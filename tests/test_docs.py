"""Docs checks over the docsite (user pages): citations, tag ranges, API coverage, statuses and
tolerances in the termination page, the policy paragraph not restated, the register's phrases and
runnable code blocks (offline). The preserved sources of the moved pages are checked in
``tests/test_paper_sources.py``."""

import re
from pathlib import Path

import pytest

import tradespace
from derivation.axioms import AXIOMS

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SOURCES = DOCS / "superpowers" / "notes" / "paper-sources"
GLOSSARY_YAML = ROOT / "glossary.yaml"


def docsite_pages():
    """Hand-written docsite pages, recursive: not the generated glossary, not the notes."""
    return sorted(
        p
        for p in DOCS.rglob("*.md")
        if p.relative_to(DOCS).parts[0] not in ("generated", "superpowers")
    )


PAGES = [p.relative_to(DOCS).as_posix() for p in docsite_pages()]

BIB_KEYS = set(
    re.findall(r"^@\w+\{([^,\s]+),", (DOCS / "references.bib").read_text(encoding="utf-8"), re.M)
)
CITE_RE = re.compile(r"\[(@[^\]]+)\]")
LEMMA_RE = re.compile(r"\bL(\d+)\b")
LEDGER_RE = re.compile(r"\b([AIRF]\d+)\b")


def _text(page):
    return (DOCS / page).read_text(encoding="utf-8")


def _guide_text():
    """api-reference.md and the user-guide pages together."""
    return "\n".join(
        _text(p) for p in PAGES if p == "api-reference.md" or p.startswith("user-guide/")
    )


def _keys(text):
    keys = []
    for group in CITE_RE.findall(text):
        keys += [k.strip().lstrip("@") for k in group.split(";")]
    return keys


@pytest.mark.parametrize("page", PAGES)
def test_citation_keys_resolve(page):
    keys = _keys(_text(page))
    assert BIB_KEYS
    assert [k for k in keys if k not in BIB_KEYS] == []


@pytest.mark.parametrize("page", PAGES)
def test_lemma_tags_and_ledger_ids_in_range(page):
    """A docsite page that names a lemma or a ledger id names one that exists."""
    text = _text(page)
    assert all(1 <= int(n) <= 14 for n in LEMMA_RE.findall(text))
    assert [i for i in LEDGER_RE.findall(text) if i not in AXIOMS] == []


def test_every_exported_name_appears_in_api():
    text = _guide_text()
    missing = [n for n in tradespace.__all__ if n not in text]
    assert missing == []


def test_submodule_functions_appear_in_api():
    text = _guide_text()
    names = [
        "knn_gap_scores",
        "find_holes",
        "frontier_targets",
        "orient_by_pca",
        "TradeOffReport",
        "plot_association",
        "plot_log_plane",
        "plot_frontier_surface_3d",
        "plot_frontier_coordinates",
        "plot_v_by_variable",
    ]
    assert [n for n in names if n not in text] == []


# ---- the policy paragraph is not restated on the docsite; statuses and tolerances are documented
def test_policy_paragraph_not_restated_on_the_docsite():
    for page in PAGES:
        text = _text(page)
        assert "all models are wrong" not in text.lower(), f"{page} restates the policy"
        assert len(re.findall(r"Map and territory", text)) <= 1, page


def test_statuses_and_tolerances_documented():
    termination = _text("user-guide/termination.md")
    guide = _guide_text()
    statuses = (
        "certified",
        "stationary_without_margin",
        "uncertified",
        "guard_stop",
        "iteration_cap",
        "not_applicable",
    )
    for st in statuses:
        assert f"`{st}`" in termination, st
        assert st in guide, st
    for const in ("EPS_KKT", "EPS_FEAS", "GUARD_TOL", "POLISH_STEPS"):
        assert const in termination, const
    for field in ("termination_", "conditioning_"):
        assert field in termination and field in guide, field


# ------------------------------------------------------------------ the register's phrases
NOTATION = ROOT / "docs/superpowers/notes/notation.md"


def _register_list(label):
    """Phrases from the bullet list under a heading or bold lead containing ``label``, or None."""
    lines = NOTATION.read_text(encoding="utf-8").splitlines()
    start = next(
        (
            i
            for i, ln in enumerate(lines)
            if label in ln and (ln.startswith("#") or ln.startswith("**"))
        ),
        None,
    )
    if start is None:
        return None
    phrases = []
    for ln in lines[start + 1 :]:
        if ln.startswith("#") or ln.startswith("**"):
            break
        if ln.lstrip().startswith(("- ", "* ")):
            quoted = re.findall(r"`([^`]+)`|\"([^\"]+)\"", ln)
            found = [a or b for a, b in quoted]
            phrases += (
                found if found else [re.split(r"\s+[-\u2014:]\s+", ln.lstrip()[2:])[0].strip()]
            )
    return phrases


def _prose(pages=None):
    pages = pages or PAGES
    return "\n".join(re.sub(r"<!--.*?-->", "", _text(p)) for p in pages)


def test_register_phrases_present():
    phrases = _register_list("Register phrases")
    if phrases is None:
        pytest.skip("notation.md has no 'Register phrases' subsection yet")
    assert phrases, "the 'Register phrases' subsection lists nothing"
    text = _prose().lower()
    assert [p for p in phrases if p.lower() not in text] == []


