# CLAUDE.md

Public repo for the Piping Toolset plugin (`piping-toolset`): six engineering skills, each a `SKILL.md` plus standard-library Python scripts, installable in Claude Code, Cowork and Agent Plugins hosts (Codex). Optional remote data connector declared in `plugins/piping-toolset/.mcp.json` and `server.json`. Releases and history: `CHANGELOG.md`; plan: `ROADMAP.md`; user docs: `README.md`. Everything here is public, so write nothing private into it.

## Layout
- `plugins/piping-toolset/skills/<skill>/{SKILL.md,references/,scripts/}`: the six skills (bolted-flange, load-case-builder, nozzle-load, pipe-stress-check, pipe-support, stress-import). `tests/test_manifests.py` and `tests/test_skill_references.py` require exactly six skill folders with a `SKILL.md`; an untracked leftover folder makes them fail locally.
- Manifests that must agree: `.claude-plugin/marketplace.json`, `plugins/piping-toolset/.claude-plugin/plugin.json`, `plugins/piping-toolset/plugin.json` (Agent Plugins), `.agents/plugins/marketplace.json`. `tests/test_manifests.py` checks name, version and description agree and holds the OpenAI listing limits.
- `tools/`: repo tooling, not shipped. `tests/`: unittest suite; `tests/golden`, `tests/fixtures/calc-core` are locked outputs; `tests/e2e` is a manual/headless prompt runner, not run in CI.

## Commands (PowerShell, from the repo root)
```powershell
python -m unittest discover -s tests -v          # CI test job, Python 3.9 and 3.12 (CI also json-loads the four manifests; test_manifests.py covers it)
python tools\package_plugin.py --out dist --check # CI package job: builds .plugin, .zip, skills zip, verification bundle, SHA256SUMS.txt; runs checks
python -m pip install skills-ref==0.1.1           # CI validates every skill folder with it (needs Python 3.11+)
foreach ($d in Get-ChildItem plugins\piping-toolset\skills -Directory) { python -m skills_ref.cli validate $d.FullName }
python tools\sync_shared_blocks.py                # copy tools\shared\* into all six skills; add --check to detect drift
```
- Supported Python: skill scripts must run on 3.9+ with stdlib only (CI matrix 3.9 and 3.12; every `SKILL.md` frontmatter says so, enforced by `tests/test_manifests.py`). Tooling in `tools/` is also 3.9+ stdlib.
- Shared code (`project_basis`, `result_status`, project-basis docs/example) is edited ONLY in `tools/shared/`, then run `sync_shared_blocks.py`; skills are standalone, so copies are byte-identical (`tests/test_project_basis_shared.py`, `tests/test_result_status_shared.py` fail on drift).
- `tools\sync_fixtures.py --src <pipecalcpro checkout>` and `tools\goldens\regen.py --src <checkout>` refresh parity fixtures/goldens from the private calculation-engine repo (the latter also needs Node `npx`). They need that private checkout; add `--check` to detect drift.

## Release (no hand tagging)
A release PR bumps the version in the three manifests that carry it (`.claude-plugin/marketplace.json`, both `plugin.json` files; `.agents/plugins/marketplace.json` has no version field) and in `tests/e2e/HOSTS-CHECKLIST.md`, and adds a `## [x.y.z] — date` entry to `CHANGELOG.md`. Merging to `main` runs the `release` job in `.github/workflows/ci.yml`: it reads the version from `plugins/piping-toolset/.claude-plugin/plugin.json`, creates tag `v<version>` if absent, publishes the GitHub Release with that CHANGELOG section, and attaches the three packages, `piping-toolset-verification.zip` (the plugin, `tests/`, `tools/` and a per-file SHA-256 manifest) and `SHA256SUMS.txt`. A merge with an unchanged version releases nothing. `tests/test_manifests.py` requires the checklist to name the shipped version. Fixes that could make a result less conservative are labelled UNCONSERVATIVE-FIX in CHANGELOG (see its header).

## Rules
- The `directory` branch is generated: the release job rebuilds it from `main` with `tools/build_directory_edition.py` (scripts-free edition) on every push to `main`. Never edit it by hand; `main` is never changed by it. While `.github/directory-freeze` exists the job does neither (it only checks the branch still sits at the commit on that file's first line); delete the file in a PR to lift the freeze, on the owner's word only. The edition is held to a text budget (`MAX_PLUGIN_BYTES` in the generator; the directory refuses a plugin it cannot finish searching and publishes no limit): references give way in `SHED_ORDER` until the plugin folder fits, and `tools/directory_edition/` holds hand-written edition text for files in `OVERRIDES`, each pinned by `tests/test_directory_policy_guard.py` to the hash of the full file it was written from. To check the generator locally: `python tools\build_directory_edition.py --out <empty temp dir> --check` (`tests/test_directory_edition.py` does this).
- No network in shipped scripts: `tests/test_no_network.py` fails on any networking import or dynamic import in `plugins/piping-toolset/skills/**/*.py`, and even on the library names in comments. Code-table values reach scripts only as user-supplied inputs or a `code_values` block, never fetched by the script.
- `tests/content_guard.py` (run by `tests/test_content_guard.py`) bans hashed personal, employer and internal-source terms, Windows absolute paths and hand-offs to non-shipped skills anywhere under `plugins/`. `tests/test_directory_scanner_guard.py` bans the directory scanner's flagged status-word phrasings. Run the full suite after editing any skill text.
- Embedded code-table values: the README/ROADMAP promise none are embedded; no test scans for embedded table values (`content_guard.py` covers only the items above). `tests/test_review_fixes.py` requires the code-table contract section in every `SKILL.md`. Keep values out by review.
- Windows paths and LF: `.gitattributes` forces LF for text; `*.pcf` is `-text`, so never normalise PCF line endings.
