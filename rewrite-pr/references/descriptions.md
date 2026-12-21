# Writing the description

## Who you're writing for

The reviewer knows the codebase. They haven't read the ticket, the chat threads or the coding session, and they have other PRs waiting. Behind the reviewer are the people the change affects: the team whose workflow changes, on-call, the admins of an internal tool. Months later, someone arrives from `git blame` or an incident review, and once a PR is merged they become the main reader. If the user names an audience, write for it.

All of these readers want the effect before the mechanism:

1. what's new or different for them, and why
2. what they need to do
3. why they can trust it

How it works comes last, and only as much as a reviewer needs to judge it.

## Open with what changes

Most readers decide from the first two sentences whether to keep reading.

- **Lead with the effect and the most consequential specific fact.**
  - Say what the PR does in terms of what people will see, get or do differently. That fact might be the problem it ends, the number that moves, who it unblocks or the risk it removes.
  - Specific beats emphatic: "41 pages in one weekend" pulls a reader in, while "significantly reduces alert noise" doesn't.
- **Lead with a verb** (Adds, Fixes, Stops, Speeds up, Removes) **or with the problem.** A reader shouldn't need the second paragraph to learn what the PR is.
- **Put the effect before the mechanism.** "Customers see their refund status on the order page" comes before "a webhook writes refund events to a new table".
- **Never overstate.** A true, concrete fact earns attention. Adjectives don't.
- **Push these further down**:
  - a ticket-link line, unless the repo puts one first
  - merge instructions
  - definitions of internal names
  - dependency versions
  - "This PR…"
  - background that delays the point

Openings that work:

- **Outcome:** "Cuts the iOS CI build from 14 to 9 minutes by caching CocoaPods between runs."
- **Problem:** "Over the sale weekend, the checkout error alert paged on-call 41 times. Only 2 of those were real outages."
- **Context, for one piece of a larger effort:** "We're moving search from Elasticsearch to OpenSearch over three PRs. This one stands up the OpenSearch cluster, and nothing reads from it yet."
- **Plain and personal, for a low-stakes PR:** "I made a small dashboard for on-call handoffs and want to host it internally so the whole team can use it."

Openings that fail:

- "`CheckoutErrorRate` is the Prometheus rule that fires when the checkout service's 5xx count passes the threshold in `alerts.yaml`." It defines internals before making the point.
- "**Merge after the cutover window, once #181 is in.**" The logistics come before the point, and "the cutover window" is jargon.
- "Introduces a state machine that orchestrates approvals across distinct service boundaries." It's an abstract summary of the mechanism. It says nothing about who can now do what.

## Answer the reader's questions

The questions from step 3 of SKILL.md decide what goes in. Answer each one where it fits best:

- in the opening, when it's the first thing a reader would ask
- in a sentence next to the decision it explains
- in its own short section, when one question dominates ("Why one region?")
- in a few question-and-answer bullets near the end, when several small questions remain
- with an example, a link, a screenshot or a diagram, when that answers it better than prose

None of these is required. Don't add a FAQ to a PR the text already explains, and don't answer the same question twice.

These answers are often worth giving:

- **What's new and what changed.**
  - Keep the two apart.
  - Name the kind of thing each part is. For example: "Adds a refund panel to the order page and a nightly job that reconciles refunds. The refund email now links to the panel."
- **Who's affected.**
  - Say what changes for each person or role, and whether it means more work or less.
  - Say it plainly when it's more work, and say what isn't automated yet.
- **When it takes effect.**
  - Separate what happens on merge, what needs a deploy or a manual step, and what happens by itself later.
  - Say what breaks if those steps happen out of order.
  - Name the one-way steps, such as migrations and deletions, and how to undo the rest.
- **Where the other pieces are.** For a change split across PRs, give a compact chain that says what each one does:
  - "#41 adds the table → #42 (this PR) records refunds → #43 shows them to customers."
  - Name anything it depends on that isn't merged or doesn't exist yet.
