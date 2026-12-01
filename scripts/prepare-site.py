"""Build the public release notes and reproducible installation ZIP."""

import hashlib
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
GENERATED = ROOT / "docs/.vitepress/generated"
DOWNLOADS = ROOT / "docs/public/deploy"
DEPLOY = ROOT / "tg-chronos-deploy"
TARGETS = json.loads((ROOT / "site-targets.json").read_text(encoding="utf-8"))
DEPLOY_FILES = (".env.example", "README.md", "compose.yaml", "config/config.env.example", "init.sh")
CHANNELS = {"Alpha", "Beta", "RC", "Stable"}
ARCHITECTURES = {"linux/amd64": "Linux AMD64", "linux/arm64": "Linux ARM64"}

manifest = json.loads((ROOT / "releases.json").read_text(encoding="utf-8"))
repository = manifest["repository"]
versions = set()
sections = []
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
        or not platforms
        or len(set(platforms)) != len(platforms)
        or not set(platforms) <= ARCHITECTURES.keys()
        or not release["changes"]
        or not release["limitations"]
    ):
        raise ValueError(f"Invalid public release: {version}")
    versions.add(version)
    date = datetime.fromisoformat(release["publishedAt"].replace("Z", "+00:00"))
    date = date.astimezone(timezone(timedelta(hours=8)))
    dockerhub = repository.removeprefix("docker.io/")
    anchor = f" {{#{release['anchor']}}}" if "anchor" in release else ""
    sections.extend([
        f"## {version}{anchor}",
        "",
        f"{date:%Y-%m-%d}（北京时间） · {channel} · "
        + " / ".join(ARCHITECTURES[platform] for platform in platforms),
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
        "已知限制：" + "".join(release["limitations"]),
        "",
    ])

if not manifest["releases"] or manifest["releases"][0]["version"] != manifest["current"]:
    raise ValueError("The current release must be the first release in releases.json")

current = manifest["releases"][0]
version = current["version"]
revision = current.get("bundleRevision", 1)
if not isinstance(revision, int) or revision < 1:
    raise ValueError("Public bundle revision must be a positive integer")
artifact_version = version if revision == 1 else f"{version}-r{revision}"
bundle_name = f"tg-chronos-deploy-{artifact_version}.zip"
installer_name = f"tg-chronos-install-{artifact_version}.sh"
image = f"{repository}@{current['digest']}"
image_tag = f"{repository.removeprefix('docker.io/')}:{current['tag']}"
source = "cloudflare" if os.environ.get("CF_PAGES") == "1" else "github"
site = TARGETS[source]
DOWNLOADS.mkdir(parents=True, exist_ok=True)
GENERATED.mkdir(parents=True, exist_ok=True)


def render(filename, selected_image=image):
    text = (DEPLOY / filename).read_text(encoding="utf-8")
    return text.replace("@IMAGE@", selected_image).replace("@VERSION@", version)


def write_checksum(name):
    checksum = hashlib.sha256((DOWNLOADS / name).read_bytes()).hexdigest()
    (DOWNLOADS / f"{name}.sha256").write_text(f"{checksum}  {name}\n", encoding="ascii")
    print(f"{checksum}  {name}")
    return checksum


with ZipFile(DOWNLOADS / bundle_name, "w", compression=ZIP_STORED) as archive:
    for filename in DEPLOY_FILES:
        info = ZipInfo(f"tg-chronos-deploy/{filename}")
        info.create_system = 3
        info.external_attr = (0o100755 if filename == "init.sh" else 0o100644) << 16
        archive.writestr(info, render(filename).encode("utf-8"))

bundle_sha = write_checksum(bundle_name)
installer = (
    render("install.sh")
    .replace("@GITHUB@", TARGETS["github"])
    .replace("@CLOUDFLARE@", TARGETS["cloudflare"])
    .replace("@PLATFORMS@", " ".join(current["platforms"]))
    .replace("@BUNDLE@", bundle_name)
    .replace("@BUNDLE_SHA256@", bundle_sha)
)
(DOWNLOADS / installer_name).write_text(installer, encoding="utf-8")
write_checksum(installer_name)

(GENERATED / "deployment.json").write_text(
    json.dumps({"bundle": bundle_name, "installer": installer_name, "tag": image_tag}) + "\n",
    encoding="utf-8",
)
(GENERATED / "releases.md").write_text("\n".join(sections), encoding="utf-8")
(GENERATED / "image.md").write_text(f"```text\n{image}\n```\n", encoding="utf-8")
(GENERATED / "install.md").write_text(
    f"""```sh
download_dir=$(mktemp -d) && (
  cd "$download_dir" &&
  curl -fsSLO '{site}deploy/{installer_name}' &&
  curl -fsSLO '{site}deploy/{installer_name}.sha256' &&
  sha256sum -c '{installer_name}.sha256' &&
  sudo sh './{installer_name}' --source {source}
)
```
""",
    encoding="utf-8",
)
(GENERATED / "manual.md").write_text(
    f"""```sh
(
  set -eu
  umask 077
  install_dir="$HOME/tg-chronos"
  mkdir "$install_dir"
  cd "$install_dir"
  mkdir config

  cat > compose.yaml <<'COMPOSE_YAML'
{render("compose.yaml").rstrip()}
COMPOSE_YAML

  cat > .env.example <<'ENV_EXAMPLE'
{render(".env.example", image_tag).rstrip()}
ENV_EXAMPLE

  cat > config/config.env.example <<'POLICY_ENV'
{render("config/config.env.example").rstrip()}
POLICY_ENV

  cat > init.sh <<'INIT_SH'
{render("init.sh").rstrip()}
INIT_SH

  sh ./init.sh
  docker compose pull
  docker compose up -d --wait --wait-timeout 90
  curl -fsS http://127.0.0.1:8765/healthz
)
```
""",
    encoding="utf-8",
)
