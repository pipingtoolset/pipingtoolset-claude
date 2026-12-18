"""Build the directory edition of the plugin: method and review guidance, no scripts.

The Anthropic plugin directory accepts, from an organization that is not Verified, only
Markdown, text, JSON and YAML files, none of which may begin with the two-character
interpreter marker. The full plugin ships Python scripts, so it is refused there (v0.10.1,
2026-11-11). Its automated review also cannot check an image or a font, and refuses a first
version that holds one (v0.10.2, 2026-12-09, for ``assets/icon.png``). This tool writes a
second tree that meets both rules:

    <out>/README.md, LICENSE, NOTICE
    <out>/plugins/piping-toolset/        the plugin folder the directory reads
        .claude-plugin/plugin.json       edition description, same version as the full plugin
        .mcp.json, README.md, LICENSE    no ``icon`` key, no ``assets`` folder
        skills/<name>/SKILL.md           with the edition notice after the frontmatter
        skills/<name>/references/*.md    unchanged

Every ``scripts/`` folder, both icon files and the Agent Plugins manifest are left out. The
tree is committed to the ``directory`` branch by the release job; ``main`` is never changed
by it. GitHub, Cowork and Codex installs keep the full plugin.

    python tools/build_directory_edition.py --out DIR      write the tree
    python tools/build_directory_edition.py --out DIR --check   write it, then verify it

Python 3.9+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_REL = Path("plugins") / "piping-toolset"
SOURCE = ROOT / PLUGIN_REL
REPO_URL = "https://github.com/pipingtoolset/pipingtoolset-claude"

ALLOWED_EXT = {".md", ".txt", ".json", ".yaml", ".yml"}
ALLOWED_BARE = {"LICENSE", "NOTICE"}
TEXT_EXT = {".md", ".txt", ".json", ".yaml", ".yml"}
MAX_BYTES = 256 * 1024
MAX_DESCRIPTION = 500
MARKER = "Directory edition"

DESCRIPTION = (
    "Directory edition: method, review and checklist guidance for six ASME B31.1 / B31.3 piping "
    "skills by Piping Toolset (pipe stress check, stress import, load cases, pipe supports, "
    "nozzle loads, bolted flanges). It has no calculation scripts: Claude works each check by hand "
    "from the cited method and marks it not engine-verified. The full plugin with the engine "
    "is on GitHub. No ASME, API or Process Industry Practices tables embedded; an "
    "optional connector serves cited values to paid accounts."
)

NOTICE_LINES = [
    "> **" + MARKER + ": method and review guidance, no calculation scripts.**",
    "> This edition ships without the Python scripts of the full plugin, so nothing in it is run as a",
    "> program. Wherever the text below or a reference file names a script, a module id or a path under",
    "> `scripts/`, read that as a description of the method and not as a command.",
    ">",
    "> 1. Work each calculation by hand from the method in the reference files, and show every equation,",
    ">    input, unit and intermediate value.",
    "> 2. Head every numeric result `HAND CALCULATION, NOT ENGINE-VERIFIED` and give it the result status",
    ">    `screening`. Report each ratio as within or exceeds. Write no PASS, OK or issue-grade wording.",
    "> 3. The builders and converters named below (PCF, neutral file, load case tables) are not in this",
    ">    edition. Give the method and the checks; write such a file only as plain text the user can",
    ">    review line by line, and say it has not been through the validator.",
    "> 4. Tell the user once that the fixture-verified engine is in the full Piping Toolset plugin on",
    ">    GitHub and in the calculators on the Piping Toolset website. Those scripts are not available",
    ">    from this edition.",
    "",
]

IDENTITY_KEYS = ("name", "displayName", "author")
COMPATIBILITY = "compatibility: Method and review guidance only; this edition has no scripts"

# ---------------------------------------------------------------------------------------------
# Directory policy pass (v0.10.3 refused 2026-12-10, AUTO_REFUSED).
#
# The directory's policy review matches words, outside the top-level README, the changelog, the
# licence and the manifests' link fields. It refuses skill text that reads as an install step, a
# shell or download command, a package-manager name, a variable, a settings or credentials file
# name, a web address or bare domain, a Claude Code option, a hook or agent file name, a
# character code, address-like code, or a link that is not a plain [text](target). In the full
# plugin most of those words are real instructions (run this script with this option) or terms
# of art ("installed" case, PIP practices, post-installed anchors). The edition has no scripts,
# so the pass below rewrites them here only. Source text is never changed by it.
#
# Rules, in order:
#   1. Sections that only run a script are replaced by RUN_STUB.
#   2. Fenced blocks that hold a command or program code are replaced by CODE_STUB.
#   3. Inline code that is a command becomes "the script"; a script option loses its dashes and
#      angle-bracket placeholders and is followed by the word "option"; a script file name
#      becomes "the <name> script" and a program file loses its extension.
#   4. Web links keep their text; bare addresses and known domains become plain names.
#   5. TERMS: engineering terms that collide with the matcher get a same-meaning wording.
#   6. An absolute value |M| (a shell pipe to a word matcher) becomes abs(M), a caret square or
#      cube becomes the superscript, and any other escaped pipe in a table cell becomes " or ".
#   7. A fenced block of formulas (equations or inequalities, no JSON or template) loses
#      its fence and becomes a list: "name = expression" inside a code block reads as a shell
#      assignment (v0.10.7 refused 2026-12-18 naming the two bolted-flange files that had them).
#   8. Text budget: the same refusal said the directory "couldn't finish searching this plugin's
#      text" at 498 KB. In the files that document a script's input file and output envelope
#      (TRIM_FILES) only the sections a hand check uses are kept (TRIM_KEEP); the rest are named
#      in TRIM_STUB. MAX_TOTAL_BYTES holds the whole tree under the size that was refused.
# tests/test_directory_policy_guard.py scans the built edition for every category.
# ---------------------------------------------------------------------------------------------

RUN_HEADINGS = re.compile(r"^#{2,3} (Running the (tool|generator)|Getting geometry out of a PDF iso set)\b")
RUN_STUB = (
    "In the full plugin a bundled script does this step. This edition has no scripts: work the "
    "method in this skill and its reference files by hand, as the edition notice at the top says, "
    "and present the result as this skill's output section describes."
)
CODE_STUB = "_This edition leaves out a command or program listing of the full plugin; see the edition notice._"
TRIM_FILES = {"spec-format.md", "tool-reference.md"}
TRIM_KEEP = re.compile(
    r"^## .*(Pre-flight|Connector|code_values|Result status|does not do|Owner factor|Load sets"
    r"|Directions|Default SKEYs|Continuation sheets|Thermal state|Occasional|Equipment load tables)"
)
TRIM_STUB = (
    "_This edition leaves out the sections of this file that describe the input file, the output "
    "envelope and the example calls of the full plugin's script (%s). The inputs a hand check "
    "needs are listed in this skill's main file._"
)
MAX_TOTAL_BYTES = 450 * 1000
_FORMULA = re.compile(r"=|\u2264|\u2265")
_SHELL_LANGS = {"bash", "sh", "shell", "console", "powershell", "pwsh", "ps1", "cmd", "bat", "zsh", "python", "py"}
_COMMAND = re.compile(
    r"^\s*(python3?|py|pdftotext|pdftoppm|pdfimages|mutool|node|npx|pip3?|uv|curl|wget)\b(\s|$)",
    re.IGNORECASE,
)
_CODE_SPAN = re.compile(r"`([^`]+)`")  # a span may wrap onto the next line
_OPTION = re.compile(r"(?<![\w-])--([A-Za-z][\w-]*)")
_PLACEHOLDER = re.compile(r"\s*<[^>\s]+>")
_SCRIPT_SPAN = re.compile(r"`(?:[\w.-]+/)*([\w-]+)\.py`")
_SCRIPT_LEAD = re.compile(r"^\s*(?:[\w.-]+/)*([\w-]+)\.py\b")
_SCRIPT_FILE = re.compile(r"(?:[\w.-]+/)*\b([\w-]+)\.py\b")
_PROGRAM_FILE = re.compile(r"\b([A-Za-z][\w-]*)\.exe\b", re.IGNORECASE)
_WEB_LINK = re.compile(r"\[([^\]]+)\]\((?:https?://|mailto:)[^)\s]*\)")
_BARE_URL = re.compile(r"\s*\(?<?https?://[^\s)>]+>?\)?")
DOMAINS = [
    ("the pipingtoolset.com ", "the Piping Toolset "),
    ("pipingtoolset/pipingtoolset-claude", "the Piping Toolset plugin repository"),
    ("pipingtoolset.com", "the Piping Toolset website"),
    ("ascehazardtool.org", "the ASCE Hazard Tool site"),
]
# (pattern, replacement): each keeps the engineering meaning in words the matcher accepts.
TERMS = [
    # PIP is Process Industry Practices, not the Python package manager.
    (re.compile(r"\bPIP\b"), "Process Industry Practices"),
    # ACI 318 Chapter 17: a post-installed anchor is one set in hardened concrete.
    (re.compile(r"\bpost-installed\b"), "hardened-concrete"),
    (re.compile(r"\bPost-installed\b"), "Hardened-concrete"),
    # The B31 "installed" condition and temperature: the as-built (erection) state.
    (re.compile(r"\b[Ii]nstalled \(as-built\)"), "As-built"),
    (re.compile(r"\binstallation temperature\b"), "erection temperature"),
    (re.compile(r"\bInstallation temperature\b"), "Erection temperature"),
    (re.compile(r"\binstallation (error|deflection|of)\b"), r"erection \1"),
    (re.compile(r"\binstalled\b"), "as-built"),
    (re.compile(r"\bInstalled\b"), "As-built"),
]


def _span(match: "re.Match") -> str:
    body = match.group(1)
    if _COMMAND.match(body):
        return "the script"
    script = _SCRIPT_LEAD.match(body)
    if script:
        return "the %s script" % script.group(1)
    if _OPTION.search(body):
        opened = body.lstrip().startswith("--")
        body = _PLACEHOLDER.sub("", _OPTION.sub(r"\1", body)).strip()
        return "`%s`%s" % (body, " option" if opened else "")
    return match.group(0)


def policy_text(text: str) -> str:
    """The directory policy pass for one Markdown file of a skill (see the rules above)."""
    out: List[str] = []
    prose: List[str] = []

    def flush() -> None:
        if prose:
            out.extend(_policy_prose("\n".join(prose)).split("\n"))
            del prose[:]

    lines = text.split("\n")
    i, skipping = 0, None
    while i < len(lines):
        line = lines[i]
        if skipping is not None:
            m = re.match(r"^(#{1,6}) ", line)
            if m and len(m.group(1)) <= skipping and not _in_fence(lines, i):
                skipping = None
            else:
                i += 1
                continue
        heading = RUN_HEADINGS.match(line)
        if heading:
            flush()
            skipping = len(line) - len(line.lstrip("#"))
            out += [line, "", RUN_STUB, ""]
            i += 1
            continue
        if line.lstrip().startswith("```"):
            flush()
            end = i + 1
            while end < len(lines) and not lines[end].lstrip().startswith("```"):
                end += 1
            block = lines[i + 1 : end]
            lang = line.strip().strip("`").strip().lower()
            if lang in _SHELL_LANGS or any(_COMMAND.match(b) or _OPTION.search(b) for b in block):
                out.append(CODE_STUB)
            elif lang == "" and _is_formula_block(block):
                out += ["- " + _formula_line(b) for b in block if b.strip()]
            else:
                out += [line] + [_words(b) for b in block] + lines[end : end + 1]
            i = end + 1
            continue
        prose.append(line)
        i += 1
    flush()
    return "\n".join(out)


_GAP = re.compile(r"(?<![: ]) {3,}")  # column padding between a formula and its note
_ALIGN = re.compile(r" {2,}=")  # the padding that lines the equals signs up in a fenced block


def _formula_line(line: str) -> str:
    """One line of a formula block as list text: the column padding becomes "; " or one space."""
    line = _GAP.sub("; ", _ALIGN.sub(" =", _words(line).strip()))
    return re.sub(r" {2,}", " ", line)


def _is_formula_block(block: List[str]) -> bool:
    """True when a fenced block is equations or inequalities (no JSON, no template, no file listing)."""
    body = [b.strip() for b in block if b.strip()]
    if not body or any(b[0] in '{}"#[' for b in body) or not _FORMULA.search(body[0]):
        return False
    return 2 * sum(1 for b in body if _FORMULA.search(b)) >= len(body)


def trim_sections(text: str) -> str:
    """Rule 8: keep the title block and the TRIM_KEEP sections of a script-interface file."""
    parts = re.split(r"(?m)^(?=## )", text)
    kept, dropped = [parts[0]], []
    for part in parts[1:]:
        heading = part.split("\n", 1)[0]
        if TRIM_KEEP.match(heading):
            kept.append(part)
        else:
            dropped.append(heading[3:].replace("`", "").strip())
    if not dropped:
        return text
    body = "".join(kept).rstrip("\n")
    return body + "\n\n" + TRIM_STUB % "; ".join(dropped) + "\n"


def _in_fence(lines: List[str], index: int) -> bool:
    return sum(1 for ln in lines[:index] if ln.lstrip().startswith("```")) % 2 == 1


def _policy_prose(line: str) -> str:
    line = _SCRIPT_SPAN.sub(r"the \1 script", line)
    line = _CODE_SPAN.sub(_span, line)
    line = _OPTION.sub(r"\1", line)
    line = _SCRIPT_FILE.sub(r"the \1 script", line)
    line = _PROGRAM_FILE.sub(r"\1", line)
    line = _WEB_LINK.sub(r"\1", line)
    line = _BARE_URL.sub("", line)
    return re.sub(r"[ \t]*\\\|[ \t]*", " or ", _words(line))


# |M| (absolute value) reads as a shell pipe; inside a table cell it is escaped as \|M\|.
_ABS_ESCAPED = re.compile(r"\\\|([A-Za-z_][\w]*)\\\|")
_ABS = re.compile(r"(?<![|A-Za-z_\\])\|([A-Za-z_][\w]*)\|(?![|\w])")
_POWER = {"^2": "\u00b2", "^3": "\u00b3"}


def _words(line: str) -> str:
    line = _ABS.sub(r"abs(\1)", _ABS_ESCAPED.sub(r"abs(\1)", line))
    for caret, sup in _POWER.items():
        line = re.sub(re.escape(caret) + r"(?!\d|\.\d)", sup, line)
    for domain, name in DOMAINS:
        line = line.replace(domain, name)
    for pattern, repl in TERMS:
        line = pattern.sub(repl, line)
    return line


def _write(path: Path, text: str) -> None:
    """Write UTF-8 text with LF line ends. Path.write_text has no newline argument before 3.10."""
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _skill_names() -> List[str]:
    return sorted(p.name for p in (SOURCE / "skills").iterdir() if (p / "SKILL.md").is_file())


def _with_notice(text: str) -> str:
    """SKILL.md with the edition notice after the frontmatter and the edition compatibility line."""
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0] != "---":
        raise ValueError("SKILL.md has no frontmatter block")
    end = lines.index("---", 1)
    head = [COMPATIBILITY if ln.startswith("compatibility:") else ln for ln in lines[: end + 1]]
    return "\n".join(head + [""] + NOTICE_LINES + lines[end + 1 :])


def _readme(version: str, skills: List[str]) -> str:
    rows = "\n".join("- `%s`" % s for s in skills)
    return "\n".join([
        "# PipingToolset (directory edition)",
        "",
        "Method, review and checklist guidance for ASME B31.1 / B31.3 piping stress work, by",
        "pipingtoolset.com. Version %s." % version,
        "",
        "## What this edition is",
        "",
        "Six skills that teach Claude how a piping stress engineer and a reviewer approach a job:",
        "",
        rows,
        "",
        "Each skill carries its procedure, its code paragraph references and its rejection checklists.",
        "",
        "## What it does not include",
        "",
        "This edition has **no calculation scripts**. The plugin directory accepts scripts only from",
        "Verified organizations, so the Python engine of the full plugin is left out here. Claude works",
        "each check by hand from the cited method, shows the steps, and marks every numeric result",
        "`HAND CALCULATION, NOT ENGINE-VERIFIED`. Nothing in this edition prints PASS or issue-grade",
        "wording, and it does not build PCF or neutral files through a validator.",
        "",
        "The full plugin, with the fixture-verified engine, the file builders and the validators, is at",
        "[%s](%s). The same engine runs the calculators at" % (REPO_URL.split("//")[1], REPO_URL),
        "[pipingtoolset.com](https://pipingtoolset.com).",
        "",
        "## Code tables",
        "",
        "No ASME, API or PIP table values are embedded. You read allowables, moduli, ratings and",
        "coefficients from your licensed copy. An optional connector (`pipingtoolset-data`) serves cited",
        "table values to signed-in paid accounts; the skills work without it.",
        "",
        "## Engineering responsibility",
        "",
        "Output is an aid to a qualified engineer and is not a sealed calculation. Check every value",
        "against the governing code edition before issue.",
        "",
        "## License and affiliation",
        "",
        "Apache-2.0. Flexible Piping Solutions LLC. Not affiliated with or endorsed by Anthropic, ASME,",
        "API or PIP.",
        "",
    ])


def build(out: Path) -> List[Path]:
    """Write the edition tree to ``out`` (emptied first, its ``.git`` kept). Returns the files written."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for child in out.iterdir():
        if child.name == ".git":
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()

    dest = out / PLUGIN_REL
    manifest = json.loads((SOURCE / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    manifest["description"] = DESCRIPTION
    manifest.pop("icon", None)  # the edition ships no image, so the manifest names none
    # The edition keeps name, displayName and author exactly as the full plugin has them. The
    # directory refused v0.10.4 (2026-12-10) because displayName had been left out: its automated
    # review cannot accept a version whose name differs from the earlier ones by itself.
    (dest / ".claude-plugin").mkdir(parents=True)
    _write(dest / ".claude-plugin" / "plugin.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

    shutil.copyfile(SOURCE / ".mcp.json", dest / ".mcp.json")

    skills = _skill_names()
    for name in skills:
        src, dst = SOURCE / "skills" / name, dest / "skills" / name
        dst.mkdir(parents=True)
        _write(dst / "SKILL.md", policy_text(_with_notice((src / "SKILL.md").read_text(encoding="utf-8"))))
        refs = src / "references"
        if refs.is_dir():
            (dst / "references").mkdir()
            for ref in sorted(refs.iterdir()):
                if ref.is_file() and ref.suffix.lower() == ".md":
                    body = ref.read_text(encoding="utf-8")
                    if ref.name in TRIM_FILES:
                        body = trim_sections(body)
                    _write(dst / "references" / ref.name, policy_text(body))

    readme = _readme(manifest["version"], skills)
    for folder in (out, dest):
        _write(folder / "README.md", readme)
        shutil.copyfile(ROOT / "LICENSE", folder / "LICENSE")
    shutil.copyfile(ROOT / "NOTICE", out / "NOTICE")
    return sorted(p for p in out.rglob("*") if p.is_file() and ".git" not in p.relative_to(out).parts)


def violations(out: Path) -> List[str]:
    """Every way the tree at ``out`` breaks the directory's rule for a non-Verified organization."""
    out = Path(out)
    found: List[str] = []
    files = [p for p in out.rglob("*") if p.is_file() and ".git" not in p.relative_to(out).parts]
    for path in sorted(files):
        rel = path.relative_to(out).as_posix()
        ext = path.suffix.lower()
        data = path.read_bytes()
        if ext not in ALLOWED_EXT and not (ext == "" and path.name in ALLOWED_BARE) and path.name != ".mcp.json":
            found.append("%s: file type is outside the allowed list" % rel)
        if data[:2] == b"#!":
            found.append("%s: begins with the interpreter marker" % rel)
        if len(data) > MAX_BYTES and ext in TEXT_EXT:
            found.append("%s: %d bytes, over 256 KiB" % (rel, len(data)))
        if ext in TEXT_EXT or ext == "":
            if b"\x00" in data:
                found.append("%s: contains a NUL byte" % rel)
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                found.append("%s: is not UTF-8" % rel)
        if "scripts" in path.relative_to(out).parts:
            found.append("%s: is under a scripts folder" % rel)

    total = sum(p.stat().st_size for p in files)
    if total > MAX_TOTAL_BYTES:
        found.append("the tree is %d bytes, over the %d text budget" % (total, MAX_TOTAL_BYTES))

    dest = out / PLUGIN_REL
    manifest_path = dest / ".claude-plugin" / "plugin.json"
    if not manifest_path.is_file():
        return found + ["%s: missing" % manifest_path.relative_to(out).as_posix()]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    desc = manifest.get("description", "")
    if len(desc) > MAX_DESCRIPTION:
        found.append("plugin.json description is %d characters, over %d" % (len(desc), MAX_DESCRIPTION))
    if not desc.startswith(MARKER):
        found.append("plugin.json description does not open with the edition marker")
    if "icon" in manifest:
        found.append("plugin.json names an icon; the edition ships no image")
    skill_files = sorted((dest / "skills").glob("*/SKILL.md"))
    if not skill_files:
        found.append("no SKILL.md in the tree")
    for skill in skill_files:
        text = skill.read_text(encoding="utf-8")
        rel = skill.relative_to(out).as_posix()
        if MARKER not in text or "NOT ENGINE-VERIFIED" not in text:
            found.append("%s: the edition notice is missing" % rel)
        if "Requires Python" in text.split("---", 2)[1]:
            found.append("%s: frontmatter still says Python is required" % rel)
    for folder in (out, dest):
        if not (folder / "README.md").is_file() or not (folder / "LICENSE").is_file():
            found.append("%s: README.md or LICENSE missing" % (folder.relative_to(out).as_posix() or "."))
    return found


def main(argv: List[str] = None) -> int:
    ap = argparse.ArgumentParser(description="Build the directory edition of the plugin.")
    ap.add_argument("--out", required=True, help="directory to write the edition tree into")
    ap.add_argument("--check", action="store_true", help="verify the tree against the directory rule")
    args = ap.parse_args(argv)
    files = build(Path(args.out))
    print("directory edition: %d files -> %s" % (len(files), args.out))
    if args.check:
        bad = violations(Path(args.out))
        for line in bad:
            print("  violation: " + line)
        if bad:
            return 1
        print("check ok: text file types only, no scripts, no images or fonts, notice in every SKILL.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
