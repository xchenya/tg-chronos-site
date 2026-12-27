"""Exercise the commands users copy, with synthetic data and no Docker daemon."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "tg-chronos-deploy"
DOWNLOADS = ROOT / "docs/public/deploy"


def snippet(page, contains):
    markdown = (ROOT / f"docs/deploy/{page}.md").read_text(encoding="utf-8")
    block, = (code for code in re.findall(r"```sh\n(.*?)\n```", markdown, re.S) if contains in code)
    return block


def tree(directory):
    return {
        str(path.relative_to(directory)): (
            path.lstat().st_mode & 0o777, path.lstat().st_uid, path.lstat().st_gid,
            os.readlink(path) if path.is_symlink() else path.read_bytes() if path.is_file() else None,
        )
        for path in directory.rglob("*")
    }


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / "project"
        self.project.mkdir(mode=0o700)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.env = dict(PATH=f"{self.bin}:{os.environ['PATH']}", HOME=str(self.root))
        # Never elevate, change ownership, contact a daemon or touch a real project.
        self.stub("sudo", 'if [ "$1" = -v ]; then exit "${SUDO_STATUS:-0}"; fi\nexec "$@"')
        self.stub("id", 'test "$1" = -u && echo 501')
        self.stub("chown", 'test "$1" = 10001:10001 || exit 1\necho "$@" >> "$HOME/owners"')
        self.stub("docker", """case "$*" in
    "context inspect --format "*) echo "${ENDPOINT:-unix:///var/run/docker.sock}" ;;
    "compose -f compose.yaml config -q") exit 0 ;;
    "compose -f compose.yaml ps -aq") echo "${EXISTING:-}" ;;
    "info --format "*) echo "${SECURITY:-[]}" ;;
    "compose stop") exit "${STOP_STATUS:-0}" ;;
    "compose ps -q") echo "${RUNNING:-}" ;;
    *) exit 20 ;;
