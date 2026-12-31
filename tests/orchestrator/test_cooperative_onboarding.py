"""Disposable Git checkout tests for the optional onboarding commands."""

import fcntl
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
spec = importlib.util.spec_from_file_location("kit", SCRIPTS / "cooperative_kit.py")
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)


def snapshot(root):
    return {
        p.relative_to(root): (p.stat().st_ino, p.stat().st_mtime_ns, p.read_bytes())
        for p in root.rglob("*")
        if ".git" not in p.parts and p.is_file()
    }


class Onboarding(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "product repo"
        subprocess.run(["git", "init", "-q", self.root], check=True)
        self.parent = self.root / ".agent/cooperative"
        self.path = self.parent / "kit"
        self.marker = self.root / ".agent/COMPASS_VERSION"

    def call(self, command, *args, ok=True):
        proc = subprocess.run(
            [SCRIPTS / (command + ".sh"), *args],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode == 0, ok, proc.stdout)
        self.assertNotIn("Traceback", proc.stdout)
        return proc.stdout

    def add(self, ok=True):
        return self.call("install", "--cooperative-only", self.root, ok=ok)

    def remove(self, ok=True):
        return self.call("uninstall", "--yes", "--cooperative-only", self.root, ok=ok)

    def status(self, status):
        self.assertIn(
            status,
            self.call("doctor", "--cooperative", self.root, ok=status == "current"),
        )

    def seed(self):
        self.marker.parent.mkdir()
        self.marker.write_text("1.103.0\n")
        self.add()

    def test_combined_and_clean_copy(self):
        self.call("install", "--with-cooperative", self.root)
        self.status("current")
        self.assertTrue(self.marker.is_file())
        copy = shutil.copytree(self.path, self.base / "clean")
        before = snapshot(copy)
        for script in ["demo.py", "conformance.py"]:
            subprocess.run(
                [sys.executable, "-I", "-B", "-S", script],
                cwd=copy,
                check=True,
                stdout=subprocess.PIPE,
            )
        for example in ["setup", "practice"]:
            result = subprocess.check_output(
                [
                    SCRIPTS / "northstar",
                    "deskdive",
                    "cooperative",
                    "check",
                    copy / (example + ".json"),
                    "--transcript",
                    copy / (example + ".jsonl"),
                ],
                cwd=ROOT,
            )
            self.assertEqual(json.loads(result)["status"], "compatible")
        self.assertEqual(before, snapshot(copy))
        self.assertEqual(len(before), 14)

    def test_default_lifecycle_and_owned_files(self):
        self.add(False)
        self.status("absent")
        self.assertFalse(self.parent.exists())
        self.call("install", self.root)
        self.assertFalse(self.parent.exists())
        workflows = self.parent / "workflows"
        workflows.mkdir(parents=True)
        (workflows / "mine.json").write_text("owned")
        original = snapshot(self.root)
        self.add()
        before = snapshot(self.root)
        self.add()
        self.status("current")
        self.assertEqual(before, snapshot(self.root))
        self.remove()
        self.assertEqual(original, snapshot(self.root))
        self.call("update", self.root)
        self.assertFalse(self.path.exists())
        self.add()
        (self.path / "demo.py").write_text("raise Exception()")
        before = snapshot(self.parent)
        self.call("update", self.root)
        self.call("uninstall", "--yes", "--purge-docs", self.root)
        self.assertEqual(before, snapshot(self.parent))
        self.status("changed")
        self.remove(False)
        shutil.copyfile(kit.SOURCE / "demo.py", self.path / "demo.py")
        self.remove()
        self.assertEqual((workflows / "mine.json").read_text(), "owned")
        self.assertFalse(self.path.exists())

    def test_flags_and_roots(self):
        for cmd in ["install", "doctor", "uninstall"]:
            self.assertIn("cooperative", self.call(cmd, "--help"))
        for cmd, args in [
            ("install", ["--with-cooperative"]),
            ("install", ["--force", "--with-cooperative", self.root]),
            ("install", ["--cooperative-only", "--with-cooperative", self.root]),
            ("doctor", [self.root, "--cooperative"]),
            ("doctor", ["--cooperative", self.root, self.root]),
            ("uninstall", ["--cooperative-only", self.root]),
            ("uninstall", ["--yes", "--purge-docs", "--cooperative-only", self.root]),
        ]:
            self.call(cmd, *args, ok=False)
        sub = self.root / "sub"
        sub.mkdir()
        link = self.base / "alias"
        link.symlink_to(self.root)
        for path in [sub, link, self.base, ROOT]:
            self.call("doctor", "--cooperative", path, ok=False)
        self.assertFalse(self.marker.parent.exists())

    def test_linked_worktrees(self):
        git = [
            "git",
            "-C",
            self.root,
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "core.hooksPath=/dev/null",
        ]
        subprocess.run(
            [*git, "commit", "-qm", "fixture", "--allow-empty", "--no-gpg-sign"],
            check=True,
        )
        linked = self.base / "linked"
        subprocess.run([*git, "worktree", "add", "-q", "--detach", linked], check=True)
        with patch.object(kit, "CONTROL", self.root):
            with self.assertRaisesRegex(kit.Refusal, "control"):
                kit.product(str(linked))
        self.call("install", "--with-cooperative", linked)
        self.call("doctor", "--cooperative", linked)
        self.assertFalse(self.marker.exists())

    def test_untrusted_paths_and_source(self):
        outside = self.base / "outside"
        outside.mkdir()
        for path in [
            self.marker.parent,
            self.root / ".gitignore",
            self.root / ".cursor",
            self.root / "docs",
        ]:
            path.symlink_to(outside)
            self.call("install", "--with-cooperative", self.root, ok=False)
            path.unlink()
            self.assertFalse(self.marker.exists())
            self.assertFalse(list(outside.iterdir()))
        source = shutil.copytree(kit.SOURCE, self.base / "source")
        (source / "setup.json").write_text("changed")
        with patch.object(kit, "SOURCE", source), self.assertRaises(kit.Refusal):
            kit.run(self.root, "combined")
        self.assertFalse(self.marker.exists())
        self.parent.mkdir(parents=True)
        self.path.mkdir()
        self.call("install", "--with-cooperative", self.root, ok=False)
        self.assertFalse(self.marker.exists())

    def test_forgery_and_drift(self):
        self.seed()
        manifest = self.path / kit.MANIFEST
        for changes, status in [
            ({"revision": "future"}, "unsupported"),
            ({"files": {}}, "changed"),
        ]:
            manifest.write_text(json.dumps(dict(kit.CURRENT, **changes)))
            before = snapshot(self.root)
            self.status(status)
            self.add(False)
            self.remove(False)
            self.assertEqual(before, snapshot(self.root))
        manifest.write_bytes(kit.manifest(kit.CURRENT))
        extra = self.path / "private"
        extra.touch()
        self.remove(False)
        self.assertTrue(extra.exists())
        extra.unlink()
        file = self.path / "setup.json"
        saved = self.base / "saved"
        file.rename(saved)
        self.status("changed")
        for create in [
            lambda: file.symlink_to(saved),
            lambda: os.link(saved, file),
            lambda: os.mkfifo(file),
        ]:
            create()
            self.status("changed")
            self.remove(False)
            file.unlink()
        self.assertEqual(saved.read_bytes(), (kit.SOURCE / "setup.json").read_bytes())

    def test_partial_install_and_retry(self):
        with patch.object(kit, "publish", side_effect=OSError), patch(
            "sys.stderr"
        ) as log:
            with self.assertRaises(OSError):
                kit.run(self.root, "combined")
            self.assertIn("Base installed", str(log.write.call_args_list))
        self.assertTrue(self.marker.is_file())
        self.status("absent")
        self.add()
        self.status("current")

    def test_unsafe_kit_ancestors(self):
        self.seed()
        for path in (self.path, self.parent, self.marker.parent):
            saved = self.base / "saved"
            path.rename(saved)
            path.symlink_to(saved)
            before = snapshot(saved)
            self.status("changed")
            self.add(False)
            self.remove(False)
            self.assertEqual(before, snapshot(saved))
            path.unlink()
            saved.rename(path)

    def test_busy_and_interrupted(self):
        self.seed()
        fd = os.open(self.root, os.O_RDONLY)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX)
        self.assertIn("busy", self.remove(False))
        fcntl.flock(fd, fcntl.LOCK_UN)
        (self.parent / ".northstar-stale").mkdir()
        self.add(False)
        self.remove(False)
        self.assertTrue(self.path.exists())

    def test_refresh_rollback(self):
        self.seed()
        old = dict(kit.CURRENT, revision="synthetic-prior")
        (self.path / kit.MANIFEST).write_bytes(kit.manifest(old))
        before = snapshot(self.root)
        rename = Path.rename

        def fail_new(path, target):
            if path.name == "new":
                raise OSError("simulated publication failure")
            return rename(path, target)

        with patch.object(kit, "RELEASES", [old, kit.CURRENT]):
            with patch.object(Path, "rename", fail_new), self.assertRaises(OSError):
                kit.run(self.root, "add")
            self.assertEqual(before, snapshot(self.root))
            self.assertEqual(list(self.parent.iterdir()), [self.path])
            kit.run(self.root, "add")
            self.status("current")
