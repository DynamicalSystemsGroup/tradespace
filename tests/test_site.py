"""The site skeleton: configuration, links, workflow, root index, and the full build.

Everything here runs in the default ``uv run pytest`` with no network access. The full-build test
runs ``scripts/assemble_site.py`` into a temporary directory when ``mkdocs`` is importable and
skips with a stated reason when it is not.
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import tomllib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urldefrag, urljoin, urlparse

import pytest
import yaml
from markdown.extensions.toc import slugify

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SITE = ROOT / "site"
PUNCH_LIST = ROOT / "work-packages" / "release-punch-list.md"
CONTRACT = tomllib.loads(
    (ROOT / "work-packages" / "interface-contract.toml").read_text(encoding="utf-8")
)
GENERATED_PAGES = {
    CONTRACT["docs"]["generated_dir"].removeprefix("docs/") + n
    for n in CONTRACT["docs"]["generated_pages"]
}
PUBLIC_URL = CONTRACT["build"]["public_url"]

# The navigation, in order (WP8a Amendment 2). The Glossary is the one generated page.
NAV_PAGES = [
    "index.md",
    "getting-started.md",
    "engineering/cubesat.md",
    "engineering/battery.md",
    "engineering/study.md",
    "engineering/elasticity.md",
    "user-guide/overview.md",
    "user-guide/conditioning.md",
    "user-guide/fitting.md",
    "user-guide/temperature.md",
    "user-guide/choosing-k.md",
    "user-guide/tensions.md",
    "user-guide/tension-routes.md",
    "user-guide/chart.md",
    "user-guide/prediction.md",
    "user-guide/termination.md",
    "user-guide/limitations.md",
    "api-reference.md",
    "examples.md",
    "examples/perovskite.md",
    "examples/amniote.md",
    "examples/wheat.md",
    "examples/kitchenham.md",
    "bridge.md",
    "theory.md",
    "generated/glossary.md",
    "further-reading.md",
    "code-owners.md",
]
# Pages on disk and in the contract that are not navigation entries: the router of the typed
# address /docs/user-guide/ (contract version 22), one line, no content.
ROUTER_PAGES = {"user-guide/index.md"}
# Word budgets of the hand-written pages (code blocks and tables excluded).
BUDGETS = {
    # 206 until 2026-11-14, when the supervisor asked for a figure and a quickstart on the docs
    # home ("docs home needs a figure and a quickstart code block"); the alt text and caption count.
    # 350 from 2026-11-15, his number: "call it 350 going forward so it doesn't raise an alarm but
    # disincentivizes bloating it"
    "index.md": 350,
    "getting-started.md": 348,
    "engineering/cubesat.md": 700,
    "engineering/battery.md": 700,
    "engineering/study.md": 700,
    "engineering/elasticity.md": 700,
    "user-guide/index.md": 4,  # the router: its title line, "Start here: Overview"
    "user-guide/overview.md": 399,
    "user-guide/conditioning.md": 610,
    "user-guide/fitting.md": 668,  # 800 until WP31 U2 and U3
    "user-guide/temperature.md": 564,  # WP46: the fit temperature as a path
    "user-guide/choosing-k.md": 573,  # 707 until WP33 (the cubesat block moved to Examples)
    "user-guide/tensions.md": 730,  # 700 until WP42 (the tension matrix)
    "user-guide/tension-routes.md": 220,  # WP42
    "user-guide/chart.md": 557,  # 600 until WP28 X-1; 561 until the holes block printed
    "user-guide/prediction.md": 350,
    "user-guide/termination.md": 767,  # 600 until WP28 S-10; 743 until WP57c (+24, D.12 moved in)
    "user-guide/limitations.md": 491,
    # api.md (300) merged in; the ::: are not prose; 287 until WP42; 291 until WP46 (two links
    # to the temperature page)
    "api-reference.md": 298,
    # 720 until WP28 X-2 (the coordinates figure went); 676 until WP33; 671 until WP51 (+251,
    # the synthetic three-metric case, the root page's construction)
    # 922 until WP60 (+68, the three datasets' rows); 990 until WP76 (+10, the fourth dataset's row)
    "examples.md": 1000,
    "examples/perovskite.md": 700,  # WP60, the three example pages
    "examples/amniote.md": 700,
    "examples/wheat.md": 700,
    "examples/kitchenham.md": 700,  # WP76, the iron-triangle example page
    # 805 until the D-5 fresh read named tau, the level and the submartingale (2026-11-15)
    "bridge.md": 815,
    "theory.md": 700,
    "further-reading.md": 300,
}
# 9167 until WP60 (+700, the perovskite example page);
# 8916 until WP51 (+251, examples.md); 8340 until WP46 (+571, the temperature page and two links
# to it); 7480 until WP41 (the bridge
# page, 815); 7430 until the docs home took its figure and quickstart (his 350); 7237 until WP42;
# 7472 until WP33
# 11335 until WP76 (+700, the Kitchenham-CSC page; +10, its route on Examples); 12045 until his
# clause for observed cases on the docs home (2026-11-17, +10); WP81 (the paper pointers out, the
# working paper named on the home and in Further reading) is net negative, so the cap stays
# #45 and #94 add 2,200 to 12,055 for the four guides (2,122 words plus editing room).
TOTAL_BUDGET = 14255
# Post-release live routes (the punch list names each; stage_site.REVIEW_PAGES follows them).
LIVE_ROUTES = (
    "docs/",
    "docs/getting-started/",
    "docs/user-guide/overview/",
    "docs/theory/",
    "docs/generated/glossary/",
    "docs/api-reference/",
    "docs/further-reading/",
    "paper/",
)


class _Loader(yaml.SafeLoader):
    """SafeLoader that accepts the custom tags MkDocs configurations use."""


_Loader.add_multi_constructor("!", lambda loader, suffix, node: None)
_Loader.add_multi_constructor("tag:yaml.org,2002:python/", lambda loader, suffix, node: None)


def load_yaml(path: Path):
    return yaml.load(path.read_text(encoding="utf-8"), Loader=_Loader)


def flatten_nav(nav) -> list[str]:
    pages: list[str] = []
    for item in nav:
        if isinstance(item, str):
            pages.append(item)
        elif isinstance(item, dict):
            for value in item.values():
                if isinstance(value, str):
                    pages.append(value)
                else:
                    pages.extend(flatten_nav(value))
    return pages


def front_matter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return yaml.safe_load(match.group(1)) if match else {}


def punch_list_urls() -> set[str]:
    """URLs under 'Expected-at-release links' of the punch list."""
    text = PUNCH_LIST.read_text(encoding="utf-8")
    section = text.split("## Expected-at-release links", 1)[1].split("\n## ", 1)[0]
    return set(re.findall(r"https?://[^\s)`]+", section))


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag in ("a", "link") and d.get("href"):
            self.hrefs.append(d["href"])
        if tag in ("script", "img") and d.get("src"):
            self.hrefs.append(d["src"])


def html_links(path: Path) -> list[str]:
    parser = _Links()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser.hrefs


MD_LINK = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def md_links(path: Path) -> list[str]:
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
    return MD_LINK.findall(text)


def is_external(href: str) -> bool:
    return bool(urlparse(href).scheme) or href.startswith("//")


def source_pages() -> list[Path]:
    """The hand-written docsite pages, recursive (not the generated glossary, not the notes)."""
    return sorted(
        p
        for p in DOCS.rglob("*.md")
        if p.relative_to(DOCS).parts[0] not in ("generated", "superpowers")
    )


def prose_words(path: Path) -> int:
    """Words of a page outside fenced code blocks, tables, image alt text, HTML comments and
    mkdocstrings directives."""
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # alt text is not prose; captions count
    text = re.sub(r"^\|.*$", "", text, flags=re.M)
    text = re.sub(r"^:::.*\n(?:[ \t]+.*\n?)*", "", text, flags=re.M)  # mkdocstrings directives
    return len(text.split())


@pytest.fixture(scope="session")
def mkdocs_config() -> dict:
    return load_yaml(ROOT / "mkdocs.yml")


# --- configuration -----------------------------------------------------------------------------


def test_mkdocs_config_parses(mkdocs_config):
    cfg = mkdocs_config
    assert cfg["site_url"] == PUBLIC_URL + "docs/"
    assert cfg["theme"]["name"] == "material"
    assert "custom_dir" not in cfg["theme"], "no template override: the world lines are gone"
    assert not (ROOT / "overrides").exists()
    assert cfg["docs_dir"] == "docs"
    exts = {next(iter(e)) if isinstance(e, dict) else e for e in cfg["markdown_extensions"]}
    assert "pymdownx.arithmatex" in exts
    plugins = {next(iter(p)) if isinstance(p, dict) else p for p in cfg["plugins"]}
    assert {"mkdocstrings", "bibtex"} <= plugins
    bibtex = next(p["bibtex"] for p in cfg["plugins"] if isinstance(p, dict) and "bibtex" in p)
    assert bibtex["bib_file"] == CONTRACT["docs"]["bibliography"]
    mathjax = [s for s in cfg["extra_javascript"] if "mathjax" in s]
    assert mathjax and re.search(r"mathjax@\d+\.\d+\.\d+/", mathjax[0]), "MathJax must be pinned"
    excluded = cfg["exclude_docs"]
    assert "superpowers/" in excluded and "references.bib" in excluded


def test_nav_pages_exist_and_cover_the_contract_pages(mkdocs_config):
    pages = flatten_nav(mkdocs_config["nav"])
    for page in pages:
        assert page in GENERATED_PAGES or (DOCS / page).is_file(), page
    assert pages == NAV_PAGES
    contract_pages = set(CONTRACT["docs"]["pages"])
    assert contract_pages == set(pages) - {"api-reference.md"} - GENERATED_PAGES | ROUTER_PAGES
    assert not ROUTER_PAGES & set(pages), "the router is not a navigation entry"
    assert set(pages) >= GENERATED_PAGES
    assert {f"docs/{p}" for p in [*pages, *ROUTER_PAGES] if p not in GENERATED_PAGES} == set(
        CONTRACT["docs"]["presentation_pages"]
    )
    # every hand-written page on disk is in the navigation, and nothing else
    on_disk = {p.relative_to(DOCS).as_posix() for p in source_pages()}
    assert on_disk == (set(pages) | ROUTER_PAGES) - GENERATED_PAGES


def test_word_budget_covers_all_engineering_guides():
    guides = {p for p in NAV_PAGES if p.startswith("engineering/")}
    assert guides <= BUDGETS.keys()


def test_word_budgets_hold():
    over = {}
    total = 0
    for page, budget in BUDGETS.items():
        words = prose_words(DOCS / page)
        total += words
        if words > budget:
            over[page] = (words, budget)
    assert not over, over
    assert total <= TOTAL_BUDGET, total


def test_hand_written_pages_carry_no_review_or_proof_content():
    """No lemma block, proof, review prose or ledger-id citation on a docsite page; displayed
    formulas only on theory.md, at most six, none tagged."""
    forbidden = [
        r"^\*\*(Lemma|Proposition|Corollary)",
        r"\bWP\d+\b",
        r"supervisor",
        r"reviewer",
        r"abstraction-gaps",
        r"\bG-\d+\b",
        r"<!--\s*(lemma:|definition)",
        r"^\*\*Proof",
    ]
    for page in source_pages():
        text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
        for pattern in forbidden:
            assert not re.search(pattern, text, re.I | re.M), f"{page.name}: {pattern}"
        displays = re.findall(r"\$\$", text)
        if page.name != "theory.md":
            assert not displays, f"{page.name}: displayed formula outside theory.md"
        else:
            assert len(displays) // 2 <= 6, "theory.md: more than six displayed formulas"


def test_every_hand_written_page_is_free_of_front_matter():
    """No world key (or any front matter) on a docsite page."""
    for page in source_pages():
        assert not page.read_text(encoding="utf-8").startswith("---"), page.name


def test_no_table_needs_columns_on_a_phone(mkdocs_config):
    """D3: the hand-written pages use lists, and the API reference renders parameters as lists."""
    for page in source_pages():
        tables = [ln for ln in page.read_text(encoding="utf-8").splitlines() if ln.startswith("|")]
        assert not tables, f"{page.name}: a table (use a list)"
    handler = next(p["mkdocstrings"] for p in mkdocs_config["plugins"] if "mkdocstrings" in p)
    assert handler["handlers"]["python"]["options"]["docstring_section_style"] == "list"


def test_api_reference_names_equal_the_contract():
    text = (DOCS / "api-reference.md").read_text(encoding="utf-8")
    names = re.findall(r"^::: tradespace\.(\w+)\s*$", text, re.M)
    assert sorted(names) == sorted(CONTRACT["package"]["public_names"])
    assert len(names) == len(set(names))


def test_citations_resolve():
    bib = (DOCS / "references.bib").read_text(encoding="utf-8")
    keys = set(re.findall(r"^@\w+\{([^,\s]+),", bib, re.M))
    cited = set()
    for path in source_pages():
        for group in re.findall(r"\[(@[^\]]+)\]", path.read_text(encoding="utf-8")):
            cited |= set(re.findall(r"@([\w:.\-/]+)", group))
    assert cited, "the docs should cite"
    assert cited <= keys, sorted(cited - keys)


# --- links -------------------------------------------------------------------------------------


def _doc_target_exists(page: Path, href: str) -> bool:
    target, _ = urldefrag(href)
    if not target:
        return True
    resolved = (page.parent / unquote(target)).resolve()
    if resolved.is_file():
        return True
    rel = resolved.relative_to(DOCS).as_posix() if resolved.is_relative_to(DOCS) else None
    return rel in GENERATED_PAGES


def _is_site_route(href: str) -> bool:
    """A link that leaves the docs tree for a published route (``../`` or ``../../paper/``)."""
    return href.startswith("../")


def test_docs_relative_links_resolve():
    external_expected = punch_list_urls()
    for path in source_pages():
        for href in md_links(path):
            if is_external(href):
                if href.startswith(PUBLIC_URL):
                    assert href in external_expected, f"{path.name}: {href} not on the punch list"
                continue
            if _is_site_route(href):
                continue  # published routes outside the docs tree; checked on the assembled site
            assert _doc_target_exists(path, href), f"{path.name}: broken link {href}"


def _heading_slugs(path: Path) -> set[str]:
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
    return {slugify(h, "-") for h in re.findall(r"^#{1,6}\s+(.*?)\s*#*\s*$", text, re.M)}


def test_internal_anchors_resolve():
    """A link with a fragment to a docsite page names a heading that page has."""
    for path in source_pages():
        for href in md_links(path):
            if is_external(href) or href.startswith("../"):
                continue
            target, frag = urldefrag(href)
            if not frag:
                continue
            resolved = (path.parent / unquote(target)).resolve() if target else path
            assert resolved.is_file(), f"{path.name}: {href}"
            assert frag in _heading_slugs(resolved), f"{path.name}: no heading for {href}"


def _script(name):
    """A module of ``scripts/`` by name (its directory on the path while it loads)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(str(ROOT / "scripts"))