- **Why it departs from what people expect.** If the change differs from the plan, the ticket or the last discussion in a way readers would notice, explain why in a sentence or two. Differences from incidental ticket details don't need a mention.
- **What proves it works.**
  - Give the strongest results, and say where they ran (CI, locally, the author's report) and on which revision.
  - Leave out the inventory of every run and check.
- **How to try it.**
  - When the PR adds something people can call, open or run, give a short, copyable way to see it work. That might be a `curl`, a port-forward and one request, a CLI command with its output, a link or screenshot, or repro steps for a fix.
  - Say what it needs first, and whether it works now or needs a deploy or another PR.
  - Link a runbook for anything longer.
  - A reviewer who can see it work in a minute trusts the testing section more, and it usually earns its place over another paragraph of mechanism.
- **What reviewers should check or decide**: the trade-offs, and any question you need them to answer.

## Length

- **Trivial**: one sentence.
- **Small**: one short paragraph.
- **Medium**: up to about 250 words.
- **Large or high-stakes**: up to about 400 words for the fullest option.

Write more only when the user asks, for example when an approver wants a decision record. Within the limits, the critical caveats and the answers to the top questions come first. When an option runs long, cut mechanism, not those. Length past these limits usually comes from facts stated more than once, or from answers to questions nobody asked.

Move up a tier when reviewers come from outside the team, when an operation can't be undone, when there are security implications, or when reviewers must sign off on a decision. Move down a tier when the change is routine for everyone reviewing it.

## Keep the critical caveats in every option

Some facts must survive even the shortest option:

- what breaks if steps happen out of order
- one-way steps
- what goes live on merge, including implicit deploys
- a known gap that someone could trip over

Put these in one plain sentence if space is tight. Never move them to the longer option only.

## Cut

Don't just shorten sentences. Leave out information that isn't important.

- **File-by-file lists.** The diff already shows them.
- **Development history.** That covers attempts, dead ends, temporary branches, "fixed in review" and what a review bot said. Keep a dead end only if a reviewer would otherwise suggest it.
- **Inventories** of every run, stub test and edge case. Keep only what proves the main claims.
- **Restated code**: flags, environment variables, version pins, hashes and line numbers, unless one of them is the decision under review.
- **`TODO`s and notes to the author.** They go in your notes to the user, not in the option.
- **Tool footers** such as "Generated with …".
- **Empty template sections** and status placeholders.
- **The author's boilerplate blocks**, such as a personal risk-rating table. Keep the warning they carry, in plain words.
- **Generic summaries** that restate the change in abstract terms.

Give each fact one home. If the opening gives the number, the testing section doesn't repeat it.

## Language

- **Use plain words instead of internal names.** If an identifier must appear, say what it is first: "the checkout error alert (`CheckoutErrorRate`)". Define project jargon or replace it.
- **Write complete sentences, in bullets too.**
  - Avoid "Label: fragment" bullets such as "- **CI:** 6 min faster". Write "PR checks finish about 6 minutes sooner" instead.
  - A bold label in front of a short paragraph is fine now and then. Don't make it the default shape.
- **Use concrete verbs and specific nouns.** Not "streamlines the workflow" or "manages requests throughout their lifecycle". Say who does what differently.
- **Give numbers with units and a baseline**, such as "4 min → 70 s".
  - Round to what matters, and keep numbers consistent between the title and the body.
  - Use absolute dates.
- **Use present tense for what the PR does, and past tense for what was observed.** "I" and "we" are fine.
- **Avoid em dashes.** Use a comma, a colon, parentheses or two sentences instead.
- **Cut hype.** No hype words, no emoji except a single ⚠️ on a real hazard, and only a little bold.

## Formatting (GitHub-flavored markdown)

- **Headings** only when there are three or more sections or about 200+ words. Otherwise use short paragraphs.
- **Bullets** for parallel facts, **prose** for reasoning, **tables** for comparisons.
- **Code blocks** for anything a reader might copy.
- **Links** on the noun: "[the backtest](…)", never "click here".
- **Ticket links** follow the repo's habit. If there's no habit, a footer line keeps the opening free for the point.

## Preserve

- **Closing keywords** (`Closes #123`), because automation depends on them.
- **Images and attachments**, because they can't be regenerated.
- **Template sections and checklists the repo requires.** Fill them in properly instead of deleting them.
- **Machine-managed content.** Keep HTML comments and bot or tooling markers exactly as they are, in the same place.
- **Existing @mentions that ask someone something.** Don't add new ones.

## Choosing the 2–3 options

Each option must be a defensible final answer for this PR. Options must differ in what they emphasize or how much they say, not just in wording. If two drafts share an emphasis and come within about 15% of each other's length, cut one or drop it.

- **A, the recommendation.**
  - It answers the most important questions in plain language, in about 250 words or fewer.
  - Recommend the one you would post if it were your PR, and say why in a few words.
  - When two lengths would both work, recommend the shorter one.
- **B, a different depth**: a shorter option, or a fuller one of up to about 400 words.
- **C, a different emphasis that suits this PR**:
  - the people affected and their workflows
  - decisions to check
  - rollout and operations
  - the larger project
  - evidence
  - a walkthrough of a big diff
  - the user's own role, when they aren't the author (this can be the same option as the people affected)

If the current description already answers the questions best, say so and recommend keeping it, with small fixes if needed. For a trivial PR, two options are plenty. Past PRs in the repo show conventions such as ticket links and section style. They don't set the length.
