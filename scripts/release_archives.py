"""Check immutable public downloads. Only an explicit new revision can add files."""
import hashlib
import json
import os
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "docs/public"
DOWNLOADS = PUBLIC / "deploy"
DEPLOY = ROOT / "tg-chronos-deploy"
CATALOG = ROOT / "release-archives.json"
TARGETS = json.loads((ROOT / "site-targets.json").read_text(encoding="utf-8"))
DEPLOY_FILES = (".env.example", "README.md", "compose.yaml", "config/config.env.example", "init.sh")


def render(filename, version, image):
    text = (DEPLOY / filename).read_text(encoding="utf-8")
    return text.replace("@IMAGE@", image).replace("@VERSION@", version)


def with_sites(text):
    return text.replace("@GITHUB@", TARGETS["github"]).replace("@CLOUDFLARE@", TARGETS["cloudflare"])


def bundle_bytes(version, image):
    output = BytesIO()
    with ZipFile(output, "w", compression=ZIP_STORED) as archive:
        for filename in DEPLOY_FILES:
            # ZipInfo defaults to a fixed 1980 timestamp, independent of build time.
            info = ZipInfo(f"tg-chronos-deploy/{filename}")
            info.create_system = 3
            info.external_attr = (0o100755 if filename == "init.sh" else 0o100644) << 16
            archive.writestr(info, render(filename, version, image).encode("utf-8"))
    return output.getvalue()


def checksum_path(path):
    return path.with_name(path.name + ".sha256")


def checksum_bytes(path, data):
    return f"{hashlib.sha256(data).hexdigest()}  {path.name}\n".encode("ascii")


def write_generated(path, data):
    # Replace the alias itself, never follow a stale link into a fixed archive.
    with TemporaryDirectory(dir=path.parent) as temporary:
        source = Path(temporary) / path.name
        source.write_bytes(data)
        source.replace(path)


def write_download(path, data):
    write_generated(path, data)
    write_generated(checksum_path(path), checksum_bytes(path, data))


def artifact_paths(version, revision, directory=DOWNLOADS):
    suffix = version if revision == 1 else f"{version}-r{revision}"
    return {
        "zip": directory / f"tg-chronos-deploy-{suffix}.zip",
        "installer": directory / f"tg-chronos-install-{suffix}.sh",
    }


def all_files(paths):
    for path in paths.values():
        yield path
        yield checksum_path(path)


def checked_artifacts(version, revision, image, expected, directory=DOWNLOADS):
    label = f"{version} r{revision}"
    if not isinstance(expected, dict) or set(expected) not in ({"zip"}, {"zip", "installer"}):
        raise ValueError(f"{label}: invalid archive definition in {CATALOG.name}")
    paths = {key: path for key, path in artifact_paths(version, revision, directory).items() if key in expected}
    for path in all_files(paths):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{label}: missing or unsafe archive file {path}")
    for key, path in paths.items():
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected[key]:
            raise ValueError(f"{label}: published SHA-256 mismatch for {path}")
        check = checksum_path(path)
        if check.read_bytes() != checksum_bytes(path, data):
            raise ValueError(f"{label}: invalid checksum or filename in {check}")

    bundle = paths["zip"]
    try:
        with ZipFile(bundle) as archive:
            config = archive.read("tg-chronos-deploy/.env.example").decode("utf-8")
    except (BadZipFile, KeyError, UnicodeError) as exc:
        raise ValueError(f"{label}: invalid deployment ZIP {bundle}") from exc
    images = [line for line in config.splitlines() if line.startswith("TG_CHRONOS_IMAGE=")]
    if images != [f"TG_CHRONOS_IMAGE={image}"]:
        raise ValueError(f"{label}: different image in {bundle}")
    if "installer" in paths:
        installer = paths["installer"]
        lines = installer.read_text(encoding="utf-8").splitlines()
        if (f"image='{image}'" not in lines or f"bundle='{bundle.name}'" not in lines
                or not any(expected["zip"] in line and "sha256sum -c" in line for line in lines)):
            raise ValueError(f"{label}: image or ZIP mismatch in {installer}")
    return paths


