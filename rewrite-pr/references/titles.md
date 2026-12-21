# Writing the title

A title is a different genre from a description. People read it in lists: the PR queue, notifications, release notes. In many repos it also becomes the squash-merge commit subject that stays in `git log` for good. The reader sees about 60 characters and decides whether this PR concerns them.

## What makes a good title

1. **Say what changes for someone, not what you edited.** Name the outcome or the new behavior: "Run Ruby specs in parallel", not "Add parallel_tests and a spec wrapper".
2. **Add a meaningful constraint when it's part of the point**, such as a scope, a limit or a condition:
   - "Show refund status on the order page for beta customers"
   - "Pool database connections on staging only"

   A reader should be able to tell why the PR matters without opening it.
3. **For a fix, name the symptom.** Readers recognize the bug they saw, not its root cause: "Fix profile pages crashing for users without an avatar".
4. **Keep it to one idea.** If the PR does several things, name the umbrella, such as "Release checklist updates", instead of listing them. Never chain clauses with ";" or ", and".
5. **Use plain words instead of identifiers.**
   - Use a technical name only when it's the point, such as adopting a tool ("Speed up dependency installs with uv").
   - Use one too when it's what people will search for.
   - Otherwise the plain description wins, because readers shouldn't need background to see why the PR matters.
6. **Include a number when the number is the point and it's solid.** Put the change first and the number after it, in digits: "Run the Jest suite in 4 shards (~6 min faster)".
7. **Use the imperative mood and sentence case, with no trailing period**, unless the repo does otherwise.
8. **Aim for 50–70 characters**, not counting a ticket prefix. Treat about 80 as the ceiling.
9. **Avoid empty verbs** ("Update", "Improve", "Refactor", "Changes to") unless the rest says exactly what changed.
10. **Make sure it's true of the final diff.** Titles go stale as PRs evolve.
11. **Signal safety when it matters**, with a short parenthetical such as "(no live changes)" or "(docs only)".
12. **Leave a merged PR's title alone unless it's wrong.** After a squash merge, the title is already the commit subject in `git log`, so renaming only changes the PR page.

## Follow the repo's format

The repo's recently merged titles decide the format, which the context script lists. The current title and the author's habit don't decide it. Match the recent titles on:

- **Where the ticket key goes and how it's written**: `PROJ-123: Title`, `[PROJ-123] Title` or `Title (PROJ-123)`.
- **Conventional-commit prefixes**: `fix(api): …`, `ci: …`.
- **Capitalization.**

Match the repo on where the key goes and which prefixes it uses. Smaller differences, such as a colon after the key, aren't worth changing: keep the current title's form, and keep the titles of PRs in one series consistent with each other.

Keep the ticket key itself from the current title. The exception is when the PR now belongs to a more specific ticket, for example when the title names the epic but a later ticket owns this work. In that case, switch keys and say so in your notes. If the ticket is closed or describes an older design and nothing replaces it, keep the key and mention it in your notes.

## Generating 3–5 options

Make each option a different framing, not a synonym swap:

- **Outcome**, what's better after merge: "Page on checkout errors only when they're sustained"
- **Purpose with a constraint**: "Show refund status on the order page for beta customers"
- **Problem or symptom**, what stops happening: "Stop the checkout alert paging for traffic spikes"
- **Mechanism**, only when the mechanism is the news: "Alert on the checkout error rate instead of the error count"
- **Shortest accurate**, the punchiest true version: "Run Ruby specs in parallel"

List your recommendation first and show character counts. Don't pad the list with near-duplicates: four distinct options beat five where two say the same thing. If the current title is already the best, say so. List it first as "Keep current" and offer the alternatives below it.

## Before → after

| Before | After | Why it's better |
|---|---|---|
| Add parallel_tests so RSpec can run in parallel | Run Ruby specs in parallel | It names the outcome, not the dependency |
| users: handle nil avatar_url in ProfileSerializer#as_json | Fix profile pages crashing for users without an avatar | It names the symptom people saw |
| Add refund_status column and webhook handler | Show refund status on the order page for beta customers | It gives the purpose with its constraint |
| Janitor: delete temp buckets older than 7d, warn on buckets over 1 TB | Clean up stale temp buckets and warn about oversized ones | It's one sentence with a verb |
| Release checklist: split QA tasks, drop the sign-off email, add a rollback link | Release checklist updates | It's an umbrella, not a list |
| search-db: 2 TB volume, 30-day retention, hourly backups | Grow the search database to 2 TB and back it up daily | It has a verb, and review changed hourly to daily |
| Set formatOnSave to false in the shared editor settings | Stop the editor from reformatting files on every save | It names the behavior people notice |
| Save ~10 minutes in CI by sharding Jest into 4 jobs | Run the Jest suite in 4 shards (~6 min faster) | The change leads, and the number was re-measured |
| Error-rate alert: ratio instead of count, 10m for, warnings to Slack | Page on checkout errors only when they're sustained | It names the outcome on-call cares about |
| cron fix | Stop the nightly report from emailing everyone twice | It says what changes and why |
| PROJ-88: Add InvoiceExporter and CSV endpoint | Let finance export invoices as CSV (PROJ-88) | The repo puts keys at the end, and it says who gets what |
