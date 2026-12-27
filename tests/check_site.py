"""Check actual generated pages, including references resolved from nested routes."""
import argparse
import hashlib
import json
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
TARGETS = json.loads((ROOT / "site-targets.json").read_text())
MANIFEST = json.loads((ROOT / "releases.json").read_text())
ARCHIVES = json.loads((ROOT / "release-archives.json").read_text())


class Page(HTMLParser):
    def __init__(self, path, url):
        super().__init__()
        self.url = url
        self.headings = defaultdict(str)
        self.sections = defaultdict(str)
        self.links = defaultdict(list)
        self.section = ""
        self.heading = None
        self.in_main = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "main":
            self.in_main = True
        if not self.in_main:
            return
        if tag == "h2":
            self.heading = self.section = attrs["id"]
        if tag == "a" and "href" in attrs and "header-anchor" not in attrs.get("class", ""):
            self.links[self.section].append(urljoin(self.url, attrs["href"]))

    def handle_data(self, data):
        if self.in_main:
            self.sections[self.section] += data
        if self.heading:
            self.headings[self.heading] += data

    def handle_endtag(self, tag):
        if tag == "h2":
            self.heading = None
        if tag == "main":
            self.in_main = False

    def has_link(self, url):
        return any(url in links for links in self.links.values())


def check_upgrade(dist, target):
    base = TARGETS[target]
    suffix = ".html" if target == "github" else ""

    def page(name):
        route = name.removesuffix("index") if name.endswith("/index") else name + suffix
        return Page(dist / f"{name}.html", urljoin(base, route))

    upgrade = page("deploy/upgrade")
    releases = page("releases")
    bootstrap = upgrade.url + "#beta6-bootstrap"
    historical = upgrade.url + "#beta4-adoption"
    for name in ("wiki/updates", "wiki/user-guide", "deploy/index", "releases"):
        source = page(name)
        assert source.has_link(bootstrap), f"{source.url} must link to {bootstrap}"
        assert source.has_link(historical) == (name == "wiki/user-guide"), source.url

    for anchor, number in (("beta6-bootstrap", "6"), ("beta4-adoption", "4")):
        version = f"v0.9.5-beta.{number}"
        expected = f"v0-9-5-beta-{number}"
        assert f"Beta.{number}" in upgrade.headings[anchor], (anchor, upgrade.headings[anchor])
        links = [link for link in upgrade.links[anchor] if link.startswith(releases.url + "#")]
        assert links and set(links) == {releases.url + "#" + expected}, (anchor, links)
        assert version in releases.headings[expected], expected
        record = next(r for r in MANIFEST["releases"] if r["version"] == version)
        assert record["digest"] in releases.sections[expected], version
    assert "Beta.3" in upgrade.headings["beta4-adoption"]
    for text in ("v0.9.5-beta.6", "data/runtime", "/var/lib/tg-chronos/runtime", "应用载荷", "宿主更新器"):
        assert text in upgrade.sections["beta6-bootstrap"], text

    for tag in ("alpha.21", "beta.1", "beta.4", "beta.6"):
        with ZipFile(dist / f"deploy/tg-chronos-deploy-v0.9.5-{tag}.zip") as archive:
            compose = archive.read("tg-chronos-deploy/compose.yaml").decode()
            assert ("source: ./data/runtime" in compose) == (tag == "beta.6"), tag
            if tag == "beta.6":
                assert "target: /var/lib/tg-chronos/runtime" in compose


def check_downloads(dist, target):
    base = TARGETS[target]
    suffix = ".html" if target == "github" else ""
    release_page = Page(dist / "releases.html", urljoin(base, "releases" + suffix))
    downloads = dist / "deploy"
    fixed = set()
    for release in MANIFEST["releases"]:
        version = release["version"]
        anchor = release.get("anchor", version.replace(".", "-"))
        assert version in release_page.headings[anchor], anchor
        assert release["digest"] in release_page.sections[anchor], version
        expected = set()
        for revision, hashes in enumerate(ARCHIVES[version], 1):
            identity = version if revision == 1 else f"{version}-r{revision}"
            for kind, digest in hashes.items():
                name = f"tg-chronos-deploy-{identity}.zip" if kind == "zip" else f"tg-chronos-install-{identity}.sh"
                payload = downloads / name
                assert hashlib.sha256(payload.read_bytes()).hexdigest() == digest, name
                assert (downloads / (name + ".sha256")).read_bytes() == f"{digest}  {name}\n".encode(), name
                for filename in (name, name + ".sha256"):
                    fixed.add(filename)
                    expected.add(urljoin(base, "deploy/" + filename))
        linked = {url for url in release_page.links[anchor] if "/deploy/tg-chronos-" in url}
        assert linked == expected, (version, linked ^ expected)
    assert fixed == {file.name for file in downloads.glob("tg-chronos-*-v*")}

    current = MANIFEST["current"]
    revision = len(ARCHIVES[current])
    identity = current if revision == 1 else f"{current}-r{revision}"
    pinned = downloads / f"tg-chronos-deploy-{identity}.zip"
    assert (downloads / "tg-chronos-deploy.zip").read_bytes() == pinned.read_bytes()
    pointer = downloads / f"tg-chronos-install-{identity}.sh.sha256"
    assert (downloads / "current-installer.sha256").read_bytes() == pointer.read_bytes()
    aliases = [dist / "install.sh", downloads / "tg-chronos-deploy.zip"]
    if any(r.get("rollingTag") == "alpha" for r in MANIFEST["releases"]):
        aliases.append(downloads / "tg-chronos-deploy-alpha.zip")
        with ZipFile(aliases[-1]) as archive:
            assert f'TG_CHRONOS_IMAGE={MANIFEST["repository"]}:alpha' in archive.read(
                "tg-chronos-deploy/.env.example").decode().splitlines()
    installer = aliases[0].read_text()
    assert f"source='{target}'" in installer and f"site='{base}'" in installer
    deploy = Page(dist / "deploy/index.html", urljoin(base, "deploy/"))
    for path in aliases:
        check = path.with_name(path.name + ".sha256")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert check.read_bytes() == f"{digest}  {path.name}\n".encode(), path
        for file in (path, check):
            assert deploy.has_link(urljoin(base, file.relative_to(dist).as_posix())), file
    print(f"{target}: verified {len(fixed)} fixed files, {len(aliases)} aliases and the installer pointer")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=TARGETS)
    parser.add_argument("dist", nargs="?", type=Path, default=ROOT / "docs/.vitepress/dist")
    args = parser.parse_args()
    check_downloads(args.dist, args.target)
    check_upgrade(args.dist, args.target)
    print(f"{args.target}: verified Beta.6 and historical Beta.4 upgrade destinations")
