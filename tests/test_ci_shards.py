"""The CI workflow (specification 5.3): its triggers, and three shards that run every software test
and no paper test (offline: reads the YAML and the modules)."""

import re
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8")
WF = yaml.safe_load(TEXT)
TRIGGERS = WF.get("on", WF.get(True))
JOB = WF["jobs"]["test"]
RUN = next(s["run"] for s in JOB["steps"] if "pytest" in s.get("run", ""))
WINDOWS = WF["jobs"]["windows"]
WINDOWS_RUN = next(s["run"] for s in WINDOWS["steps"] if "pytest" in s.get("run", ""))
DOCS_MODULES = WF["env"]["DOCS_MODULES"].split()
SLOW_PARTS = [WF["env"][f"SLOW_PART_{k}"].split() for k in (1, 2)]
SLOW_GATE = WF["jobs"]["slow"]
SLOW_IF = (
    "${{ always() && !((github.event_name == 'push' || github.base_ref == 'dev') && "
    "github.workflow == 'Tests') }}"
)
PAPER_MODULES = {
    "tests/test_paper.py",
    "tests/test_paper_static_figures.py",
    "tests/test_container.py",
    "tests/test_paper_model.py",
}


CONTROLS = WF["jobs"]["controls"]
# Every pull request into dev, a person's or Dependabot's, runs lint and the fast shard; the
# settings check (controls) is skipped there, since a pull request may carry a declaration ahead
# of the live settings.
CONTROLS_IF = (
    "${{ (github.workflow == 'Tests' || inputs.controls) && "
    "(github.event_name != 'pull_request' || github.base_ref != 'dev') }}"
)
TEST_IF = (
    "${{ !cancelled() && (needs.controls.result == 'success' || "
    "needs.controls.result == 'skipped') }}"
)


def test_workflow_runs_on_dispatch_call_pull_requests_to_main_and_pushes_to_dev():
    assert set(TRIGGERS) == {"push", "pull_request", "workflow_dispatch", "workflow_call"}
    assert TRIGGERS["pull_request"] == {"branches": ["main", "dev"]}
    assert TRIGGERS["push"] == {"branches": ["dev"]}
    assert TRIGGERS["workflow_call"]["inputs"]["windows"]["default"] is False
    assert TRIGGERS["workflow_dispatch"]["inputs"]["windows"]["default"] is True
    # The required checks on a pull request read `test (fast)`, `test (slow)`, `test (docs)`: a
    # matrix entry without a Python version keeps the name `test (<shard>)`.
    assert JOB["name"] == (
        "${{ matrix.python && format('test (fast, python {0})', matrix.python) "
        "|| format('test ({0})', matrix.shard) }}"
    )
    assert JOB["strategy"]["matrix"]["python"] == [""]


