#!/usr/bin/env python3
"""Build the distributable archives of the ``piping-toolset`` plugin.

``piping-toolset.plugin`` is the Cowork install file: a ZIP whose root holds
``.claude-plugin/plugin.json`` directly (no wrapping folder) plus everything else in
``plugins/piping-toolset``, including the Agent Plugins root ``plugin.json`` (with the
``extensions.com.openai.interface`` listing block), the declaration of the optional
Engineering Data connector (``.mcp.json``, read by Claude Code and Cowork) and ``assets/`` (the
logo both directories show), so the same archive serves any Agent Plugins 1.0 host. The archive
carries no Agent Plugins ``mcp.json``: a declaration there made Codex ask for a sign-in at install
(owner's install test of 0.7.0, 2026-10-30), so from 0.7.1 the connector is added by hand in Codex
and ``check`` fails if ``mcp.json`` returns.

``piping-toolset.zip`` is that same archive, byte for byte, under the ``.zip`` extension the
OpenAI plugin submission portal (platform.openai.com/plugins, "Create plugin") and other
upload dialogs expect. Its ``.claude-plugin/plugin.json`` at the archive root is what the
portal's submit-a-Claude-plugin route keys on.

``piping-toolset-skills.zip`` holds only ``skills/`` (``skills/<name>/...`` at the root),
for hosts that take a bare Agent Skills upload: Manus, Perplexity and the like. It carries
no manifest, no connector declaration and no logo, so it is not the file to submit to a plugin
directory, and installing it adds no remote server.

``piping-toolset-verification.zip`` is the verification bundle: the plugin as released, the
whole ``tests/`` tree (unit tests, the calculation-engine parity fixtures, the hand-calculation
fixtures and the golden outputs), ``tools/`` (the golden generators and the shared blocks) and
the few root files the suite reads. Unpacked, ``python -m unittest discover -s tests`` runs the
same suite the release was built from. ``VERIFICATION.json`` at its root names the plugin
version and the SHA-256 of every file in the bundle, so a reader can tell which fixtures and
goldens a given release was checked against. It is not an install file.

``SHA256SUMS.txt`` lists the SHA-256 of the four archives, in the ``sha256sum`` format
(``sha256sum -c SHA256SUMS.txt`` or ``Get-FileHash`` checks a download against it).

All four archives are built reproducibly: sorted entries, a fixed 1980-01-01 timestamp, fixed
permissions, so a rebuild of the same tree is byte-identical.

Usage:
    python tools/package_plugin.py [--out DIR] [--check]

Exit codes: 0 ok, 1 check failed, 2 manifest missing or name not kebab-case.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = REPO_ROOT / "plugins" / "piping-toolset"
MANIFEST_REL = ".claude-plugin/plugin.json"
AGENT_MANIFEST_REL = "plugin.json"
CLAUDE_CONNECTOR_REL = ".mcp.json"
# Retired in 0.7.1: the Agent Plugins declaration. It must stay out of every archive.
RETIRED_AGENT_CONNECTOR_REL = "mcp.json"
CONNECTOR_RELS = (CLAUDE_CONNECTOR_REL,)
NO_DECLARATION_RELS = (CLAUDE_CONNECTOR_REL, RETIRED_AGENT_CONNECTOR_REL)
SKILLS_REL = "skills"
FIXED_DATE = (1980, 1, 1, 0, 0, 0)
EXCLUDE_DIRS = {"__pycache__"}
EXCLUDE_PATTERNS = ("*.pyc", ".DS_Store")
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# The verification bundle: what `python -m unittest discover -s tests` needs to run from an
# unpacked copy. Folders are taken whole; root files are named one by one so a stray file in a
# working copy (a built archive, an editor backup) never rides along.
VERIFICATION_DIRS = (".agents", ".claude-plugin", ".github", "plugins", "tests", "tools")
VERIFICATION_FILES = ("CHANGELOG.md", "LICENSE", "NOTICE", "README.md", "ROADMAP.md", "server.json")
VERIFICATION_MANIFEST = "VERIFICATION.json"
VERIFICATION_RUN = "python -m unittest discover -s tests -v"
# What a reader expects to find in it; `check_verification` fails when one is missing.
VERIFICATION_REQUIRED_PREFIXES = (
    "tests/fixtures/calc-core/", "tests/fixtures/hand/", "tests/golden/", "tools/goldens/",
    "plugins/piping-toolset/skills/",
)
SUMS_NAME = "SHA256SUMS.txt"


def _excluded(path: Path, base: Path) -> bool:
    rel = path.relative_to(base)
    if any(part in EXCLUDE_DIRS for part in rel.parts):
        return True
    return any(fnmatch.fnmatch(path.name, pat) for pat in EXCLUDE_PATTERNS)


def read_name(plugin_dir: Path):
    """Return the plugin name from plugin.json, or None if missing/invalid."""
    manifest = plugin_dir / MANIFEST_REL
    if not manifest.is_file():
        print("error: %s not found" % manifest, file=sys.stderr)
        return None
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print("error: cannot parse %s: %s" % (manifest, exc), file=sys.stderr)
        return None
    name = data.get("name") if isinstance(data, dict) else None
    if not isinstance(name, str) or not KEBAB.match(name):
        print("error: plugin.json name %r is not kebab-case" % (name,), file=sys.stderr)
        return None
    return name


def _write_zip(root: Path, subdir: Path, out_file: Path) -> int:
    """Zip every file under ``subdir`` with names relative to ``root``, reproducibly."""
    files = sorted(
        (p for p in subdir.rglob("*") if p.is_file() and not _excluded(p, root)),
        key=lambda p: p.relative_to(root).as_posix(),
    )
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_file, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            info = zipfile.ZipInfo(path.relative_to(root).as_posix(), date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3  # unix, so external_attr is honoured identically everywhere
            info.external_attr = 0o644 << 16
            zf.writestr(info, path.read_bytes())
    return len(files)


def build(plugin_dir: Path, out_file: Path) -> int:
    """The ``.plugin`` archive: the whole plugin folder, manifests at the root."""
    return _write_zip(plugin_dir, plugin_dir, out_file)


def build_skills(plugin_dir: Path, out_file: Path) -> int:
    """The skills-only archive: ``skills/<name>/...`` at the root, no manifests."""
    return _write_zip(plugin_dir, plugin_dir / SKILLS_REL, out_file)


def read_version(plugin_dir: Path) -> str:
    """The plugin version from plugin.json (the release job tags `v<version>` from the same field)."""
    data = json.loads((plugin_dir / MANIFEST_REL).read_text(encoding="utf-8"))
    return str(data["version"])


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _zip_entry(zf: zipfile.ZipFile, name: str, data: bytes) -> None:
    info = zipfile.ZipInfo(name, date_time=FIXED_DATE)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o644 << 16
    zf.writestr(info, data)


def verification_files(repo_root: Path):
    """Sorted (archive name, path) pairs of the verification bundle. Raises if a named part is absent."""
    pairs = []
    for rel in VERIFICATION_DIRS:
        folder = repo_root / rel
        if not folder.is_dir():
            raise FileNotFoundError("verification bundle: folder %s not found" % rel)
        pairs.extend(
            (p.relative_to(repo_root).as_posix(), p)
            for p in folder.rglob("*") if p.is_file() and not _excluded(p, repo_root)
        )
    for rel in VERIFICATION_FILES:
        path = repo_root / rel
        if not path.is_file():
            raise FileNotFoundError("verification bundle: file %s not found" % rel)
        pairs.append((rel, path))
    return sorted(pairs)


def build_verification(repo_root: Path, plugin_dir: Path, out_file: Path) -> int:
    """The verification bundle, with ``VERIFICATION.json`` (version and per-file SHA-256) at its root."""
    name = read_name(plugin_dir)
    entries = [(rel, path.read_bytes()) for rel, path in verification_files(repo_root)]
    manifest = {
        "plugin": name,
        "version": read_version(plugin_dir),
        "run": VERIFICATION_RUN,
        "python": "3.9 or later, standard library only",
        "hash": "sha256",
        "files": {rel: _sha256(data) for rel, data in entries},
    }
    text = json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_file, "w", zipfile.ZIP_DEFLATED) as zf:
        _zip_entry(zf, VERIFICATION_MANIFEST, text.encode("utf-8"))
        for rel, data in entries:
            _zip_entry(zf, rel, data)
    return len(entries) + 1


def write_sums(files, out_file: Path) -> None:
    """``SHA256SUMS.txt`` in the sha256sum binary-mode format: ``<hex> *<file name>`` per line."""
    lines = ["%s *%s" % (_sha256(f.read_bytes()), f.name) for f in sorted(files, key=lambda f: f.name)]
    out_file.write_bytes(("\n".join(lines) + "\n").encode("ascii"))


def check_verification(out_file: Path, plugin_dir: Path) -> bool:
    names = _names(out_file)
    if names is None:
        return False
    ok = True
    if VERIFICATION_MANIFEST not in names:
        print("check failed: %s not at the root of %s" % (VERIFICATION_MANIFEST, out_file.name), file=sys.stderr)
        return False
    with zipfile.ZipFile(out_file) as zf:
        manifest = json.loads(zf.read(VERIFICATION_MANIFEST).decode("utf-8"))
        listed = manifest.get("files", {})
        if manifest.get("version") != read_version(plugin_dir):
            print("check failed: %s names version %r, plugin.json says %r"
                  % (VERIFICATION_MANIFEST, manifest.get("version"), read_version(plugin_dir)), file=sys.stderr)
            ok = False
        if sorted(listed) != sorted(n for n in names if n != VERIFICATION_MANIFEST):
            print("check failed: %s does not list exactly the files in the bundle" % VERIFICATION_MANIFEST,
                  file=sys.stderr)
            ok = False
        else:
            wrong = [n for n in listed if _sha256(zf.read(n)) != listed[n]]
            if wrong:
                print("check failed: SHA-256 mismatch for %s" % wrong[:5], file=sys.stderr)
                ok = False
    for prefix in VERIFICATION_REQUIRED_PREFIXES:
        if not any(n.startswith(prefix) for n in names):
            print("check failed: nothing under %s in the verification bundle" % prefix, file=sys.stderr)
            ok = False
    stray = [n for n in names if n.endswith((".pyc", ".zip", ".plugin")) or "__pycache__" in n]
    if stray:
        print("check failed: build leftovers in the verification bundle: %s" % stray[:5], file=sys.stderr)
        ok = False
    if ok:
        print("check ok: verification bundle for %s, %d files, every SHA-256 matches %s"
              % (manifest["version"], len(listed), VERIFICATION_MANIFEST))
    return ok


def check_sums(sums_file: Path, files) -> bool:
    want = {f.name: _sha256(f.read_bytes()) for f in files}
    have = {}
    for line in sums_file.read_text(encoding="ascii").splitlines():
        digest, _, name = line.partition(" *")
        have[name] = digest
    if have != want:
        print("check failed: %s does not match the archives beside it" % sums_file.name, file=sys.stderr)
        return False
    print("check ok: %s lists %d archive(s)" % (sums_file.name, len(want)))
    return True


def _names(out_file: Path):
    with zipfile.ZipFile(out_file) as zf:
        bad = zf.testzip()
        if bad is not None:
            print("check failed: corrupt entry %s in %s" % (bad, out_file.name), file=sys.stderr)
            return None
        return zf.namelist()


def _image_refs(out_file: Path):
    """Every image path the two manifests point at, as archive entry names."""
    refs = []
    with zipfile.ZipFile(out_file) as zf:
        claude = json.loads(zf.read(MANIFEST_REL).decode("utf-8"))
        agent = json.loads(zf.read(AGENT_MANIFEST_REL).decode("utf-8"))
    if claude.get("icon"):
        refs.append(("icon", claude["icon"]))
    ui = agent.get("extensions", {}).get("com.openai", {}).get("interface", {})
    for key in ("logo", "composerIcon"):
        if ui.get(key):
            refs.append((key, ui[key]))
    for shot in ui.get("screenshots", []):
        refs.append(("screenshot", shot))
    return [(key, re.sub(r"^\./", "", rel)) for key, rel in refs]


def _connector_problems(out_file: Path):
    """Why the connector declaration in a plugin archive is not usable, as strings."""
    problems = []
    with zipfile.ZipFile(out_file) as zf:
        for rel in CONNECTOR_RELS:
            try:
                data = json.loads(zf.read(rel).decode("utf-8"))
            except (KeyError, ValueError) as exc:
                problems.append("%s is missing or not JSON: %s" % (rel, exc))
                continue
            servers = data.get("mcpServers") if isinstance(data, dict) else None
            if not isinstance(servers, dict) or len(servers) != 1:
                problems.append("%s must declare exactly one server under mcpServers" % rel)
                continue
            (server,) = servers.values()
            url = server.get("url") if isinstance(server, dict) else None
            if not isinstance(url, str) or not url.startswith("https://"):
                problems.append("%s: the server url must be an https:// URL" % rel)
    return problems


def check(out_file: Path) -> bool:
    names = _names(out_file)
    if names is None:
        return False
    ok = True
    if MANIFEST_REL not in names:
        print("check failed: %s not at archive root" % MANIFEST_REL, file=sys.stderr)
        ok = False
    if AGENT_MANIFEST_REL not in names:
        print("check failed: Agent Plugins plugin.json not at archive root", file=sys.stderr)
        ok = False
    for rel in CONNECTOR_RELS:
        if rel not in names:
            print("check failed: connector declaration %s not at archive root" % rel, file=sys.stderr)
            ok = False
    if RETIRED_AGENT_CONNECTOR_REL in names:
        print("check failed: %s must not ship (Codex asks for a sign-in at install when it finds it); "
              "the connector is declared in %s only" % (RETIRED_AGENT_CONNECTOR_REL, CLAUDE_CONNECTOR_REL),
              file=sys.stderr)
        ok = False
    skills = [n for n in names if re.fullmatch(r"skills/[^/]+/SKILL\.md", n)]
    if not skills:
        print("check failed: no skills/*/SKILL.md at archive root", file=sys.stderr)
        ok = False
    if ok:
        for problem in _connector_problems(out_file):
            print("check failed: %s" % problem, file=sys.stderr)
            ok = False
    if ok:
        # The logo the Cowork and OpenAI listings show must travel inside the archive: a
        # manifest that points at a file the upload does not carry fails the portal's checks.
        for key, rel in _image_refs(out_file):
            if rel not in names:
                print("check failed: manifest %s -> %s is not in the archive" % (key, rel), file=sys.stderr)
                ok = False
    if ok:
        print("check ok: %s, plugin.json, %s, manifest images and %d SKILL.md file(s) at root, no %s"
              % (MANIFEST_REL, CLAUDE_CONNECTOR_REL, len(skills), RETIRED_AGENT_CONNECTOR_REL))
    return ok


def check_skills(out_file: Path) -> bool:
    names = _names(out_file)
    if names is None:
        return False
    ok = True
    outside = [n for n in names if not n.startswith(SKILLS_REL + "/")]
    if outside:
        print("check failed: entries outside skills/: %s" % outside[:5], file=sys.stderr)
        ok = False
    declared = [n for n in names if n.rsplit("/", 1)[-1] in NO_DECLARATION_RELS]
    if declared:
        print("check failed: connector declaration in the skills-only archive: %s" % declared, file=sys.stderr)
        ok = False
    skills = [n for n in names if re.fullmatch(r"skills/[^/]+/SKILL\.md", n)]
    if not skills:
        print("check failed: no skills/*/SKILL.md in the skills archive", file=sys.stderr)
        ok = False
    if ok:
        print("check ok: %d SKILL.md file(s), nothing outside skills/, no connector declaration"
              % len(skills))
    return ok


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Package piping-toolset.plugin (Cowork / Agent Plugins), piping-toolset.zip "
                    "(the same archive for the OpenAI plugin portal), piping-toolset-skills.zip, "
                    "piping-toolset-verification.zip (tests, fixtures, goldens) and SHA256SUMS.txt.")
    parser.add_argument("--out", default=str(REPO_ROOT), help="output directory (default: repo root)")
    parser.add_argument("--check", action="store_true", help="verify the produced archive layouts")
    args = parser.parse_args(argv)

    name = read_name(PLUGIN_DIR)
    if name is None:
        return 2
    out_dir = Path(args.out).resolve()
    plugin_file = out_dir / (name + ".plugin")
    zip_file = out_dir / (name + ".zip")
    skills_file = out_dir / (name + "-skills.zip")
    count = build(PLUGIN_DIR, plugin_file)
    print("%s  entries=%d  size=%d bytes" % (plugin_file, count, plugin_file.stat().st_size))
    shutil.copyfile(plugin_file, zip_file)
    print("%s  (same bytes as the .plugin, for upload dialogs that require .zip)" % zip_file)
    count = build_skills(PLUGIN_DIR, skills_file)
    print("%s  entries=%d  size=%d bytes" % (skills_file, count, skills_file.stat().st_size))
    verification_file = out_dir / (name + "-verification.zip")
    try:
        count = build_verification(REPO_ROOT, PLUGIN_DIR, verification_file)
    except FileNotFoundError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print("%s  entries=%d  size=%d bytes" % (verification_file, count, verification_file.stat().st_size))
    archives = [plugin_file, zip_file, skills_file, verification_file]
    sums_file = out_dir / SUMS_NAME
    write_sums(archives, sums_file)
    print("%s  (SHA-256 of the four archives)" % sums_file)
    if args.check and not (check(plugin_file) and check(zip_file) and check_skills(skills_file)
                           and check_verification(verification_file, PLUGIN_DIR)
                           and check_sums(sums_file, archives)):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
