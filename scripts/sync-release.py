"""Verify and stage an app release for the public website."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "releases.json"
IMAGE = "xchenya/tg-chronos"
VERSION = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-(alpha|beta|rc)\.(0|[1-9][0-9]*))?")
CHANNELS = {None: "Stable", "alpha": "Alpha", "beta": "Beta", "rc": "RC"}
ROLLING_TAGS = {"Stable": "latest", "Alpha": "alpha"}
PLATFORMS = {"linux/amd64", "linux/arm64"}
FIELDS = {"version", "channel", "tag", "digest", "publishedAt", "platforms", "changes", "limitations"}
MAX_INDEX_BYTES = 2 * 1024 * 1024


def version_number(version):
    major, minor, patch, _, iteration = VERSION.fullmatch(version).groups()
    return int(major), int(minor), int(patch), int(iteration or 0)


def validate_release(release):
    if not isinstance(release, dict) or not FIELDS <= release.keys() <= FIELDS | {"rollingTag"}:
        raise ValueError("Expected the public release fields documented in README")
    version = VERSION.fullmatch(release["version"])
    if not version or release["tag"] != release["version"][1:] or release["channel"] != CHANNELS[version[4]]:
        raise ValueError("Version, Docker tag and channel must agree")
    if release.get("rollingTag") != ROLLING_TAGS.get(release["channel"]):
        raise ValueError("Alpha and Stable releases require the alpha and latest tags, respectively")
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", release["digest"]):
        raise ValueError("Expected an OCI SHA-256 digest")
    timestamp = release["publishedAt"]
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", timestamp):
        raise ValueError("Expected a UTC publishedAt such as 2026-12-01T08:29:54Z")
    if datetime.fromisoformat(timestamp[:-1] + "+00:00") > datetime.now(timezone.utc):
        raise ValueError("Publication date is in the future")
    platforms = release["platforms"]
    if not isinstance(platforms, list) or len(platforms) != len(PLATFORMS) or set(platforms) != PLATFORMS:
        raise ValueError("Expected Linux AMD64 and ARM64")
    for field in ("changes", "limitations"):
        entries = release[field]
        if not isinstance(entries, list) or not 1 <= len(entries) <= 12:
            raise ValueError(f"{field} must have 1–12 entries")
        for entry in entries:
            if not isinstance(entry, str) or not 1 <= len(entry.strip()) <= 500 or any(
                ord(character) < 32 or character in '<>{}[]`' for character in entry
            ):
                raise ValueError(f"{field} only accepts single-line plain text")


def verify_image(release):
    query = urlencode({"service": "registry.docker.io", "scope": f"repository:{IMAGE}:pull"})
    with urlopen(f"https://auth.docker.io/token?{query}", timeout=30) as response:
        token = json.load(response)["token"]
    for reference in (release["tag"], release["digest"], release.get("rollingTag")):
        if not reference:
            continue
        request = Request(
            f"https://registry-1.docker.io/v2/{IMAGE}/manifests/{quote(reference, safe=':')}",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json",
            },
        )
        with urlopen(request, timeout=30) as response:
            raw = response.read(MAX_INDEX_BYTES + 1)
        if len(raw) > MAX_INDEX_BYTES or f"sha256:{hashlib.sha256(raw).hexdigest()}" != release["digest"]:
            raise ValueError(f"Public index for {reference} does not match the provided digest")
        platforms = set()
        for descriptor in json.loads(raw)["manifests"]:
            if descriptor.get("annotations", {}).get("vnd.docker.reference.type") == "attestation-manifest":
                continue
            platform = descriptor["platform"]
            platforms.add(f"{platform['os']}/{platform['architecture']}")
        if platforms != PLATFORMS:
            raise ValueError(f"Unexpected architectures for {reference}")


def apply_release(manifest, release):
    records = manifest["releases"]
    head = next(record for record in records if record["version"] == manifest["current"])
    same_version = next((record for record in records if record["version"] == release["version"]), None)
    if same_version is None:
        records.append(release)
        records.sort(key=lambda record: record["publishedAt"], reverse=True)
    else:
        immutable = FIELDS - {"changes", "limitations"}
        if any(release[field] != same_version[field] for field in immutable):
            raise ValueError("Published version metadata is immutable")
        if "rollingTag" in release:
            same_version["rollingTag"] = release["rollingTag"]
    channel = release["channel"]
    if (channel == "Stable" and head["channel"] != "Stable") or (
        channel == head["channel"] and version_number(release["version"]) > version_number(head["version"])
    ):
        manifest["current"] = release["version"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    original = MANIFEST.read_bytes()
    manifest = json.loads(original)
    if manifest["repository"] != f"docker.io/{IMAGE}":
        raise ValueError("Unexpected image repository")
    release = json.loads(args.release.read_text(encoding="utf-8"))
    validate_release(release)
    prepare = [sys.executable, str(ROOT / "scripts/prepare-site.py")]
    # A replay must never repair missing history with today's templates.
    subprocess.run([*prepare, "--verify-archives"], check=True)
    verify_image(release)
    prior = json.dumps(manifest, ensure_ascii=False)
    apply_release(manifest, release)
    changed = json.dumps(manifest, ensure_ascii=False) != prior
    if changed:
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        subprocess.run([*prepare, "--archive-version", release["version"]], check=True)
    except subprocess.CalledProcessError:
        if changed:
            MANIFEST.write_bytes(original)
        raise


if __name__ == "__main__":
    main()
