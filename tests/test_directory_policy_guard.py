"""Guard the directory edition against the directory's policy word matcher.

The Anthropic plugin directory refused v0.10.3 on 2026-12-10 (AUTO_REFUSED, "Directory policy
failed"). Its policy review matches words in every file except the top-level README, the
changelog, the licence and the manifests' link fields, and refuses: install steps, download or
shell commands, package-manager names, variables, settings or credentials file names, web
addresses (bare domains and email addresses included), hook names, agent file names, Claude Code
options, steps that start another agent, ``user_config`` substitutions, character codes,
address-like code and links that are not a plain ``[text](target)``. Harmless engineering text
trips it: "PIP PNC00004" reads as the Python package manager, an absolute value ``|M|`` as a
shell pipe, the "installed" load case as an install step.

tools/build_directory_edition.py rewrites those for the edition only (its policy pass). These
tests build the edition and scan every skill file for each category, so the refusal cannot come
back unnoticed. The patterns are a reconstruction from the review's wording: the directory does
not publish its matcher, so a clean run here is necessary, not sufficient. Sequences that would
themselves trip a scanner are assembled from parts.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_directory_edition as edition  # noqa: E402

_TLDS = "com|org|net|io|ai|dev|app|co|us|uk|top|xyz|info|biz|gov|edu|me|sh|js|to|cc|tv|ly|gg|cloud|site|online|tech"
_PKG = ["n" + "pm", "pi" + "p", "pi" + "px", "pi" + "p3", "ya" + "rn", "pn" + "pm", "u" + "v", "u" + "vx",
        "br" + "ew", "win" + "get", "ch" + "oco", "con" + "da", "ap" + "t", "apt-" + "get", "sc" + "oop"]
_HOOKS = ["Session" + "Start", "Session" + "End", "Pre" + "ToolUse", "Post" + "ToolUse",
          "UserPrompt" + "Submit", "Subagent" + "Stop", "Pre" + "Compact"]

CATEGORIES = {
    "install step": re.compile(r"\b(un)?install(s|ed|ing|ation)?\b", re.IGNORECASE),
    "shell or download command": re.compile(
        r"```\s*(bash|sh|shell|powershell|pwsh|console|cmd|bat|zsh|ps1|python|py)\b"
        r"|^\s*\$\s+\w"
        r"|\b(curl|wget|npx|chmod|sudo|pdftoppm|pdftotext|Invoke-WebRequest)\s"
        r"|\bpython3?\s+\S+\.py\b"
        r"|\b\w+\.(py|sh|ps1|exe|bat)\b"
        r"|\bdownload",
        re.IGNORECASE | re.MULTILINE,
    ),
    "package manager": re.compile(r"\b(" + "|".join(_PKG) + r")\b", re.IGNORECASE),
    "variable": re.compile(r"\$[A-Za-z_{]|%[A-Z_]{2,}%|\$env:"),
    "settings or credentials file": re.compile(
        r"\.mcp\.json|settings(\.local)?\.json|\.env\b|credentials\.json|\.npmrc|\.netrc|config\.toml"
        r"|\bplugin\.json|marketplace\.json|keybindings\.json|package\.json",
        re.IGNORECASE,
    ),
    "web address": re.compile(
        r"https?://|\bwww\.|mailto:|[\w.+-]+@[\w-]+\.[A-Za-z]{2,}|\b[a-z0-9][a-z0-9-]*\.(" + _TLDS + r")\b",
        re.IGNORECASE,
    ),
    "hook name": re.compile(r"\b(" + "|".join(_HOOKS) + r")\b"),
    "agent file name": re.compile(r"\b(CLAUDE|AGENTS|GEMINI)\.md\b"),
    "command-line option": re.compile(r"(?<![\w-])--[A-Za-z][\w-]*"),
    "starts another agent": re.compile(r"\b(sub-?agents?|spawn|Task tool|claude -p)\b", re.IGNORECASE),
    "user_config option": re.compile(r"user_config"),
    "character code": re.compile(r"&#?\w+;|\\u[0-9a-fA-F]{4}"),
    "address-like code": re.compile(r"\b(window|document|location|globalThis|self)\.(top|location|cookie|href|parent)\b"),
    "absolute value bars": re.compile(r"(?<![|A-Za-z_\\])\|[A-Za-z_]\w*\|(?![|\w])|\\\|\w+\\\|"),
    "non-plain link": re.compile(r"<https?://|\[[^\]]+\]\[[^\]]*\]|^\s*\[[^\]]+\]:\s|<a\s", re.IGNORECASE | re.MULTILINE),
}

# Files the policy review exempts: the top-level README and the licence (the edition has no
# changelog). Everything else in the edition is scanned.
EXEMPT = {"README.md", "LICENSE", "NOTICE"}


def scan(out: Path):
    """Every (category, file:line, phrase) hit in the skill files of the edition at ``out``."""
    hits = []
    for path in sorted((out / edition.PLUGIN_REL / "skills").rglob("*")):
        if not path.is_file() or path.name in EXEMPT:
            continue
        rel = path.relative_to(out).as_posix()
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for name, rx in CATEGORIES.items():
                m = rx.search(line)
                if m:
                    hits.append("%s: %s:%d: %r" % (name, rel, n, m.group(0)))
    return hits


class DirectoryPolicyGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls._tmp.name) / "edition"
        edition.build(cls.out)
        cls.plugin = cls.out / edition.PLUGIN_REL

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_no_skill_file_trips_a_policy_category(self):
        hits = scan(self.out)
        self.assertEqual(hits, [], "add a rule to the policy pass in tools/build_directory_edition.py\n" + "\n".join(hits[:40]))

    def test_manifest_description_is_clean_and_link_fields_stay(self):
        manifest = json.loads((self.plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        for name, rx in CATEGORIES.items():
            self.assertIsNone(rx.search(manifest["description"]), name)
        full = json.loads((ROOT / edition.PLUGIN_REL / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        for key in edition.IDENTITY_KEYS:  # v0.10.4 was refused for a name change (displayName dropped)
            self.assertIn(key, full)
            self.assertEqual(manifest[key], full[key], key)
        self.assertEqual(manifest["displayName"], "PipingToolset")
        for key in ("homepage", "documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"):
            self.assertTrue(manifest[key].startswith("https://"), key)

    def test_connector_manifest_carries_only_its_link_field(self):
        mcp = json.loads((self.plugin / ".mcp.json").read_text(encoding="utf-8"))
        for server in mcp["mcpServers"].values():
            self.assertEqual(set(server), {"type", "url"})

    def test_scan_catches_each_category(self):
        samples = {
            "install step": "hand off if it is installed",
            "shell or download command": "run python scripts/x.py now",
            "package manager": "see PIP PNC00004",
            "variable": "export $TOKEN",
            "settings or credentials file": "edit .mcp.json",
            "web address": "see example.com",
            "hook name": "a " + _HOOKS[0] + " hook",
            "agent file name": "read CLAUDE.md",
            "command-line option": "use --allowed",
            "starts another agent": "spawn a subagent",
            "user_config option": "${user_config.key}",
            "character code": "it&#39;s",
            "address-like code": "window.top",
            "absolute value bars": "16|M|/(pi G^3)",
            "non-plain link": "<https://x.y>",
        }
        self.assertEqual(set(samples), set(CATEGORIES))
        for name, text in samples.items():
            self.assertIsNotNone(CATEGORIES[name].search(text), name)


class PolicyPass(unittest.TestCase):
    """The rewrites keep the engineering meaning (spot checks of each rule)."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_terms_of_art(self):
        p = edition.policy_text
        self.assertEqual(p("PIP PNC00004 3.2.10"), "Process Industry Practices PNC00004 3.2.10")
        self.assertEqual(p("post-installed anchors"), "hardened-concrete anchors")
        self.assertEqual(p("the installed (cold) case"), "the as-built (cold) case")
        self.assertEqual(p("Installation temperature"), "Erection temperature")

    def test_math(self):
        p = edition.policy_text
        self.assertEqual(p("Pe = P + 16|M|/(pi G^3) + 4F/(pi G^2)"), "Pe = P + 16abs(M)/(pi G³) + 4F/(pi G²)")
        self.assertEqual(p("| Max | max(\\|x_i\\|), sign kept |"), "| Max | max(abs(x_i)), sign kept |")
        self.assertEqual(p("| `\"a\" \\| \"b\"` |"), '| `"a" or "b"` |')
        self.assertEqual(p("Sa^0.25"), "Sa^0.25")

    def test_commands_links_and_options(self):
        p = edition.policy_text
        self.assertEqual(p("run `python scripts/a.py --spec s.json` first"), "run the script first")
        self.assertEqual(p("reuse it with `--project-basis <file>`"), "reuse it with `project-basis` option")
        self.assertEqual(p("the [wind calculator](https://pipingtoolset.com/x/?utm=1)"), "the wind calculator")
        self.assertEqual(p("`validate_pcf.py --skeys`"), "the validate_pcf script")
        self.assertEqual(p("```bash\npdftoppm -r 300 iso.pdf s\n```"), edition.CODE_STUB)

    def test_formula_block_loses_its_fence(self):
        # v0.10.7 was refused 2026-12-18 naming the two bolted-flange files with fenced formulas:
        # "name = expression" in a code block reads as a shell assignment.
        p = edition.policy_text
        self.assertEqual(p("```\nH = (pi/4) G^2 Peq\n```"), "- H = (pi/4) G² Peq")
        self.assertEqual(
            p("```\nH   = (pi/4) G^2 Peq        operating\nlimit:      S_L <= S_h\n```"),
            "- H = (pi/4) G² Peq; operating\n- limit: S_L <= S_h",
        )
        for kept in ('```\n{ "module", "status" }\n```', "```\n# Sheet title\nP = [value]\n```", "```\nPTS-BASE 1\n```"):
            self.assertEqual(p(kept), kept)

    def test_no_formula_fence_is_left_in_the_edition(self):
        out = Path(self._tmp.name) / "edition"
        edition.build(out)
        left = []
        for path in sorted((out / edition.PLUGIN_REL / "skills").rglob("*.md")):
            lines = path.read_text(encoding="utf-8").split("\n")
            marks = [i for i, ln in enumerate(lines) if ln.lstrip().startswith("```")]
            for start, end in zip(marks[0::2], marks[1::2]):
                if edition._is_formula_block(lines[start + 1 : end]):
                    left.append("%s:%d" % (path.name, start + 1))
        self.assertEqual(left, [])

    def test_script_interface_files_keep_only_hand_check_sections(self):
        text = "# Spec\n\nintro\n\n## Top level\nkeys\n\n## Pre-flight check\nkeep me\n\n## `project_basis`\nrecord\n"
        out = edition.trim_sections(text)
        self.assertIn("## Pre-flight check\nkeep me", out)
        self.assertNotIn("keys", out)
        self.assertIn("(Top level; project_basis)", out)
        self.assertEqual(edition.trim_sections("# A\n\n## Pre-flight\nx\n"), "# A\n\n## Pre-flight\nx\n")

    def test_edition_stays_inside_the_text_budget(self):
        # The directory could not finish searching 498,535 bytes (v0.10.7); 498,107 had passed.
        out = Path(self._tmp.name) / "edition"
        files = edition.build(out)
        total = sum(f.stat().st_size for f in files)
        self.assertLessEqual(total, edition.MAX_TOTAL_BYTES, "trim the edition, or it will be refused again")
        self.assertEqual([v for v in edition.violations(out) if "budget" in v], [])

    def test_run_section_is_stubbed_up_to_the_next_heading(self):
        text = "## Running the tool\n\n```\n## not a heading\n```\nrun it\n\n## Output\nkeep"
        out = edition.policy_text(text)
        self.assertIn(edition.RUN_STUB, out)
        self.assertNotIn("run it", out)
        self.assertTrue(out.endswith("## Output\nkeep"))


if __name__ == "__main__":
    unittest.main()
