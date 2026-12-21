# Writing the title

A title is a different genre from a description. People read it in lists: the PR queue, notifications, release notes. In many repos it also becomes the squash-merge commit subject that stays in `git log` for good. The reader sees about 60 characters and decides whether this PR is theirs to care about. One glance has to answer "what changes?"

## What makes a good title

1. **Say what changes for someone, not what you edited.** Name the outcome or the new behavior: "Run Ruby specs in parallel", not "Add parallel_tests and a spec wrapper". "Give each preview deploy its own database", not "Provision 1 DB per review app".
2. **For a fix, name the symptom.** Readers recognize the bug they saw, not its root cause: "Fix password-reset emails linking to the wrong account". "Stop the editor from reformatting files on every save".
3. **Keep it to one idea.** If the PR does several things, name the umbrella, such as "Release checklist updates", instead of listing them. Never chain clauses with ";" or ", and".
4. **Use plain words instead of identifiers.** Write "the CI metrics collector", not `runstats-agent`, and "Kubernetes runners", not `stg-k8s-pool`, unless the identifier is what readers know it by or search for. Keep a tool's name when adopting the tool is the point: "Speed up dependency installs with uv".
5. **Add scope when it disambiguates**: "on staging", "in Grafana", "in the iOS app", "for nightly builds".
6. **Include a number when the number is the point and it's solid.** Put the change first and the number after it, in digits: "Lazy-load images on the home page (~1.2s faster)".
7. **Use the imperative mood and sentence case, with no trailing period**, unless the repo does otherwise.
8. **Keep it short.** Aim for 50–70 characters, not counting a ticket prefix, and treat about 80 as the ceiling.
9. **Avoid empty verbs** ("Update", "Improve", "Refactor", "Changes to", "Misc") unless the rest of the title says exactly what changed.
10. **Make sure it's true of the final diff.** Titles go stale as PRs evolve, so re-check numbers and scope.
11. **Signal safety when it matters.** A short parenthetical such as "(no live changes)" or "(docs only)" tells reviewers how much care the PR needs.
12. **A merged PR's title is already history.** After a squash merge, the old title is the commit subject in `git log`, so renaming only changes the PR page. Recommend keeping a decent title rather than churning it.

## Follow the repo's convention

Check the recently merged titles, which the context script lists, and match them on:

- **Ticket key format and position**: `PROJ-123: Title`, `[PROJ-123] Title` or `Title (PROJ-123)`.
- **Conventional-commit prefixes**: `fix(api): …`, `ci: …`, `docs: …`.
- **Capitalization.**

Keep the ticket key that's in the current title, unless the PR now belongs to a more specific ticket, for example when the title names the epic but a later ticket owns this work. In that case, switch keys and say so in the heads-up. If the repo has no clear convention, keep the current title's form. The words after the prefix still follow the rules above.

## Generating 3–5 options

Make each option a different framing, not a synonym swap:

- **Outcome**, what's better after merge: "Page on checkout errors only when they're sustained".
- **Problem or symptom**, what stops happening: "Stop the checkout alert paging for traffic spikes".
- **Mechanism**, only when the mechanism is the news: "Alert on the checkout error ratio instead of the error count".
- **Quantified**, when there's a solid number: "Run the Jest suite in 4 shards (~6 min faster)".
- **Shortest accurate**, the punchiest true version: "Run Ruby specs in parallel".

List your recommendation first and show character counts. Don't pad the list with near-duplicates: four distinct options beat five where two say the same thing. If the current title is already the best, say so. List it first as "keep current" and offer the alternatives below it.

## Before → after

| Before | After | Why it's better |
|---|---|---|
| Add parallel_tests so RSpec can run in parallel | Run Ruby specs in parallel | Outcome, not the dependency |
| users: handle nil avatar_url in ProfileSerializer#as_json | Fix profile pages crashing for users without an avatar | The symptom people saw, not the code path |
| release: print the chart version the deploy job expects | Fix the chart version printed in release notes | Plain words; says where the reader sees it |
| Janitor: delete temp buckets older than 7d, warn on buckets over 1 TB | Clean up stale temp buckets and warn about oversized ones | One sentence with a verb; no thresholds |
| Release checklist: split QA tasks, drop the sign-off email, add a rollback link | Release checklist updates | An umbrella, not a list |
| search-db: 2 TB volume, 30-day retention, hourly backups | Grow the search database to 2 TB and back it up daily | A verb, and corrected after review changed hourly to daily |
| Set formatOnSave to false in the shared editor settings | Stop the editor from reformatting files on every save | The behavior people notice |
| Save ~10 minutes in CI by sharding Jest into 4 jobs | Run the Jest suite in 4 shards (~6 min faster) | The change leads; the number was re-measured |
| Run Meilisearch with a crawler sidecar on the docs cluster | Add search to the docs site | What it is, not which components |
| Error-rate alert: ratio instead of count, 10m for, warnings to Slack | Page on checkout errors only when they're sustained | The outcome on-call cares about |
| cron fix | Stop the nightly report from emailing everyone twice | Says what changes and why |
| Add .nvmrc and pin Node 20 in the CI image | PROJ-217: Pin the Node.js version to prevent type-check failures | Adds the why; keeps the repo's ticket prefix |
