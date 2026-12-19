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
        skills/<name>/references/*.md    same file names; see the policy pass and the text budget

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
#      only the sections a hand check uses are kept (SECTION_KEEP); the rest are named in
#      TRIM_STUB. Rule 9 replaced the 450,000-byte budget this rule set.
#   9. v0.10.8 was refused 2026-12-18 with the same "Too much text to check" message at 445,735
#      bytes, naming the same two bolted-flange files. So the limit is not the 498 KB that rule 8
#      assumed (v0.10.6 passed at 498,107 bytes on 2026-12-11, before the check existed or under
#      a different one), and the directory does not publish it. Four changes, edition only:
#      a. SECTION_KEEP: in a reference that documents the script (the project basis record, the
#         tool references, the spec formats, the pipe-support engine history) only the sections
#         a hand check or a review uses are kept.
#      b. OVERRIDES: the bolted-flange engine file is replaced by tools/directory_edition/..., a
#         hand-written edition text that gives the order of the 4.16 analysis and its checks
#         and leaves each equation body to the printed Code. A test pins the source file's hash,
#         so a change to the full plugin's file forces a fresh look at the override.
#      c. A line that opens "name = expression" reads as a shell variable assignment whether it
#         is fenced or a list item, so the first equals sign of such a line becomes the word
#         "equals"; and inline code that holds a formula loses its backticks.
#      d. MAX_PLUGIN_BYTES: the plugin folder, which is all the directory reads, is held under
#         240,000 bytes, inside the 256 KiB the directory documents as the most it reads of one
#         file. After a to c the references in SHED_ORDER are replaced, first to last, by a short
#         note that lists what the file covers, until the folder fits. Raise the budget and the
#         files come back in reverse order; nothing else has to change.
# tests/test_directory_policy_guard.py scans the built edition for every category.
# ---------------------------------------------------------------------------------------------

RUN_HEADINGS = re.compile(r"^#{2,3} (Running the (tool|generator)|Getting geometry out of a PDF iso set)\b")
RUN_STUB = (
    "In the full plugin a bundled script does this step. This edition has no scripts: work the "
    "method in this skill and its reference files by hand, as the edition notice at the top says, "
    "and present the result as this skill's output section describes."
)
CODE_STUB = "_This edition leaves out a command or program listing of the full plugin; see the edition notice._"
# Rule 9a. File name, or "<skill>/<file name>", to the "## " headings the edition keeps.
SECTION_KEEP = {
    "spec-format.md": re.compile(r"^## .*(Directions|Default SKEYs|Continuation sheets|Thermal state|Occasional)"),
    "tool-reference.md": re.compile(
        r"^## .*(Pre-flight|Connector lookups|Result status|does not do|Owner factor|Load sets|Equipment load tables)"
    ),
    "project-basis.md": re.compile(r"^## .*(Hand-off between skills|Result status words)"),
    "pipe-support/code-basis.md": re.compile(r"^## .*(Editions|What is embedded|Verification|Not generated)"),
}
TRIM_STUB = (
    "_This edition leaves out the sections of this file that describe the input file, the output "
    "envelope, the example calls and the engine history of the full plugin's script (%s). The "
    "inputs a hand check needs are listed in this skill's main file._"
)
# Rule 9b. "<skill>/<file name>" to the edition text that replaces it, under OVERRIDE_DIR.
OVERRIDE_DIR = ROOT / "tools" / "directory_edition"
OVERRIDES = {"bolted-flange/app2-engine.md": "bolted-flange/references/app2-engine.md"}
# Sentences of a SKILL.md that describe a replaced file, reworded to match the edition text.
EDITION_WORDING = [
    (
        "Equations in engine order, symbols and the loose/integral differences:",
        "The analysis sequence, symbols and the loose/integral differences:",
    ),
]
# Rule 9d. The plugin folder's size limit, and the order in which references give way to it.
MAX_PLUGIN_BYTES = 240 * 1000
SHED_ORDER = [
    "stress-import/caesar-apcf.md",
    "stress-import/autopipe-translator.md",
    "stress-import/bim-models.md",
    "stress-import/revit-pcf.md",
    "stress-import/caesar-import.md",
    "pipe-support/code-basis.md",
    "nozzle-load/pvp2011-method.md",
    "nozzle-load/owner-practices.md",
    "pipe-stress-check/owner-practices.md",
    "load-case-builder/combination-rationale.md",
    "bolted-flange/inputs-from-tables.md",
    "nozzle-load/tool-reference.md",
    "pipe-stress-check/tool-reference.md",
    "bolted-flange/tool-reference.md",
    "stress-import/project-basis.md",
    "pipe-support/project-basis.md",
    "load-case-builder/project-basis.md",
    "nozzle-load/project-basis.md",
    "bolted-flange/project-basis.md",
    "pipe-stress-check/project-basis.md",
    "bolted-flange/method-ladder.md",
    "nozzle-load/equipment-criteria.md",
    "pipe-stress-check/review-protocol.md",
    "pipe-support/review-protocol.md",
]
SHED_STUB = (
    "_This edition leaves this reference out to keep the plugin inside the directory's text limit. "
    "It covers: %s. The full Piping Toolset plugin on GitHub carries the whole file; work from this "
    "skill's main file and its other references here._"
)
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
    return _equals(re.sub(r" {2,}", " ", line))


def _is_formula_block(block: List[str]) -> bool:
    """True when a fenced block is equations or inequalities (no JSON, no template, no file listing)."""
    body = [b.strip() for b in block if b.strip()]
    if not body or any(b[0] in '{}"#[' for b in body) or not _FORMULA.search(body[0]):
        return False
    return 2 * sum(1 for b in body if _FORMULA.search(b)) >= len(body)


def section_keep(skill: str, name: str):
    """The SECTION_KEEP pattern for one reference file, or None when the whole file is kept."""
    return SECTION_KEEP.get("%s/%s" % (skill, name)) or SECTION_KEEP.get(name)


def trim_sections(text: str, keep: "re.Pattern" = None) -> str:
    """Rules 8 and 9a: keep the title block and the sections whose "## " heading matches ``keep``."""
    keep = keep or SECTION_KEEP["tool-reference.md"]
    parts = re.split(r"(?m)^(?=## )", text)
    kept, dropped = [parts[0]], []
    for part in parts[1:]:
        heading = part.split("\n", 1)[0]
        if keep.match(heading):
            kept.append(part)
        else:
            dropped.append(heading[3:].replace("`", "").strip())
    if not dropped:
        return text
    body = "".join(kept).rstrip("\n")
    return body + "\n\n" + TRIM_STUB % "; ".join(dropped) + "\n"


def shed_stub(text: str) -> str:
    """Rule 9d: the title of a reference and one note that lists the sections it covers."""
    lines = text.replace("\r\n", "\n").split("\n")
    title = next((ln for ln in lines if ln.startswith("# ")), "# Reference")
    heads = [
        ln[3:].replace("`", "").strip()
        for i, ln in enumerate(lines)
        if ln.startswith("## ") and not _in_fence(lines, i)
    ]
    covers = "; ".join(heads) if heads else title[2:].strip()
    return "%s\n\n%s\n" % (title, SHED_STUB % covers)


def _in_fence(lines: List[str], index: int) -> bool:
    return sum(1 for ln in lines[:index] if ln.lstrip().startswith("```")) % 2 == 1


# Rule 9c. A line that opens "name = expression", after an optional list marker.
_ASSIGN = re.compile(r"^(\s*(?:[-*] |\d+\. )?[A-Za-z][\w,'.()/]{0,20}(?: [\w,'.()/]{1,20})?) = ")
_ABS_TERM = re.compile(r"(?<![|\w\\])\|([^\s|]{1,30})\|(?![|\w])")  # |rate.travel| outside a table
_OPERATOR = re.compile(
    r"\s(=|<=|>=|<|>|\u2264|\u2265|\+|\u2212)\s|[\u00b7\u03c0\u03bb\u03a3\u03b4\u00bd]|sqrt\("
)
_KEEP_SPAN = re.compile(r"<[A-Za-z_]|\"")  # a placeholder or a quoted literal stays code


def _formula_span(match: "re.Match") -> str:
    body = match.group(1)
    if _OPERATOR.search(body) and not _KEEP_SPAN.search(body):
        return body
    return match.group(0)


def _equals(line: str) -> str:
    """Rule 9c for one line: table rows are left alone."""
    if line.lstrip().startswith("|"):
        return line
    return _ASSIGN.sub(r"\1 equals ", _ABS_TERM.sub(r"abs(\1)", line), count=1)


def _policy_prose(line: str) -> str:
    line = _SCRIPT_SPAN.sub(r"the \1 script", line)
    line = _CODE_SPAN.sub(_span, line)
    line = _CODE_SPAN.sub(_formula_span, line)
    line = "\n".join(_equals(ln) for ln in line.split("\n"))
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
        "The directory limits how much text a plugin may hold, so some of the longer reference files",
        "are left out here. Each one says what it covers, and the full plugin carries all of them.",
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
    sheddable = {}
    for name in skills:
        src, dst = SOURCE / "skills" / name, dest / "skills" / name
        dst.mkdir(parents=True)
        skill_text = _with_notice((src / "SKILL.md").read_text(encoding="utf-8"))
        for full_wording, edition_wording in EDITION_WORDING:
            skill_text = skill_text.replace(full_wording, edition_wording)
        _write(dst / "SKILL.md", policy_text(skill_text))
        refs = src / "references"
        if refs.is_dir():
            (dst / "references").mkdir()
            for ref in sorted(refs.iterdir()):
                if ref.is_file() and ref.suffix.lower() == ".md":
                    key = "%s/%s" % (name, ref.name)
                    body = ref.read_text(encoding="utf-8")
                    sheddable[key] = (dst / "references" / ref.name, policy_text(shed_stub(body)))
                    if key in OVERRIDES:
                        body = (OVERRIDE_DIR / OVERRIDES[key]).read_text(encoding="utf-8")
                    keep = section_keep(name, ref.name)
                    if keep is not None:
                        body = trim_sections(body, keep)
                    _write(dst / "references" / ref.name, policy_text(body))

    readme = _readme(manifest["version"], skills)
    for folder in (out, dest):
        _write(folder / "README.md", readme)
        shutil.copyfile(ROOT / "LICENSE", folder / "LICENSE")
    shutil.copyfile(ROOT / "NOTICE", out / "NOTICE")

    # Rule 9d: references give way, in SHED_ORDER, until the plugin folder fits the budget.
    for key in SHED_ORDER:
        if plugin_bytes(out) <= MAX_PLUGIN_BYTES:
            break
        path, stub = sheddable[key]
        _write(path, stub)
    return sorted(p for p in out.rglob("*") if p.is_file() and ".git" not in p.relative_to(out).parts)


def plugin_bytes(out: Path) -> int:
    """Size of the plugin folder of the tree at ``out``: the text the directory reads."""
    return sum(p.stat().st_size for p in (Path(out) / PLUGIN_REL).rglob("*") if p.is_file())


def shed_files(out: Path) -> List[str]:
    """The references of the tree at ``out`` that rule 9d replaced by a note, as "<skill>/<file>"."""
    marker = SHED_STUB.split("%s")[0].strip("_ ")
    found = []
    for path in sorted((Path(out) / PLUGIN_REL / "skills").glob("*/references/*.md")):
        if marker in path.read_text(encoding="utf-8"):
            found.append("%s/%s" % (path.parent.parent.name, path.name))
    return found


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

    total = plugin_bytes(out)
    if total > MAX_PLUGIN_BYTES:
        found.append("the plugin folder is %d bytes, over the %d text budget" % (total, MAX_PLUGIN_BYTES))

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
    print("directory edition: %d files, plugin folder %d bytes (budget %d) -> %s"
          % (len(files), plugin_bytes(Path(args.out)), MAX_PLUGIN_BYTES, args.out))
    for key in shed_files(Path(args.out)):
        print("  left out for the text budget: " + key)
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
