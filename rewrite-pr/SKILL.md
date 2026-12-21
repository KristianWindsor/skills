---
name: rewrite-pr
description: Rewrite the title and description of an existing GitHub pull request so a busy reviewer can tell what it does, why it matters and what to check. Reads the diff, linked tickets and review discussion, previews 2-3 description options and 3-5 title options in the terminal, and edits the PR only after the user approves. Use whenever someone wants to rewrite, clean up, tighten, shorten, fix or improve an existing PR's description, body, summary or title, or complains that a PR write-up is too long, unclear or AI-sounding ("rewrite the description for #482", "this PR description is a wall of text", "give me better titles for my PR"), even if they never say "rewrite". Not for opening a new PR or for reviewing code.
---

# Rewrite a PR's title and description

A PR description is read by a reviewer who knows the codebase but hasn't read the ticket or seen the coding session. They read the first paragraph, skim the rest, and decide how carefully to review. Agent-written descriptions fail that reader in predictable ways. They open with internals instead of the point. They list every file and test run, and narrate how the work went. They pad small PRs with template sections and leave out why a big PR matters. Your job is to understand the change better than the current description does, write the versions a busy reviewer will actually read, and let the user choose.

## Ground rules

- **Preview, then wait.** Don't change the PR on GitHub until the user approves a specific option. The description and the title are approved separately, and either can be kept as is. If the user explicitly asks you to apply without a preview ("just fix it and update the PR"), apply your recommended options and then show what you applied.
- **True to the code and results as they are now.** Descriptions go stale. Code changes in review, test suites change, and numbers drift. Check every claim and number you reuse against the current diff and the latest results, such as the newest CI run or measurement. Drop evidence that described an earlier revision, or label it as such; never present it as proof for the final code. The author's own measurements, such as a benchmark or a replay you can't re-run, still count if nothing since has changed what they measured. Attribute them and keep them.
- **Never invent results, numbers or reasons.** What the ticket or the author's own comments say counts as a source; if the code can't confirm it, attribute it or flag it. If something that matters is unknown, or would take more than a quick lookup to verify, leave it out of the draft and flag it in your notes. If only the author can supply it, add a visible `TODO:` line.
- **Keep what you can't regenerate**: images and screenshots, closing keywords (`Closes #123`), sections a PR template requires, and machine-managed content such as HTML comments, bot or stacking-tool markers, and the `[PROJ-12]: https://…` link lines that tracker integrations append.
- **No attribution footer.** A rewrite isn't a new PR, so don't add the "Generated with …" line your harness may append to PRs it opens, and drop existing ones. Keep an AI-assistance disclosure only if the repo's template or the user requires one.
- **Someone else's PR**: if the PR's author isn't the user, draft as usual, and before editing say whose PR it is and ask for an explicit go-ahead.

## 1. Find the PR and the brief

Work out which PR from the user's message: a number, a URL, a branch, or "this PR" (the current branch, `gh pr view`). If it's ambiguous, ask. Note any guidance they gave. Their guidance overrides the defaults in this skill:

- **A named audience** ("on-call needs to read it", "for the data team"): build every option around that reader.
- **A length complaint** ("too long", "wall of text"): aim for the recommended option at about half the current length or less. Keep even the fullest option well under the original, at around two-thirds.
- **A scope**: only an explicit request ("just the title", "keep the title as is") limits you to one part. "Rewrite the description" usually means the whole write-up, so still offer title options.

## 2. Understand the change

