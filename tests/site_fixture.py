"""Temporary copies of the public release inputs. Never write to the checkout."""
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SiteFixture(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        for directory in ("scripts", "tg-chronos-deploy"):
            shutil.copytree(ROOT / directory, self.root / directory)
        for name in ("releases.json", "release-archives.json", "site-targets.json"):
            shutil.copyfile(ROOT / name, self.root / name)
        self.downloads = self.root / "docs/public/deploy"
        self.downloads.mkdir(parents=True)
        for path in (ROOT / "docs/public/deploy").glob("tg-chronos-*-v*"):
            shutil.copyfile(path, self.downloads / path.name)
        self.generated = self.root / "docs/.vitepress/generated"
        self.manifest = json.loads((self.root / "releases.json").read_text())
        self.sync = runpy.run_path(str(self.root / "scripts/sync-release.py"))

    def save(self):
        (self.root / "releases.json").write_text(json.dumps(self.manifest, ensure_ascii=False))

    def prepare(self, *args, cf=False, success=True):
        result = subprocess.run(
            [sys.executable, "scripts/prepare-site.py", *args], cwd=self.root,
            env={**os.environ, "CF_PAGES": "1" if cf else "0"},
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result

    def public_record(self, version, channel, timestamp):
        return {
            "version": version, "tag": version[1:], "channel": channel,
            "digest": "sha256:" + "a" * 64, "publishedAt": timestamp,
            "platforms": ["linux/amd64", "linux/arm64"],
            "changes": ["合成记录"], "limitations": ["仅供离线测试"],
            **({"rollingTag": {"Stable": "latest", "Alpha": "alpha"}[channel]}
               if channel in ("Stable", "Alpha") else {}),
        }