def test_forbidden_phrases_absent():
    phrases = _register_list("Forbidden phrases")
    if phrases is None:
        pytest.skip("notation.md has no 'Forbidden phrases' subsection yet")
    assert phrases, "the 'Forbidden phrases' subsection lists nothing"
    text = _prose().lower()
    preserved = "\n".join(
        f.read_text(encoding="utf-8") for f in sorted(SOURCES.glob("*.md"))
    ).lower()
    source = GLOSSARY_YAML.read_text(encoding="utf-8").lower()
    assert [p for p in phrases if p.lower() in text] == []
    assert [p for p in phrases if p.lower() in preserved] == [], "paper-sources"
    assert [p for p in phrases if p.lower() in source] == [], "glossary.yaml"


# ------------------------------------------------------------------ runnable code blocks (R-18)
RUNNABLE_RE = re.compile(r"^```python \{\.runnable(?: \.no-figure)?\}\n(.*?)^```", re.M | re.S)


def _runnable_blocks(page):
    return RUNNABLE_RE.findall(_text(page))


RUNNABLE_PAGES = [p for p in PAGES if _runnable_blocks(p)]


def test_runnable_blocks_exist_where_the_guide_promises_them():
    assert "getting-started.md" in RUNNABLE_PAGES
    assert sum(len(_runnable_blocks(p)) for p in RUNNABLE_PAGES) >= 5


def _page_output(page):
    """Run a page once and keep only each block's position and stdout for numeric checks."""
    import contextlib
    import io

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    namespace = {"__name__": "__docs_block__"}
    output = []
    try:
        for i, block in enumerate(RUNNABLE_RE.finditer(_text(page)), 1):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                exec(compile(block[1], f"{page}[block {i}]", "exec"), namespace)
            output.append((block.start(), out.getvalue()))
    finally:
        plt.close("all")
    return tuple(output)


@pytest.mark.slow
# The numeric check below executes the entire examples page, including its figures.
@pytest.mark.parametrize("page", [p for p in RUNNABLE_PAGES if p != "examples.md"])
def test_runnable_blocks_execute(page):
    """Each page's blocks run in order in one namespace."""
    _page_output(page)


@pytest.mark.slow
def test_examples_page_choosing_k_numbers_are_the_blocks_output():
    """The Examples page's choosing-K sentences quote what its blocks print on the regenerated
    record (thirteen metrics, 3,000 designs per regime): each pinned fragment is in the prose and
    in the output, to the digits the page gives (no more than the reading of a break needs)."""
    page = "examples.md"
    section = re.search(r"## Choosing K on the case\n(.*?)\n## ", _text(page), re.S)
    assert section is not None
    printed = "".join(
        text for pos, text in _page_output(page) if section.start(1) <= pos < section.end(1)
    )
    prose = " ".join(section[1].split())
    pinned = [
        # (the fragment of the prose, the fragments of the output it quotes)
        ("The primary regime drops by 0.078, then 0.023, 0.012 and 0.005",
         ["drops [0.078 0.023 0.012 0.005]"]),
        ("a break at K = 2, where the thinnest term holds 0.28 (0.21 at K = 3)",
         ["K=2 slack=0.043 thinnest=0.28", "K=3 slack=0.020 thinnest=0.21"]),
        ("The baseline regime drops by 0.055, 0.031, 0.012 and 0.010, bending with no break",
         ["drops [0.055 0.031 0.012 0.01 ]"]),
        ("0.35 at K = 2 and 0.13 at K = 3",
         ["K=2 slack=0.060 thinnest=0.35", "K=3 slack=0.030 thinnest=0.13"]),
        ("0.18 to 0.20 at K = 2, 0.15 to 0.29 at K = 3 and 0.14 to 0.95 at K = 4",
         ["2 [0.2  0.2  0.18]", "3 [0.15 0.29 0.16]", "4 [0.14 0.95 0.79]"]),
    ]  # fmt: skip
    for sentence, fragments in pinned:
        assert sentence in prose, sentence
        for fragment in fragments:
            assert fragment in printed, (sentence, fragment)


@pytest.mark.slow
def test_examples_page_case_numbers_are_the_computed_record():
    """The Examples page's cubesat sentences quote what the case code computes on the data of
    record (thirteen metrics, 3,000 designs, the case's K = 2): each number is recomputed here and
    must round to the digits the page gives; the claims about the sets are checked as sets."""
    import sys

    sys.path.insert(0, str(DOCS.parent / "examples" / "adcs"))
    import case

    prose = " ".join(_text("examples.md").split())
    study = case.load_study("primary")
    fits = case.k_fits(study, (1, case.CASE_K))
    assert case.CASE_K == 2
    one = case.term_table(study, fits, K=1).iloc[0]
    two = case.term_table(study, fits, K=2)
    slack = case.mean_slack_fixed_tau(study, fits).set_index("K")["mean_slack_"]
    sets = [set(s.split(", ")) for s in two["contending set"]]
    shares = [round(100 * s) for s in two["share"]]
    est = fits[2].estimator
    assert est.termination_.status == "certified"
    assert len(study.raw) == 3000 and len(study.M) == 2134 and study.M.shape[1] == 13
    assert one["n_lemma"] == 7 and len(one["contending set"].split(", ")) == 7
    assert [len(s) for s in sets] == [8, 7] and shares == [74, 26]
    # the larger term adds peak slew power to the one-term set; the smaller is that set
    one_set = set(one["contending set"].split(", "))
    assert sets[0] == one_set | {"peak slew power"} and sets[1] == one_set
    assert (round(slack[1], 3), round(slack[2], 3)) == (0.122, 0.043)
    for fragment in [
        "has 2,134 feasible designs of 3,000",
        "a 7-lemma",
        "contending set of seven metrics that trade off",
        "falls from 0.122 to 0.043",
        "contending sets of 8 and 7 metrics and shares of 74 and 26 percent",
        "The larger adds peak slew power to the one-term contending set,",
        "and the smaller is that set",
        "Thirteen metrics",
    ]:
        assert fragment in prose, fragment
