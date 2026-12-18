# WP82 — Decisions: the 0.2 governance update (the bypass removal and WP78's gap items)

Supervisor: Michael Zargham (`mzargham`). Every answer below is his, quoted verbatim from the popup he answered; the
question is paraphrased. Branch `governance-bypass-removal`, cut from `dev` 7973fbd1 on 2026-11-17; the pull request
into `dev` opens after `dev` is merged into `main` for 0.1 (his word, below), for `danlessa` to review and merge.

## His ask (2026-11-17, evening, in the v0.2 session), verbatim

> if you wrap up the doc site work. i need you to go back and interrogate the governance change part of 0.2. i made
> some changes on dev as i am working on getting 0.1 out. you may need to make sure our governance changes in 0.2 have
> a PR that will actually clear. once dev goes into main for the 0.1 release i need PRs for the governance update and
> the documentation update for dev. to share with danilo and team

**Applied as.** The live settings read back conforming to `dev`'s declaration (61 fields, a local run). The bypass
removal was prepared first as one commit (2044e6ff: the declaration, the recorded fixture hand-edited to the declared
state, the local-only test turned around, `GOVERNANCE.md`, the code owners' page, the 0.2 changelog entry) and checked
(66 governance tests; the checker conforming on the fixture and in runner mode, one difference live until the ruleset
page changes; ruff clean). What a pull request into `dev` must clear, read from `dev`: `closes #n` or `small-fix`;
the template's five sections; a merge by a code owner who is not the author (the row binds with three code owners);
no test runs on a pull request into `dev`, the suite and the `controls` job run on the push after the merge. The
readiness note is in the sessions' shared notes folder (`0.2-pull-requests-readiness.md`).

## What the governance pull request carries (2026-11-17)

Asked whether the pull request carries the bypass removal only (his release line), the bypass plus gap items he names,
or waits for 0.1. His answer, verbatim:

> Bypass plus gap items

Asked which of WP78's gap items (`work-packages/WP78-rounds/gaps.md`) go in, any number of: the default workflow
permissions to read (gap 1, local-only); `controls` as a required status check on `main` (gap 3, runner-checked, so the
push to `dev` after the merge is red until the setting follows); a control on the governed files (amendment 2, the
mechanism a second question); the admissibility rows (gaps 4, 6, 7, documents only). His answer, verbatim:

> Workflow permissions to read,controls required on main,A control on the governed files,The admissibility rows

**Applied as.** All four, in this one pull request with the bypass removal. Gap 2 (the local-only fields: keep them,
a token with Administration (read), or the fields out of the declaration) was not offered and is not changed: the
default workflow permissions and the rulesets' bypass actors stay local-only. Gap 5 is WP79's; gap 8 names non-goals;
gap 9 is done.

## The mechanism for the governed files (2026-11-17)

Asked which of GitHub's mechanisms the declaration adopts for the governed files (a push ruleset restricting the
governed paths; CODEOWNERS path lines; a review rule with file patterns; CODEOWNERS lines plus a push ruleset), with
each one's reach, bypass and cost to direct commits on `dev` as the gaps readout lays them out. His answer, verbatim:

> CODEOWNERS lines plus a push ruleset

**Applied as.** `.github/CODEOWNERS` gains a line per governed path naming who approves a change to it (his principle
of 2026-11-17, 13:40: CODEOWNERS is the source of truth for authority); a push ruleset restricts pushes that touch the
governed paths, with a bypass list that keeps a code owner's direct commits to `dev` possible; the declaration gains the
fifth ruleset and the `control` field of each `governed_files` entry names both; `scripts/admissibility.py` reads the
path lines. Who the lines name and who the push ruleset's bypass is are the next two questions.

## The push ruleset's bypass list (2026-11-17)

Asked who is on the bypass list of the push ruleset on the governed files (always on; a pull request's merge is a push,
so with no bypass nobody could change a governed file): the Repository admin role (today him and Danilo; direct
commits to `dev` by an admin continue, anyone else changes governed files through a pull request an admin merges);
Maintain and above; an organisation team he names. His answer, verbatim:

> Repository admins

## Whom the CODEOWNERS path lines name (2026-11-17)