def _paper_keys_module():
    spec = importlib.util.spec_from_file_location("_paper_keys", ROOT / "scripts" / "paper_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_docsite_cites_the_paper_only_through_keys():
    """D-6 and WP65 section 4: a link into the paper is ``[text](paper:key)`` and nothing else;
    every cited key is in the committed manifest, the only key source; the docs cite the paper."""
    keys = _paper_keys_module().load_manifest()
    cited = []
    for path in source_pages():
        for href in md_links(path):
            if href.startswith("paper:"):
                cited.append(href.removeprefix("paper:"))
                continue
            assert "paper/" not in href and "paper_sections" not in href, f"{path.name}: {href}"
    # WP81 (his rule, 2026-11-17): while the paper is in abstract mode the docs carry no citation,
    # since every one would land on the abstract page; the links return under the rule when a pin
    # is served, and then each key must be in the manifest.
    if _paper_keys_module().slot() == "abstract":
        assert cited == [], f"paper citations while the paper is in abstract mode: {cited}"
    assert set(cited) <= set(keys), sorted(set(cited) - set(keys))
    source = (ROOT / "scripts" / "paper_keys.py").read_text(encoding="utf-8")
    assert ".ipynb" not in source, "the docs build reads no notebook"


def test_the_working_paper_is_named_where_the_rule_says():
    """WP81: the home and Further reading name the working paper, say its abstract is published and
    that the full text builds from the repository; no docs page points into the paper otherwise
    (notes/paper-references.md)."""
    for page in ("index.md", "further-reading.md"):
        text = (DOCS / page).read_text(encoding="utf-8")
        assert "working paper" in text and "abstract" in text, page
        assert "builds from" in text and "repository" in text, page
    if _paper_keys_module().slot() == "abstract":
        for page in source_pages():
            assert "(paper:" not in page.read_text(encoding="utf-8"), page.name


def test_keys_resolve_to_anchors_in_a_pinned_slot_and_to_the_abstract_otherwise(
    tmp_path, monkeypatch
):
    mod = _paper_keys_module()
    keys = mod.load_manifest()
    assert keys["thm-kkt"] == "paper/" and keys["appendix-e"] == "paper/supporting-material/"
    text = "[a](paper:thm-kkt) and [b](paper:appendix-e)"
    assert mod.resolve(text, "", keys, "pin") == (
        "[a](../paper/#thm-kkt) and [b](../paper/supporting-material/#appendix-e)"
    )
    assert mod.resolve(text, "", keys, "abstract") == "[a](../paper/) and [b](../paper/)"
    assert mod.resolve("[a](paper:fig-nlemma)", "user-guide/fitting/", keys, "pin") == (
        "[a](../../../paper/#fig-nlemma)"
    )
    assert mod.resolve("[a](paper:fig-nlemma)", "user-guide/fitting/", keys, "abstract") == (
        "[a](../../../paper/)"
    )
    assert mod.resolve("[a\nb](paper:thm-kkt)", "", keys, "pin") == "[a\nb](../paper/#thm-kkt)"
    fenced = "```\n[a](paper:thm-kkt)\n```"
    for slot in ("pin", "abstract"):
        assert mod.resolve(fenced, "", keys, slot) == fenced, "a code fence is left as written"
    # the slot: HTS_PAPER_SLOT when set, else the mode file (abstract mode gives abstract)
    mode = tmp_path / "mode.toml"
    monkeypatch.delenv("HTS_PAPER_SLOT", raising=False)
    mode.write_text('schema = 1\nmode = "abstract"\n', encoding="utf-8")
    assert mod.slot(mode) == "abstract"
    mode.write_text('schema = 1\nmode = "working"\n', encoding="utf-8")
    assert mod.slot(mode) == "pin"
    monkeypatch.setenv("HTS_PAPER_SLOT", "abstract")
    assert mod.slot(mode) == "abstract"
    monkeypatch.setenv("HTS_PAPER_SLOT", "sometimes")
    with pytest.raises(ValueError):
        mod.slot(mode)
    # the manifest's rules (WP65 section 4): a broken one is a ValueError
    good = mod.canonical({"b-key": "paper/", "a-key": "paper/supporting-material/"})
    assert good.startswith('{\n  "schema": 1,\n  "keys": {\n    "a-key"') and good.endswith("}\n")
    path = tmp_path / "keys.json"
    path.write_text(good, encoding="utf-8")
    assert mod.load_manifest(path) == {"a-key": "paper/supporting-material/", "b-key": "paper/"}
    for broken in (
        good.replace('"schema": 1', '"schema": 2'),
        good.replace('"paper/"', '"elsewhere/"'),
        good.replace('"b-key"', '"b key"'),
        good.rstrip("\n"),
        '{\n  "schema": 1,\n  "keys": {}\n}\n',
        '{"schema": 1, "keys": {"a-key": "paper/"}}\n',
    ):
        path.write_text(broken, encoding="utf-8")
        with pytest.raises(ValueError):
            mod.load_manifest(path)


def test_unknown_key_fails_in_both_slots():
    mod = _paper_keys_module()
    keys = mod.load_manifest()
    for slot in ("pin", "abstract"):
        with pytest.raises(mod.UnknownPaperKey):
            mod.resolve("[a](paper:no-such-key)", "", keys, slot)
    with pytest.raises(ValueError):
        mod.resolve("[a](paper:thm-kkt)", "", keys, "sometimes")


def _resolve_site_href(page_url: str, href: str) -> str:
    """Resolve ``href`` against the public path of a page, returning an absolute site path."""
    base = urlparse(PUBLIC_URL).path  # /tradespace/
    page_path = base.rstrip("/") + page_url
    return urlparse(urljoin(f"http://x{page_path}", href)).path


def _site_file_for(path_in_site: str, site_root: Path) -> Path | None:
    base = urlparse(PUBLIC_URL).path
    assert path_in_site.startswith(base), path_in_site
    rel = path_in_site[len(base) :]
    if Path(site_root) == SITE and rel == "paper/":
        rel = "paper/abstract.html"  # the template the composer renders at /paper/ (abstract mode)
    candidate = site_root / rel
    if candidate.is_dir():
        candidate = candidate / "index.html"
    return candidate if candidate.is_file() else None


# Images the assembled root page gets at build time (the story figure and the slices figure,
# generated); they are not in site/ and are checked on the assembled site.
BUILT_IMAGES = {
    "site-slices-light.png",
    "site-slices-dark.png",
    "ternary-planted-light.png",
    "ternary-planted-dark.png",
    "preview.png",  # the preview image the pages' metadata names
}


def test_root_and_paper_links_classified():
    """Every link on the two hand-written pages is internal and resolvable, or external and
    either the repository or a punch-list URL."""
    expected = punch_list_urls() | {"https://dynamicalsystemsgroup.com/"}
    repo = "https://github.com/DynamicalSystemsGroup/tradespace"
    for rel, page_url in (("index.html", "/"), ("paper/abstract.html", "/paper/")):
        for href in html_links(SITE / rel):
            if href.startswith("data:"):
                continue  # the empty icon: the page asks the server for no /favicon.ico (404)
            if is_external(href):
                assert href.startswith(repo) or href in expected, f"{rel}: unlisted external {href}"
                continue
            if rel == "index.html" and href in BUILT_IMAGES:
                continue
            route = _resolve_site_href(page_url, href)
            assert route.startswith(urlparse(PUBLIC_URL).path)
            sub = route[len(urlparse(PUBLIC_URL).path) :]
            if sub.startswith(("docs/", "paper/supporting-material/")):
                continue  # docsite and built paper pages: checked on the assembled site
            assert _site_file_for(route, SITE) is not None, f"{rel}: {href} does not resolve"


def test_root_index_is_thin_and_routes_by_need():
    """WP33 G2, R-3, and the supervisor's recast of 2026-11-14 (WP33-decisions.md): after the title,
    the plain summary, then three sections without headers in depth order (why: the line between
    what is possible and what is preferable; what: trade studies and the three conditions; how: PCA
    and the n-lemma); the page closes on a lead paragraph that routes to the documentation's example
    and two doors (paper, tool), each a card that is one link (his ruling of 2026-11-15,
    WP51-decisions.md: cards, not a bullet list); no subtitle or adoption line."""
    text = (SITE / "index.html").read_text(encoding="utf-8")
    assert "<script" not in text.lower()
    assert "prefers-color-scheme: dark" in text
    doors = re.search(r'<div class="doors">(.*?)</div>', text, re.S).group(1)
    items = re.findall(r'<a class="card" href="([^"]+)">(.*?)</a>', doors, re.S)
    assert [href for href, _ in items] == ["paper/", "docs/getting-started/"], items
    assert all(
        re.fullmatch(r"<strong>[^<]+</strong><span>[^<]+</span>", body) for _, body in items
    ), items
    assert "<ul" not in text.split('class="lead"')[1], "the doors are cards, not a list"
    assert text.count('class="lead"') == 1 and 'class="subtitle"' not in text
    assert 'class="adopt"' not in text
    low = " ".join(text.lower().split())
    assert "<h2>" not in low, "the three sections carry no headers"
    assert low.count("<section>") == 3
    order = [
        low.index(k)
        for k in (
            'class="summary"',
            "what is possible and what trades against",
            "trade studies are usually decided",
            "explains variance; this explains trade-offs",
            'class="lead"',
            'class="doors"',
        )
    ]
    assert order == sorted(order), "order: summary, why, what, how, lead, doors"
    # "feature engineering" left the page with the abstract's ruling of 2026-11-14 (three readers
    # read it as frontier estimation); the page says unsupervised learning, beside PCA
    for needle in ("scikit-learn", "unsupervised", "pca"):
        assert needle in low, needle
    for banned in ("sympy", "worked example", "chatgpt", "openai"):
        assert banned not in low, banned
    hrefs = html_links(SITE / "index.html")
    for href in ("paper/", "docs/getting-started/"):
        assert href in hrefs
    assert any(h.endswith("tradespace") for h in hrefs), "repository link"
    footer = re.search(r"<footer>(.*?)</footer>", text, re.S).group(1)
    assert re.findall(r">([^<]+)</a>", footer) == [
        "Source code", "Documentation", "PyPI", "Release notes", "History and acknowledgements",
    ]  # fmt: skip
    assert "github.com/" not in re.sub(r"<[^>]+>", "", footer), "the URL is not shown as text"
    assert '<link rel="icon" href="data:,">' in text  # D6: no /favicon.ico request, no 404
    assert '<link rel="icon" href="data:,">' in (SITE / "paper" / "abstract.html").read_text(
        encoding="utf-8"
    )
    # R1: a wide figure may use a wide screen's width
    assert "min(94vw" in text and "figure.wide" in text
    assert "break-all" not in text and "anywhere" not in text
    # R3: the wording matches the thinned docsite
    for stale in ("page by page", "its mathematics", "in full"):
        assert stale not in text.lower(), stale
    # the supervisor, 2026-11-14 night: "this should also have a placeholder link for pypi"; the
    # project page answers 404 until the first publish (the punch list marks it expected-at-release)
    assert "https://pypi.org/project/tradespace/" in html_links(SITE / "index.html")
    paper = (SITE / "paper" / "abstract.html").read_text(encoding="utf-8")
    assert "The paper is iterated towards release" in paper
    assert "../docs/getting-started/" in html_links(SITE / "paper" / "abstract.html")
    assert "../" in html_links(SITE / "paper" / "abstract.html")
    assert not (SITE / "paper" / "index.html").exists(), "the placeholder left (C15)"
    assert "working draft" not in (text + paper).lower()
    for stale in ("page by page", "its mathematics", "in full"):
        assert stale not in paper.lower(), stale


HISTORY = SITE / "history.html"


class _VisibleText(HTMLParser):
    """The visible words of a page: no head, style, script or markup."""

    def __init__(self):
        super().__init__()
        self.skip = 0
        self.words = []
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        if tag in ("head", "style", "script", "title"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("head", "style", "script", "title"):
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.words += data.split()
            self.chunks.append(data)


def _history_text() -> str:
    parser = _VisibleText()
    parser.feed(HISTORY.read_text(encoding="utf-8"))
    return " ".join("".join(parser.chunks).split())


def _load_script(name):
    spec = importlib.util.spec_from_file_location(f"_{name}", ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


HISTORY_RECORD = _load_script("history_record")

NAMED = (
    "Markus Koch",
    "Danilo Bernardineli",
    "Rohan Mehta",
    "Joshua Jodesty",
    "Jamsheed Shorish",
    "Kris Paruch",
    "Andrew Penland",
    "Jakob Hackel",
    "Emanuel Lima",
    "Andrew Clark",
    "Sean McOwen",
    "Carolina Riascos-\u00c1lvarez",
    "Matthew Barlin",
    "Zeke Medley",
)


def test_history_record_holds_the_schema_and_every_entry_has_its_required_fields():
    """WP37 D-9: the record's schema is described at its top; every entry has the required fields
    and an https URL; ids and URLs are unique; the fourteen people each have an entry."""
    raw = (ROOT / "history.yaml").read_text(encoding="utf-8")
    head = raw.split("entries:")[0]
    for field in HISTORY_RECORD.REQUIRED + HISTORY_RECORD.OPTIONAL:
        assert re.search(rf"^#\s+{field}\b", head, re.M), f"schema description lacks {field}"
    entries = HISTORY_RECORD.load()
    assert HISTORY_RECORD.validate(entries) == []
    assert len(entries) >= 60
    persons = {e["title"] for e in entries if e["kind"] == "person"}
    assert persons == set(NAMED)
    for e in entries:
        assert set(HISTORY_RECORD.REQUIRED) <= set(e), e["id"]
        assert e["url"].startswith("https://"), e["id"]


def test_history_record_credits_who_the_source_credits_and_lists_only_the_arc():
    """WP37 closing unit 2 (the supervisor, 2026-11-13) and WP52 (2026-11-14): the block-diagrams
    entry names Zeke Medley (the author), Carolina Riascos-Álvarez (credited in the write-up,
    not
    the git history) and Danilo Bernardineli (reviewer); cadCAD is the work of its 19
    contributors; the
    Boyd tutorial and the exploratory repositories are not entries."""
    entries = {e["id"]: e for e in HISTORY_RECORD.load()}
    people = {p["name"] for p in entries["2024-dynamical-block-diagrams"]["people"]}
    assert people == {"Zeke Medley", "Danilo Bernardineli", "Carolina Riascos-Álvarez"}
    assert "19 contributors" in entries["2018-cadcad-contributors"]["shows"]
    assert entries["2018-cadcad-repo"]["url"] == "https://github.com/cadCAD-org/cadCAD"
    assert len(entries["2018-cadcad-repo"]["people"]) > 1
    assert "not of one person" in entries["2018-cadcad-repo"]["shows"]
    # the arc starts in 2013; Roth 2002 and Olfati-Saber 2007 are cited background the supervisor
    # named (WP52, 2026-11-14 and 2026-11-15)
    arc = (
        e
        for e in entries.values()
        if e["kind"] != "role" and not e["id"].startswith(("2002-roth", "2007-consensus"))
    )
    assert min(e["date"] for e in arc) >= "2013"
    for gone in ("2007-gp-tutorial", "2026-flexo-rtm", "2026-toaster", "2026-view-editor"):
        assert gone not in entries, gone
    assert not any("Boyd" in p["name"] for e in entries.values() for p in e.get("people", []))


def test_history_record_flags_special_cases_and_keeps_the_register():
    """The Filecoin and RAI items carry the special-case flag; nothing else in a cryptocurrency
    setting is left unflagged by id."""
    entries = {e["id"]: e for e in HISTORY_RECORD.load()}
    for eid in ("2023-fip-0056", "2023-consensus-pledge", "2021-rai-design", "2024-edinburgh"):
        assert entries[eid].get("special_case") is True, eid


def test_history_record_validation_names_each_defect():
    good = {
        "id": "2020-x",
        "date": "2020",
        "kind": "paper",
        "title": "T",
        "url": "https://example.org/a",
        "read_on": "2026-11-12",
        "shows": "s",
        "claim": "sourced",
    }
    assert HISTORY_RECORD.validate([good]) == []
    for change, expect in (
        ({"url": "http://example.org/a"}, "https"),
        ({"date": "20"}, "date"),
        ({"kind": "blog"}, "kind"),
        ({"claim": "maybe"}, "claim"),
        ({"shows": ""}, "missing"),
        ({"people": [{"nom": "x"}]}, "people"),
        ({"special_case": "yes"}, "boolean"),
        ({"extra": 1}, "unknown"),
    ):
        bad = {**good, **change}
        problems = HISTORY_RECORD.validate([bad])
        assert any(expect in p for p in problems), (change, problems)
    twin = {**good, "id": "2020-y"}
    assert any("duplicate url" in p for p in HISTORY_RECORD.validate([good, twin]))


def test_history_page_renders_none_of_the_record():
    """The record stays in the background for fact-checking (the supervisor, 2026-11-15: "i don't
    want the history records forced into the page"); the published page is the prose alone."""
    entries = HISTORY_RECORD.load()
    raw = HISTORY.read_text(encoding="utf-8")
    assert HISTORY_RECORD.MARKER not in raw and "Dated references" not in raw
    page = HISTORY_RECORD.build_page(raw, entries)
    assert page == raw and 'id="record"' not in page
    assert HISTORY_RECORD.build_page("<p>x</p>" + HISTORY_RECORD.MARKER, entries) == "<p>x</p>"


class _Names(HTMLParser):
    """The text of each <span class="n"> on a page: the names the prose marks."""

    def __init__(self):
        super().__init__()
        self.depth = 0
        self.names = []
        self._buf = None

    def handle_starttag(self, tag, attrs):
        if tag == "span" and dict(attrs).get("class") == "n":
            self._buf = []

    def handle_endtag(self, tag):
        if tag == "span" and self._buf is not None:
            self.names.append(" ".join("".join(self._buf).split()))
            self._buf = None

    def handle_data(self, data):
        if self._buf is not None:
            self._buf.append(data)


class _Anchors(HTMLParser):
    """``(href, text)`` of each link."""

    def __init__(self):
        super().__init__()
        self.items, self._href, self._buf = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href, self._buf = dict(attrs).get("href"), []

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.items.append((self._href, " ".join("".join(self._buf).split())))
            self._href = None

    def handle_data(self, data):
        if self._href is not None:
            self._buf.append(data)


def _page_names(raw: str) -> list[str]:
    """The names marked on the page, the quoted nickname dropped (Andrew "Octopus" Penland)."""
    parser = _Names()
    parser.convert_charrefs = True
    parser.feed(raw)
    return [re.sub(r"\s*[\u201c\"][^\u201d\"]*[\u201d\"]\s*", " ", n).strip() for n in parser.names]


def _anchors(raw: str):
    parser = _Anchors()
    parser.feed(raw)
    return parser.items


def _record_years(entries) -> set[str]:
    return {HISTORY_RECORD.year(e) for e in entries} | {e["read_on"][:4] for e in entries}


#: the page's own links inside the site: the method (root page), the paper, the generated list
HISTORY_SITE_LINKS = ("./", "paper/")


def test_history_every_link_on_the_page_is_a_record_entry():
    """WP37 D-9: each link of the prose is the URL of a record entry, so the prose cannot drift
    from the record."""
    entries = HISTORY_RECORD.load()
    urls = {e["url"] for e in entries}
    prose = [
        h for h, _ in _anchors(HISTORY.read_text(encoding="utf-8")) if h not in HISTORY_SITE_LINKS
    ]
    assert len(prose) >= 15
    unrecorded = [h for h in prose if h not in urls]
    assert not unrecorded, f"links on the page that no record entry holds: {unrecorded}"
    built = HISTORY_RECORD.build_page_file()
    for href, _ in _anchors(built):
        assert href in urls or href in HISTORY_SITE_LINKS, href


def test_history_every_name_on_the_page_is_in_the_record():
    """Each name the prose marks is a person or a named co-author of a record entry (a surname
    alone must be the surname of one); the fourteen are all named."""
    entries = HISTORY_RECORD.load()
    names = HISTORY_RECORD.person_names(entries)
    surnames = {n.split()[-1] for n in names}
    marked = _page_names(HISTORY.read_text(encoding="utf-8"))
    assert marked
    for n in marked:
        assert n in names or n in surnames, f"{n!r} is on the page and not in the record"
    for person in NAMED:
        assert person in marked, person


def test_history_every_year_on_the_page_is_a_year_of_the_record():
    """Each year printed on the page (prose and list) is a year of a record date or read date; a
    year printed as a link's text, or in brackets straight after a link, is that entry's year."""
    entries = HISTORY_RECORD.load()
    known = _record_years(entries)
    built = HISTORY_RECORD.build_page_file()
    for y in re.findall(r"\b((?:19|20)\d{2})\b", " ".join(_visible(built))):
        assert y in known, f"{y} is on the page and in no record date"
    by_url = {e["url"]: e for e in entries}
    raw = HISTORY.read_text(encoding="utf-8")
    for href, text in _anchors(raw):
        if re.fullmatch(r"(?:19|20)\d{2}", text):
            assert HISTORY_RECORD.year(by_url[href]) == text, (href, text)
    for m in re.finditer(r'<a href="([^"]+)"[^>]*>[^<]*</a>\s*\(((?:19|20)\d{2})\)', raw):
        assert HISTORY_RECORD.year(by_url[m.group(1)]) == m.group(2), m.group(0)


def _visible(raw: str) -> list[str]:
    parser = _VisibleText()
    parser.feed(raw)
    return parser.words


def test_history_special_case_sentences_carry_no_mark_but_the_trace_does():
    """R-7 as the supervisor revised it on 2026-11-14 (WP52-decisions.md): a prose sentence that
    cites a record entry flagged special_case says what the work was in neutral words and carries
    no "special case" mark; the flag lives in the record and shows in the trace table."""
    entries = HISTORY_RECORD.load()
    page = HISTORY.read_text(encoding="utf-8")
    cited = 0
    for sentence in HISTORY_RECORD.sentences(page):
        _, _, _, special, _ = HISTORY_RECORD.classify(sentence, entries)
        if special:
            cited += 1
            assert "special case" not in sentence["text"].lower(), sentence["text"]
    assert cited >= 1
    assert "| yes |" in HISTORY_RECORD.TRACE.read_text(encoding="utf-8")


def test_history_team_account_sentences_are_marked():
    """R-3: a prose sentence resting on a team-account entry carries the mark in the sentence
    ("our own account"), or is in the firm's first person ("We ...")."""
    entries = HISTORY_RECORD.load()
    page = HISTORY.read_text(encoding="utf-8")
    by_url = {e["url"]: e for e in entries}
    for sentence in HISTORY_RECORD.sentences(page):
        team = any(by_url[h]["claim"] == "team-account" for h in sentence["hrefs"] if h in by_url)
        if team:
            assert any(m in sentence["text"] for m in HISTORY_RECORD.TEAM_MARKS), sentence["text"]


def test_history_every_prose_sentence_has_a_row_in_the_claims_register():
    """R-18: a row of claims_register.toml (kind S) for each sentence of the prose, whose fragment
    opens the sentence; the row's note carries the record ids and URLs."""
    import html as htmllib
    import tomllib

    with open(ROOT / "claims_register.toml", "rb") as fh:
        rows = [r for r in tomllib.load(fh)["claim"] if r["file"] == "site/history.html"]
    plain = []
    for r in rows:
        assert r["kind"] == "S" and r["note"], r["id"]
        text = htmllib.unescape(re.sub(r"<[^>]+>", "", r["fragment"]))
        plain.append(" ".join(text.replace(" ... ", " ").split()))
    page = HISTORY.read_text(encoding="utf-8")
    for sentence in HISTORY_RECORD.sentences(page):
        opening = " ".join(sentence["text"].split()[:3])
        assert any(opening in p for p in plain), f"no claims row opens: {sentence['text']}"
    assert len(rows) >= len(HISTORY_RECORD.sentences(page))


def test_history_trace_table_is_current():
    """R-18: work-packages/WP37-rounds/trace.md is the table derived from the page and the record
    (uv run python scripts/history_record.py --trace); every sentence has a kind."""
    entries = HISTORY_RECORD.load()
    page = HISTORY.read_text(encoding="utf-8")
    table = HISTORY_RECORD.trace_table(page, entries)
    assert HISTORY_RECORD.TRACE.read_text(encoding="utf-8") == table
    for sentence in HISTORY_RECORD.sentences(page):
        kinds, *_ = HISTORY_RECORD.classify(sentence, entries)
        assert set(kinds) <= {"sourced", "link", "team-account", "page"}


def test_history_sentences_are_split_and_classified_from_the_record():
    page = (
        '<main><p>First, in our own account, a claim. <a href="https://x.org/a">Linked</a> '
        "work (2020). We perform things.</p><footer></footer></main>"
    )
    entry = {"url": "https://x.org/a", "claim": "sourced", "id": "2020-a", "special_case": False}
    got = HISTORY_RECORD.sentences(page)
    assert [s["text"] for s in got] == [
        "First, in our own account, a claim.",
        "Linked work (2020).",
        "We perform things.",
    ]
    assert got[1]["hrefs"] == ["https://x.org/a"]
    assert HISTORY_RECORD.classify(got[0], [entry])[0] == ["team-account"]
    assert HISTORY_RECORD.classify(got[1], [entry])[0] == ["sourced"]
    assert HISTORY_RECORD.classify(got[2], [entry])[0] == ["team-account"]


def _link_checker():
    return _load_script("check_history_links")


def test_link_checker_reads_the_record_and_classifies_answers(monkeypatch, tmp_path):
    """The network check reads the record (offline here: the fetch is mocked) and reports ok,
    blocked (403 or 429) and FAIL; the page's own links are parsed from its prose."""
    import urllib.error

    checker = _link_checker()
    entries = HISTORY_RECORD.load()
    assert checker.record_urls(entries) == [e["url"] for e in entries]
    assert set(checker.external_links(HISTORY)) <= {e["url"] for e in entries}

    answers = {"https://a.org/": ("ok", 200), "https://b.org/": ("blocked", 403)}
    rows = checker.check(
        ["https://a.org/", "https://b.org/", "https://c.org/"],
        fetch=lambda u: answers.get(u, ("FAIL", 404)),
    )
    assert rows == [
        ("https://a.org/", "ok", 200),
        ("https://b.org/", "blocked", 403),
        ("https://c.org/", "FAIL", 404),
    ]

    class _Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake(code):
        def opener(request, timeout=0):
            if code is None:
                return _Response()
            raise urllib.error.HTTPError(request.full_url, code, "x", {}, None)

        return opener

    for code, expect in (
        (None, ("ok", 200)),
        (403, ("blocked", 403)),
        (429, ("blocked", 429)),
        (404, ("FAIL", 404)),
    ):
        monkeypatch.setattr(checker.urllib.request, "urlopen", fake(code))
        assert checker.status("https://a.org/") == expect

    page = tmp_path / "p.html"
    page.write_text(
        '<a href="https://z.org/1">x</a><a href="./">y</a><a href="https://z.org/1">z</a>',
        encoding="utf-8",
    )
    assert checker.external_links(page) == ["https://z.org/1"]


@pytest.mark.slow
def test_history_page_links_resolve_over_the_network():
    """Network variant: every link of the page's prose answers 2xx or 3xx, or is blocked to
    automated requests (open it in a browser); none is dead. A dead link (a 4xx answer) fails;
    a host outage (a 5xx answer or a timeout, the UPenn repository on 2026-11-15) is reported and
    does not fail, since a release gate cannot depend on a third party's uptime; the dead-link
    check runs on every CI run and the outage list is read by the driver.
    Run: pytest -m slow -k history."""
    checker = _link_checker()
    rows = checker.check(checker.external_links(HISTORY))
    failed = [(u, c) for u, label, c in rows if label == "FAIL"]
    dead = [(u, c) for u, c in failed if isinstance(c, int) and 400 <= c < 500]
    outages = [(u, c) for u, c in failed if (u, c) not in dead]
    if outages:
        print("history page links unreachable now (not dead):", outages)
    assert not dead, dead


#: the page's word bound. WP37 closing unit 2: 406 words before it, 397 after. On 2026-11-15 the
#: supervisor set 1,000 words as guidance ("the 1000 word is a guidance not a hard requirement"),
#: then made the page an essay in its own right ("we can treat this as an essay in its own right
#: that stands in contrast to the academic work cited which cannot capture lived experience and
#: grey literature"; "2000 is generous and once you have a full draft we can go back and carve it
#: down to ensure everyone word and reference earns its place"). The bound catches an accidental
#: doubling, no more.
WORDS_CEILING = 2000


def test_history_page_is_one_screen_in_the_root_page_register():
    """WP37: a stand-alone page, light and dark like the root page, no script; since WP52 an essay,
    bounded only against an accidental doubling."""
    raw = HISTORY.read_text(encoding="utf-8")
    assert "<script" not in raw.lower()
    assert "prefers-color-scheme: dark" in raw
    assert '<link rel="icon" href="data:,">' in raw
    assert "<h1>History and acknowledgements</h1>" in raw
    assert 250 <= len(_history_text().split()) <= WORDS_CEILING


def test_history_page_is_linked_from_the_root_page_and_links_resolve():
    """The root page links to it once; its internal links resolve; its external links are plain
    absolute https URLs (the network check is scripts/check_history_links.py)."""
    assert html_links(SITE / "index.html").count("history.html") == 1
    seen = set()
    for href in html_links(HISTORY):
        if href.startswith("data:"):
            continue  # the empty icon
        if is_external(href):
            parts = urlparse(href)
            assert parts.scheme == "https" and parts.netloc and " " not in href, href
            assert href not in seen, f"duplicate external link {href}"
            seen.add(href)
            continue
        target, _ = urldefrag(href)
        if not target:
            continue
        route = _resolve_site_href("/history.html", target)
        assert _site_file_for(route, SITE) is not None, f"history.html: {href} does not resolve"


_BANNED = (
    r"crypto",
    r"token",
    r"blockchain",
    r"smart contract",
    r"web3",
    r"\bdao\b",
    r"\bdefi\b",
    r"\bnft\b",
)


def test_history_page_uses_no_cryptocurrency_or_web3_vocabulary():
    """WP37 register rule: the page's own words avoid it (a linked source's title may carry it)."""
    text = _history_text().lower()
    for banned in _BANNED:
        assert not re.search(banned, text), banned
    # the sentence on the team's backgrounds is dropped (the supervisor, 2026-11-13)
    assert "backgrounds" not in text


def test_history_page_credits_the_fourteen_named_people():
    text = _history_text()
    for name in (
        "Markus Koch",
        "Danilo Bernardineli",
        "Rohan Mehta",
        "Joshua Jodesty",
        "Jamsheed Shorish",
        "Kris Paruch",
        "Penland",
        "Jakob Hackel",
        "Emanuel Lima",
        "Andrew Clark",
        "Sean McOwen",
        "Carolina Riascos-\u00c1lvarez",
        "Matthew Barlin",
        "Zeke Medley",
    ):
        assert name in text, name


def test_history_page_marks_the_team_account_and_credits_cadcad_to_its_contributors():
    """WP37 W3 decisions as revised by the supervisor on 2026-11-14 (WP52-decisions.md): the
    page does not say "in our own account" ("stuff we say is by definition in our own account"); the
    team's account is marked in the record and the trace, not in the prose. cadCAD is the work of
    its contributors (19 on GitHub, the supervisor 2026-11-13), the names those AUTHORS.txt
    gives."""
    text = _history_text()
    assert text.count("our own account") + text.count("the same account") == 0
    assert "cadCAD is the work of 19 contributors" in text
    assert "implemented" not in text
    raw = HISTORY.read_text(encoding="utf-8")
    assert "https://github.com/cadCAD-org/cadCAD/graphs/contributors" in raw
    assert text.count("Barlin") == 1


def test_history_page_follows_the_supervisors_wording_rulings():
    """WP37 decisions, the last entries govern: the firm's description and the activities sentence
    verbatim; Generalized Dynamical Systems without 'Part I'; the Applied Network Science journal
    paper cited in place of the preprint; Carolina by name only (no link on any person's name);
    one merged paragraph for the work on client projects that cannot be named and the projects
    cleared for public release."""
    text = _history_text()
    raw = HISTORY.read_text(encoding="utf-8")
    assert "contract research and engineering firm" in text
    assert (
        "We perform requirements, architecture, design, simulation and analysis for clients, "
        "all software-defined, studying the spaces of feasible designs of their systems under "
        "uncertain, strategic and adversarial users."
    ) in text
    assert "Part I" not in text and "generalized" not in text.lower().replace(
        "generalized dynamical systems", ""
    )
    assert "https://doi.org/10.1007/s41109-020-0254-9" in raw
    assert "1807.00955" not in raw
    assert "Zixuan Zhang" in text and "Victor Preciado" in text
    assert "CarolinaRiascos" not in raw and "linkedin" not in raw.lower()
    assert "worked on client projects we cannot name" in text
    assert "cannot describe here" in text
    for ref in ("gds-axelrod", "10.1007/s10614-023-10445-9", "dynamical-block-diagrams"):
        assert ref in raw, ref
    # the "cleared for public release" aside is gone (the supervisor, 2026-11-14: it made readers
    # think about the setting more than they would have); the two public items stay
    assert "cleared for public release" not in text and "algorithmic debt market" in text
    assert "workshop in Edinburgh (ICMS), October 2024" in text


def test_history_page_follows_the_scope_order_and_the_closing_unit_rulings():
    """WP37 closing unit (the supervisor's standing rulings, WP37-decisions.md): the scope's six-
    part order (the firm today before the special cases, no closing phrase); the back link to the
    method at the top as well as the footer; the bridge from geometric programs to the paper; the
    Penland and Clark sentences as ruled, their team-account clauses marked in the trace."""
    raw = HISTORY.read_text(encoding="utf-8")
    text = _history_text()
    main = raw[raw.index("<main>") :]
    assert (
        main.index('<a href="./">')
        < main.index("<h1>")
        < main.index("The people and the lineage of this work")
    )
    assert raw.count('<a href="./">') == 2  # top and footer
    assert "With computers, fast but with confidence" not in text
    order = (
        "Before the firm",
        "cadCAD",
        "Jamsheed",
        "serves on",
        "client projects we cannot name",  # Hackel is also named earlier, on the 2024 paper
    )
    positions = [
        text.index(m, text.index("Before the firm") if m != "Before the firm" else 0) for m in order
    ]
    assert positions == sorted(positions), positions
    # the opening sentence's link to the record was dropped on the supervisor's word (2026-11-15)
    assert 'href="#record">long-running endeavour' not in raw
    assert 'posynomial like <a href="paper/">this paper</a>' in raw
    assert (
        "Andrew \u201cOctopus\u201d Penland led workshops on MAIDs, GDS and cadCAD "
        "under a contract with BlockScience (2024)."
    ) in text
    assert "research engineer" not in text
    assert (
        "Andrew Clark wrote with Alexander Mihailov and Zargham a community-currency model "
        "(2023), developed with the Red Cross and Grassroots Economics, which applied related "
        "methods in modeling, simulation and analysis."
    ) in text
    entries = HISTORY_RECORD.load()
    for sentence in HISTORY_RECORD.sentences(raw):
        if (
            "under a contract with" in sentence["text"]
            or "applied related methods" in sentence["text"]
        ):
            kinds, _, marked, _, _ = HISTORY_RECORD.classify(sentence, entries)
            assert marked and "team-account" in kinds, sentence["text"]


def test_punch_list_covers_post_release_checks():
    text = PUNCH_LIST.read_text(encoding="utf-8")
    for route in LIVE_ROUTES:
        assert f"`{route}`" in text, route
    assert "PyPI" in text and "release notes" in text.lower()
    assert "stable reference keys" in text, "the deferred paper-reference item stays recorded"


def test_stage_review_pages_follow_the_live_routes():
    spec = importlib.util.spec_from_file_location("_stage_site", ROOT / "scripts" / "stage_site.py")
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    assert tuple(mod.REVIEW_PAGES) == ("/", *(f"/{r}" for r in LIVE_ROUTES))


# --- the site workflows (WP65 specification, 3.5) ---------------------------------------------


def _workflow(name: str) -> dict:
    wf = load_yaml(ROOT / ".github" / "workflows" / name)
    # PyYAML reads the key `on` as boolean True.
    wf["on"] = wf.pop("on", wf.pop(True, None))
    return wf


def _step_text(job: dict) -> str:
    return " ".join(str(s.get("uses", "")) + " " + str(s.get("run", "")) for s in job["steps"])


def test_site_workflow_composes_and_never_deploys():
    wf = _workflow("site.yml")
    assert set(wf["on"]) == {"workflow_call", "workflow_dispatch"}, "never a push or a tag"
    assert set(wf["on"]["workflow_call"]["outputs"]) == {"slot", "pin"}
    assert wf["permissions"] == {"contents": "read"}
    assert set(wf["jobs"]) == {"compose"}
    job = wf["jobs"]["compose"]
    assert job["runs-on"] == "ubuntu-24.04"
    assert set(job["outputs"]) == {"slot", "pin"}
    text = _step_text(job)
    for needle in (
        "actions/checkout",
        "astral-sh/setup-uv",
        "uv sync --locked",
        "actions/cache",
        "uv run python scripts/assemble_site.py --out _site --summary",
        "assemble_site: slot ",
        "actions/upload-pages-artifact",
    ):
        assert needle in text, needle
    checkout = next(s for s in job["steps"] if "actions/checkout" in s.get("uses", ""))
    assert checkout["with"]["fetch-depth"] == 0
    upload = next(s for s in job["steps"] if "upload-pages-artifact" in s.get("uses", ""))
    assert upload["with"]["path"] == "_site"
    for absent in ("pytest", "deploy-pages", "myst", "--strict-slot", "--paper"):
        assert absent not in text, absent
    raw = (ROOT / ".github" / "workflows" / "site.yml").read_text(encoding="utf-8")
    assert "pages: write" not in raw and "environment" not in raw
    assert "refs/tags/" not in raw and "ref_type" not in raw


def test_pages_deploy_workflow_is_called_only():
    wf = _workflow("pages-deploy.yml")
    assert set(wf["on"]) == {"workflow_call"}
    assert set(wf["on"]["workflow_call"]["outputs"]) == {"page_url"}
    assert set(wf["jobs"]) == {"deploy"}
    job = wf["jobs"]["deploy"]
    assert job["runs-on"] == "ubuntu-24.04"
    assert job["permissions"] == {"pages": "write", "id-token": "write"}
    assert job["environment"]["name"] == "github-pages"
    assert job["environment"]["url"] == "${{ steps.deployment.outputs.page_url }}"
    assert job["concurrency"] == {"group": "pages", "cancel-in-progress": False}
    assert len(job["steps"]) == 1
    step = job["steps"][0]
    assert "actions/deploy-pages@" in step["uses"] and step["id"] == "deployment"
    assert job["outputs"]["page_url"] == "${{ steps.deployment.outputs.page_url }}"
    raw = (ROOT / ".github" / "workflows" / "pages-deploy.yml").read_text(encoding="utf-8")
    assert "refs/tags/" not in raw and "ref_type" not in raw
    groups = [
        p.name
        for p in (ROOT / ".github" / "workflows").glob("*.yml")
        if re.search(r"group:\s*pages\b", p.read_text(encoding="utf-8"))
    ]
    assert "pages-deploy.yml" in groups and "site.yml" not in groups


# --- the full build ----------------------------------------------------------------------------


@pytest.mark.slow
def test_assembled_layout(assembled):
    for rel in ("index.html", "docs/index.html", "paper/index.html"):
        assert (assembled / rel).is_file(), rel
    assemble_site, paper_abstract = _script("assemble_site"), _script("paper_abstract")
    assert (assembled / "index.html").read_text(encoding="utf-8") == assemble_site.root_page(
        assemble_site.Slot("abstract")
    )
    for name in sorted(BUILT_IMAGES):
        assert (assembled / name).stat().st_size > 10_000, name
    assert not (assembled / "figure1.png").exists(), "the paper's Figure 1 left the root page"
    assert (assembled / "paper" / "index.html").read_text(
        encoding="utf-8"
    ) == paper_abstract.render(), "/paper/ is the abstract page"
    assert sorted(p.name for p in (assembled / "paper").iterdir()) == ["index.html"]


def test_assembled_site_carries_the_history_page(assembled):
    """The assembled page is the hand-written prose alone; the record is not rendered (the
    supervisor, 2026-11-15). The composer adds the public-link metadata to the head and nothing
    to the body."""
    built = (assembled / "history.html").read_text(encoding="utf-8")
    assert built == _script("assemble_site").history_page()
    source = HISTORY.read_text(encoding="utf-8")
    assert built.split("</head>", 1)[1] == source.split("</head>", 1)[1]
    assert built.split("<style>", 1)[1] == source.split("<style>", 1)[1]
    assert HISTORY_RECORD.MARKER not in built and 'id="record"' not in built


def test_every_link_in_the_assembled_site_resolves(assembled):
    expected = punch_list_urls()
    base = urlparse(PUBLIC_URL).path
    problems = []
    # In the abstract slot every citation of the paper lands on paper/, which exists.
    for page in assembled.rglob("*.html"):
        rel_url = "/" + page.relative_to(assembled).as_posix()
        page_url = rel_url[: -len("index.html")] if rel_url.endswith("index.html") else rel_url
        for href in html_links(page):
            if href.startswith(("#", "mailto:", "data:", "javascript:")):
                continue
            if is_external(href):
                if href.startswith(PUBLIC_URL) and href not in expected:
                    target = _site_file_for(urlparse(href).path, assembled)
                    if target is None:
                        problems.append((rel_url, href))
                continue
            target_path, _ = urldefrag(href)
            if not target_path:
                continue
            route = _resolve_site_href(page_url, target_path)
            if not route.startswith(base):
                continue
            if _site_file_for(route, assembled) is None:
                problems.append((rel_url, href))
    assert not problems, problems[:20]


def test_math_markers_in_built_pages(assembled):
    html = (assembled / "docs" / "theory" / "index.html").read_text(encoding="utf-8")
    assert 'class="arithmatex"' in html
    assert "mathjax@" in html
    for page in source_pages():
        if re.search(r"\$[^$\n]+\$", page.read_text(encoding="utf-8")):
            rel = page.relative_to(DOCS).with_suffix("").as_posix()
            built = (assembled / "docs" / rel / "index.html").read_text(encoding="utf-8")
            assert 'class="arithmatex"' in built, f"{rel}: inline math is not rendered"


@pytest.mark.slow
def test_no_world_lines_in_built_pages(assembled):
    for html in (assembled / "docs").rglob("index.html"):
        assert "world-line" not in html.read_text(encoding="utf-8"), html


def test_citations_render_and_further_reading_lists_the_references(assembled):
    html = (assembled / "docs" / "further-reading" / "index.html").read_text(encoding="utf-8")
    assert "[@" not in re.sub(r"<code.*?</code>", "", html, flags=re.S)
    assert "<ol" in html or '<li id="' in html or "references" in html.lower()
    for key_text in ("Boyd", "Hoburg"):
        assert key_text in html, key_text


def test_api_reference_renders_every_public_name(assembled):
    html = (assembled / "docs" / "api-reference" / "index.html").read_text(encoding="utf-8")
    for name in CONTRACT["package"]["public_names"]:
        assert f"tradespace.{name}" in html, name
    assert "doc-class" in html and "doc-function" in html


def test_generated_pages_in_the_build(assembled, generated_dir):
    for name in CONTRACT["docs"]["generated_pages"]:
        stem = name[: -len(".md")]
        assert (assembled / "docs" / "generated" / stem / "index.html").is_file()
    # OD1: derivations and verification are the paper's build, not the docsite's
    # the glossary page and the figures the pages embed
    assert sorted(p.name for p in (assembled / "docs" / "generated").iterdir()) == [
        "figures",
        "glossary",
    ]
    for name in CONTRACT["derivation"]["generated_pages"]:
        assert (generated_dir / name).is_file(), "built by the assemble step into the given dir"
        assert not (ROOT / "docs" / "generated" / name).exists()


# --- R-26: nothing refers to removed content ----------------------------------------------------

# Moved or removed content, as the patterns a reference to it would match.
REMOVED_REFERENCES = {
    "moved file names": r"\b(?:method|literature|why-and-how|preconditioning|case)\.md\b",
    "moved routes": r"docs/(?:method|literature|why-and-how|preconditioning|case|limitations)/",
    "generated pages under the docsite": r"generated/(?:derivations|verification)",
    "the Mathematics page": r"\]\(\s*method|see Mathematics|Mathematics page|\[Mathematics\]",
    "lemma tags": r"\bL(?:1[0-4]|[1-9])\b",
    "the world key": r"world-line|^world:|\bworld line\b",
}


def _refs(text: str) -> list[str]:
    found = []
    for label, pattern in REMOVED_REFERENCES.items():
        if re.search(pattern, text, re.M | re.I if label != "lemma tags" else re.M):
            found.append(label)
    return found


def test_r26_docsite_sources_refer_to_no_removed_content():
    problems = {
        p.relative_to(DOCS).as_posix(): _refs(p.read_text(encoding="utf-8")) for p in source_pages()
    }
    assert {k: v for k, v in problems.items() if v} == {}


def test_r26_root_page_navigation_and_site_scripts_refer_to_no_removed_content():
    scanned = [
        SITE / "index.html",
        SITE / "paper" / "abstract.html",
        ROOT / "mkdocs.yml",
        ROOT / "scripts" / "assemble_site.py",
        ROOT / "scripts" / "stage_site.py",
    ]
    problems = {}
    for path in scanned:
        text = path.read_text(encoding="utf-8")
        if path.name == "mkdocs.yml":
            text = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
            assert "overrides" not in text and "world" not in text.lower(), path.name
        hits = [h for h in _refs(text) if h != "lemma tags"]
        if hits:
            problems[path.name] = hits
    assert problems == {}


def test_r26_route_lists_refer_to_no_removed_content():
    assert _refs("\n".join(LIVE_ROUTES)) == []
    assert _refs("\n".join(NAV_PAGES)) == []
    assert not any("derivations" in r or "verification" in r for r in LIVE_ROUTES)
    text = PUNCH_LIST.read_text(encoding="utf-8")
    section = text.split("## Post-release live checks", 1)[1]
    assert _refs(section.split("- Deferred", 1)[0]) == []


def test_r26_no_removed_pages_on_disk():
    for name in ("method", "literature", "why-and-how", "preconditioning", "case", "limitations"):
        assert not (DOCS / f"{name}.md").exists(), name
    assert not (ROOT / "overrides").exists()
    assert not (DOCS / "generated" / "derivations.md").exists()
    assert not (DOCS / "generated" / "verification.md").exists()


def test_r26_built_docsite_refers_to_no_removed_content(assembled):
    problems = {}
    for html in sorted((assembled / "docs").rglob("index.html")):
        hrefs = [h for h in html_links(html) if not is_external(h)]
        bad = [h for h in hrefs if _refs(urldefrag(h)[0])]
        if bad:
            problems[html.relative_to(assembled).as_posix()] = bad
    assert problems == {}
    for removed in ("method", "literature", "why-and-how", "preconditioning", "case"):
        assert not (assembled / "docs" / removed).exists(), removed
    assert not (assembled / "docs" / "generated" / "derivations").exists()
    assert not (assembled / "docs" / "generated" / "verification").exists()


@pytest.mark.slow
def test_bare_mkdocs_build_leaves_the_root_site_directory_alone(mkdocs_config, assembled):
    """O-4: the default ``site_dir`` is not the tracked root ``site/`` directory."""
    assert Path(mkdocs_config["site_dir"]).resolve() != SITE.resolve()
    assert (ROOT / mkdocs_config["site_dir"]).resolve() != SITE.resolve()
    sys.path.insert(0, str(ROOT / "scripts"))
    import assemble_site

    with assemble_site._build_lock():  # the default site_dir is shared by parallel runs
        subprocess.run(
            [sys.executable, "-m", "mkdocs", "build", "--strict", "-f", str(ROOT / "mkdocs.yml")],
            cwd=ROOT,
            check=True,
            capture_output=True,
        )
    assert (SITE / "index.html").is_file()
    assert (SITE / "paper" / "abstract.html").is_file()


# --- the figures and the code columns ------------------------------------------------------------


def _docs_line_length():
    """The one setting of the code column: ruff's ``line-length`` in ``docs/ruff.toml``, which
    formats the Markdown code blocks (a code line that fits the column at 1280 px)."""
    import tomllib

    return tomllib.loads((DOCS / "ruff.toml").read_text(encoding="utf-8"))["line-length"]


CODE_COLUMN = _docs_line_length()
FENCE = re.compile(r"^```[^\n]*\n(.*?)^```", re.M | re.S)


def _figures_module():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import build_figures

        return build_figures
    finally:
        sys.path.remove(str(ROOT / "scripts"))


def test_no_code_line_in_a_docsite_page_exceeds_the_column():
    """D2: the rendered column holds about 72 characters at 1280 px (measured in the browser pass),
    so no code line is longer; imports and comments are wrapped."""
    long_lines = {}
    for page in source_pages():
        for block in FENCE.findall(page.read_text(encoding="utf-8")):
            for line in block.splitlines():
                if len(line) > CODE_COLUMN:
                    long_lines.setdefault(page.name, []).append(line)
    assert long_lines == {}


def test_figures_are_few_captioned_and_in_both_colour_schemes():
    """D1: at most nine figures (WP18 OD2); each is a light and a dark image with the same alt text
    and one caption, directly below the code block that makes it."""
    bf = _figures_module()
    names = []
    for page in source_pages():
        text = page.read_text(encoding="utf-8")
        for name in re.findall(r"!\[[^\]]*\]\([^)\s#]*?([\w-]+)-light\.png#only-light\)", text):
            names.append(name)
            pair = re.findall(
                rf"!\[([^\]]+)\]\([^)\s#]*{name}-(light|dark)\.png#only-(?:light|dark)\)", text
            )
            assert sorted(k for _, k in pair) == ["dark", "light"], name
            assert pair[0][0] == pair[1][0] and len(pair[0][0].split()) >= 8, f"alt text: {name}"
            # the docs home repeats Getting started's Figure 1 as its preview and carries no number
            # of its own (the supervisor read and landed it so, 2026-11-14)
            number = "" if page.name == "index.md" else r"Figure \d+\. "
            assert re.search(
                rf"{name}-dark\.png[^\n]*\n<figcaption>{number}[^<]{{30,}}</figcaption>", text
            )
        assert [i for i, _ in bf.page_figures(page)] == sorted(i for i, _ in bf.page_figures(page))
    # the docs home repeats Getting started's Figure 1 as its preview (the supervisor, 2026-11-14:
    # "docs home needs a figure and a quickstart code block"); a repeated image is one figure
    assert 1 <= len(set(names)) <= bf.MAX_FIGURES == 12  # 10 until WP76's two figures
    assert len(names) - len(set(names)) <= 1
    assert {"first-fit", "three-terms", "tension-report", "log-plane"} <= set(names)
    assert any(n.startswith("adcs-") for n in names), "an example from the case, on the frozen data"


def test_figure_numbers_run_one_to_n_in_navigation_order(mkdocs_config):
    """The captions' numbers are the docsite's own sequence (the paper has its own figures and
    numbers): read in the navigation's order they are 1, 2, ... with none missing or repeated, so a
    figure added or removed on one page cannot leave a stale number on the next."""
    numbers = []
    for name in flatten_nav(mkdocs_config["nav"]):
        path = DOCS / name
        if path.exists() and path in source_pages() and name != "index.md":
            text = path.read_text(encoding="utf-8")
            numbers += [int(n) for n in re.findall(r"<figcaption>Figure (\d+)\.", text)]
    assert numbers == list(range(1, len(numbers) + 1)), numbers


def test_figure_build_runs_only_the_blocks_needed_for_images(tmp_path):
    bf = _figures_module()
    page = tmp_path / "example.md"
    page.write_text(
        "```python {.runnable}\nx = 2\n```\n"
        "```python {.runnable .no-figure}\nraise AssertionError\n```\n"
        "```python {.runnable}\nimport matplotlib.pyplot as plt\nplt.plot([x])\n```\n"
        "![plot](plot-light.png#only-light)\n"
        "```python {.runnable}\nraise AssertionError\n```\n",
        encoding="utf-8",
    )
    assert bf.build_page(page, tmp_path, schemes=("light",)) == [tmp_path / "plot-light.png"]


def test_figure_build_rejects_a_stale_image(tmp_path, monkeypatch):
    bf = _figures_module()
    page = tmp_path / "example.md"
    page.write_text(
        "```python {.runnable}\npass\n```\n![plot](plot-light.png#only-light)\n", encoding="utf-8"
    )
    (tmp_path / "plot-dark.png").touch()
    monkeypatch.setattr(bf, "build_page", lambda page, out: [out / "plot-light.png"])
    with pytest.raises(ValueError, match=r"missing figures.*plot-dark"):
        bf.build(tmp_path, docs=tmp_path)


@pytest.mark.slow
def test_each_figure_is_produced_by_the_code_shown_above_it(assembled):
    """The builder checks each page's writes. Check the images served by that same build."""
    from PIL import Image

    bf = _figures_module()
    figures = assembled / "docs" / "generated" / "figures"
    embedded = {name for page in bf.pages_with_figures(DOCS) for _, name in bf.page_figures(page)}
    assert {p.name for p in figures.glob("*.png")} == {
        f"{name}-{scheme}.png" for name in embedded for scheme in ("light", "dark")
    }
    for name in embedded:
        images = {}
        for scheme in ("light", "dark"):
            im = Image.open(figures / f"{name}-{scheme}.png").convert("RGBA")
            assert min(im.size) > 150, (name, im.size)
            alpha = im.getchannel("A")
            assert alpha.getextrema()[1] == 255
            colours = {c for _, c in im.getcolors(1_000_000)}
            assert len(colours) > 20, f"{name}-{scheme} looks blank"
            images[scheme] = im.tobytes()
        assert images["light"] != images["dark"], name
    on_pages = set()
    for page in source_pages():
        on_pages |= set(
            re.findall(r"([\w-]+)-light\.png#only-light", page.read_text(encoding="utf-8"))
        )
    assert embedded == on_pages


# ---- the index page's images: Why, What --------------------------------------------------


class _Figures(HTMLParser):
    """The root page's figures: for each, its links, images (src, alt) and caption text."""

    def __init__(self) -> None:
        super().__init__()
        self.figures: list[dict] = []
        self._cap = False
        self._open = False

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "figure":
            self._open = True
            self.figures.append(
                {"class": d.get("class", ""), "a": [], "img": [], "cap": "", "cap_links": []}
            )
        elif self._open and tag == "a" and self._cap:
            self.figures[-1]["cap_links"].append(d.get("href"))
        elif self._open and tag == "a":
            self.figures[-1]["a"].append(d.get("href"))
        elif self._open and tag == "img":
            self.figures[-1]["img"].append((d.get("src"), d.get("alt")))
        elif self._open and tag == "figcaption":
            self._cap = True

    def handle_endtag(self, tag):
        if tag == "figcaption":
            self._cap = False
        elif tag == "figure":
            self._open = False

    def handle_data(self, data):
        if self._cap:
            self.figures[-1]["cap"] += data


def _index_figures():
    parser = _Figures()
    parser.feed((SITE / "index.html").read_text(encoding="utf-8"))
    return parser.figures


def test_index_has_a_figure_in_the_what_and_how_sections_in_that_order():
    text = (SITE / "index.html").read_text(encoding="utf-8")
    figures = _index_figures()
    # the supervisor's choice (WP28-decisions): the planted ternary is the story figure, and the
    # plain Why image is gone; after the recast of 2026-11-14 the ternary sits in the second
    # section (what) and, from WP51, the slices figure (three metric pairs by three views) in the
    # third
    # (how), where the paper's Figure 1 used to be; the first section carries none
    assert [f["class"].split()[0] if f["class"] else "" for f in figures] == ["why", "wide"]
    assert "story" in figures[0]["class"].split() and "slices" in figures[1]["class"].split()
    srcs = [f["img"][0][0] for f in figures]
    assert srcs == ["ternary-planted-light.png", "site-slices-light.png"]
    assert "figure1.png" not in text, "the paper's Figure 1 is no longer on the root page"
    sections = [m.start() for m in re.finditer("<section>", text)]
    assert len(sections) == 3
    ends = [*sections[2:], len(text)]
    for n, (f, start, end) in enumerate(zip(figures, sections[1:], ends, strict=True), start=2):
        pos = text.index(f["img"][0][0], start)
        assert pos < end, f"section {n}: the figure sits in its own section"
    assert text.index("ternary-planted-light.png") > sections[1], (
        "the why section carries no figure"
    )
    assert "<script" not in text.lower()


def test_index_images_have_alt_text_captions_and_full_size_links():
    figures = _index_figures()
    story, slices = figures
    assert [a for a in story["a"]] == ["ternary-planted-light.png", "ternary-planted-dark.png"]
    assert [i[0] for i in story["img"]] == ["ternary-planted-light.png", "ternary-planted-dark.png"]
    assert "constructed dataset" in story["cap"] and "three terms" in story["cap"]
    assert "numbered marker" in story["cap"]
    assert "each shaded region is where one term binds" in story["cap"]
    assert "characteristic point, where that term is strongest" in story["cap"]
    # G3: the ternary is the one view of the whole position space, of the table the slices cut
    assert "whole position space" in story["cap"]
    for meta in ("below", "above", "further down", "you "):  # no sentence about the page itself
        assert meta not in (story["cap"] + slices["cap"]).lower(), meta
    assert (
        story["cap"].count(". ") == 0
    )  # one sentence; the full-size line left on his ruling of 2026-11-15
    assert not any("why-regions" in i[0] for f in figures for i in f["img"])
    assert slices["a"] == ["site-slices-light.png", "site-slices-dark.png"]
    assert [i[0] for i in slices["img"]] == ["site-slices-light.png", "site-slices-dark.png"]
    for f in figures:
        assert all(alt and len(alt) > 60 for _, alt in f["img"]), "alt text names what is shown"
        assert len(f["cap"].strip()) > 40
    # the slices figure: the pairs, the three views, the held third metric and the three pieces
    for _, alt in slices["img"]:
        assert "three rows" in alt.lower() and "third metric" in alt and "median" in alt
    for word in ("at its median", "metric space", "log space", "chart"):
        assert word in slices["cap"], word
    # the pieces' colours and the characteristic points are explained in the prose above the figure,
    # not in the caption (his ruling of 2026-11-15: the caption was overloaded)
    page = (SITE / "index.html").read_text(encoding="utf-8")
    assert (
        "one curve whose" in page and "characteristic point" in page.split('class="wide slices"')[0]
    )
    # the construction lives in the documentation: no temperature, percentile or band on the page
    for word in ("temperature", "percentile", "band", "\u221a"):
        assert word not in slices["cap"], word
    assert slices["cap_links"] == [] and story["cap_links"] == []
    # the route to the construction is the lead paragraph before the doors
    lead = page.split('class="lead"')[1].split("</p>")[0]
    assert 'href="docs/examples/#the-synthetic-three-metric-case"' in lead
    assert "same dataset" in slices["cap"] and "full size" not in slices["cap"]
    for f in figures:  # plain links: each figure's link is the file the image shows
        assert [i[0] for i in f["img"]] == f["a"]
    # in the dark scheme the light twin is hidden (and the dark one shown), by CSS alone
    css = (SITE / "index.html").read_text(encoding="utf-8")
    assert "figure.why .only-dark { display: none; }" in css
    assert "figure.why .only-light { display: none; }" in css
    assert "figure.slices .only-dark { display: none; }" in css
    assert "figure.slices .only-light { display: none; }" in css


def test_assembled_index_images_exist_and_links_resolve(assembled):
    for f in _index_figures():
        for href in f["a"] + [i[0] for i in f["img"]]:
            assert (assembled / href).is_file(), href
            assert (assembled / href).stat().st_size > 10_000, href


# ---- the Why image generator ------------------------------------------------------------------


@pytest.fixture(scope="module")
def why_fit():
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_site_figures as bsf

    return bsf, bsf.fit_why()


def test_why_regions_partition_the_triangle_and_there_are_three_terms(why_fit):
    import numpy as np

    bsf, fit = why_fit
    assert fit["W"].shape == (3, 3) and np.allclose(fit["W"].sum(axis=1), 1.0, atol=1e-6)
    pts, reg = bsf.regions(fit, fit["spread"], n=120)
    assert np.allclose(pts.sum(axis=1), 1.0) and (pts > 0).all()  # inside the triangle
    assert set(np.unique(reg)) == {0, 1, 2}, "three regions, every one non-empty"
    # exact: each position is in the region of the term that is the largest affine piece there
    a = fit["W"] @ fit["colmean"] - fit["beta"]
    g = a + fit["spread"] * (np.log(pts) @ fit["W"].T)
    assert (g.argmax(axis=1) == reg).all()
    # the planar projection is the barycentric one: corners to corners, equal sides
    x, y = bsf.project([1, 0, 0], [0, 1, 0], [0, 0, 1])
    assert np.allclose(x, [0.5, 0, 1]) and np.allclose(y, [np.sqrt(3) / 2, 0, 0])


def test_why_labels_come_from_the_exponents(why_fit):
    import numpy as np

    bsf, fit = why_fit
    W = fit["W"]
    labels = {k: bsf.says(W[k]).replace("\n", " ") for k in range(3)}
    trade_all = [k for k in range(3) if labels[k] == "all three trade"]
    assert len(trade_all) == 1, labels
    assert (W[trade_all[0]] > bsf.BIG).all()
    for k in set(range(3)) - set(trade_all):
        big = [f"metric {j + 1}" for j in np.argsort(-W[k]) if W[k, j] > bsf.BIG]
        assert labels[k] == f"{big[0]} trades against {big[1]}", (labels[k], W[k])
    # the same words after permuting the metrics' names would follow the exponents, not a table
    assert bsf.says(np.array([0.1, 0.45, 0.45])) == "metric 2 trades\nagainst metric 3"
    assert bsf.says(np.array([0.3, 0.3, 0.4])) == "all three trade"
    assert bsf.colours(W)[trade_all[0]] == bsf.AMBER


@pytest.mark.slow
def test_why_figure_files_have_the_expected_size_and_no_overlay_by_default(tmp_path, why_fit):
    import inspect

    from PIL import Image

    bsf, fit = why_fit
    assert inspect.signature(bsf.build).parameters["lines"].default is False
    assert inspect.signature(bsf.draw).parameters["lines"].default is False
    plain = bsf.build(tmp_path / "plain", fit=fit)
    assert {p.name for p in plain.values()} == {
        "why-regions-light.png",
        "why-regions-dark.png",
    }
    for scheme, path in plain.items():
        with Image.open(path) as im:
            assert im.size == (round(bsf.FIGSIZE[0] * bsf.DPI), round(bsf.FIGSIZE[1] * bsf.DPI))
            assert im.mode == "RGBA" and im.getpixel((2, 2))[3] == 0, "transparent background"
        assert path.stat().st_size > 30_000, scheme
    # the default draws no line and no star; the option adds them (stars: one per term)
    import matplotlib.pyplot as plt

    fig = bsf.draw(fit, "light")
    ax = fig.axes[0]
    n_default = len(ax.collections)
    plt.close(fig)
    fig = bsf.draw(fit, "light", lines=True)
    ax = fig.axes[0]
    assert len(ax.collections) > n_default, "the option adds the contours and the stars"
    plt.close(fig)
    assert "--lines" in bsf.__doc__ and "off by default" in bsf.__doc__


@pytest.mark.slow
def test_story_figure_is_the_planted_table_with_the_overlay(tmp_path, why_fit):
    """The root page's story figure: the same planted fit as the Why image, drawn with lines."""
    bsf, fit = why_fit
    paths = bsf.build_story(tmp_path, fit=fit)
    assert {p.name for p in paths.values()} == {
        "ternary-planted-light.png",
        "ternary-planted-dark.png",
    }
    assert all(p.stat().st_size > 30_000 for p in paths.values())


def test_why_lines_overlay_is_the_fixed_total_function(why_fit):
    """Option on: at the total fixed, term k's exponent vector is where its own piece peaks."""
    import numpy as np

    bsf, fit = why_fit
    W = fit["W"]
    a = W @ fit["colmean"] - fit["beta"]
    comp = bsf.shares(fit, 1.0)
    assert np.allclose(comp.sum(axis=1), 1.0)
    # log V = s log L + f(c), exactly (the identity the overlay rests on)
    Y = np.exp(fit["U"] - fit["colmean"])
    f = (a + np.log(comp) @ W.T).max(axis=1)
    assert np.abs(np.log(Y.sum(axis=1)) + f - fit["logv"]).max() < 1e-8
    # each piece is largest at c = w_k among all c on the simplex (weighted vs arithmetic mean)
    rng = np.random.default_rng(0)
    c = rng.dirichlet(np.ones(3), size=2000)
    for k in range(3):
        wk = W[k]
        assert wk @ np.log(np.clip(wk, 1e-300, None)) >= (np.log(c) @ wk).max() - 1e-12


def _label_boxes(bsf, fit, scheme):
    """Each label's box in plane units (from the renderer), the regions' map and the triangle."""
    import matplotlib.pyplot as plt

    fig = bsf.draw(fit, scheme)
    ax = fig.axes[0]
    fig.canvas.draw()
    inv = ax.transData.inverted()
    boxes = {}
    for t in ax.texts:
        gid = t.get_gid() or ""
        if gid.startswith("why-label-"):
            bb = t.get_bbox_patch().get_window_extent(fig.canvas.get_renderer())
            (x0, y0), (x1, y1) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])
            boxes[int(gid.rsplit("-", 1)[1])] = (x0, y0, x1, y1, t.get_text(), t.get_fontsize())
    plt.close(fig)
    return boxes


@pytest.mark.slow
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_why_labels_lie_wholly_inside_their_own_region_and_do_not_overlap(why_fit, scheme):
    import numpy as np

    bsf, fit = why_fit
    boxes = _label_boxes(bsf, fit, scheme)
    assert set(boxes) == {0, 1, 2}
    for k, (x0, y0, x1, y1, text, size) in boxes.items():
        assert text.replace("\n", " ") == bsf.says(fit["W"][k]).replace("\n", " ")
        assert size >= 14.0, "legible when the page shrinks the image to a phone's width"
        # the box's corners, edge midpoints and a lattice inside it all fall in the label's region
        gx, gy = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(y0, y1, 9))
        top = gy / bsf.SQ3
        right = gx - top / 2.0
        left = 1.0 - top - right
        assert (top > 0).all() and (left > 0).all() and (right > 0).all(), (
            k,
            "inside the triangle",
        )
        reg = bsf.region_of(fit, fit["spread"], top, left, right)[0]
        assert (reg == k).all(), (k, "the label crosses a border")
    for i in range(3):
        for j in range(i + 1, 3):
            a, b = boxes[i], boxes[j]
            assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], (i, j)


