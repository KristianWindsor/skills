# Writing the description

## Who you're writing for

The main reader is the reviewer. They know the codebase. They haven't read the ticket, the chat thread or the agent session, and they have other PRs waiting. They read the first paragraph, skim headings and bold text, then decide how closely to look. A second reader arrives months later from `git blame`, a changelog or an incident review, wanting to know why the change exists. Once a PR is merged, that later reader is the main one.

If the user names the audience ("on-call has to read this", "the data team reviews these"), write for that reader instead. Lead with what they need to know or do, in their vocabulary.

Write so that reader can answer these questions, in this order:

1. What does this do, and why should I care? Answer this in the first paragraph.
2. What will behave differently, and for whom?
3. Why this approach, and which decisions should I check?
4. Why should I trust it? This is the evidence.
5. What do I need to do or decide? Merge order, deploy steps, open questions.

## The first paragraph is the hook

Most reviewers decide from the first two sentences whether to keep reading and how carefully. Give them the point at once.

- **Say what the PR does in terms of its effect, and put the most consequential specific fact first.** That fact might be the problem it ends, the number that moves, who it unblocks or the risk it removes. Specific beats emphatic: "41 pages in one weekend" pulls a reader in, while "significantly reduces alert noise" doesn't.
- **Lead with a verb** (Adds, Fixes, Stops, Speeds up, Removes) **or with the problem.** A reader shouldn't need the second paragraph to learn what the PR is.
- **Never overstate.** The hook earns attention with a true, concrete fact. Adjectives and teasers don't earn it.
- **Push these down the page:** a ticket-link line (unless the repo puts one first), merge or deploy instructions, definitions of internal names, dependency versions, "This PR…" preambles, and background that delays the point.

Openings that work:

- **Outcome:** "Cuts the iOS CI build from 14 to 9 minutes by caching CocoaPods between runs."
- **Problem:** "Over the sale weekend, the checkout error alert paged on-call 41 times, and only 2 of those were real outages."
- **Context**, for one piece of a larger effort: "We're moving search from Elasticsearch to OpenSearch over three PRs. This one stands up the OpenSearch cluster; nothing reads from it yet."
- **Plain and personal** suits a low-stakes PR: "I made a small dashboard for on-call handoffs and want to host it internally so the whole team can use it."

Openings that fail:

- "`CheckoutErrorRate` is the Prometheus rule that fires when the checkout service's 5xx count passes the threshold in `alerts.yaml`." This defines internals before making the point.
- "**Merge after the cutover window, once #181 is in.**" Logistics come before the point, and "the cutover window" is jargon.
- "This PR adds `jest-shard==2.1.0` to the dev dependencies. On its own it changes nothing." This leads with the mechanism and then undercuts itself.

## Size it to what the reviewer needs

Length should follow what a reviewer needs to judge the change, not the size of the diff or the effort it took. Agents tend to get this backwards. A four-line config change gets "Impact" and "Testing" sections, while a risky migration gets a file list instead of an explanation.

| The PR | Shape | Typical length |
|---|---|---|
| Trivial: add a user, bump a pin, fix a typo, routine config | One sentence, plus the ticket link if the team uses them | 5–40 words |
| Small: a focused fix or tweak | One short paragraph, or 2–4 bold-labeled lines (**Problem.** **Change.** **Impact.** **Testing.**) | 40–150 words |
| Medium: new behavior, several parts | An opening paragraph and a few short sections | 150–400 words |
| Large or high-stakes: a new dependency or tool, a migration, anything that pages people or touches production data, one PR in a series | The medium shape plus decisions, trade-offs, rollout and rollback, and merge order | 400–800 words, rarely more |

Move up a tier when reviewers come from outside the team, when an operation can't be undone, when there are security or compliance implications, or when reviewers must sign off on a decision. Move down a tier when the change is routine for everyone who will review it. A two-line change to how every developer runs tests deserves a careful 100 words. A thousand lines of generated config deserve one sentence.

## Building blocks

Use only the blocks that earn their place, roughly in this order. Name a section for what it says when that's clearer than a stock heading, for example "What on-call will notice" or "Why wait 30 days".

- **Opening.** Always include it. See above.
- **Series context**, for one PR of several. A short blockquote helps reviewers place it:
  > Part 2 of 3 for [PROJ-602](…): moving search from Elasticsearch to OpenSearch.
  > **Merge order:** #84 → **#86 (this PR)** → #91. #84 creates the cluster this PR writes to.
