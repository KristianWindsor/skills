# Before → after examples

Each "before" is the kind of description a coding agent writes. Each "after" is the kind an experienced engineer rewrites it into. The examples are invented, but every pattern comes from real rewrites. They show shape: length, opening and what to keep. They're not templates and not sources of facts. Every claim and number in a real rewrite comes from the PR at hand, so don't copy section names or numbers from here.

Most rewrites of agent-written descriptions get shorter. A few get longer, because the original never said why the change matters or what reviewers are approving.

---

## 1. Trivial: one config entry (+3 lines)

**Before** (121 words):

```markdown
## Summary
This PR enables the `billing_v2` feature flag for Acme Corp as part of their beta.

## Changes
- `config/flags.yml`: adds `acme-corp` (org id 4417) to `billing_v2.allowlist`.

## Impact
- No deploy is needed; flags reload every 60 seconds.
- Only Acme Corp's users see the new billing page. Other orgs are unaffected.
- Rollback: remove the line.

## Testing
- `yamllint` passes.
- Flag unit tests pass locally.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

**After** (12 words):

```markdown
Turns on the new billing page for Acme Corp's beta. [SALES-812](https://example.atlassian.net/browse/SALES-812)
```

Every reviewer of this repo has approved dozens of these. The diff is three lines, and there's nothing to decide.

---

## 2. Small fix: one paragraph (+6/−1)

**Before**: 140 words under "Root cause", "Fix" and "Testing" headings, with a 20-line stack trace and a list of the serializer's fields.

**After** (44 words):

```markdown
Profile pages have returned a 500 for users without an avatar since #2210 made `avatar_url`
required in the serializer. This makes it optional again and falls back to initials, as the
mobile app already does. Added a test for a user with no avatar.
```

The problem with its cause, the fix and the evidence fit in three sentences. A reviewer doesn't need headings to find them.

---

## 3. Small diff, wide reach: say less, more carefully (+4/−1, 7 reviewers)

**Before** (310 words): explains how the migration runner opens connections, lists every existing migration it checked, quotes the database docs on transactional DDL, and walks through three local test runs step by step.

**After** (108 words):

```markdown
New database migrations now run inside a transaction, so one that fails halfway rolls back
instead of leaving the schema half-changed. That happened twice last quarter ([INC-118](…), [INC-131](…)).

**Impact:** existing migrations are unaffected. A migration that can't run in a transaction,
such as one that builds an index concurrently, must opt out with `transactional = False`.
The migration template shows how.

**Testing:** ran all 412 migrations from scratch on Postgres 16, and checked that a failing
migration leaves no partial changes behind.

**Alternative:** a lint rule that only warns. It's cheaper, but it wouldn't have prevented
either incident.
```

Seven people review a five-line change to how everyone writes migrations. They need the behavior change, what it asks of them, the evidence and the obvious alternative, and nothing else. Bold labels give it structure without headings.

---

## 4. Medium: lead with the consequence (+180/−40, 4 reviewers)

**Before** (610 words) opens like this:

```markdown
## Problem

`CheckoutErrorRate` is the Prometheus rule that fires when the checkout service's 5xx count
exceeds the threshold in `alerts.yaml` (currently 50/min, evaluated over 1m). The rule routes
to the `payments-critical` receiver, which pages through PagerDuty and posts to …

## What changes
- **Rule:** replace `sum(rate(http_requests_total{code=~"5.."}[1m]))` with …
## Design decisions
- **Ratio, not count.** …
## Testing
- **Replay, Aug 1 – Oct 30 (129,600 evaluations):** …
## Deploy
- Expected plan: …
```

It explains the internals before the reader knows why to care. "Design decisions" repeats "What changes" from another angle. The numbers also described the first commit, not the final one.

**After** (330 words):

```markdown
Over the sale weekend (Nov 28–30), the checkout error alert paged on-call 41 times. Only 2 were
real outages: the rest were traffic spikes that tripled the error *count* while the error
*rate* stayed flat.

## What changes

**Alert on the error rate, not the count** (`CheckoutErrorRate`)

We want to hear about failing checkouts, not about busy days.

- Fires when more than 2% of checkout requests fail, instead of more than 50 failures a minute.
- Must hold for 10 minutes before it pages; shorter blips post to #payments-alerts only.

**Page when checkouts stop succeeding** (`CheckoutSuccessDrop`, new)

An outage that also drops traffic can keep the error rate low, so the old rule could miss it.

- Pages when successful checkouts fall more than 40% below the same hour last week, for 5 minutes.

## Testing

Replayed both rules against the last 90 days:

- **Pages:** 3 instead of 41. Both real outages still paged, 2 and 4 minutes in.
- **Slack-only warnings:** 26, all during the sale's traffic peaks.
- CI passed; the [rule tests](…) cover the spike, the outage and a deploy blip.

