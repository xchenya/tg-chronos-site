"""Check actual generated pages, including references resolved from nested routes."""
import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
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
        self.in_footer = False
        self.ids = set()
        self.references = []
        self.canonicals = []
        self.icons = set()
        self.nav = []
        self.footer = []
        self.h1 = 0
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        classes = attrs.get("class", "").split()
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "footer" and "VPFooter" in classes:
            self.in_footer = True
        if tag == "h1":
            self.h1 += 1
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs["href"])
        elif tag in ("a", "link", "img", "script"):
            href = attrs.get("href") or attrs.get("src")
            if href:
                self.references.append(href)
                if attrs.get("rel") in ("icon", "apple-touch-icon"):
                    self.icons.add(urlsplit(href).path)
                if "VPNavBarMenuLink" in classes:
                    self.nav.append(urljoin(self.url, href))
                if self.in_footer:
                    self.footer.append(urljoin(self.url, href))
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
        if tag == "footer":
            self.in_footer = False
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
    staged = upgrade.url + "#alpha21-staged"
    assert staged in releases.links["v0-9-5-alpha-21"]
    assert staged in page("deploy/index").links[""]
    steps = ("beta2-data-format", "beta3-data-format", "beta4-adoption", "beta6-runtime")
    links = upgrade.links["alpha21-staged"]
    assert all(upgrade.url + "#" + step in links for step in steps)
    for text in ("7 → 7", "7 → 8", "8 → 8", "试恢复", "新增写入"):
        assert text in upgrade.sections["alpha21-staged"], text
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

    for tag in ("alpha.21", "beta.1", "beta.2", "beta.3", "beta.4", "beta.6"):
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
    check_instructions(dist, base, suffix, deploy, release_page)
    install = deploy.sections["一键安装-推荐"]
    for filename in ("install.sh", "install.sh.sha256"):
        assert f"'{base}{filename}'" in install, (base, filename)
    for option in ("--source github", "--source cloudflare", "同名项目"):
        assert option in install, (base, option)
    for text in ("Alpha.21", "Beta.6", "缺少 compose.yaml", "递归更改属主", "docker compose ps -a"):
        assert text in deploy.sections["zip"], (base, text)
    for path in aliases:
        check = path.with_name(path.name + ".sha256")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert check.read_bytes() == f"{digest}  {path.name}\n".encode(), path
        for file in (path, check):
            assert deploy.has_link(urljoin(base, file.relative_to(dist).as_posix())), file
    print(f"{target}: verified {len(fixed)} fixed files, {len(aliases)} aliases and the installer pointer")


def check_instructions(dist, base, suffix, deploy, release_page):
    releases = MANIFEST["releases"]
    current = next(item for item in releases if item["version"] == MANIFEST["current"])
    latest = max(releases, key=lambda item: datetime.fromisoformat(item["publishedAt"].replace("Z", "+00:00")))
    roles = [(latest, "最新发布"), (current, "默认安装")] if latest != current else [(current, "最新发布 · 默认安装")]
    for record, role in roles:
        version = record["version"]
        anchor = record.get("anchor", version.replace(".", "-"))
        for page in (deploy, release_page):
            assert role + version in page.sections[""], (page.url, role, version)
            assert release_page.url + "#" + anchor in page.links[""], (page.url, anchor)
        assert record["channel"] in release_page.sections[anchor]
        assert role.replace("默认安装", "推荐 · 默认安装") in release_page.sections[anchor]

    repository = MANIFEST["repository"].removeprefix("docker.io/")
    tag = f"{repository}:{current['tag']}"
    manual = f"{repository}:{current.get('rollingTag', current['tag'])}"
    assert tag in deploy.sections[""] and manual in deploy.sections[""]
    yaml = (ROOT / "tg-chronos-deploy/compose.manual.yaml").read_text()
    yaml = yaml.replace("@IMAGE@", manual).replace("@VERSION@", current["version"]).rstrip()
    for name in ("manual", "configuration", "backup", "upgrade"):
        page = Page(dist / f"deploy/{name}.html", urljoin(base, "deploy/" + name + suffix))
        if name == "manual":
            assert yaml in page.sections["安装"], page.url
        if name == "configuration":
            assert f"{MANIFEST['repository']}@{current['digest']}" in page.sections["固定镜像"], page.url
        if name == "backup":
            assert "创建时间、应用版本和验证状态" in page.sections["项目目录备份与恢复"], page.url
            assert page.url + "#应用内加密备份" in {unquote(link) for link in page.links["恢复"]}
            for text in ("待验证", "完整性和试恢复通过", "备份时单独记录的版本", "暂停切换"):
                assert text in page.sections["应用内加密备份"], (page.url, text)
        # Code highlighted by the theme must still copy exactly as tested.
        markdown = (ROOT / f"docs/deploy/{name}.md").read_text()
        for snippet in re.findall(r"```(?:sh|yaml)\n(.*?)\n```", markdown, re.S):
            assert any(snippet in text for text in page.sections.values()), (page.url, snippet[:50])