def alpha21_r2(bundle, image):
    """Keep Alpha.21's five mounts and update policy independent of rolling templates."""
    version = "v0.9.5-alpha.21"
    original = {
        "zip": "bfc3d1b70da0fdaed5fb0ef5fe888425f33317ea5632abd9b00781294da0ea39",
        "installer": "2009fb8ca20decd9bb088b07dff11b65c96200c4a566024c84e44ee067b6970d",
    }
    paths = checked_artifacts(version, 1, image, original)
    init = (ROOT / "scripts/alpha21-r2/init.sh").read_bytes()
    output = BytesIO()
    with ZipFile(paths["zip"]) as source, ZipFile(output, "w") as target:
        for entry in source.infolist():
            data = init if entry.filename == "tg-chronos-deploy/init.sh" else source.read(entry)
            target.writestr(entry, data)
    data = output.getvalue()
    installer = (paths["installer"].read_bytes()
                 .replace(paths["zip"].name.encode(), bundle.name.encode())
                 .replace(original["zip"].encode(), hashlib.sha256(data).hexdigest().encode()))
    return data, installer


def create_revision(release, image, catalog):
    version = release["version"]
    revision = release.get("bundleRevision", 1)
    # Validate in isolation. Hard links below fail if any destination already exists.
    with TemporaryDirectory(dir=DOWNLOADS) as temporary:
        staging = Path(temporary)
        paths = artifact_paths(version, revision, staging)
        bundle = paths["zip"]
        if (version, revision) == ("v0.9.5-alpha.21", 2):
            data, installer = alpha21_r2(bundle, image)
        else:
            data = bundle_bytes(version, image)
            installer = (with_sites(render("install.sh", version, image))
                         .replace("@PLATFORMS@", " ".join(release["platforms"]))
                         .replace("@BUNDLE@", bundle.name)
                         .replace("@BUNDLE_SHA256@", hashlib.sha256(data).hexdigest())
                         .encode("utf-8"))
        write_download(bundle, data)
        write_download(paths["installer"], installer)
        hashes = {key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in paths.items()}
        checked_artifacts(version, revision, image, hashes, staging)
        catalog.setdefault(version, []).append(hashes)
        added = []
        try:
            for path in all_files(paths):
                destination = DOWNLOADS / path.name
                os.link(path, destination)
                added.append(destination)
            write_generated(CATALOG, (json.dumps(catalog, indent=2) + "\n").encode("utf-8"))
        except BaseException:
            for path in added:
                path.unlink()
            raise
    return artifact_paths(version, revision)


def verified_archives(manifest, create=None):
    """Return verified files by version and revision, including intentional gaps."""
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    result = {}
    expected_files = set()
    pending = None
    for release in manifest["releases"]:
        version = release["version"]
        revision = release.get("bundleRevision", 1)
        image = f"{manifest['repository']}@{release['digest']}"
        entries = catalog.get(version)
        label = f"{version} r{revision}"
        if type(revision) is not int or revision < 1:
            raise ValueError(f"{label}: expected a positive integer bundleRevision")
        if version == create and version not in catalog and revision == 1:
            entries = []
            pending = release, image
        elif not isinstance(entries, list):
            raise ValueError(f"{label}: missing archive definition in {CATALOG.name}")
        elif entries and version == create and revision == len(entries) + 1:
            pending = release, image
        elif len(entries) != revision and (entries or "bundleRevision" in release):
            raise ValueError(f"{label}: revision count mismatch in {CATALOG.name}")
        result[version] = []
        for number, hashes in enumerate(entries, start=1):
            paths = checked_artifacts(version, number, image, hashes)
            expected_files.update(all_files(paths))
            result[version].append(paths)

    unknown = catalog.keys() - result.keys()
    if unknown:
        raise ValueError(f"Unknown versions in {CATALOG.name}: {sorted(unknown)}")
    extras = set(DOWNLOADS.glob("tg-chronos-*-v*")) - expected_files
    if extras:
        raise ValueError(f"Undeclared versioned archive in {CATALOG.name}: {min(extras)}")
    current = manifest["current"]
    if not (pending and pending[0]["version"] == current):
        if not result[current] or "installer" not in result[current][-1]:
            raise ValueError(f"{current}: default installation requires a ZIP and installer in {CATALOG.name}")
    if pending:
        release, image = pending
        result[create].append(create_revision(release, image, catalog))
    return result