def test_the_fast_shard_runs_on_every_supported_python():
    """The shards run on .python-version, the oldest supported Python; the fast shard also runs
    on each newer version the classifiers name, and on no other."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    classified = sorted(
        (
            c.rsplit(" :: ", 1)[1]
            for c in project["classifiers"]
            if re.fullmatch(r"Programming Language :: Python :: 3\.\d+", c)
        ),
        key=lambda v: tuple(map(int, v.split("."))),
    )
    oldest = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    assert classified[0] == oldest
    assert project["requires-python"] == f">={oldest}"
    include = JOB["strategy"]["matrix"]["include"]
    assert all(entry["shard"] == "fast" for entry in include), include
    assert [entry["python"] for entry in include] == classified[1:]
    setup = next(s for s in JOB["steps"] if s.get("uses") == "./.github/actions/astral-sh/setup-uv")
    assert setup["with"]["python-version"] == "${{ matrix.python }}"


def test_three_shards_cover_every_software_test():
    shards = ("fast", "slow-1", "slow-2", "slow-3", "docs")
    assert all(f'"{shard}"' in JOB["strategy"]["matrix"]["shard"] for shard in shards)
    # fast: unmarked; slow: marked, outside the docs modules, in three parts; docs: marked, inside
    # them. Parts 1 and 2 name their modules; part 3 ignores those and the docs modules.
    assert 'fast) uv run pytest $opts -m "not slow and not paper" ;;' in RUN
    assert 'slow-1) uv run pytest $opts -m "slow and not paper" $SLOW_PART_1 ;;' in RUN
    assert 'slow-2) uv run pytest $opts -m "slow and not paper" $SLOW_PART_2 ;;' in RUN
    part3 = RUN.split("slow-3)", 1)[1].split(";;", 1)[0]
    assert "for m in $DOCS_MODULES $SLOW_PART_1 $SLOW_PART_2;" in part3
    assert 'uv run pytest $opts -m "slow and not paper" $ignores' in part3
    assert "--ignore=$m" in RUN
    docs = RUN.split("docs)", 1)[1].split(";;", 1)[0]
    assert 'uv run pytest -q -m "slow and not paper and xdist_group" $DOCS_MODULES' in docs
    assert 'uv run pytest $opts -m "slow and not paper and not xdist_group" $DOCS_MODULES' in docs
    for run in (RUN, WINDOWS_RUN):
        commands = [line for line in run.splitlines() if "uv run pytest" in line]
        assert commands and all("not paper" in c for c in commands), commands
    assert "--deselect" not in RUN and "-k " not in RUN
    assert "--dist loadgroup" in RUN


def test_the_slow_parts_name_distinct_software_modules():
    """Parts 1 and 2 name modules that exist, once each, outside the docs and paper modules; part 3
    takes the rest, so the three parts together are the slow shard."""
    named = [m for part in SLOW_PARTS for m in part]
    assert all(SLOW_PARTS) and len(named) == len(set(named)), SLOW_PARTS
    for m in named:
        assert (ROOT / m).is_file(), m
        assert m not in DOCS_MODULES and m not in PAPER_MODULES, m


def test_the_required_slow_check_is_the_gate_over_the_parts():
    """`test (slow)`, a required check on main (.github/governance.toml), is the job that waits on
    the test matrix and passes only when it passed; it runs wherever the slow parts run, and a
    cancelled run turns it red. Skipped (a push to dev, whose head a release pull request shares),
    it must not carry the required name, since GitHub counts a skipped job as passing: the name
    comes from a one-entry matrix, which a skipped job leaves unexpanded."""
    declared = tomllib.loads((ROOT / ".github" / "governance.toml").read_text(encoding="utf-8"))
    assert "test (slow)" in repr(declared)
    assert SLOW_GATE["name"] == "test (${{ matrix.check }})"
    assert SLOW_GATE["strategy"]["matrix"] == {"check": ["slow"]}
    assert SLOW_GATE["needs"] == "test"
    assert SLOW_GATE["if"] == SLOW_IF
    (step,) = SLOW_GATE["steps"]
    assert step["env"] == {"RESULT": "${{ needs.test.result }}"}
    assert 'test "$RESULT" = success' in step["run"]
    # The parts run exactly where the gate does: the matrix's fast-only case is the gate's negation.
    into_dev = "(github.event_name == 'push' || github.base_ref == 'dev')"
    assert f"{into_dev} && github.workflow == 'Tests'" in JOB["strategy"]["matrix"]["shard"]
    assert f"!({into_dev} && github.workflow == 'Tests')" in SLOW_IF


def test_docs_modules_exist_and_hold_no_paper_module():
    assert DOCS_MODULES == [
        "tests/test_site.py",
        "tests/test_build_generated.py",
        "tests/test_docs.py",
        "tests/test_narrative.py",
        "tests/test_paper_slot.py",
        "tests/test_site_metadata.py",
    ]
    for m in DOCS_MODULES:
        assert (ROOT / m).is_file(), m
        assert m not in PAPER_MODULES, m
        text = (ROOT / m).read_text(encoding="utf-8")
        assert not re.search(r"^pytestmark\s*=.*\bpaper\b", text, re.M), m


def test_no_shard_sets_the_paper_switch():
    assert "HTS_PAPER_TESTS" not in TEXT
    assert "PAPER_BUILD" not in TEXT and "PAPER_EXECUTE" not in TEXT


def test_windows_never_runs_on_a_pull_request():
    assert "github.event_name != 'pull_request'" in WINDOWS["if"]
    assert "inputs.windows" in WINDOWS["if"]
    assert WINDOWS["strategy"]["matrix"]["shard"] == ["fast", "slow"]
    assert "github.event_name != 'push'" in WINDOWS["if"]


def test_a_push_to_dev_and_a_pull_request_into_dev_run_the_fast_shard_alone():
    # A called workflow sees the caller's event, so both cases name this workflow too (the WP67
    # dry run found the release's test job reduced to the fast shard without it).
    into_dev = "(github.event_name == 'push' || github.base_ref == 'dev')"
    on_push = f"""({into_dev} && github.workflow == 'Tests') && '["fast"]'"""
    otherwise = """|| '["fast", "slow-1", "slow-2", "slow-3", "docs"]'"""
    assert JOB["strategy"]["matrix"]["shard"] == f"${{{{ fromJSON({on_push} {otherwise}) }}}}"


def test_a_pull_request_into_dev_runs_the_fast_shard_for_anyone_and_skips_controls():
    # controls is skipped on a pull request into dev; test accepts a skipped controls (the release's
    # call skips it too) and carries no condition on the event or the actor. Windows is already off
    # on every pull request.
    assert CONTROLS["if"] == CONTROLS_IF
    assert JOB["if"] == TEST_IF
    assert "github.actor" not in TEXT
    # The controls job declares the reads its endpoints need.
    assert CONTROLS["permissions"] == {"contents": "read", "actions": "read", "pages": "read"}


def test_every_shard_keeps_the_provisioning():
    text = yaml.safe_dump(JOB)
    for needle in (
        "experiments.toolkit fetch",
        "~/.opensysml",
        "REQUIRE_OPENSYSML",
        "actions/cache",
    ):
        assert needle in text, needle
    assert "uv sync --locked" in text


def test_docs_and_site_cache_only_the_pinned_archives_before_building():
    site = yaml.safe_load((ROOT / ".github/workflows/site.yml").read_text(encoding="utf-8"))
    expected = set()
    manifests = ["examples/amniote/manifest.toml", "examples/perovskite/manifest.toml"]
    for path in manifests:
        manifest = tomllib.loads((ROOT / path).read_text(encoding="utf-8"))
        expected.add((Path(path).parent / "data" / manifest["file"]).as_posix())
    for job, command in [
        (JOB, "uv run pytest"),
        (site["jobs"]["compose"], "scripts/assemble_site.py"),
    ]:
        steps = job["steps"]
        cache = next(s for s in steps if s.get("name") == "Cache documentation source archives")
        assert cache["uses"] == "./.github/actions/actions/cache"
        assert cache.get("if") == ("matrix.shard == 'docs'" if job is JOB else None)
        assert set(cache["with"]["path"].split()) == expected
        assert cache["with"]["key"] == (
            "docs-archives-v1-${{ hashFiles('examples/amniote/manifest.toml', "
            "'examples/perovskite/manifest.toml') }}"
        )
        assert steps.index(cache) < next(
            i for i, s in enumerate(steps) if command in s.get("run", "")
        )
