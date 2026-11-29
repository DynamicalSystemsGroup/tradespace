# The settings fixture

Responses of the GitHub API recorded on 2026-11-17 by `uv run python scripts/check_repo_settings.py --record
tests/data/wp78` (WP78; `collaborators__jshorish__permission.json` added by WP79; `collaborators__tylerdmace__permission.json`
recorded on 2026-11-29, WP82 Amendment 8), one file per endpoint, the
`__` standing for `/`. The fixture is the declared state, so `test_the_conforming_fixture_passes` holds it to
`.github/governance.toml`.

Three files are not recordings but the declared state written by hand (WP82, 2026-11-17), since a setting changes
on GitHub only after the declaration's pull request is merged: `rulesets__27470804.json` (`main-review`, bypass
actors empty), `actions__permissions__workflow.json` (read, no approving reviews), `rulesets__27471737.json`
(`main-checks`, `controls` among the required checks); and `rulesets__1.json` with its entry in `rulesets.json` is
the `governance-files` push ruleset in the API's shape with a placeholder id. A `--record` run after the settings
are changed replaces all of them with recordings.

`repository.json` (the repository itself, `GET repos/{owner}/{repo}`, for the `[general]` table) was recorded on
2026-11-17 (WP82 Amendment 3) and its one compared field, `delete_branch_on_merge`, edited from the live `false` to
the declared `true`; the same `--record` run replaces it.