@pytest.mark.slow
def test_why_label_placement_is_the_same_in_both_schemes(why_fit):
    bsf, fit = why_fit
    light, dark = _label_boxes(bsf, fit, "light"), _label_boxes(bsf, fit, "dark")
    assert light == dark


@pytest.mark.slow
def test_why_image_is_drawn_by_the_package_function(why_fit, monkeypatch):
    """WP18 R-3: one implementation, two consumers; no second projection in the script."""
    import matplotlib.pyplot as plt

    from tradespace import plotting

    bsf, fit = why_fit
    text = (ROOT / "scripts" / "build_site_figures.py").read_text(encoding="utf-8")
    assert "def project" not in text and "def place_labels" not in text
    calls = []
    real = plotting.plot_ternary
    monkeypatch.setattr(bsf, "plot_ternary", lambda *a, **k: calls.append(k) or real(*a, **k))
    plt.close(bsf.draw(fit, "dark", lines=True))
    assert len(calls) == 1 and calls[0]["lines"] is True and calls[0]["scheme"] == "dark"
    assert bsf.project is plotting._ternary_project


def test_site_does_not_import_a_ternary_package():
    text = (ROOT / "scripts" / "build_site_figures.py").read_text(encoding="utf-8")
    assert "import mpltern" not in text and "projection=" not in text
    assert "mpltern" not in (ROOT / "pyproject.toml").read_text(encoding="utf-8")


