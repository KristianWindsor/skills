# Before → after examples

Each "before" is the kind of description a coding agent writes. Each "after" is what a good rewrite looks like. The examples are invented, but every pattern comes from real rewrites.

They show shape: the length, the opening, and what gets kept or cut. They're not templates or sources of facts. Take every claim and number from the PR at hand, and don't copy section names from here.

---

## 1. Trivial: one config entry (+3 lines)

**Before** (121 words): "Summary", "Changes", "Impact" and "Testing" headings around a single allowlist entry, plus the agent's footer.

**After** (12 words):

```markdown
Turns on the new billing page for Acme Corp's beta. [SALES-812](https://example.atlassian.net/browse/SALES-812)
```

Reviewers of this repo have approved dozens of these, and there's nothing to decide.

---

## 2. Small fix: one paragraph (+6/−1)

**Before** (140 words): "Root cause", "Fix" and "Testing" headings, a 20-line stack trace, and a list of the serializer's fields.

**After** (44 words):

```markdown
Profile pages have returned a 500 for users without an avatar since #2210 made `avatar_url`
required in the serializer. This makes it optional again and falls back to initials, as the
mobile app already does. A new test covers a user with no avatar.
```

---

## 3. Small diff, wide reach (+4/−1, 7 reviewers)

**Before** (310 words): how the migration runner opens connections, every existing migration it checked, quotes from the database docs, and three local test runs step by step.

**After** (96 words):

```markdown
New database migrations now run inside a transaction, so one that fails halfway rolls back
instead of leaving the schema half-changed. That happened twice last quarter ([INC-118](…), [INC-131](…)).

Existing migrations are unaffected. A migration that can't run in a transaction, such as one
that builds an index concurrently, now has to opt out with `transactional = False`, as the
template shows.

I ran all 412 migrations from scratch on Postgres 16 locally (CI only runs new ones) and
checked that a failing migration leaves nothing behind. A lint rule that only warns would have
been cheaper, but it wouldn't have prevented either incident.
```

Seven people review a five-line change to how everyone writes migrations. They need four things: the new behavior, what it asks of them, where the evidence came from, and the obvious alternative.

---

## 4. Medium: lead with the consequence (+180/−40)

**Before** (610 words): it opens by defining the alert rule's PromQL. It has "What changes" and "Design decisions" sections that say the same things from two angles, and a testing section with numbers from the first commit.

**After** (240 words):

```markdown
Over the sale weekend (Nov 28–30), the checkout error alert paged on-call 41 times. Only 2 were
real outages. The rest were traffic spikes that tripled the error count while the error rate
stayed flat.

**Alert on the error rate, not the count.** We want to hear about failing checkouts, not busy
days. The alert now fires when more than 2% of checkout requests fail for 10 minutes. Shorter
blips post to #payments-alerts without paging.

**Page when checkouts stop succeeding.** An outage that also drops traffic can keep the error
rate low, so a new alert pages when successful checkouts fall more than 40% below the same hour
last week for 5 minutes.

Replayed against the last 90 days, the two rules page 3 times instead of 41, and both real
outages still page within 4 minutes. Rule tests in CI cover a spike, an outage and a deploy
blip. Merging applies the rules to production through the alerts pipeline.

[PAY-431](…) · Related: [PAY-440, payment-provider timeouts](…)
```

The first sentence is the most consequential fact. Each change starts with why. Every number appears once, and the reader learns that merging goes live.

---

## 5. A change people work with every day (+1,400/−60)

**Before** (520 words): it opens with "Implements an approval state machine with a database-level guard". After that come the trigger logic, the new database roles, the migration file by file, and 31 test names.

**After** (235 words):

```markdown
Managers now approve expenses over $500 before finance can pay them, so large reimbursements
get a second look. Smaller expenses work as before.

It adds an approvals page where managers see their team's pending expenses and approve or
reject them, plus a daily Slack reminder for anything waiting more than two days. The database
refuses to mark a large expense paid until it has an approval.

Two existing screens change. Finance's Pay button stays disabled on large expenses until a
manager approves, with the reason shown on hover, and the expense list gains an "awaiting
approval" filter.

Managers get a new queue: about 40 expenses a month at current volume, by the finance team's
estimate. Finance does no new work but waits on approvals. Nothing changes for people filing
expenses.

⚠️ Run the migration before the new app starts. The app reads a table that only the migration
creates, and the image is tagged `:latest`, so any restart picks it up. The Slack reminder goes
live on merge.

The 64 tests pass in CI. I tried the full flow on staging with a test manager account
([screenshot](…)).
```

It's ordered by what people will notice: what's new, what changed, who does more or less work, and the one sequencing risk. The trigger and the roles are left to the diff.

---

## 6. Answering what reviewers will ask (+900/−0, part of a series)

**Before** (450 words): component tables, resource requests, every test case, and "Merge order: #84 → #86 → #91".

**After** (230 words):

```markdown
Stands up the OpenSearch cluster that will replace product search. Nothing reads from it yet,
so merging changes nothing for customers.

#84 (this PR) runs the cluster → #86 indexes products nightly → #91 switches the search page
over, behind a flag.

### Why OpenSearch?

The design doc proposed Postgres full-text search. In our load test it missed the 200 ms budget
for fuzzy queries at peak traffic, and OpenSearch met it with room to spare
([results](…)). It runs as three small nodes, about $310 a month.

### Try it

The cluster is up on staging. Port-forward and run a query:

    kubectl -n search port-forward svc/opensearch 9200:9200
    curl -s 'localhost:9200/products-test/_search?q=name:boots' | jq '.hits.total'

It holds a 10,000-product sample until #86 lands. The [runbook](…) covers resizing and
snapshots.

Deploying adds the cluster and changes nothing that exists. Reverting deletes the cluster and
its data.
```

The likely questions shape it: Postgres was the plan, so why not Postgres? Can I see it work? Where are the other pieces? The chain names each PR's job instead of only the merge order.

---

## 7. A process or template change (+25/−8)

**Before** (640 words): the template-rendering function that changed, a table mapping requests to code, a 30-line code block of the generated document, and five manual test steps.

**After** (80 words):

```markdown
Updates the incident postmortem template per [OPS-377](…). Incident leads fill in a new
customer-impact section and link follow-up tickets before the review meeting. The timeline
spreadsheet is gone because the incident bot now records the timeline. Responders see no
change.

<img width="740" alt="Rendered template" src="https://github.com/user-attachments/assets/…" />

Merging doesn't publish it. I'll publish it once this is approved.
```

Reviewers care about what the template will say and who has to do what, so a screenshot beats a code block.