def check_routes(dist, target):
    base = TARGETS[target]
    root = urlsplit(base)
    suffix = ".html" if target == "github" else ""
    pages = {}
    for source in (ROOT / "docs").rglob("*.md"):
        if ".vitepress" in source.parts:
            continue
        name = source.relative_to(ROOT / "docs").with_suffix(".html")
        route = name.as_posix()
        if name.name == "index.html":
            route = route.removesuffix("index.html")
        elif not suffix:
            route = route.removesuffix(".html")
        url = urljoin(base, route)
        pages[urlsplit(url).path] = Page(dist / name, url)
    sitemap = ET.parse(dist / "sitemap.xml")
    locations = [element.text for element in sitemap.iterfind(".//{*}loc")]
    assert sorted(locations) == sorted(p.url for p in pages.values()), "sitemap differs from canonical routes"
    assert (dist / "404.html").is_file()
    expected_icons = {root.path + name for name in (
        "chronos.svg", "favicon.ico", "favicon-32.png", "apple-touch-icon.png")}
    internal_hosts = {urlsplit(address).netloc for address in TARGETS.values()}
    count = 0
    for page in pages.values():
        assert page.h1 == 1 and page.canonicals == [page.url], page.url
        assert page.icons == expected_icons, page.url
        assert page.nav == [base + path for path in ("", "deploy/", "wiki/", "releases" + suffix,
                                                      "feedback" + suffix)], page.url
        assert page.footer == [base + "third-party-notices.txt"] + [
            base + name + suffix for name in ("disclaimer", "terms", "privacy")], page.url
        for href in page.references:
            ref = urlsplit(urljoin(page.url, href))
            if ref.netloc not in internal_hosts:
                continue
            label = f"{page.url} -> {href}"
            assert ref.netloc == root.netloc and ref.path.startswith(root.path), label
            if ref.path in pages:
                assert not ref.fragment or unquote(ref.fragment) in pages[ref.path].ids, label
            else:
                file = dist / unquote(ref.path.removeprefix(root.path))
                assert file.suffix != ".html" and file.is_file(), label
            count += 1
    # Only fingerprinted assets may receive the long-lived Cloudflare cache rule.
    for asset in (dist / "assets").rglob("*"):
        if asset.is_file():
            assert re.search(r"\.[\w-]{8}(?:\.lean)?\.(?:css|js|woff2)$", asset.name), asset
    headers = (dist / "_headers").read_text()
    assert "/assets/*\n  Cache-Control: public, max-age=31536000, immutable" in headers
    for path in ("install.sh", "deploy/tg-chronos-deploy.zip", "deploy/tg-chronos-deploy-alpha.zip"):
        for ending in ("", ".sha256"):
            assert f"/{path}{ending}\n  Cache-Control: no-cache" in headers
    assert "/deploy/current-installer.sha256\n  Cache-Control: no-cache" in headers
    print(f"{target}: verified {len(pages)} canonical pages, sitemap and {count} local references")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=TARGETS)
    parser.add_argument("dist", nargs="?", type=Path, default=ROOT / "docs/.vitepress/dist")
    args = parser.parse_args()
    check_routes(args.dist, args.target)
    check_downloads(args.dist, args.target)
    check_upgrade(args.dist, args.target)
    print(f"{args.target}: verified Alpha.21 stages and Beta.6 and Beta.4 upgrade destinations")