# ---- the slices figure (WP51) -----------------------------------------------------------------


def test_slices_figure_is_drawn_from_the_one_fit_of_fit_why(monkeypatch, tmp_path):
    """R-1: the root page's images come from one call of ``fit_why``; the figure never fits."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_site_figures as bsf

    import tradespace as hts

    fit = bsf.fit_why()

    def no_fit(*a, **k):
        raise AssertionError("the slices figure must not fit a second model")

    with monkeypatch.context() as m:
        m.setattr(hts.HyperbolicTradeSpace, "fit", no_fit)
        paths = bsf.build_slices(tmp_path, fit=fit)  # drawn from the given fit, without fitting
    assert {p.name for p in paths.values()} == {"site-slices-light.png", "site-slices-dark.png"}
    # build_all fits once and hands that fit to both figures
    calls, seen = [], []

    def counted():
        calls.append(1)
        return fit

    monkeypatch.setattr(bsf, "fit_why", counted)
    monkeypatch.setattr(bsf, "build_story", lambda out, fit=None: seen.append(fit) or {})
    monkeypatch.setattr(bsf, "build_slices", lambda out, fit=None: seen.append(fit) or {})
    monkeypatch.setattr(bsf, "build_preview", lambda out, fit=None: seen.append(fit) or {})
    bsf.build_all(tmp_path)
    assert len(calls) == 1 and seen == [fit, fit, fit]


def _pieces_at(bsf, fit, i, j, percentile):
    import numpy as np

    U = fit["U"]
    span = np.percentile(U, bsf.SLICE_SPAN, axis=0)
    (third,) = [m for m in range(3) if m not in (i, j)]
    hold = bsf.held_at(fit, third, np.percentile(U[:, third], percentile))
    return hold, bsf.slice_pieces(fit, i, j, hold, (span[:, i], span[:, j]))


def test_slices_are_the_fitted_surface_with_the_third_metric_at_its_median(why_fit):
    """Each drawn piece lies on the fitted surface (log V = 0) with the third metric at its
    median, led by its own term; the three panes of the figure show all three terms; and holding
    the third metric elsewhere changes which terms are drawn (a term enters or leaves)."""
    import numpy as np

    bsf, fit = why_fit
    assert bsf.SLICE_PAIRS == ((0, 1), (1, 2), (0, 2))
    W, beta = fit["W"], fit["beta"]
    shown = set()
    for i, j in bsf.SLICE_PAIRS:
        hold, pieces = _pieces_at(bsf, fit, i, j, 50)
        assert pieces, "the surface crosses the plane in view"
        for k, xy in pieces:
            xy = xy[~np.isnan(xy).any(axis=1)]
            u = np.tile(hold, (len(xy), 1))
            u[:, i], u[:, j] = xy[:, 0], xy[:, 1]
            phi = u @ W.T - beta
            assert np.abs(phi.max(axis=1)).max() < 1e-6, "on the surface, log V = 0"
            assert (phi.argmax(axis=1) == k).all(), "coloured by the term that leads there"
            shown.add(k)
    assert shown == {0, 1, 2}
    for i, j in bsf.SLICE_PAIRS:
        at = {p: {k for k, _ in _pieces_at(bsf, fit, i, j, p)[1]} for p in (20, 50, 80)}
        assert len({frozenset(v) for v in at.values()}) > 1, "the terms drawn change as it moves"


def test_the_planted_table_reaches_its_surface_with_about_a_tenth_beyond(why_fit):
    """Round 3: most designs lie on or just below the surface and about a tenth beyond it."""
    import numpy as np

    bsf, fit = why_fit
    assert bsf.PLANT == {"frontier_fraction": 0.7, "interior_scale": 0.25, "noise": 0.07}
    assert 0.05 < float((fit["logv"] > 0).mean()) < 0.15
    assert float(np.median(fit["logv"])) > -0.4, "the data lie close to the surface"


def test_slices_draw_nine_panes_with_one_surface_each_and_no_formula(why_fit):
    import matplotlib.pyplot as plt

    bsf, fit = why_fit
    assert fit["estimator"].temperature == bsf.TEMPERATURE == 50.0
    for scheme in ("light", "dark"):
        fig = bsf.draw_slices(fit, scheme)
        axes = [a for a in fig.axes if a.get_label() != "<legend>"]
        assert len(axes) == 9
        for ax in axes:
            assert ax.collections, "the designs near the held value are drawn"
            assert len(ax.lines) >= 1, "the surface is drawn in the term colours"
            assert "\u221a" not in ax.get_xlabel() + ax.get_ylabel()
        for ax in axes[2::3]:
            assert ax.get_ylabel() == "log V" and ax.get_xlabel().startswith("position along")
        plt.close(fig)


def test_the_terms_own_points_lie_on_the_surface_at_their_exponent_shares(why_fit):
    """The triangle's markers, taken to the surface along their rays: log V is 0 there, and the
    shares of the point (each metric in units of its typical size) are the term's exponents."""
    import numpy as np

    bsf, fit = why_fit
    pts = bsf.marker_points(fit)
    assert pts.shape == (3, 3)
    assert np.allclose(bsf._hard_logv(fit, pts), 0.0, atol=1e-9)
    shares = np.exp(pts - fit["colmean"])
    assert np.allclose(shares / shares.sum(axis=1, keepdims=True), fit["W"], atol=1e-9)