esac""")
        if not shutil.which("sha256sum"):
            self.stub("sha256sum", 'exec shasum -a 256 "$@"')

    def stub(self, name, commands):
        binary = self.bin / name
        binary.write_text("#!/bin/sh\nset -eu\n" + commands + "\n")
        binary.chmod(0o700)

    def shell(self, code, cwd=None, success=True, **environment):
        result = subprocess.run(
            ["sh", "-c", code], cwd=cwd or self.project, env={**self.env, **environment},
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr or result.stdout)
        return result

    def manual(self):
        compose = (TEMPLATES / "compose.manual.yaml").read_text()
        (self.project / "compose.yaml").write_text(compose.replace("@IMAGE@", "xchenya/tg-chronos:alpha"))
        return snippet("manual", "mkdir data/runtime")

    def test_manual_new_repeat_and_existing_data(self):
        prepare = self.manual()
        self.shell(prepare)
        self.assertEqual((self.root / "owners").read_text().split(),
                         ["10001:10001", "data/runtime", "config", "logs", "data"])
        for folder in ("config", "data", "data/runtime", "logs"):
            self.assertEqual((self.project / folder).stat().st_mode & 0o777, 0o700)
        self.assertFalse((self.project / "config/webui-password").exists())
        self.shell(prepare, success=False)
        (self.project / "data/business").write_text("kept")
        (self.project / "config/webui-password").write_text("existing")
        before = tree(self.project)
        self.shell(prepare, success=False)
        self.assertEqual(before, tree(self.project))
        self.assertEqual(len((self.root / "owners").read_text().splitlines()), 1)

    def test_manual_rejects_unsafe_paths_and_mapped_ids(self):
        prepare = self.manual()
        for security in ("rootless", "userns"):
            self.shell(prepare, SECURITY=security, success=False)
        for name in ("config", "data", "logs", ".env", ".state"):
            path = self.project / name
            path.symlink_to(self.root / "missing")
            before = tree(self.project)
            self.shell(prepare, success=False)
            self.assertEqual(before, tree(self.project))
            path.unlink()
        compose = self.project / "compose.yaml"
        compose.rename(self.root / "source")
        self.shell(prepare, success=False)
        compose.symlink_to(self.root / "source")
        self.shell(prepare, success=False)
        self.assertFalse((self.root / "owners").exists())

    def test_manual_stops_before_creating_paths_in_wrong_project(self):
        prepare = self.manual()
        original = tree(self.project)
        for overrides in ({"EXISTING": "stopped-container"}, {"SUDO_STATUS": "1"},
                          {"COMPOSE_FILE": "../another.yaml"}, {"COMPOSE_PROJECT_NAME": "old"},
                          {"DOCKER_HOST": "tcp://example.invalid:2376"},
                          {"DOCKER_CONTEXT": "remote", "ENDPOINT": "ssh://example.invalid"}):
            with self.subTest(overrides=overrides):
                self.shell(prepare, success=False, **overrides)
                self.assertEqual(original, tree(self.project))
                self.assertFalse((self.root / "owners").exists())

    def test_zip_init_stops_before_changes(self):
        rolling = DOWNLOADS / "tg-chronos-deploy-alpha.zip"
        releases = json.loads((ROOT / "releases.json").read_text())["releases"]
        if any(release.get("rollingTag") == "alpha" for release in releases):
            with ZipFile(rolling) as archive:
                archive.extractall(self.root / "rolling")
            self.project = self.root / "rolling/tg-chronos-deploy"
        else:
            # Without a rolling download, retain coverage of the next ZIP template.
            self.assertFalse(rolling.exists())
            shutil.copytree(TEMPLATES, self.project, dirs_exist_ok=True)
        command = "sh init.sh"
        for name in (".env.example", "config/config.env.example", "compose.yaml"):
            path = self.project / name
            saved = path.rename(self.root / "saved")
            self.shell(command, success=False)
            path.symlink_to(saved)
            self.shell(command, success=False)
            path.unlink()
            saved.rename(path)
        extra = self.project / "config/.existing"
        extra.write_text("keep")
        before = tree(self.project)
        self.shell(command, success=False)
        self.assertEqual(before, tree(self.project))
        extra.unlink()
        self.shell(command)
        self.assertTrue((self.project / "data/runtime").is_dir())
        for name in (".env", "config/config.env", "config/webui-password"):
            self.assertEqual((self.project / name).stat().st_mode & 0o777, 0o600)
        before = tree(self.project)
        self.shell(command, success=False)
        self.assertEqual(before, tree(self.project))

    def test_alpha21_r2_preflight_and_installer_port(self):
        with ZipFile(DOWNLOADS / "tg-chronos-deploy-v0.9.5-alpha.21.zip") as archive:
            archive.extractall(self.root)
        self.project = self.root / "tg-chronos-deploy"
        shutil.copyfile(ROOT / "scripts/alpha21-r2/init.sh", self.project / "init.sh")

        def stops():
            before = tree(self.project)
            result = self.shell("sh init.sh", success=False)
            self.assertTrue(result.stderr)
            self.assertNotIn("初始化完成", result.stdout)
            self.assertEqual(tree(self.project), before)
            self.assertFalse((self.root / "owners").exists())

        for name in ("compose.yaml", ".env.example", "config/config.env.example"):
            path = self.project / name
            saved = path.rename(self.root / "original")
            stops()
            path.symlink_to(saved)
            stops()
            path.unlink()
            path.touch()
            stops()
            path.write_text("truncated")
            stops()
            saved.replace(path)
        for name in ("config/unrelated", "config/.hidden", "config/..entry", "config/webui-password", ".env"):
            path = self.project / name
            path.write_text("keep")
            stops()
            path.unlink()
        for name in ("config/subdir", "data", "logs"):
            path = self.project / name
            path.mkdir()
            stops()
            path.rmdir()
        env = self.project / ".env.example"
        env.write_text(env.read_text().replace("PORT=8765", "PORT=19876"))
        original = tree(self.project)
        self.shell("sh init.sh")
        self.assertIn("TG_CHRONOS_PORT=19876\n", (self.project / ".env").read_text())
        self.assertFalse((self.project / "data/runtime").exists())
        self.assertNotIn("config.env.example", (self.root / "owners").read_text())
        after = tree(self.project)
        for name in original.keys() - {"config"}:
            self.assertEqual(original[name], after[name])
        self.shell("sh init.sh", success=False)
        self.assertEqual(tree(self.project), after)

    def test_initial_fixed_zips_have_narrower_guards(self):
        # These are the immutable initial revisions, even after a future alias switch.
        self.stub("chown", 'printf "%s\\n" "$*" >> "$HOME/owners"')
        for tag in ("alpha.21", "beta.6"):
            with self.subTest(tag=tag):
                with ZipFile(DOWNLOADS / f"tg-chronos-deploy-v0.9.5-{tag}.zip") as archive:
                    archive.extractall(self.root / tag)
                self.project = self.root / tag / "tg-chronos-deploy"
                for name in (".env", "config/config.env", "config/webui-password", "data", "logs"):
                    item = self.project / name
                    if name in ("data", "logs"):
                        item.mkdir()
                    else:
                        item.write_text("existing")
                    before = tree(self.project)
                    self.shell("sh init.sh", success=False)
                    self.assertEqual(before, tree(self.project))
                    if item.is_dir():
                        item.rmdir()
                    else:
                        item.unlink()
                # Missing Compose and a foreign config entry are not guarded here.
                (self.project / "compose.yaml").unlink()
                (self.project / "config/.existing").write_text("keep")
                self.shell("sh init.sh")
                owners = self.root / "owners"
                self.assertEqual(owners.read_text().splitlines(), ["-R 10001:10001 config data logs"])
                owners.unlink()

    def round_trip(self):
        before = tree(self.project)
        backup = self.shell(snippet("backup", "tar --numeric-owner -c"))
        snapshot = Path(backup.stdout.splitlines()[-1])
        self.assertEqual(snapshot.parent, self.project.resolve().parent)
        self.assertEqual((snapshot / "project.tar.gz").stat().st_mode & 0o777, 0o600)
        self.shell(snippet("backup", "tar --numeric-owner -x"), cwd=snapshot)
        restored, = snapshot.parent.glob("chronos-restore-*")
        self.assertEqual(tree(restored), {path: item for path, item in before.items()
                         if path.split("/")[0] in {"compose.yaml", ".env", "data", "config", "logs"}})
        self.assertEqual(before, tree(self.project))
        with (snapshot / "project.tar.gz").open("ab") as stream:
            stream.write(b"corrupt")
        self.shell(snippet("backup", "tar --numeric-owner -x"), cwd=snapshot, success=False)
        self.assertEqual(list(snapshot.parent.glob("chronos-restore-*")), [restored])

    def test_manual_snapshot_with_and_without_env(self):
        self.shell(self.manual())
        for name in ("config/webui-password", "data/runtime/state", "data/db-wal", "logs/log"):
            path = self.project / name
            path.write_text("synthetic")
            path.chmod(0o600)
        for index, env in enumerate((None, "", "PORT=18765\n")):
            with self.subTest(env=env):
                if env is not None:
                    (self.project / ".env").write_text(env)
                self.round_trip()
                restored, = self.root.glob("chronos-restore-*")
                restored.rename(self.root / f"verified-{index}")

    def test_missing_files_or_live_instance_fail_closed(self):
        self.shell(self.manual())
        backup = snippet("backup", "tar --numeric-owner -c")
        self.shell(backup, success=False, STOP_STATUS="1")
        self.shell(backup, success=False, RUNNING="busy")
        for name in ("compose.yaml", "config", "data/runtime", "logs"):
            path = self.project / name
            saved = path.rename(self.root / "saved")
            self.shell(backup, success=False)
            saved.rename(path)
        (self.project / ".env").symlink_to(self.root / "unknown")
        self.shell(backup, success=False)
        self.assertFalse(list(self.root.glob("tg-chronos-backup-*")))

    def test_zip_snapshots_require_env_policy_and_bind_sources(self):
        # The immutable, older init scripts use chown -R on the extracted fixture.
        self.stub("chown", 'test "$1" = -R && test "$2" = 10001:10001')
        for version in ("alpha.13", "alpha.21", "beta.6"):
            with self.subTest(version=version):
                with ZipFile(DOWNLOADS / f"tg-chronos-deploy-v0.9.5-{version}.zip") as archive:
                    archive.extractall(self.root / version)
                self.project = self.root / version / "tg-chronos-deploy"
                self.shell("sh init.sh")
                self.assertEqual("COMPOSE_PROJECT_NAME=" in (self.project / ".env").read_text(),
                                 version != "alpha.13")
                self.assertEqual((self.project / "data/runtime").is_dir(), version == "beta.6")
                for name in (".env", "config/config.env", "data/sessions", "data/database", "data/backups"):
                    path = self.project / name
                    saved = path.rename(self.root / "saved")
                    result = self.shell(snippet("backup", "tar --numeric-owner -c"), success=False)
                    self.assertIn(name, result.stderr)
                    saved.rename(path)
                self.round_trip()

    @unittest.skipUnless(shutil.which("docker"), "Docker Compose CLI unavailable")
    def test_rendered_compose_without_daemon(self):
        generated = ROOT / "docs/.vitepress/generated"
        yaml = (generated / "manual.md").read_text().removeprefix("```yaml\n").removesuffix("```\n")
        (self.project / "compose.yaml").write_text(yaml)
        result = subprocess.run(
            ["docker", "compose", "-p", "site-qa", "config", "--format", "json"],
            cwd=self.project, check=True, text=True, capture_output=True,
        )
        service = json.loads(result.stdout)["services"]["chronos"]
        self.assertEqual(service["image"], json.loads((generated / "deployment.json").read_text())["composeTag"])
        self.assertEqual(service["user"], "10001:10001")
        self.assertTrue(service["read_only"])
        self.assertEqual(service["ports"][0]["host_ip"], "127.0.0.1")
        self.assertEqual(service["environment"]["ENABLED"], "false")
        self.assertEqual(service["environment"]["DRY_RUN"], "true")
        mounts = {"config": "/config", "data": "/data", "logs": "/logs",
                  "data/runtime": "/var/lib/tg-chronos/runtime"}
        self.assertEqual(len(service["volumes"]), len(mounts))
        self.assertEqual({Path(v["source"]).relative_to(self.project.resolve()).as_posix(): v["target"]
                          for v in service["volumes"]}, mounts)
        # Compose 2.40 emits bind: {} for an explicit false. Compose 5 retains
        # the boolean. Check the YAML too so omitting the option cannot pass.
        self.assertEqual(re.findall(r"create_host_path:\s*(\w+)", yaml), ["false"] * len(mounts))
        for volume in service["volumes"]:
            self.assertEqual(volume["type"], "bind")
            self.assertIs(volume["bind"].get("create_host_path", False), False)
