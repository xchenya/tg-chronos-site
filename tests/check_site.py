"""Check actual generated pages, including references resolved from nested routes."""
import argparse
import json
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
TARGETS = json.loads((ROOT / "site-targets.json").read_text())
MANIFEST = json.loads((ROOT / "releases.json").read_text())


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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=TARGETS)
    parser.add_argument("dist", nargs="?", type=Path, default=ROOT / "docs/.vitepress/dist")
    args = parser.parse_args()
    check_upgrade(args.dist, args.target)
    print(f"{args.target}: verified Beta.6 and historical Beta.4 upgrade destinations")
