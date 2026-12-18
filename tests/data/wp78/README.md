# The settings fixture

Responses of the GitHub API recorded by `uv run python scripts/check_repo_settings.py --record tests/data/wp78`,
one file per endpoint, the `__` standing for `/`. Every file is a recording: the whole set was last recorded on
2026-12-18 by a Repository admin, after the settings of issue #24 were applied, when the live run read
`conforming (66 fields)`. The fixture is the declared state, so `test_the_conforming_fixture_passes` holds it to
`.github/governance.toml`; a change to the declaration that the fixture does not yet show is hand-edited here
until the setting changes on GitHub and the next `--record` run replaces the edit.