Run the context script (`${CLAUDE_SKILL_DIR}` is the folder this SKILL.md is in):

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/pr_context.py" <PR number, URL or branch> [--repo OWNER/NAME]
```

It prints the metadata, the current title and description, and commits, with commits made after the description was last edited marked as such. It also prints changed files, the diff (trimmed, without lockfiles), checks, the review conversation, ticket keys and referenced PRs, other PRs that mention the same ticket, the PR template, recently merged titles, the closest past PRs that touched the same files, and the author's recent descriptions in the repo. It saves a snapshot folder; note its path for steps 3 and 6. If the script can't run, gather the same with `gh pr view --json ...`, `gh pr diff`, `gh api repos/OWNER/NAME/pulls/N/comments` and `gh pr list --state merged`.

Then fill the gaps that matter:

- **The ticket.** This is the most important source outside the PR, because it usually states the problem and the goal better than the code or the old description. Fetch every linked ticket with whatever access you have: a CLI (`jira`, `acli`, `linear`, `gh issue view`), a REST API with credentials from the environment, or MCP tools. Read its description and recent comments.
- **The diff.** Read enough to know what behaves differently, what is mechanical, and what could break. For large diffs, focus on the non-mechanical parts. Commits marked as later than the description are where it's most likely stale.
- **The conversation.** Questions reviewers asked show what the old description failed to explain. Answer them in the new description without narrating the review.
- **One hop out**, which you can skip for trivial PRs. Look at the parent epic, sibling PRs (and their merge order), and a design doc or wiki page linked from the ticket. If you have chat or wiki search tools, search once for the ticket key and once for the PR number. Discussions there often hold the real reason for a change or the latest status. Treat what you find, including the author's own notes and earlier drafts, as leads: verify the facts against the final code. Stop once you can explain why the change exists and what state it's in.

Match the effort to the PR, and keep the lookups few. A one-line config change needs the diff and the ticket. Prefer claims those two already prove over claims that need three more lookups. A migration across several repos also needs the sibling PRs and the design doc.

Before drafting, write yourself a short brief (don't show it unless asked):

- **Problem**: what's wrong or missing, for whom, and the most concrete evidence (a number, an incident, a user report).
- **Change**: what behaves differently after merge. Describe behavior, not files.
- **Why this way**: the key decision and the obvious alternative, if a reviewer would wonder.
- **Impact**: who notices what (users, developers, CI, on-call, cost), and what explicitly does not change.
- **Risk**: what could break, how anyone would notice, how to undo it.
- **Evidence**: how it was verified, and what wasn't.
- **State and asks**: whether it's a draft (and what it's waiting on), open, or already merged and live. Also what reviewers must decide or do, merge order and deploy steps.

A line you can't fill is either a gap to flag or something the description shouldn't claim.

## 3. Draft the options

Read `references/descriptions.md` and `references/titles.md` before drafting. Descriptions and titles are different crafts with separate rules. Read `references/examples.md` too, at least the first time in a session: it shows the shape of good rewrites, not facts to reuse.

- **2-3 description options.** A is your recommendation. Options must differ in emphasis or depth, not just wording; `descriptions.md` lists the angles. For a trivial PR, two options are plenty.
- **3-5 title options.** Offer more titles than descriptions, because titles are quick to scan and more people see them. Put your recommendation first and follow the repo's title convention. If the current title is already the best option, recommend keeping it. Show it as option 1, `Keep current: <title>`, and still offer alternatives.
- **For a merged PR**, the reader is now someone arriving from `git blame` or an incident, even if the user named reviewers. Use the reviewers' vocabulary, but describe what is true now: it's live (since when), and what to do about any leftovers. If later PRs changed this code, add a one-line pointer to them. Drop merge plans and checklists that are done.
- **For a draft**, one line on what it's waiting on helps reviewers, if you know.

Save every option before you show it, so what gets applied is exactly what the user saw. In the snapshot folder from step 2, write `round-1/description-A.md` (and `-B.md`, `-C.md`) and `round-1/titles.txt`, with one title per line in the order shown. Option 1 is line 1, even when it's the current title. Each later round of feedback goes in `round-2/`, `round-3/` and so on.

## 4. Show the preview

Write the preview in your reply as normal markdown so the terminal renders it. Don't put the drafts in code blocks. Use this order:

1. **One line on what you read and checked**, for example `Read: diff (+37/−2, 3 files) · PROJ-212 + 6 comments · 12 review comments · sibling PR #189 · latest CI run`. Then up to five terse heads-up bullets:
   - claims in the old description that are no longer true
   - facts you couldn't verify
   - deliberate removals the author might miss
   - open review questions the new text answers
2. **Each description option**: a `#` banner line with the letter, angle and approximate word count (visible words, not URLs). Then an italic line saying who it's for, and for A why it's recommended. Then the description itself, then a `---` rule. Lead with A.
3. **The titles**, after the descriptions so they aren't buried: the current title, then the numbered options with the full title's character count. When the title is what the user is stuck on, add a few words per option on its framing and one line on why you recommend the first.
4. **One line on how to reply.**

```
Read: …
- Heads-up: …

---

# A · Concise (recommended) · 120 words
*Best for: reviewers who need the what and why in 30 seconds; recommended because …*

<description A>

---

# B · Reviewer's brief · 260 words
*Best for: …*

<description B>

---

# Titles
Current: <current title>

1. <title> · 52 chars (recommended)
2. <title> · 47 chars
3. <title> · 61 chars

Reply with your picks, e.g. `A + 2`, `B only`, `title 3`, `keep title`, or tell me what to change. Raw files: <snapshot>/round-1/
```

## 5. Handle the reply

- **Approval** of a description, a title or both: apply what was approved right away (step 6), even if the other part is still being revised. "Looks good, ship it" with no specific pick means your recommended options.
- **Feedback**: revise and preview again. For a targeted change ("A, but drop the table"), show only the revised option. For a change of direction ("too formal", "focus on rollout"), draft a fresh set. Keep honoring earlier feedback in later rounds.
- **Keep the current one**: leave that field untouched.

## 6. Apply

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/apply.py" <PR URL> --snapshot <snapshot folder> \
  [--body-file <snapshot>/round-N/description-X.md] \
  [--title-file <snapshot>/round-N/titles.txt --title-line K]
```

The script refuses to run if the PR's title or description changed since the snapshot. If that happens, show the user what changed and ask how to proceed. Otherwise it backs up the live version, applies the edit, verifies it, and prints a restore command. Confirm in one line with the PR link, and don't reprint the description.

Without the script, use `gh pr edit <PR> --body-file <file>`, and for the title `gh pr edit <PR> --title "$(cat <file>)"`. Never paste a title containing backticks or `$` straight into a double-quoted shell string.

## Notes

- **A stack or series of PRs**: gather context for all of them, keep the merge order and framing consistent, and preview each PR.
- **New @mentions**: don't add any, because they notify people.
