"""Build the public release notes and reproducible installation ZIP."""

import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
GENERATED = ROOT / "docs/.vitepress/generated"
PUBLIC = ROOT / "docs/public"
DOWNLOADS = PUBLIC / "deploy"
DEPLOY = ROOT / "tg-chronos-deploy"
TARGETS = json.loads((ROOT / "site-targets.json").read_text(encoding="utf-8"))
DEPLOY_FILES = (".env.example", "README.md", "compose.yaml", "config/config.env.example", "init.sh")
CHANNELS = {"Alpha", "Beta", "RC", "Stable"}
ROLLING_TAGS = {"Alpha": "alpha", "Stable": "latest"}
ARCHITECTURES = {"linux/amd64": "Linux AMD64", "linux/arm64": "Linux ARM64"}

manifest = json.loads((ROOT / "releases.json").read_text(encoding="utf-8"))
repository = manifest["repository"]
versions = set()
for release in manifest["releases"]:
    version = release["version"]
    tag = release["tag"]
    digest = release["digest"]
    channel = release["channel"]
    platforms = release["platforms"]
    if (
        version in versions
        or not re.fullmatch(r"v\d+\.\d+\.\d+(?:-[a-z]+\.\d+)?", version)
        or version != f"v{tag}"
        or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
        or channel not in CHANNELS
        or ("rollingTag" in release and release["rollingTag"] != ROLLING_TAGS.get(channel, ""))
        or not platforms
        or len(set(platforms)) != len(platforms)
        or not set(platforms) <= ARCHITECTURES.keys()
        or not release["changes"]
        or not release["limitations"]
    ):
        raise ValueError(f"Invalid public release: {version}")
    versions.add(version)


releases = {release["version"]: release for release in manifest["releases"]}
current = releases[manifest["current"]]
latest = max(releases.values(), key=lambda r: datetime.fromisoformat(r["publishedAt"].replace("Z", "+00:00")))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--archive-version", choices=releases, help="Generate versioned files and print their names")
args = parser.parse_args()
source = "cloudflare" if os.environ.get("CF_PAGES") == "1" else "github"
site = TARGETS[source]
DOWNLOADS.mkdir(parents=True, exist_ok=True)
GENERATED.mkdir(parents=True, exist_ok=True)


def render(filename, version, image):
    text = (DEPLOY / filename).read_text(encoding="utf-8")
    return text.replace("@IMAGE@", image).replace("@VERSION@", version)


def release_anchor(record):
    # Keep the original Markdown slugs, including the two short Alpha anchors.
    return record.get("anchor", record["version"].replace(".", "-"))


def version_links():
    roles = [(latest, "最新发布"), (current, "默认安装")]
    if latest == current:
        roles = [(current, "最新发布 · 默认安装")]
    page = "/releases" if source == "cloudflare" else "/releases.html"
    return [
        {"label": label, "version": record["version"], "channel": record["channel"],
         "link": f"{page}#{release_anchor(record)}"}
        for record, label in roles
    ]


def checksum_line(path):
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    return f"{checksum}  {path.name}\n"


def artifact_paths(version, revision):
    if type(revision) is not int or revision < 1:
        raise ValueError("Public bundle revision must be a positive integer")
    artifact_version = version if revision == 1 else f"{version}-r{revision}"
    bundle = DOWNLOADS / f"tg-chronos-deploy-{artifact_version}.zip"
    installer = DOWNLOADS / f"tg-chronos-install-{artifact_version}.sh"
    checksums = [path.with_name(f"{path.name}.sha256") for path in (bundle, installer)]
    return [bundle, installer, *checksums]


def write_bundle(bundle, version, image):
    with ZipFile(bundle, "w", compression=ZIP_STORED) as archive:
        for filename in DEPLOY_FILES:
            info = ZipInfo(f"tg-chronos-deploy/{filename}")
            info.create_system = 3
            info.external_attr = (0o100755 if filename == "init.sh" else 0o100644) << 16
            archive.writestr(info, render(filename, version, image).encode("utf-8"))


def write_checksum(path):
    path.with_name(f"{path.name}.sha256").write_text(checksum_line(path), encoding="ascii")


def checked_artifacts(release):
    version = release["version"]
    archive_files = artifact_paths(version, release.get("bundleRevision", 1))
    bundle, installer, *checksums = archive_files
    image = f"{repository}@{release['digest']}"

    if not any(path.exists() for path in archive_files):
        write_bundle(bundle, version, image)
        installer.write_text(
            with_sites(render("install.sh", version, image))
            .replace("@PLATFORMS@", " ".join(release["platforms"]))
            .replace("@BUNDLE@", bundle.name)
            .replace("@BUNDLE_SHA256@", checksum_line(bundle).split()[0]),
            encoding="utf-8",
        )
        for path in (bundle, installer):
            write_checksum(path)

    if not all(path.is_file() for path in archive_files):
        raise ValueError(f"Incomplete deployment archive for {release['version']}")
    for path, checksum in zip((bundle, installer), checksums):
        if checksum.read_text(encoding="ascii") != checksum_line(path):
            raise ValueError(f"Invalid checksum for {path.name}")
    with ZipFile(bundle) as archive:
        config = archive.read("tg-chronos-deploy/.env.example").decode("utf-8")
        if f"TG_CHRONOS_IMAGE={image}" not in config.splitlines():
            raise ValueError(f"{bundle.name} uses a different image")
    installer_text = installer.read_text(encoding="utf-8")
    if not all(line in installer_text.splitlines() for line in (
        f"image='{image}'",
        f"bundle='{bundle.name}'",
    )) or checksum_line(bundle).split()[0] not in installer_text:
        raise ValueError(f"{installer.name} uses a different image or ZIP")

    return archive_files


