import hashlib
import json
import os
import shutil
import subprocess
import sys
from zipfile import ZipFile

from site_fixture import SiteFixture


class ArchiveTests(SiteFixture):
    def original_files(self):
        return {p.name: p.read_bytes() for p in self.downloads.glob("tg-chronos-*-v*")}

    def sync_offline(self, record, success=True):
        # Run the real sync path in the temporary copy, replacing registry verification only.
        (self.root / "record.json").write_text(json.dumps(record))
        result = subprocess.run([sys.executable, "-c", """
import runpy
import sys
from unittest.mock import patch

sys.argv = ['sync-release.py', 'record.json']
with patch('urllib.request.urlopen', side_effect=AssertionError('unexpected network')):
    main = runpy.run_path('scripts/sync-release.py')['main']
    with patch.dict(main.__globals__, verify_image=lambda record: None):
        main()
"""], cwd=self.root, text=True, capture_output=True, timeout=20)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result

    def test_normal_build_never_repackages_fixed_archives(self):
        files = self.original_files()
        index = (self.root / "release-archives.json").read_bytes()
        for cf in (False, True):
            self.prepare(cf=cf)
            self.assertEqual(self.original_files(), files)
            self.assertEqual((self.root / "release-archives.json").read_bytes(), index)
            fixed = self.manifest["current"]
            record = next(r for r in self.manifest["releases"] if r["version"] == fixed)
            if record.get("bundleRevision", 1) > 1:
                fixed += f"-r{record['bundleRevision']}"
            self.assertEqual((self.downloads / "tg-chronos-deploy.zip").read_bytes(),
                             files[f"tg-chronos-deploy-{fixed}.zip"])
            self.assertEqual((self.downloads / "current-installer.sha256").read_bytes(),
                             files[f"tg-chronos-install-{fixed}.sh.sha256"])

    def test_missing_groups_and_partial_revisions_block_both_targets(self):
        self.manifest["current"] = "v0.9.5-alpha.21"
        self.save()
        for tag, revision, pattern, count in (
            ("alpha.21", 1, "*-v0.9.5-alpha.21.*", 4),
            ("beta.6", 1, "*-v0.9.5-beta.6.zip.sha256", 1),
            ("alpha.13", 1, "*-v0.9.5-alpha.13.zip*", 2),
            ("alpha.14", 2, "*-v0.9.5-alpha.14-r2.sh", 1),
        ):
            missing = {p.name: p.read_bytes() for p in self.downloads.glob(pattern)}
            self.assertEqual(len(missing), count)
            for name in missing:
                (self.downloads / name).unlink()
            old = self.original_files()
            for cf in (False, True):
                with self.subTest(tag=tag, cf=cf):
                    result = self.prepare(cf=cf, success=False)
                    self.assertIn(f"v0.9.5-{tag} r{revision}", result.stderr)
                    self.assertTrue(any(name in result.stderr for name in missing))
                    self.assertEqual(self.original_files(), old)
                    self.assertFalse((self.generated / "releases.md").exists())
            self.prepare("--archive-version", f"v0.9.5-{tag}", success=False)
            for name, data in missing.items():
                (self.downloads / name).write_bytes(data)

    def test_changed_body_with_new_sidecar_is_still_rejected(self):
        path = self.downloads / "tg-chronos-install-v0.9.5-beta.4.sh"
        path.write_bytes(path.read_bytes() + b"\n")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        (self.downloads / (path.name + ".sha256")).write_text(f"{digest}  {path.name}\n")
        self.assertIn(path.name, self.prepare(success=False).stderr)

    def test_wrong_checksum_filename_and_image(self):
        path = self.downloads / "tg-chronos-deploy-v0.9.5-beta.6.zip.sha256"
        old = path.read_bytes()
        path.write_bytes(old.replace(b"beta.6", b"beta.4"))
        self.assertIn(path.name, self.prepare(success=False).stderr)
        path.write_bytes(old)
        beta = next(r for r in self.manifest["releases"] if r["version"] == "v0.9.5-beta.6")
        beta["digest"] = "sha256:" + "0" * 64
        self.save()
        self.assertIn("different image", self.prepare(success=False).stderr)

    def test_historical_gap_is_declared_not_inferred(self):
        version = "v0.9.5-alpha.12"
        self.assertEqual(self.prepare("--archive-version", version).stdout, "")
        self.assertFalse(list(self.downloads.glob(f"*-{version}.*")))
        index = self.root / "release-archives.json"
        catalog = json.loads(index.read_text())
        catalog.pop(version)
        index.write_text(json.dumps(catalog))
        self.assertIn(version, self.prepare(success=False).stderr)

    def test_explicit_new_revision_and_replay(self):
        files = self.original_files()
        record = next(r for r in self.manifest["releases"] if r["version"] == "v0.9.5-alpha.14")
        record["bundleRevision"] += 1
        self.save()
        self.prepare(success=False)
        record_version = record["version"]
        created = self.prepare("--archive-version", record_version).stdout.splitlines()
        self.assertEqual(len(created), 4)
        self.assertTrue(all(f"-r{record['bundleRevision']}." in name for name in created))
        self.assertEqual(files.items() - self.original_files().items(), set())
        frozen = self.original_files()
        (self.root / "tg-chronos-deploy/init.sh").write_text("changed template")
        self.prepare("--archive-version", record_version, cf=True)
        self.prepare()
        self.assertEqual(frozen, self.original_files())

    def test_alpha21_r2_changes_only_init_and_installer_references(self):
        version = "v0.9.5-alpha.21"
        record = next(r for r in self.manifest["releases"] if r["version"] == version)
        before = self.original_files()
        if record.get("bundleRevision", 1) == 1:
            record["bundleRevision"] = 2
            self.save()
            self.prepare(success=False)
            # Neither a changing rolling template nor a newer installer may leak into r2.
            for name in ("compose.yaml", "init.sh", "install.sh"):
                (self.root / "tg-chronos-deploy" / name).write_text("rolling only")
            self.prepare("--archive-version", version)
        self.prepare("--verify-archives")
        self.assertFalse(before.items() - self.original_files().items())
        first = self.downloads / f"tg-chronos-deploy-{version}.zip"
        second = self.downloads / f"tg-chronos-deploy-{version}-r2.zip"
        with ZipFile(first) as old, ZipFile(second) as new:
            self.assertEqual(old.namelist(), new.namelist())
            for name in old.namelist():
                a, b = old.getinfo(name), new.getinfo(name)
                self.assertEqual((a.external_attr, a.date_time, a.compress_type),
                                 (b.external_attr, b.date_time, b.compress_type))
                if name == "tg-chronos-deploy/init.sh":
                    self.assertNotEqual(old.read(name), new.read(name))
                    self.assertEqual(new.read(name), (self.root / "scripts/alpha21-r2/init.sh").read_bytes())
                else:
                    self.assertEqual(old.read(name), new.read(name))
        installer = (self.downloads / f"tg-chronos-install-{version}.sh").read_bytes()
        expected = installer.replace(first.name.encode(), second.name.encode()).replace(
            hashlib.sha256(first.read_bytes()).hexdigest().encode(),
            hashlib.sha256(second.read_bytes()).hexdigest().encode())
        self.assertEqual((self.downloads / f"tg-chronos-install-{version}-r2.sh").read_bytes(), expected)

    def test_sync_new_release_replay_and_reproducibility(self):
        record = self.public_record("v99.0.0-beta.1", "Beta", "2020-01-01T00:00:00Z")
        original = self.original_files()
        created = self.sync_offline(record).stdout.splitlines()
        self.assertEqual(len(created), 4)
        added = {name: (self.root / name).read_bytes() for name in created}
        self.assertEqual(original.items() - self.original_files().items(), set())
        self.assertEqual(self.manifest["current"], json.loads((self.root / "releases.json").read_text())["current"])
        with ZipFile(next(self.root / p for p in created if p.endswith(".zip"))) as archive:
            self.assertIn(record["digest"], archive.read("tg-chronos-deploy/.env.example").decode())
        index = self.root / "release-archives.json"
        after = index.read_bytes()
        template = self.root / "tg-chronos-deploy/README.md"
        saved = template.read_bytes()
        template.write_text("updated template")
        self.assertEqual(created, self.sync_offline(record).stdout.splitlines())
        self.assertEqual(after, index.read_bytes())
        self.assertEqual(added, {name: (self.root / name).read_bytes() for name in created})
        # Repeat the first publication in a clean fixture with the same inputs.
        template.write_bytes(saved)
        self.save()
        catalog = json.loads(after)
        catalog.pop(record["version"])
        index.write_text(json.dumps(catalog, indent=2) + "\n")
        for name in created:
            (self.root / name).unlink()
        self.sync_offline(record)
        self.assertEqual(after, index.read_bytes())
        self.assertEqual(added, {name: (self.root / name).read_bytes() for name in created})

    def test_sync_cannot_overwrite_a_preexisting_path_or_heal_history(self):
        record = self.public_record("v99.0.0-beta.1", "Beta", "2020-01-01T00:00:00Z")
        path = self.downloads / f"tg-chronos-deploy-{record['version']}.zip"
        path.write_bytes(b"unindexed")
        self.sync_offline(record, success=False)
        self.assertEqual(path.read_bytes(), b"unindexed")
        path.unlink()
        old = next(r for r in self.manifest["releases"] if r["version"] == "v0.9.5-beta.6")
        for path in self.downloads.glob("*-v0.9.5-beta.6.*"):
            path.unlink()
        self.sync_offline(old, success=False)
        self.assertFalse(list(self.downloads.glob("*-v0.9.5-beta.6.*")))

    def test_alias_cannot_modify_a_fixed_file(self):
        files = self.original_files()
        alias = self.downloads / "tg-chronos-deploy.zip"
        alias.symlink_to(self.downloads / "tg-chronos-deploy-v0.9.5-alpha.13.zip")
        self.prepare()
        self.assertFalse(alias.is_symlink())
        self.assertEqual(files, self.original_files())

    def test_permanent_entrypoint_routes_and_verifies_before_handoff(self):
        # Run only the public selector. Capture its handoff instead of executing
        # any versioned installer. Both downloads come from the isolated copy.
        tools = self.root / "bin"
        tools.mkdir()

        def stub(name, body):
            path = tools / name
            path.write_text("#!/bin/sh\nset -eu\n" + body + "\n")
            path.chmod(0o700)

        stub("curl", r'''
while [ "$1" != "-o" ]; do shift; done
printf '%s\n' "$3" >> "$TMPDIR/urls"
cp "$DOWNLOADS/${3##*/}" "$2"
''')
        stub("sh", r'''printf '%s\n' "${1##*/}" "$2" "$3" > "$TMPDIR/handoff"''')
        if not shutil.which("sha256sum"):
            stub("sha256sum", 'exec shasum -a 256 "$@"')
        env = dict(PATH=f"{tools}:{os.environ['PATH']}", TMPDIR=str(self.root), DOWNLOADS=str(self.downloads))
        sites = json.loads((self.root / "site-targets.json").read_text())
        pointer = self.downloads / "current-installer.sha256"
        trace = self.root / "urls"
        handoff = self.root / "handoff"

        def select():
            trace.unlink(missing_ok=True)
            handoff.unlink(missing_ok=True)
            return subprocess.run(["/bin/sh", "docs/public/install.sh"], cwd=self.root, env=env,
                                  text=True, capture_output=True, timeout=10)

        for source, site in sites.items():
            with self.subTest(source=source):
                self.prepare(cf=source == "cloudflare")
                filename = pointer.read_text().split()[1]
                result = select()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(trace.read_text().splitlines(),
                                 [site + "deploy/" + name for name in (pointer.name, filename)])
                self.assertEqual(handoff.read_text().splitlines(), [filename, "--source", source])
                installer = self.downloads / filename
                original = installer.read_bytes()
                installer.write_bytes(original + b"\n")
                self.assertNotEqual(select().returncode, 0)
                self.assertFalse(handoff.exists())
                installer.write_bytes(original)
                pointer.write_text("malformed\n")
                self.assertNotEqual(select().returncode, 0)
                self.assertFalse(handoff.exists())
                self.assertEqual(len(trace.read_text().splitlines()), 1)