def test_ternary_and_slices_draw_each_term_with_the_same_number_colour_and_marker(why_fit):
    """The supervisor: the two figures' terms are numbered and coloured the same. Built from the
    one fit; the artists are inspected (the ternary's marker collections and number labels, the
    slices' legend handles and chart markers), not the pixels."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import to_rgba
    from matplotlib.markers import MarkerStyle

    bsf, fit = why_fit
    styles = bsf.term_styles(fit)
    assert [s[0] for s in styles] == [1, 2, 3]

    def shape_vertices(shape):
        m = MarkerStyle(shape)
        return m.get_path().transformed(m.get_transform()).vertices

    for scheme in ("light", "dark"):
        tern = bsf.draw(fit, scheme, lines=True)
        by_gid = {c.get_gid(): c for c in tern.axes[0].collections if c.get_gid()}
        labels = {t.get_gid(): t for t in tern.axes[0].texts if t.get_gid()}
        sl = bsf.draw_slices(fit, scheme)
        handles = sl.legends[0].legend_handles
        lines, points = handles[0::2], handles[1::2]
        chart = [a for a in sl.axes if a.get_label() != "<legend>"][2]
        chart_marks = [
            c for c in chart.collections if c.get_sizes().size and len(c.get_offsets()) == 1
        ]
        assert len(lines) == len(points) == len(styles) == len(chart_marks)
        for k, (number, colour, shape, _) in enumerate(styles):
            star = by_gid[f"ternary-star-{k}"]
            assert labels[f"ternary-star-label-{k}"].get_text() == str(number)
            assert (star.get_facecolor()[0] == to_rgba(colour)).all(), "ternary colour"
            assert (star.get_paths()[0].vertices == shape_vertices(shape)).all(), "ternary marker"
            assert lines[k].get_label() == f"term {number}"
            assert to_rgba(lines[k].get_color()) == to_rgba(colour), "slices line colour"
            assert points[k].get_marker() == shape, "slices legend marker"
            assert to_rgba(points[k].get_markerfacecolor()) == to_rgba(colour)
            assert (chart_marks[k].get_facecolor()[0] == to_rgba(colour)).all()
            assert (chart_marks[k].get_paths()[0].vertices == shape_vertices(shape)).all()
        plt.close(tern)
        plt.close(sl)


def test_the_held_metric_quantile_is_an_option_not_a_constant(why_fit):
    """His ruling of 2026-11-15 (WP51-decisions.md): the metric left out of a pair is held at a
    quantile the caller chooses, the median by default, and the row's title says which."""
    import matplotlib.pyplot as plt
    import numpy as np

    bsf, fit = why_fit
    assert bsf.held_label(0.5) == "its median"
    assert bsf.held_label(0.2) == "its 20th percentile"
    assert bsf.held_label(0.91) == "its 91st percentile"
    third = 2
    assert bsf.held_at(fit, third, 0.0, 0.2)[0] == np.quantile(fit["U"][:, 0], 0.2)
    titles = {}
    for q in (0.5, 0.2):
        fig = bsf.draw_slices(fit, "light", pairs=[(0, 1)], quantile=q)
        titles[q] = next(t.get_text() for t in fig.texts if "against" in t.get_text())
        plt.close(fig)
    assert titles[0.5].endswith("at its median") and titles[0.2].endswith("at its 20th percentile")
