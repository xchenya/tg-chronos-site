import json
from zipfile import ZipFile

from site_fixture import SiteFixture


class VersionTests(SiteFixture):
    def deployment(self, cf=False):
        self.save()
        self.prepare(cf=cf)
        data = json.loads((self.generated / "deployment.json").read_text())
        self.assertIn("image: " + data["composeTag"] + "\n", (self.generated / "manual.md").read_text())
        current = next(r for r in self.manifest["releases"] if r["version"] == self.manifest["current"])
        self.assertIn(f":{current['tag']}", data["tag"])
        revision = current.get("bundleRevision", 1)
        suffix = f"-r{revision}" if revision > 1 else ""
        fixed = self.downloads / f"tg-chronos-deploy-{current['version']}{suffix}.zip"
        default = self.downloads / "tg-chronos-deploy.zip"
        self.assertEqual(default.read_bytes(), fixed.read_bytes())
        with ZipFile(default) as archive:
            env = archive.read("tg-chronos-deploy/.env.example").decode()
            self.assertIn(f"TG_CHRONOS_IMAGE={self.manifest['repository']}@{current['digest']}", env)
        return data

    def test_latest_by_date_is_independent_of_default(self):
        self.manifest["current"] = "v0.9.5-alpha.21"
        self.manifest["releases"].reverse()
        beta = next(r for r in self.manifest["releases"] if r["version"] == "v0.9.5-beta.6")
        beta["publishedAt"] = "2099-01-01T00:00:00Z"
        for cf in (False, True):
            data = self.deployment(cf)
            base = "/releases" if cf else "/releases.html"
            self.assertEqual([(v["label"], v["link"]) for v in data["versions"]], [
                ("最新发布", base + "#v0-9-5-beta-6"), ("默认安装", base + "#v0-9-5-alpha-21")])
            self.assertEqual(data["rollingTag"], "alpha")
            self.assertEqual(data["composeTag"], "xchenya/tg-chronos:alpha")

    def test_stable_remains_default_after_a_new_alpha(self):
        stable = self.public_record("v99.0.0", "Stable", "2099-01-01T00:00:00Z")
        alpha = self.public_record("v99.1.0-alpha.1", "Alpha", "2099-01-02T00:00:00Z")
        for release in (stable, alpha):
            self.sync["apply_release"](self.manifest, release)
            self.save()
            self.prepare("--archive-version", release["version"])
            data = self.deployment()
            self.assertEqual(self.manifest["current"], stable["version"])
            self.assertEqual(data["composeTag"], "xchenya/tg-chronos:latest")
            if release == stable:
                self.assertEqual(len(data["versions"]), 1)
                self.assertEqual(data["versions"][0]["label"], "最新发布 · 默认安装")
            else:
                self.assertEqual([v["channel"] for v in data["versions"]], ["Alpha", "Stable"])

    def test_no_rolling_tag_and_historical_revisions(self):
        self.manifest["current"] = "v0.9.5-alpha.14"
        self.deployment()
        for release in self.manifest["releases"]:
            release.pop("rollingTag", None)
        data = self.deployment()
        self.assertIsNone(data["rollingTag"])
        self.assertIsNone(data["downloads"]["alpha"])
        self.assertFalse((self.downloads / "tg-chronos-deploy-alpha.zip").exists())
        self.assertEqual(data["composeTag"], data["tag"])
        self.assertTrue(data["versions"][-1]["link"].endswith("#alpha-14"))
        notes = (self.generated / "releases.md").read_text()
        for suffix in ("", "-r2", "-r3"):
            self.assertIn(f"tg-chronos-deploy-v0.9.5-alpha.14{suffix}.zip.sha256", notes)
        self.assertNotIn("tg-chronos-install-v0.9.5-alpha.14.sh", notes)
        self.assertNotIn("tg-chronos-deploy-v0.9.5-alpha.12.zip", notes)
