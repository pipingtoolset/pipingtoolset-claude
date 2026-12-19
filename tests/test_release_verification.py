"""The release ships its own verification: tests, fixtures and goldens as a hashed bundle.

``tools/package_plugin.py`` builds ``piping-toolset-verification.zip`` and ``SHA256SUMS.txt``
beside the install archives. These tests hold what a reader relies on: the bundle carries the
plugin under test, the fixtures and the goldens; ``VERIFICATION.json`` names the released
version and the SHA-256 of every file; a rebuild is byte-identical; and the checksum file
matches the archives it sits beside.
"""
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_packager():
    spec = importlib.util.spec_from_file_location("package_plugin", str(ROOT / "tools" / "package_plugin.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_main(packager, out):
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
        code = packager.main(["--out", str(out), "--check"])
    return code, err.getvalue()


class VerificationBundle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packager = load_packager()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "dist"
        cls.code, cls.err = run_main(cls.packager, cls.out)
        cls.bundle = cls.out / "piping-toolset-verification.zip"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def manifest(self):
        with zipfile.ZipFile(self.bundle) as zf:
            return json.loads(zf.read("VERIFICATION.json").decode("utf-8"))

    def test_packager_builds_and_checks_the_bundle(self):
        self.assertEqual(self.code, 0, self.err)
        self.assertTrue(self.bundle.is_file())
        self.assertTrue((self.out / "SHA256SUMS.txt").is_file())

    def test_manifest_names_the_released_version_and_how_to_run(self):
        version = json.loads((ROOT / "plugins" / "piping-toolset" / ".claude-plugin" / "plugin.json")
                             .read_text(encoding="utf-8"))["version"]
        manifest = self.manifest()
        self.assertEqual(manifest["plugin"], "piping-toolset")
        self.assertEqual(manifest["version"], version)
        self.assertEqual(manifest["hash"], "sha256")
        self.assertIn("unittest discover -s tests", manifest["run"])

    def test_every_file_is_listed_with_its_sha256(self):
        listed = self.manifest()["files"]
        with zipfile.ZipFile(self.bundle) as zf:
            names = [n for n in zf.namelist() if n != "VERIFICATION.json"]
            self.assertEqual(sorted(names), sorted(listed))
            for name in names:
                self.assertEqual(hashlib.sha256(zf.read(name)).hexdigest(), listed[name], name)

    def test_bundle_matches_the_working_tree(self):
        listed = self.manifest()["files"]
        for rel in ("tests/parity.py", "tools/package_plugin.py",
                    "plugins/piping-toolset/.claude-plugin/plugin.json", "CHANGELOG.md"):
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), listed[rel], rel)

    def test_it_carries_the_plugin_the_fixtures_and_the_goldens(self):
        listed = self.manifest()["files"]
        for prefix in ("tests/fixtures/calc-core/", "tests/fixtures/hand/", "tests/golden/",
                       "tools/goldens/", "plugins/piping-toolset/skills/"):
            self.assertTrue(any(n.startswith(prefix) for n in listed), prefix)
        for rel in ("tests/fixtures/calc-core/MANIFEST.json", "LICENSE", ".github/workflows/ci.yml"):
            self.assertIn(rel, listed)
        skills = [n for n in listed if n.startswith("plugins/piping-toolset/skills/") and n.endswith("/SKILL.md")]
        self.assertEqual(len(skills), 6)

    def test_no_build_leftovers(self):
        for name in self.manifest()["files"]:
            self.assertNotIn("__pycache__", name)
            self.assertFalse(name.endswith((".pyc", ".zip", ".plugin")), name)

    def test_rebuild_is_byte_identical(self):
        again = Path(self.tmp.name) / "dist2"
        code, err = run_main(self.packager, again)
        self.assertEqual(code, 0, err)
        for name in ("piping-toolset-verification.zip", "SHA256SUMS.txt"):
            self.assertEqual((again / name).read_bytes(), (self.out / name).read_bytes(), name)

    def test_checksum_file_matches_the_four_archives(self):
        lines = (self.out / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
        have = dict(reversed(line.split(" *", 1)) for line in lines)
        self.assertEqual(sorted(have), ["piping-toolset-skills.zip", "piping-toolset-verification.zip",
                                        "piping-toolset.plugin", "piping-toolset.zip"])
        for name, digest in have.items():
            self.assertEqual(hashlib.sha256((self.out / name).read_bytes()).hexdigest(), digest, name)

    def test_check_fails_when_a_listed_hash_is_wrong(self):
        tampered = Path(self.tmp.name) / "tampered.zip"
        with zipfile.ZipFile(self.bundle) as src, zipfile.ZipFile(tampered, "w") as dst:
            for item in src.infolist():
                data = src.read(item.filename)
                if item.filename == "tests/parity.py":
                    data += b"\n# changed after the manifest was written\n"
                dst.writestr(item, data)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
            ok = self.packager.check_verification(tampered, self.packager.PLUGIN_DIR)
        self.assertFalse(ok)
        self.assertIn("SHA-256 mismatch", err.getvalue())

    def test_release_job_uploads_the_bundle_and_the_checksums(self):
        workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        upload = [line for line in workflow.splitlines() if "gh release upload" in line]
        self.assertEqual(len(upload), 1)
        for name in ("dist/piping-toolset-verification.zip", "dist/SHA256SUMS.txt"):
            self.assertIn(name, upload[0])
            self.assertGreaterEqual(workflow.count(name), 2, name)  # the artifact and the release


if __name__ == "__main__":
    unittest.main()
