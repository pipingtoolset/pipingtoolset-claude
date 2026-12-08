"""The directory-branch freeze: while .github/directory-freeze exists, the release job must
not rebuild or push the generated `directory` branch."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FREEZE = ROOT / ".github" / "directory-freeze"
CI = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

STEP_MARK = "\n      - name: "
FROZEN_IF = "hashFiles('.github/directory-freeze') != ''"
OPEN_IF = "hashFiles('.github/directory-freeze') == ''"


def step(name_fragment):
    """The text of the one workflow step whose name contains name_fragment."""
    hits = [p for p in CI.split(STEP_MARK) if name_fragment in p.split("\n", 1)[0]]
    if len(hits) != 1:
        raise AssertionError("expected one step named like %r, found %d" % (name_fragment, len(hits)))
    return hits[0]


class DirectoryFreezeTest(unittest.TestCase):
    def test_publish_step_is_skipped_while_the_freeze_file_exists(self):
        publish = step("Publish the directory edition")
        self.assertIn(OPEN_IF, publish.split("\n")[1])

    def test_git_push_to_directory_happens_only_in_the_guarded_step(self):
        self.assertEqual(CI.count("git push origin directory"), 1)
        self.assertIn("git push origin directory", step("Publish the directory edition"))

    def test_frozen_step_checks_the_branch_and_never_pushes(self):
        frozen = step("Directory edition is frozen")
        self.assertIn(FROZEN_IF, frozen.split("\n")[1])
        self.assertIn("git ls-remote origin refs/heads/directory", frozen)
        self.assertNotIn("git push", frozen)

    def test_freeze_file_names_a_full_commit_when_present(self):
        if not FREEZE.exists():
            self.skipTest("freeze lifted")
        first = FREEZE.read_text(encoding="utf-8").splitlines()[0].strip()
        self.assertRegex(first, r"^[0-9a-f]{40}$")


if __name__ == "__main__":
    unittest.main()