def with_sites(text):
    return text.replace("@GITHUB@", TARGETS["github"]).replace("@CLOUDFLARE@", TARGETS["cloudflare"])


if args.archive_version:
    print(*(path.relative_to(ROOT).as_posix() for path in checked_artifacts(releases[args.archive_version])), sep="\n")
    raise SystemExit(0)

bundle, _, _, installer_checksum = checked_artifacts(current)
(DOWNLOADS / "current-installer.sha256").write_bytes(installer_checksum.read_bytes())
public_installer = PUBLIC / "install.sh"
public_installer.write_text(
    with_sites((DEPLOY / "install-current.sh").read_text(encoding="utf-8")).replace("@SOURCE@", source),
    encoding="utf-8",
)
write_checksum(public_installer)

public_bundle = DOWNLOADS / "tg-chronos-deploy.zip"
public_bundle.write_bytes(bundle.read_bytes())
write_checksum(public_bundle)

alpha_bundle = DOWNLOADS / "tg-chronos-deploy-alpha.zip"
has_alpha = any(release.get("rollingTag") == "alpha" for release in releases.values())
if has_alpha:
    write_bundle(alpha_bundle, "Alpha 滚动版", f"{repository}:alpha")
    write_checksum(alpha_bundle)
else:
    alpha_bundle.unlink(missing_ok=True)
    alpha_bundle.with_name(f"{alpha_bundle.name}.sha256").unlink(missing_ok=True)

dockerhub = repository.removeprefix("docker.io/")
image = f"{repository}@{current['digest']}"
image_tag = f"{dockerhub}:{current['tag']}"
compose_tag = f"{dockerhub}:{current.get('rollingTag', current['tag'])}"
choices = version_links()

(GENERATED / "deployment.json").write_text(
    json.dumps({
        "downloads": {
            "installer": f"/{public_installer.name}",
            "bundle": f"/deploy/{public_bundle.name}",
            "alpha": f"/deploy/{alpha_bundle.name}" if has_alpha else None,
        },
        "tag": image_tag,
        "composeTag": compose_tag,
        "rollingTag": current.get("rollingTag"),
        "versions": choices,
    }, ensure_ascii=False) + "\n",
    encoding="utf-8",
)
sections = []
for release in manifest["releases"]:
    version = release["version"]
    tag = release["tag"]
    digest = release["digest"]
    platforms = release["platforms"]
    channel = release["channel"]
    date = datetime.fromisoformat(release["publishedAt"].replace("Z", "+00:00"))
    date = date.astimezone(timezone(timedelta(hours=8)))
    role = next((item["label"] for item in choices if item["version"] == version), None)
    if release == current:
        role = role.replace("默认安装", "推荐 · 默认安装")
    badge = f' <span class="release-role">{role}</span>' if role else ""
    sections.extend([
        f"## {version} {{#{release_anchor(release)}}}",
        "",
        f"{date:%Y-%m-%d}（北京时间） · {channel} · "
        + " / ".join(ARCHITECTURES[platform] for platform in platforms) + badge,
        "",
        *[f"- {item}" for item in release["changes"]],
        "",
        f"镜像标签 [`{dockerhub}:{tag}`](https://hub.docker.com/r/{dockerhub}/tags?name={tag})",
        "",
        "::: details 固定镜像摘要",
        "",
        "```text",
        f"{repository}@{digest}",
        "```",
        "",
        ":::",
        "",
        "**已知限制**",
        "",
        *[f"- {item}" for item in release["limitations"]],
        "",
    ])

    if version == "v0.9.5-beta.6":
        sections.extend(["[升级到 Beta.6 前检查挂载与兼容性](/deploy/upgrade#beta6-bootstrap)", ""])

    archive_links = []
    latest_revision = release.get("bundleRevision", 1)
    for revision in range(latest_revision, 0, -1):
        bundle_archive, installer_archive, *_ = artifact_paths(version, revision)
        for path, label in ((bundle_archive, "部署 ZIP"), (installer_archive, "安装脚本")):
            if not path.is_file() or not path.with_name(f"{path.name}.sha256").is_file():
                continue
            if latest_revision > 1:
                label += f"（修订 {revision}）" if revision > 1 else "（初版）"
            href = f"./deploy/{path.name}"
            archive_links.append(
                f'<div class="archive-row"><a href="{href}" download aria-label="{version} {label}">{label}</a>'
                f'<a href="{href}.sha256" download aria-label="{version} {label} SHA-256">SHA-256</a></div>'
            )
    if archive_links:
        if role:
            sections.extend(["**固定版本下载**", "", *archive_links, ""])
        else:
            sections.extend(["::: details 固定版本下载", "", *archive_links, "", ":::", ""])

(GENERATED / "releases.md").write_text("\n".join(sections), encoding="utf-8")
(GENERATED / "image.md").write_text(f"```text\n{image}\n```\n", encoding="utf-8")
(GENERATED / "install.md").write_text(
    f"""```sh
download_dir=$(mktemp -d) && (
  cd "$download_dir" &&
  curl -fsSLO '{site}install.sh' &&
  curl -fsSLO '{site}install.sh.sha256' &&
  sha256sum -c install.sh.sha256 &&
  sudo sh ./install.sh
)
```
""",
    encoding="utf-8",
)
(GENERATED / "manual.md").write_text(
    f"```yaml\n{render('compose.manual.yaml', current['version'], compose_tag).rstrip()}\n```\n",
    encoding="utf-8",
)