[PAY-431](…) · [PAY-440 — Review payment-provider timeouts](…)
```

The first sentence is the most consequential fact, and it is concrete and true. Each change opens with one plain sentence of why. The rule names appear once, in parentheses, for reviewers who want to find them. Testing gives the result of the replay, not its method. The ticket links moved to the footer.

---

## 5. Developer-facing change: outcome first, then what developers will notice (+60/−10)

**Before** (380 words) opens with "This PR adds `jest-shard@2.1.0` to the dev dependencies so Jest can be split across runners. On its own it changes nothing…". Its sections are "Why", "Changes" (four files), "Dependency check" (license, audit output, bundle impact) and "Testing" (six run links, one still marked "running, result to follow"). It ends with a note about the temporary branches the tests ran on.

**After** (230 words):

```markdown
Splits the Jest suite across 4 parallel CI jobs, so the test step finishes in about 6 minutes
instead of 12.

## Problem

- Jest runs on one runner: about 12 minutes, the longest step in every PR's CI.
- A hanging test holds the whole run until the 30-minute timeout, without naming the test.

## Solution

CI now splits the test files into 4 shards, balanced by each file's recent run time, and runs
them as separate jobs. A hung test now fails only its shard, and the job log names it.

Locally nothing changes: `npm test` still runs everything in one process. To reproduce a CI
shard, run `npm run test:shard -- 2/4`, as the README now shows.

## Impact

- **CI:** about 6 minutes faster per PR.
- **Runner minutes:** up about 15%, because each shard installs dependencies.
- **Developers:** unchanged locally; a failing shard is quicker to find in the checks list.

## Testing

- [This PR's CI](…): 4 shards, 5m 48s, same 2,914 tests passed as on `main`.
- [A deliberately hanging test](…): its shard failed after 10 minutes and named the test.
```

The dependency audit belongs where the team tracks dependencies, not in the reviewer's path. The runner-minute cost stayed, because a reviewer would ask about it. The local-reproduction line stayed, because it answers the first question developers will have.

---

## 6. One PR in a series: place it, then say what's special about merging it (−1,200 lines)

**Before** (80 words):

```markdown
[OPS-602](…)

**Merge after the cutover**, once the app PR that drops the old callers is in, and after #88.

Deletes `deploy-legacy.yml` and `deploy-legacy-canary.yml`. The app repo was the only caller.
The new deploy workflow replaces both.

**Before merging:** rebase after #88 lands, …
```

It's short, but it was written for the author. "The cutover" and "the app PR" mean nothing without the project in your head, and it never says why the timing matters.

**After** (290 words):

```markdown
Deletes the two legacy deploy workflows that the new pipeline replaced.

> Part of [OPS-602](…): moving production deploys from Jenkins to GitHub Actions.
> **Merge order:** #84 → #86 → app#1290 → **#91 (this PR)**, 30 days after app#1290.

### Why wait 30 days
GitHub lets anyone re-run a workflow run for 30 days, and "Re-run all jobs" loads the
workflow files again from `main` ([docs](…)). Once these files are gone, a full re-run of a
deploy from before app#1290 fails to start.

### Who else calls them
- The app's `main` branch and its PRs: nothing, once app#1290 merges.
- Old release branches: a manual dispatch fails until the branch is updated.
- Other repos: none, by an org-wide code search.

### Before merging
- [ ] No run of these workflows has started in the last 30 days ([check](…)).

**Rollback:** revert. If app#1290 also needs reverting, revert this first.
```

Three things made this description longer and better: one sentence of project context, the unusual merge timing with its reason, and a way to check that merging is safe. Every PR in the series uses the same context box, so reviewers can place each one.

---

## 7. When the description should grow: a decision reviewers must sign off on

A PR switched the monorepo's package manager from npm to pnpm (+40/−15, plus the lockfile). The agent's description was 200 words: why it's faster, the changed config files and the merge order. The engineering manager reviewing it asked about supply-chain risk and maturity. The final description ran to about 1,100 words, deliberately:

- **Problem**: clean installs take 4 minutes of every CI run, and the cache doesn't survive dependency bumps.
- **Decision**: install with pnpm, through the same command for developers and CI. 4 min → 70 s.
- **What changes**: the install command, CI caching and the lockfile, explained by behavior.
- **Design decisions to approve**: four numbered decisions, each with its constraint.
- **Adoption considerations**: who maintains the tool, where packages come from, private-registry support, the shared store's trust boundary, and version pinning and advisories.
- **Alternatives considered**: a table of five options and why not.
- **Results**: a before/after table from three CI runs.
- **Rollout**: the order across repos, with a fallback at each step.

The length bought an approval. Every section answers a question an approver would otherwise ask in review. When a description has to stand as a decision record, the thorough option is the right recommendation.

---

## 8. Process or template change: show the result, not the code (+25/−8)

**Before** (640 words): the template-rendering function that changed, a table mapping each request to a code change, a 30-line code block of the generated document, "things worth a second look", and five manual test steps.

**After** (85 words):

```markdown
Updates the incident postmortem template per [OPS-377](…).

**Changes:**
* Add section: customer impact, with a link to the status-page history
* Add step: link the follow-up tickets before the review meeting
* Remove section: the timeline spreadsheet (the incident bot now records it)
* Update step: the review checklist now lists the on-call lead as the owner

**Preview:**

<img width="740" alt="Rendered template" src="https://github.com/user-attachments/assets/…" />

**Deployment:** merging doesn't deploy automatically. I'll publish it once this is approved.
```

The reviewers care about what the template will say, not how it's assembled. A screenshot of the result beats a code block of it, and the one fact that changes how to merge (it doesn't deploy itself) gets its own line.