- **Problem / Background.** Say what's wrong or missing and how we know, with numbers, incidents or user reports. Skip this block if the opening already covered it. Assume reviewers haven't read the ticket: give the one or two facts from it that matter, then link it.
- **What changes.** Describe behavior, grouped by what someone will notice, not by file. For each change, give the reason in one plain sentence, then the specifics. Name a file, flag or function only when a reviewer needs it to find or judge the code.
- **Impact.** Go by audience: users, developers, CI, on-call, cost, other teams. Include what does *not* change, because reassurance is information: "Nothing deploys on merge." "Developers are unaffected." "Required checks are unchanged."
- **Status**, when it isn't obvious. For a draft, say in one line what it's waiting on. For a merged PR, say when it went live and what, if anything, someone still has to do. Merge plans and checklists that are already done go.
- **Testing / evidence.** Give the few results that justify trust. That means before → after numbers, the one CI run or plan output that proves the claim, and what a backtest found. Describe the method in one sentence and say what wasn't tested. Leave out the list of every run, stub check and edge case. Evidence gathered on an earlier revision of the PR doesn't prove the final code: re-check it, or drop it.
- **Trade-offs and open questions.** Give honest limitations and risks. When you genuinely need a decision, ask it directly. For example: "Is a manual refresh an acceptable trade-off, or should this stay opt-in?"
- **Alternatives considered.** Include these only when reviewers are approving a choice, such as a new dependency, an architecture or a vendor. A short table works well.
- **Before merging / Deployment / Rollback.** List concrete actions, with checkboxes only for real pre-merge steps. Say whether merging deploys anything ("⚠️ Merging deploys the workflow to production" or "Nothing deploys on merge; I'll apply it after approval"), how to verify it, and how to undo it.
- **Links.** Include the ticket, related tickets with their titles so the link says what it is, and related PRs. A footer line works well: `[PROJ-431](…) · [PROJ-440 — Review payment-provider timeouts](…)`.
- **Visuals.** Keep existing screenshots. Use a table for before/after numbers or components, a diagram when several pieces interact, and `<details>` for long commands or logs a reviewer might need but shouldn't have to scroll past.

## What to cut

Don't just shorten sentences. Leave out information that isn't important.

- **File-by-file change lists.** The diff already shows them.
- **Development history.** That covers attempts, dead ends, temporary branches, "updated after review" and how the problem was found. Keep a dead end only if a reviewer would otherwise suggest it, and then put it under alternatives.
- **Every run link, stub test and edge case checked.** Keep only what proves the main claims.
- **Restated code**: flag names, environment variables, version pins, hashes, line numbers. Keep them only when they're the decision under review.
- **Caveats that don't matter for this review**, repeated caveats, and speculative future work. A one-line "Follow-up: PROJ-123" is fine.
- **Tool and agent footers** such as "Generated with …" or links to agent sessions. Keep an AI-assistance disclosure only if the repo or the user requires one.
- **Empty or N/A template sections**, status placeholders such as "running, results to follow", and a first line that just repeats the title.

## Language

- **Use plain words instead of internal names.** If an identifier must appear, say what it is first: "the checkout error alert (`CheckoutErrorRate`)". Replace project jargon or define it, because "the cutover", "the shadow week" and "the blue pool" mean nothing to an outside reviewer.
- **Give concrete numbers with units and a baseline**, such as "4 min → 70 s" or "3 pages in 90 days, down from 41". Round to what matters: 16 s, not 15.83 s. Keep the title and body consistent, and re-check numbers against the latest results.
- **Use absolute dates** ("Mar 3–5"), not "last week".
- **Use present tense for what the PR does and past tense for what you observed.** "I" and "we" are fine, and often clearer than the passive voice.
- **Cut hype and filler**: "robust", "seamless", "comprehensive", "significantly", "leverages", "ensures". Use no emoji except a single ⚠️ on a real hazard.
- **Use bold sparingly**: for labels and the one number that matters, not half of every bullet.

## Formatting (GitHub-flavored markdown)

- **Headings** (`##`) belong only in bodies with three or more sections or about 200+ words. Otherwise use bold labels (`**Impact:**`) or plain paragraphs.
- **Bullets** suit parallel facts. Use prose for reasoning, because a "because" chain reads badly as bullets.
- **Tables** suit before/after numbers, components and test matrices.
- **Put links on the noun**, as in "[the backtest](…)" or "[CI passed](…)". Never write "click here".
- **Ticket links** follow the repo's habit, which you can see in its recent PRs. If there's no habit, a footer line keeps the opening free for the point.

## Preserve

- **Closing keywords** (`Closes #123`, `Fixes PROJ-1`), because automation depends on them.
- **Images and attachments**, which can't be regenerated. Keep them where they help.
- **Template sections and checklists the repo requires.** Fill them in properly instead of deleting them.
- **Machine-managed content**: HTML comments, markers or blocks added by stacking tools, bots or release tooling. Keep them exactly as they are, in the same place.
- **Existing @mentions that ask someone something.** Don't add new ones.

## Choosing the 2–3 options

Each option must be a defensible final answer for this PR. The options must differ in what they emphasize or how much they say, not just in wording. If two drafts share an emphasis and come within about 15% of each other's length, cut one down or drop it. A good default set:

- **A** is your recommendation.
- **B** is the strongest alternative depth: shorter if A is fairly long, fuller if A is lean.
- **C** is a different emphasis that suits this PR.

Angles to choose from:

- **Concise**: the opening plus the two to four facts a reviewer can't do without.
- **Standard**: problem → change → impact → testing, each kept short.
- **Reviewer's brief**: design decisions, trade-offs, risks and the questions you need answered.
- **Project context**: where this fits in the bigger effort, related PRs, merge order and what comes next.
- **Rollout and operations**: deploy steps, what on-call, developers or users will notice, and how to verify and roll back.
- **Evidence**: measurements, backtests and before/after tables, for performance work or risky changes.
- **Walkthrough**: how the change is structured and where to start reading the diff, for big diffs.
- **Thorough**: everything a reviewer could reasonably want, still without the noise listed under "What to cut", for high-stakes approvals.

For a trivial PR, offer two options, for example one sentence versus one sentence plus its impact. Recommend the one you would post if it were your PR, and give the reason in a few words. When two lengths would both work, recommend the shorter one. Reviewers can always ask for more, but nobody can un-read a wall of text. Past PRs in the repo show conventions such as ticket links and section style. They don't set the length; this PR's needs do.