Asked whom the path lines name as the approvers of each governed file: him alone; him and Danilo (the admins,
matching the push ruleset's bypass); all three code owners written out per path. His answer, verbatim:

> All three code owners

**Applied as.** One line per governed path, each `@mzargham @danlessa @rororowyourboat`; the push ruleset
`governance-files` restricts pushes touching those paths with `RepositoryRole` 5 (Repository admin), mode `always`,
as its one bypass actor; the declaration's `control` field of every governed file names both. Who may approve is
the lines; who may push is the ruleset.

## Approval of the scope (2026-11-17)

Asked whether he approves `WP82-scope-of-work.md` at 19f64d5b for execution (the bypass removal; the four gap items;
the checker, fixture and tests following; the window written down; no setting changed by anyone but him, after the
merge; the Agent's defaults as one item). His answer, verbatim:

> Approved

Execution runs on `governance-bypass-removal`; the pull request waits for `dev` to be in `main` for 0.1.

## Execution (2026-11-17, evening)

Branch `governance-bypass-removal`, rebased onto `dev` 7b0d7cdf (the paper's route, WP79, landed there while the
package was scoped); content head 9fa94658. The live check on the branch, `uv run python scripts/check_repo_settings.py`,
reports five differences (six with Amendment 3's `general.delete_branch_on_merge`), which are the settings he
changes on GitHub. As first written they followed the merge, a runner-checked field first, so that the red window was
short; Amendment 4 (2026-11-19) moves the runner-checked ones before the merge, so there is no red window, and finds
that `general.delete_branch_on_merge` cannot be runner-checked (below), so it is local-only. Any Repository admin
(today `mzargham` and `danlessa`) does the sitting; issue #24 on the repository is its checklist. The sequence now:
after the declaration is approved in review, in one sitting before the merge of the governance pull request, an
admin applies

1. Settings, Rules, Rulesets: the `main-checks` ruleset's required status checks gain `controls` (runner-checked).
2. Settings, Rules, New push ruleset `governance-files`, enforcement active, "Restrict file paths" with the nine
   governed paths of the declaration, bypass list: Repository admin, always (runner-checked).

Then the merge of the governance pull request; no other push to `dev` happens between the settings and the merge, so
the push run after it compares the new declaration with settings already changed and is green. After the merge (the
first of them may also be set before it), the three local-only settings:

3. Settings, General, Pull Requests: "Automatically delete head branches" on (local-only; Amendment 3, Amendment 4).
4. Settings, Rules, Rulesets, `main-review`: remove the bypass actor (local-only).
5. Settings, Actions, General, Workflow permissions: read, and untick "Allow GitHub Actions to create and approve
   pull requests" (local-only).

6. A local run reads `conforming (70 fields)`; `--runner` reads `conforming (62 fields on the runner; 8
   local-only)`; a `--record tests/data/wp78` run replaces the hand-edited fixture with recordings (a follow-up
   commit).

The live lines on the branch before any of that, verbatim: `rulesets: expected ["dev", "governance-files",
"main-checks", "main-review", "paper"], found ["dev", "main-checks", "main-review", "paper"]`;
`rulesets.main-review.bypass_actors: expected [], found ["User:10465438:pull_request"]`;
`rulesets.main-checks.rules.required_status_checks.required_status_checks: expected ["admissibility", "controls",
"test (docs)", "test (fast)", "test (slow)"], found ["admissibility", "test (docs)", "test (fast)", "test (slow)"]`;
`actions.default_workflow_permissions: expected "read", found "write"`;
`actions.can_approve_pull_request_reviews: expected false, found true`; and, from Amendment 3,
`general.delete_branch_on_merge: expected true, found false`.

Decided during execution (the Agent's defaults, noted here): the bug and question rows name the form's required
fields as their machine side and the triaging code owner as their judged side; the judged rows cite the paragraph of
`CONTRIBUTING.md` or the section of `docs/code-owners.md` by name; the permissions test accepts a workflow whose own
line reads contents and writes issues or pull requests for its one job.

## The push ruleset on a public repository (2026-11-17, from the independent read)

GitHub's documentation offers push rulesets for "a private or internal repository"; this repository is public, and
the session could not tell from the API without creating one. Asked whether Settings, Rules, Rulesets, New ruleset
offers "New push ruleset" here (else CODEOWNERS lines alone, or a review rule on `dev`). His answer, verbatim:

> Yes, it is offered

The branch stands as built. The reviewer's other findings (the ordered settings list on the code owners' page as the
scope asks; three `GOVERNANCE.md` sentences; the index row's columns; the checker's branch test by target) are fixed in
the review's second pass, `WP82-review.md`.

## Acceptance (2026-11-17)

Asked whether he accepts WP82, delivered on `governance-bypass-removal` at a99e2ca2 with `WP82-review.md` recommending
acceptance (the declaration with the bypass removal and his four items; the fixture and the runner mode conforming; the
live run's five lines his post-merge settings account for; the fast suite 2,036 passed; the independent read's findings
fixed or dispositioned; the code owners' page captured). His answer, verbatim:

> Accepted

The pull request into `dev` opens after `dev` is in `main` for 0.1, for `danlessa` to review and merge; then his five
settings changes in the order under "Execution".

## Amendment 1: the versioning rule (2026-11-17, evening)

His words, in this order, verbatim:

> i recommend we also indicate that the governance update is the reason why this qualifies as an 0.2.0 rather than an
> 0.1.1 since documentation updates since didn't touch the optimizer just the documentation and the governance
> machinery

> i think we probably need to ensure we have explicit guidance and checks for semantic versioning. this also probably
> amounts to changes in the governance

Asked where the versioning rule lands (amend WP82: the rule, the surface record and the check join the 0.2 governance
pull request before it opens; its own package in 0.2; its own package after 0.2). His answer, verbatim:

> Amend WP82

**Applied as.** Amendment 1 of `WP82-scope-of-work.md` (goal G4, deliverables D-7 to D-10, requirements R-8 to R-10,
the Agent's defaults listed there), delivered on the governance branch before the pull request opens: a `## Versions`
section in `GOVERNANCE.md` (the patch, minor and major rule while the major is 0; the executable and the judged side;
the sentence that 0.2.0 is minor for the governance update with the package's code unchanged since 0.1.0); the public
surface as the record `tests/data/api_surface.json`, written by `scripts/api_surface.py` and held equal to the package
by `tests/test_api_surface.py`; the release check `scripts/release_checks.py version-kind` in `release.yml`'s
admissibility job, with its tests; the machine row and the judged part in `.github/RELEASE_ADMISSIBILITY.md`, the test
named in `.github/PR_ADMISSIBILITY.md`, the rule on the code owners' page, the changelog entry under `### Added`. The
secondary-rules list and the declaration are unchanged: the record is a record, not a rule.

## Amendment 2: the Dependabot route (2026-11-17, evening)

His sentence at about 20:50 EST, with a screenshot of the eight open Dependabot pull requests #4 to #11 (each "Review
required", 15 of 18 checks failing), verbatim:

> we're going to need to handle this stuff. in v0.2 if possible

The driver's finding: `.github/dependabot.yml` named no `target-branch`, so Dependabot's pull requests targeted
`main`, the default branch, and were judged as releases: the release `admissibility` job, the template-fields check and
the linked-issue check failed on each, while `controls` and the three test shards passed on every bump. Asked where
the Dependabot route lands (target branch `dev`, the labels, the bot's admissibility row, tests on its pull requests),
with the options "Amend WP82", "Own package in 0.2" and "After 0.2", his answer, verbatim:

> Amend WP82

At about 21:15 EST, verbatim:

> i also think we should extend our governance PR content to provide instructions for how dependabot PRs should be
> handled since it seems like they will be a common occurance (some of our dependencies are advancing rather quickly)

**Applied as.** Amendment 2 of `WP82-scope-of-work.md` (goal G5, deliverables D-11 to D-14, requirements R-11 to
R-13, the Agent's defaults and the "After the merge" steps listed there), delivered on the governance branch before
the pull request opens: `.github/dependabot.yml` targets `dev` with the `dependencies` label, minor and patch bumps
grouped weekly per ecosystem and a major on its own; a dependency row in `.github/PR_ADMISSIBILITY.md`, which the
linked-issue and fields checks of `scripts/admissibility.py` pass with a notice quoting it (the three conditions: the
bot, the label, the base `dev`), `pr-fields.yml` firing on `labeled` too; `test.yml` running lint, `controls` and the
fast shard on the bot's pull requests into `dev` and nothing on anyone else's; the route in `GOVERNANCE.md`'s
pull-request paragraph and the code owner's steps in `docs/code-owners.md`, "Dependency updates"; the changelog entry
under `### Changed`. `.github/dependabot.yml` is not added to the secondary rules (the reason is in the amendment's
defaults); the declaration, the fixture and the governed set are unchanged. The eight pull requests against `main` are
handled after the merge as the amendment says: "Check for updates" on the Dependabot page, the stale ones closed with a
one-line comment naming the route, each new one merged on its own by a code owner after the Tests workflow passes.

## Amendment 3: the gates prepared by command (2026-11-17, evening)

Two failures earlier in the evening. A release dry run of a content branch at version 0.1.0, pushed to `qc/release`, was
refused by the `tag` check: `v0.1.0` is on `main`'s merge commit and the package files had changed since it, so the
head was `taken`, the rule's answer to a released version with changed package files. The throwaway version bump
then made by hand set five of the six places the version is written and missed the contract document's quoted value;
`tests/test_interface_contract.py::test_r8_document_quotes_the_manifest` caught it.

His sentence at about 21:10 EST, verbatim:

> do we need to update how we do dry runs or how we prepare our code before dry runs so we don't have these kinds of
> errors in the future. in general i'd prefer to set up our processes to not fail the gate, than relax the gate

Asked where the release-preparation tooling lands (the one-command version bump, the gates runnable locally, the page
naming them), with the options "Own package in 0.2", "Amend WP82" and "After 0.2", his answer within minutes, verbatim:

> Amend WP82

At about 21:20 EST, verbatim:

> i am also seeing branch sprawl on github remote. another SOP we may need integrated into our governance work is
> making sure we're cleaning up after ourselves

**Applied as.** Amendment 3 of `WP82-scope-of-work.md` (goal G6, deliverables D-15 to D-18, requirements R-14 to
R-17, the Agent's defaults listed there), delivered on the governance branch. No gate is relaxed.
`scripts/release_checks.py bump <version> --changelog final|stub|none [--date]` writes the version in its six places
(`pyproject.toml`, `__version__`, `CITATION.cff`, the contract manifest and the two values its document quotes),
refreshes the lock and edits the changelog for a release or a dry run; `scripts/release_checks.py gates [--release]`
runs the Tests workflow's checks, the vocabulary, surface, settings and branch checks and, with `--release`, the
admissibility checks locally, one line each with a verdict, the step before a report, a push, a pull request or a dry
run; `scripts/release_checks.py branches` names a remote branch the rules do not account for. The branch rule is
`GOVERNANCE.md`, "Branches", with `delete_branch_on_merge = true` declared in `.github/governance.toml` (`[general]`,
since the key `repository` is the repository's name) and compared by the settings check from
`GET repos/{owner}/{repo}` on the runner; live it is `false` today, the sixth difference, item 5 of the post-merge list
under "Execution" above; the fixture's `repository.json` is recorded and edited to the declared value, 70 fields. The
dry-run step is "A dry run" on the code owners' page: a throwaway `bump <next version> --changelog stub` commit on
top of the head, `gates --release` green, pushed to `qc/release`, never merged, deleted after the run; the checklist's
row R2 says the same.

The runs. At the content head 312a16c2, `gates --release` reads 12 of 15 green and three refusals, each the correct
answer: `repository settings` (the six live differences, his post-merge list), `branches` (`origin/deps-2026-11`,
stray, with `qc/release` noticed as a dry-run branch left behind; both a code owner's to delete) and `tag`
(`v0.1.0 is taken: v0.1.0 is on 74e62fdaf256, which is not an ancestor of 312a16c2cc5a`, a content branch at a
released version). On a throwaway commit over it, `bump 0.2.0 --changelog stub` (seven files, `uv.lock` among them),
the same command reads `version: 0.2.0`, `tag: v0.2.0 is new`, `changelog --final` ok, `version-kind: 0.2.0 after
v0.1.0 is a minor release`, `pins` ok, the paper's mode ok: every release gate green; the commit was dropped. That
run also caught a test of this amendment that pinned the stub version instead of reading the current one; fixed in
the records commit.

## Records ride with the work they record (2026-11-17, about 21:45 EST)

Seeing five record-only commits on `dev` tonight (the driver log, the decisions files, the checklists, the board,
pushed under his identity as events happened), his question at about 21:43 EST, verbatim:

> so you are committing the notes from our conversation direct to dev?

Asked where the process records (the driver log, the decisions files, the checklists, the board) go from here, with
the options "Direct to dev, as now", "Batched pull request" and "With the work they record" (records ride in the
package's own pull request and nowhere else; between pull requests they live only in the working tree or outside the
repository), his answer at about 21:45 EST, verbatim:

> With the work they record

**Applied as.** No record-only commit to `dev` from here. Each package's records (its decisions file with his words,
its review, its rows in the index, the checklists it ticks, the board, the driver log's entries about it) land in
that package's pull request; between pull requests they are in the working tree or in the driver's notes outside the
repository. The five record commits of 2026-11-17 evening stay as history. The rule is one sentence in
`work-packages/README.md` ("Branching"); `GOVERNANCE.md`'s sentence on how a governed file is edited is about governed
files and is left as it is; `CLAUDE.md` is not edited. The times written in the driver's entries on `dev` for the
evening of 2026-11-17 after 20:45 EST run ahead of the clock by up to two hours (the entries' sequence is right; the
commit timestamps of 1f154885, eeab5201, faee0f9c, 068e79d9 and 924e253c are the record).

## Amendment 4: the test workflow on every pull request into dev (2026-11-19)

Asked which rule `dev` should have for the Tests workflow on a pull request into it, with the options "All shards, everyone", "Fast shard, everyone" and
"Fast, Dependabot only" (Amendment 2's rule). His answer, verbatim:

> Fast shard, everyone

On the cost and the red runs of a pull request whose declaration is ahead of the live settings, verbatim:

> i don't want red CI. just be judicious about when you push so we're not constantly locked up waiting on tests

Asked how far the day's work goes, verbatim:

> Plus mergeable PRs

**Applied as.** Amendment 4 of `WP82-scope-of-work.md` (goal G7, deliverables D-19 to D-21, requirements R-18 to R-20,
the Agent's defaults). `.github/workflows/test.yml`: every pull request into `dev`, a person's or Dependabot's, runs
lint and the Linux fast shard; the full set (fast, slow, docs) stays on pull requests into `main`; `controls` is
skipped on a pull request into `dev` (so no pull request is red for a declaration ahead of the live settings) and runs
on a push to `dev`, a pull request into `main`, the release's call and a dispatch; no clause on the actor remains.
Amendment 2's Dependabot-only rule and its actor gate are superseded. The settings sequence is reordered ("Execution"
above): the three runner-checked settings in one sitting before the merge, the two local-only ones after it, so the
push run after the merge is green. "No red CI" is read as a rule about the checks' answer, not about their number:
none of them is relaxed.

His question on the demo notebook's branch, put to him as: "Does the demo notebook's branch go up to GitHub? The
governance PR's branch rule says every remote branch besides main, dev and paper is an open pull request's head (or a
dry run or a bot's)." With the options "Local only for now", "Pushed, draft PR" and "Pushed, rule widened", his
answer, verbatim:

> Pushed, rule widened

His sentence on the settings changes, verbatim:

> can you put an issue in github detailing the settings changes in github. the task can be done by anyone with the
> relevant authorities in github not just me.

The driver opened issue #24 (https://github.com/DynamicalSystemsGroup/tradespace/issues/24) with the sequence. Recorded
beside it, from his screenshot of 2026-11-19 13:05: `danlessa` is now a maintainer of `tradespace` on PyPI.

**Applied as (the second part).** Three changes join the amendment (D-22 to D-24).

- `talk/*` branches. `GOVERNANCE.md`, "Branches", admits a fourth class: a `talk/*` branch holds the material of a talk
  or demo, does not merge into `dev`, and stays until a code owner deletes it. `scripts/release_checks.py branches`
  tolerates it and prints a notice (as for `qc/*`), with a case in `tests/test_release_checks.py`; the code owners'
  page line on the check says so.
- Issue #24. The code owners' page and "Execution" above name it as the checklist for the settings sitting and say any
  Repository admin does it.
- A correction by the driver. `GET repos/{owner}/{repo}` returns `delete_branch_on_merge` (and the `allow_*_merge`
  fields) only to callers with push access. Evidence: `gh api repos/DynamicalSystemsGroup/tradespace --jq
  .delete_branch_on_merge` as an admin prints `false` (the live value today), and the unauthenticated `curl -s
  https://api.github.com/repos/DynamicalSystemsGroup/tradespace | grep -c delete_branch` prints `0` (the field is
  omitted). The `controls` job's token has `contents: read`, so a runner check of the field would read null and turn
  the first push to `dev` after the merge red. `[general]` in `.github/governance.toml` is therefore `checked_on =
  "local"` with `local_reason = "GET repos/{owner}/{repo} returns delete_branch_on_merge only to callers with push
  access; the workflow token has contents: read"`; the field stays declared and a code owner's local run compares it.
  The runner count drops from 63 to 62 fields and the local-only count rises from 7 to 8 (70 in all);
  `tests/test_repo_settings.py` follows. The sequence of settings above is the result: two runner-checked before the
  merge, three local-only after it.

## Amendment 5: a code owner merges their own pull request into dev (2026-11-22)

The occasion: pull request #32 into `dev` was merged by its author, a code owner (`rororowyourboat`), and the merge
check failed on it ("merged by its own author, though another code owner exists"). The driver reported it to him with
the state of the three open pull requests. His words, verbatim:

> i am not super worried (yet) about codeowners merging their own code. i think its okay as long as they cannot tamper.
> though i know this is against our original plan but to be totally honest the friction was so high tha work ground to
> a halt. i still want a hard review gate on releases but i don't think we should have extra friction for merging into
> Dev. that observation needs to be documented and likely the rules both in the governance docs and the github config
> need to be reconciled to it. otherwise i just want to work on getting code merged into dev so we can prep a release

Put to him as: "Where should the rule change 'a code owner may merge their own pull request into dev' land, given that
PR #16 (the 0.2 governance update, issue #12) already rewrites the same governance files and merges first?" With the
options "Amendment 5 on #16", "New issue, PR after #16" and "Record now, change after 0.2", his answer, verbatim:

> Amendment 5 on #16

**The observation.** The rule of 2026-11-17 (a pull request into `dev` is merged by a code owner who is not its
author) bound from the day there were three code owners. Between 2026-11-18 and 2026-11-22 the three pull requests of
the 0.2 release (#15, #16, #18) stayed open with green checks and no merge; the one pull request that merged into `dev`
in that time (#32) merged against the rule.

**Applied as.** Amendment 5 of `WP82-scope-of-work.md` (goal G8, deliverables D-25 to D-27, requirements R-21 to R-23,
the Agent's defaults). Into `dev`, the merger is a code owner and may be the author; the merge check fails only on a
merge by someone who is not a code owner. The review by a second person is the release's: the `main-review` ruleset
(one approval, a code owner's review, no bypass) is unchanged, and GitHub does not count an author's approval of their
own pull request. "Cannot tamper" is read by the driver as the control this pull request already carries: the
`governance-files` push ruleset, under which a change to a governed file is pushed by a Repository admin. The paper's
rule (an approver who is not the author) is unchanged. No setting changes: the live `dev` ruleset (27471794) carries
the deletion and force-push rules only and never required a review, so the declaration is unchanged and issue #24's
sequence stands.

## Amendment 6: the push ruleset's bypass as a ratchet (2026-11-22)

The occasion: `rororowyourboat`'s comment on pull request #16
(https://github.com/DynamicalSystemsGroup/tradespace/pull/16#issuecomment-7085798854): the `governance-files` push
ruleset makes every edit of a workflow, a routine action-pin update included, wait for an admin, and he holds the
Maintain role. His word to the driver, verbatim:

> rohan just commented on this same concern. can you have a look at that. and use comments to direct him to the
> commits where we're adjusting this

The driver answered on the pull request with the commit of Amendment 5 and named two points as undecided
(https://github.com/DynamicalSystemsGroup/tradespace/pull/16#issuecomment-7086140104). The first was put to him as:
"Rohan objects on PR #16 that the `governance-files` push ruleset makes every governed-file edit admin-only, including
routine action-pin bumps in `.github/workflows/*.yml`; he has maintain access, not admin. What should the ruleset do?"
With the options "Keep as declared", "Workflows leave the ruleset", "Bypass widened to maintain" and "Drop the push
ruleset", his answer, in his own words, verbatim:

> let's declare a rachet. relax it for now so we can have the owners and maintainers bypass but once we have a stable
> governance structure we need to restrict its editing. that said we should also factor the code in such away that
> version bumps are not inside the governed set. that makes the changes far too frequent. the point of tightly
> controlled governed set is that once we pass the rachet it shouldn't need to be changed, and if it does need to be
> changed it should have friction

**Applied as.** Amendment 6 of `WP82-scope-of-work.md` (goal G9, deliverables D-28 to D-30, requirements R-24 and
R-25, the Agent's defaults). The bypass of `governance-files` is declared as a ratchet with two positions. Open, the
position declared and the one issue #24 now sets: the Maintain role (`RepositoryRole` 2) and Repository admins
(`RepositoryRole` 5), mode `always`. Closed: Repository admins only, the decision of 2026-11-17 ("Repository admins",
above). It closes once the governance structure is stable, by a change to the declaration, and does not reopen.
Version bumps leave the governed set before it closes. The roles read live on 2026-11-22 (`gh api
repos/DynamicalSystemsGroup/tradespace/collaborators`): admin `mzargham`, `danlessa`, `nick-phl-7`, `sayertindall`,
`furf8`; maintain `rororowyourboat`, `jshorish`. In the open position every listed collaborator bypasses, `jshorish`
among them (a paper approver, not a code owner), and the ruleset refuses a collaborator with write access only.

**Not decided here.** Where the refactor that takes version bumps out of the governed set is built (this pull
request or a package of its own), and the second point of the comment (independent review of substantive changes into
`dev`), which Amendment 5 answers for now by holding the independent review at the release.

## Amendment 7: the action pins outside the governed workflows (2026-11-22)

Asked where the refactor of Amendment 6 is built ("You said version bumps should be factored out of the governed set
(today the action pins live in `.github/workflows/*.yml`, a governed path). The ratchet is now open, so bumps are not
blocked. Where is that refactor built?"), with the options "In #16, before it merges", "Own issue, before 0.2" and
"Own issue, after 0.2", his answer, verbatim:

> In #16, before it merges

Asked which mechanism, with two designs laid out (A, the workflows leave the governed set and a governed record of
their pin-masked hashes takes their place, a check holding the workflows to it: detection on `dev`, refusal at the
release; B, the pins move into local composite actions and the workflows stay under the path restriction, the checkout
pin staying in them) and the options "A: masked hash record", "B: composite actions" and "A, plus required check on
dev", his answer, verbatim:

> B: composite actions

His word for the evening, verbatim:

> okay, the goal state i want for tonight is both the ammended scope for the governance update and a PR covering the
> changes per this design with Rohan tagged for a review request and comment in response to his comment pointing to
> the PR and the ammended scope the PR addresses. Can you plan for and hit that objective autonomously?

and, while the work ran:

> you can use the existing PR just comment on it to address the changes in scope

**The research spike** (2026-11-22, the driver's, read-only; sources by URL, none run on a runner):

- `pypa/gh-action-pypi-publish` is not wrapped. Its README ("Non-goals"): "Invoking `pypi-publish` from composite
  actions is unsupported. It is not tested. GitHub Runners have limitations and bugs in this case."
  (https://github.com/pypa/gh-action-pypi-publish#non-goals; the breakage is its issue #299).
- A composite action runs the pre and post steps of the actions it calls (the runner's ADR 1144,
  https://github.com/actions/runner/blob/main/docs/adrs/1144-composite-actions.md), so a wrapped cache or `setup-uv`
  still saves at the end of the job; a step's outputs are re-exported by `outputs.<name>.value`.
- An input passed as an empty string does not fall back to the called action's default (actions/runner#924,
  https://github.com/actions/runner/issues/924). The wrappers therefore pass only the inputs this repository's
  workflows set, each either required or empty by default upstream as well.
- Dependabot reads a composite action only in a directory named to it: `directory: /` covers `.github/workflows` and a
  root `action.yml` (https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference;
  dependabot-core#6704). Whether it moves the commit and its `# v` comment together in such a file is inferred from
  its updater, not stated in its documents.
- Reported by the spike and not built on: a same-repository reference `$/path` that needs no checkout, and workflow
  dependency lockfiles (`.github/workflows/actions.lock`). The driver has not verified either.

**Applied as.** Amendment 7 of `WP82-scope-of-work.md` (goal G10, deliverables D-31 to D-35, requirements R-26 to R-29,
the Agent's defaults). Eight actions are called through wrappers under `.github/actions/<owner>/<action>/`; three
stay pinned in the workflows (`actions/checkout`, `pypa/gh-action-pypi-publish`, `actions/deploy-pages`), each for a
stated reason. The design decisions inside his choice of mechanism were the driver's, on his word for the evening,
and are listed as the Agent's defaults of the amendment for his approval as one item.

## The defaults of Amendments 5, 6 and 7 approved (2026-11-22)

The driver's report of the evening listed the Agent's defaults of Amendments 5, 6 and 7 as one item for his approval.
His reply, verbatim:

> seems fine

Put to him as: "Does "seems fine" approve the agent's defaults of WP82 Amendments 5, 6 and 7 as one item (among them:
the wrappers under `.github/actions/` are not governed files, so a tampered wrapper is detected on dev by the `pins`
check and refused only at the release)?" With the options "Yes, approved" and "No, a general remark", his answer,
verbatim:

> Yes, approved

Still open, and his: the second point of `rororowyourboat`'s comment on pull request #16 (independent review of
substantive changes into `dev`).

## Amendment 8: `tylerdmace` a code owner (2026-11-29)

His words, verbatim:

> i am adding a collaborator. i just added tylerdmace on github he will be accepting the invite momentarily. i also
> need to make a commit on the governance PR that adds him as a codeowner so he can help clean up the repo
> configuration

And on the role, verbatim:

> i gave him maintain level permissions since he has devops skills including the ability to configure in github to
> match coded rules in the code

**Applied as.** `@tylerdmace` appended to the `*` line and to each of the nine governed files' lines of
`.github/CODEOWNERS` (the test of this repository's `CODEOWNERS` holds the governed lines equal to the `*` line); not
to `/paper/`. "The three code owners" in `governance.toml`, `GOVERNANCE.md`, `scripts/admissibility.py`,
`CHANGELOG.md` and the test now reads "the code owners". His permission response is recorded into the settings
fixture (`tests/data/wp78/collaborators__tylerdmace__permission.json`, live after he accepted: maintain), which
raises the checked fields from 70 to 71 (`tests/test_repo_settings.py`, `docs/code-owners.md`). The
invitation is at the Maintain role, which meets `[code_owners] minimum_permission = "write"`, and Maintain
(RepositoryRole 2) is on the `governance-files` push ruleset's bypass list, so he pushes governed-file changes
himself. Rulesets, Actions workflow permissions and Pages are settings GitHub gives to admins only: he edits their
declaration and an admin applies it, and his local run of `scripts/check_repo_settings.py` does not read the
admin-only fields (`[actions]`, the rulesets' `bypass_actors`). PyPI and TestPyPI ownership (`docs/code-owners.md`,
"Adding a code owner") is not given here; it is his to decide.

## Amendment 9: the push ruleset dropped (2026-12-18)

The occasion: `tylerdmace` asked an admin to do steps 1 to 3 of issue #24, merge #16, then do steps 4 to 6. In that
sitting, step 1 (`controls` required on `main-checks`) was applied through the API; step 2 was refused:
`POST repos/DynamicalSystemsGroup/tradespace/rulesets` with the declared `governance-files` payload returned HTTP 422,
"Source public repos cannot have push rules". The answer of 2026-11-17 ("Yes, it is offered", above) was about the
settings page; the API does not create one. Step 1 was reverted at once, since the `controls` job on `dev` compares
the live settings with `dev`'s declaration, which does not yet require `controls`; `dev`'s declaration read
`conforming (64 fields)` afterwards. Step 3 was not applied.

Asked "GitHub refuses push rulesets on public repositories, so the `governance-files` ruleset that #16 declares, and
that issue #24 step 2 creates, can't exist on tradespace. What should stand in for the push ruleset?", with the
options "Drop it, CODEOWNERS only", "Replace with a CI check", "Require PRs into dev" and "Make the repo private", his
answer, verbatim:

> Drop it, CODEOWNERS only

**Applied as.** Amendment 9 of `WP82-scope-of-work.md` (D-36 to D-38, R-30 and R-31). The ruleset leaves the
declaration; a governed file is approved by its `CODEOWNERS` line, whose review `main-review` requires at the release.

**What lapses with it.** The ratchet of Amendment 6 (it was the ruleset's bypass). The reading of Amendment 5 that
"cannot tamper" rests on the push ruleset: a code owner's self-merge into `dev` now rests on the review into `main`
alone. Amendment 7 stands. The second point of `rororowyourboat`'s comment (independent review of substantive changes
into `dev`) stays open, and his.

## The settings of issue #24 applied (2026-12-18)

At `tylerdmace`'s request, by `mzargham`'s account through the API. #16 merged (09b5f217, 23:53 UTC on 2026-12-17)
before steps 1 and 3 were applied, so the push run of `controls` on `dev` failed on the one runner-checked
difference (`main-checks` without `controls`); step 1 (`controls` required on `main-checks`) and step 3 (head
branches deleted on merge) were then applied and the run re-run, `controls` green. Step 2 is struck (Amendment 9).
Step 4 (`main-review` bypass list emptied; it held `User` 10465438, pull requests only) and step 5 (workflow
permissions read, approving reviews off) followed. Step 6: the local run on `dev` at 09b5f217 read
`conforming (66 fields)`, and `--record tests/data/wp78` replaced the hand-edited files with recordings; the one
change beyond timestamps is `rororowyourboat`'s permission, now admin (was write). Step 7 (Dependabot's check for
updates) is not done here; `tylerdmace` is reworking the Dependabot configuration.
