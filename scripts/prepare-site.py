"""Build the public release notes and reproducible installation ZIP."""

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
GENERATED = ROOT / "docs/.vitepress/generated"
DOWNLOADS = ROOT / "docs/public/deploy"
DEPLOY = ROOT / "tg-chronos-deploy"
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
        f"镜像标签 [`{repository}:{tag}`](https://hub.docker.com/r/{dockerhub}/tags?name={tag})",
        "",
        "```text",
        f"{repository}@{digest}",
        "```",
        "",
        "已知限制：" + "".join(release["limitations"]),
        "",
    ])

if not manifest["releases"] or manifest["releases"][0]["version"] != manifest["current"]:
    raise ValueError("The current release must be the first release in releases.json")

current = manifest["releases"][0]
name = f"tg-chronos-deploy-{current['version']}.zip"
image = f"{repository}@{current['digest']}"
DOWNLOADS.mkdir(parents=True, exist_ok=True)
GENERATED.mkdir(parents=True, exist_ok=True)

with ZipFile(DOWNLOADS / name, "w", compression=ZIP_STORED) as archive:
    for filename in DEPLOY_FILES:
        contents = (DEPLOY / filename).read_text(encoding="utf-8")
        contents = contents.replace("@IMAGE@", image).replace("@VERSION@", current["version"])
        info = ZipInfo(f"tg-chronos-deploy/{filename}")
        info.create_system = 3
        info.external_attr = (0o100755 if filename == "init.sh" else 0o100644) << 16
        archive.writestr(info, contents.encode("utf-8"))

checksum = hashlib.sha256((DOWNLOADS / name).read_bytes()).hexdigest()
(DOWNLOADS / f"{name}.sha256").write_text(f"{checksum}  {name}\n", encoding="ascii")
(GENERATED / "deployment.json").write_text(
    json.dumps({"name": name, "sha256": checksum, "image": image}) + "\n",
    encoding="utf-8",
)
(GENERATED / "releases.md").write_text("\n".join(sections), encoding="utf-8")
print(f"{checksum}  {name}")
