"""Shared pytest configuration.

Verification in tiers (notes/verification-strategy.md):

* ``slow`` marks a test that takes over about five seconds (``pytest --durations=60`` lists them).
  ``uv run pytest -m "not slow"`` is the fast suite (tier 1); ``uv run pytest`` is the full suite.
* Tests that build the site or write shared files run in the one ``xdist_group("site")``, which CI
  runs in one process to share the assembled site. A test requesting one of the
  fixtures in ``SITE_FIXTURES`` is slow and in that group without a decorator.
* ``paper`` marks a test of the paper (they run in ``.github/workflows/paper.yml`` on the ``paper``
  branch, never in the software's gate). Paper tests are deselected unless
  ``HTS_PAPER_TESTS=1``; the paper's author runs ``HTS_PAPER_TESTS=1 uv run pytest -m paper``.
"""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("MPLBACKEND", "Agg")

# Under pytest-xdist each worker is one process per core, so a numerical library that also starts
# a thread per core oversubscribes the machine (on a 4-core runner, the case-study fits ran about a
# third slower). One thread per worker: the variables reach the libraries loaded after this point
# and the subprocesses a test starts; threadpoolctl (a scikit-learn dependency) limits any loaded.
if os.environ.get("PYTEST_XDIST_WORKER"):
    for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(_var, "1")
    from threadpoolctl import threadpool_limits

    threadpool_limits(1)

PAPER_SWITCH = "HTS_PAPER_TESTS"
pytest_plugins = ("pytester",)  # tests/test_paper_model.py runs the deselection in a planted tree

SITE_FIXTURES = frozenset({"assembled", "generated_dir"})
SITE_MODULES = frozenset({"test_build_generated.py"})
# Fixtures whose set-up costs a minute: every test that requests one is slow.
SLOW_FIXTURES = frozenset({"_ctx_all", "case_sentences"})
# sklearn-compat checks (parametrized, no decorator) that take over about five seconds, and the
# plot_ternary doctest, are marked slow here by node id.
SLOW_SKLEARN_CHECKS = (
    "check_transformer_data_not_an_array",
    "check_estimators_dtypes",
    "check_pipeline_consistency",
    "check_dtype_object",
    "check_transformer_general",
    "check_fit_idempotent",
    "check_transformer_preserve_dtypes",
)


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "slow: takes over about five seconds; excluded from the fast suite"
    )
    config.addinivalue_line(
        "markers", "xdist_group(name): run the tests of one name on one worker (--dist loadgroup)"
    )
    config.addinivalue_line(
        "markers", f"paper: a test of the paper; deselected unless {PAPER_SWITCH}=1"
    )


def pytest_collection_modifyitems(config, items):
    if os.environ.get(PAPER_SWITCH) != "1":
        paper = [item for item in items if item.get_closest_marker("paper") is not None]
        if paper:
            # Reported by pytest as "N deselected"; the paper's workflow sets the switch.
            config.hook.pytest_deselected(items=paper)
            items[:] = [item for item in items if item.get_closest_marker("paper") is None]
    for item in items:
        if "plotting.plot_ternary" in item.nodeid or (
            "test_sklearn_compatible_estimator[" in item.nodeid
            and any(c in item.nodeid for c in SLOW_SKLEARN_CHECKS)
        ):
            item.add_marker(pytest.mark.slow)
        if SLOW_FIXTURES & set(getattr(item, "fixturenames", ())):
            item.add_marker(pytest.mark.slow)
        in_site = bool(SITE_FIXTURES & set(getattr(item, "fixturenames", ()))) or (
            item.path.name in SITE_MODULES
        )
        if in_site:
            item.add_marker(pytest.mark.slow)
            if item.get_closest_marker("xdist_group") is None:
                item.add_marker(pytest.mark.xdist_group("site"))


@pytest.fixture(scope="session")
def shared_result(tmp_path_factory, worker_id):
    """``shared_result(key, compute)``: ``compute()`` once per run, not once per worker.

    A module fixture is built afresh in every pytest-xdist worker that runs one of its tests, so a
    fit taking a minute ran on each of four workers. Here the first worker to ask computes it and
    pickles it under the run's shared temporary directory; the others wait and unpickle it, so
    each still gets its own copy, as when it computed one. Without workers, or if the first
    worker's computation fails, it is computed in place. One key names one computation.
    """
    if worker_id == "master":
        return lambda key, compute: compute()
    import pickle
    import time

    root = tmp_path_factory.getbasetemp().parent / "shared-results"
    root.mkdir(exist_ok=True)

    def get(key, compute):
        done, failed, lock = (root / f"{key}{ext}" for ext in (".pkl", ".failed", ".lock"))
        try:
            lock.mkdir()  # atomic on every platform: this worker computes
        except FileExistsError:
            # A worker that dies mid-computation writes neither file: after half an hour, compute.
            deadline = time.monotonic() + 1800
            while not (done.exists() or failed.exists()) and time.monotonic() < deadline:
                time.sleep(0.5)
            if done.exists():
                return pickle.loads(done.read_bytes())
            return compute()
        try:
            value = compute()
        except BaseException:
            failed.touch()
            raise
        part = root / f"{key}.{worker_id}.part"
        try:
            part.write_bytes(pickle.dumps(value, protocol=pickle.HIGHEST_PROTOCOL))
            part.replace(done)  # the waiters see the whole file or none of it
        except Exception:
            failed.touch()  # the waiters compute their own
        return value

    return get


@pytest.fixture(scope="session")
def generated_dir(tmp_path_factory) -> Path:
    """The paper's generated pages (derivations, verification), built here for the test that
    asserts them: a test never relies on a file another command left in ``build/``."""
    return tmp_path_factory.mktemp("generated")


@pytest.fixture(scope="session")
def assembled(tmp_path_factory, generated_dir) -> Path:
    """Build once for layout and metadata checks on the same site worker."""
    root = Path(__file__).resolve().parents[1]
    if not all(
        importlib.util.find_spec(m) is not None
        for m in ("mkdocs", "material", "mkdocstrings", "mkdocs_bibtex")
    ):
        pytest.skip("the docs dependency group is not installed (mkdocs not importable)")
    out = tmp_path_factory.mktemp("site")
    result = subprocess.run(
        [
            sys.executable,
            str(root / "scripts" / "assemble_site.py"),
            "--out",
            str(out),
            "--generated-dir",
            str(generated_dir),
            "--slot",
            "abstract",
        ],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-3000:]
    return out
