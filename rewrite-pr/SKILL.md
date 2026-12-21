---
name: rewrite-pr
description: Rewrite the title and description of an existing GitHub pull request so its readers can tell what it changes for them, why, and what to check, without having to ask. Reads the diff, linked tickets, review discussion and related conversations, previews 2-3 description options and 3-5 title options in the terminal, and edits the PR only after the user approves. Use whenever someone wants to rewrite, clean up, tighten, shorten, fix or improve an existing PR's description, body, summary or title, or complains that a PR write-up is too long, unclear or AI-sounding ("rewrite the description for #482", "this PR description is a wall of text", "give me better titles for my PR"), even if they never say "rewrite". Not for opening a new PR or for reviewing code.
---

# Rewrite a PR's title and description

A PR description is read by people who know the codebase but not the ticket, the chat threads or the coding session. They read the first paragraph and skim the rest. They come away either understanding the change or with a list of questions for the author.

Agent-written descriptions fail them in predictable ways. They explain the mechanism before the effect. They list every file and test run. And they still leave the obvious questions unanswered.

Your job is to understand the change and work out what its readers will wonder. Then write the shortest description that answers it, and let the user choose.

## Ground rules

- **Preview, then wait.**
  - Don't change the PR on GitHub until the user approves a specific option.
  - The description and the title are approved separately, and either can be kept as is.
  - If the user explicitly asks you to apply without a preview, apply your recommended options and then show what you applied.
- **Accurate, with sources.**
  - Every claim must hold for the code and results as they are now. Descriptions go stale as code changes in review and numbers drift.
  - Say where evidence comes from: CI, a local run, or the author's report. Drop evidence from an earlier revision, or label it as such.
  - The author's own measurements still count if nothing since has changed what they measured.
  - Never invent results, numbers or reasons. What the ticket or the author's comments say counts as a source; attribute it when the code can't confirm it.
- **Postable as is.**
  - Every option must be ready to paste. No `TODO`s, notes to the author, review-bot history or guesses.
  - Unknowns and open questions go in your notes to the user.
  - A direct question to reviewers is fine when the author genuinely needs their answer.
- **Keep what you can't regenerate**: images and screenshots, closing keywords (`Closes #123`), sections a PR template requires, and machine-managed content such as HTML comments, bot or stacking-tool markers, and the `[PROJ-12]: https://…` link lines that tracker integrations append.
- **No attribution footer.**
  - A rewrite isn't a new PR, so don't add the "Generated with …" line your harness may append to PRs it opens, and drop existing ones.
  - Keep an AI-assistance disclosure only if the repo's template or the user requires one.
- **Someone else's PR.**
  - If the user isn't the author, they are usually a reviewer or someone the change affects, so make one option answer their questions.
  - Write in a voice the author could keep: neutral, or the author's own "I".
  - Before editing, say whose PR it is and get an explicit go-ahead.

## 1. Find the PR and the brief

Work out which PR from the user's message: a number, a URL, a branch, or "this PR" (the current branch, `gh pr view`). If it's ambiguous, ask.

Note who is asking. Compare `gh api user` with the PR author, and if they differ, work out the user's role from the conversation, the ticket or the code.

The user's guidance overrides the defaults in this skill:

- **A named audience** ("on-call needs to read it", "for the data team"): write for that reader.
- **A length complaint** ("too long", "wall of text"): aim for the recommended option at about half the current length or less.
- **A scope**: only an explicit request ("just the title", "keep the title") limits you to one part. "Rewrite the description" usually means the whole write-up, so still offer titles.

## 2. Read the PR and what's around it

Run the context script (`${CLAUDE_SKILL_DIR}` is the folder this SKILL.md is in):

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/pr_context.py" <PR number, URL or branch> [--repo OWNER/NAME]
```

The script prints:

- the metadata, the current title and description, and the checks
- commits, with those made after the description was last edited marked as such
- the diff (trimmed), and the review conversation
- tickets and referenced PRs, and other PRs that mention the same ticket
- CODEOWNERS, and the workflows that run when the PR merges
- the PR template, recently merged titles, and the closest past PRs

It also saves a snapshot folder. Note its path for steps 4 and 7.

If the script can't run, gather the same with `gh pr view --json ...`, `gh pr diff`, `gh api repos/OWNER/NAME/pulls/N/comments` and `gh pr list --state merged`.

Then read around the PR, in proportion to the change. A one-line fix needs only the diff. A change to how people work needs the people and the conversations about it.

- **The ticket** usually states the goal better than the code does.
  - Read its description and recent comments with whatever access you have: a CLI, a REST API with credentials from the environment, or MCP tools.
  - Many tickets are written quickly or by AI, and mix real decisions with incidental suggestions and stale assumptions. Use them for the goal and for what people expect, not as a spec.
  - A difference from an incidental detail isn't worth mentioning. A difference from what people expect is.
- **The conversations.** Read the review threads.
  - If you have chat or wiki search, search for the ticket key, the PR number, the project name or the subject. Stay within what your tools allow, and ask the user before searching private conversations if your tool requires consent.
  - The questions people asked, the concerns they raised, the alternatives they weighed and the decisions they made are the best preview of what reviewers will ask.
  - Treat the author's own notes and drafts as leads, and check them against the final code.
- **The people.**
  - Likely reviewers include the people who reviewed sibling PRs.
  - When the PR changes something people use (an app, a workflow, a ticket template or an alert), find out who they are from admin lists, role checks, ticket templates and their assignees, CODEOWNERS and runbooks, so you can say what changes for each of them.
- **The related work**:
  - sibling PRs and what each one does
  - the plan or design doc
  - anything this PR relies on that isn't merged yet or doesn't exist

Stop when you can answer the questions in step 3.

## 3. Read it as a reviewer

Before drafting, take the reader's seat. Read the title, skim the diff, and recall what they already know: the plan they saw, the ticket, the last discussion. Note what they would wonder, what would surprise them, what they would challenge, and what they would otherwise have to ask the author or dig up themselves. These questions come up often:

- What's new, and what kind of thing is each part: a page, an API, a CLI, a database change, a job, a ticket template?
- What existing behavior changes, for whom, and why?
- For each kind of person who uses it, what do they see or do differently? Is it more work or less?
- What goes live on merge, and what waits for a deploy or a manual step? What breaks if those happen out of order? Watch for implicit deploys:
  - an image tagged `:latest` that ships on the next restart
  - a workflow that syncs or applies on merge
  - a scheduled job that pulls the newest version
- What does it depend on that isn't merged or doesn't exist yet, and where are the other pieces?
- Where does it depart from what people expect (the plan, the ticket, the last discussion), and why?
- Does it work? What was tested, where, and on which revision?
- How can a reviewer see it or try it? If the PR adds something people can call, open or run (an API, a service, a CLI, a page, a dashboard), this is usually their first practical question.
- What do reviewers need to decide or do?

Skip the questions that don't apply, and add the ones this PR raises. The answers are what the description is made of. A paragraph of the old description that answers nobody's question is a candidate to cut.

Mark the **critical caveats**: facts a reader must not miss, such as what breaks out of order, one-way steps, what goes live on merge, or a known gap.

- Check each failure mode in the code or config rather than inferring it.
- Every option includes the caveats, however short it is.
- That includes a step someone must take before or after merging, such as retargeting a stacked PR. Facts only the author needs go in your notes instead.

## 4. Draft the options

Read `references/descriptions.md` and `references/titles.md` before drafting. Descriptions and titles are different crafts with separate rules. Read `references/examples.md` too, at least the first time in a session. It shows the shape of good rewrites, not facts to reuse.

**Descriptions: 2-3 options, recommended first.**

- Option A answers the most important questions first, in plain language, before any mechanism.
- Keep A to about 250 words and the fullest option to about 400, unless the user asks for more.
- Critical caveats and the answers to the top questions win over the length cap. When A runs long, cut mechanism first.
- Options must differ in emphasis or depth, not just in wording.
- If the user isn't the author, make one option for the user's role.
- If the current description is already the strongest, recommend keeping it, with small fixes if needed.

**Titles: 3-5 options, recommended first.**

- Follow the format of the repo's recently merged titles, not the author's habit.
- If the current title is already the best, show it as option 1, `Keep current: <title>`, and still offer alternatives.

**Merged PRs and drafts.**

- For a merged PR, the reader is now someone arriving from `git blame` or an incident, even if the user named reviewers.
  - Describe what is true now: that it's live, since when, and any leftovers.
  - Point to later PRs that changed the same code.
  - Drop merge plans that are done.
- For a draft, say in one line what it's waiting on, if you know.

Save every option before you show it, so what gets applied is exactly what the user saw:

- Write them to `round-1/description-A.md` (and `-B.md`, `-C.md`) and `round-1/titles.txt` in the snapshot folder.
- Put one title per line in `titles.txt`, in the order shown. Option 1 is line 1, even when it's the current title.
- Each later round of feedback goes in `round-2/`, `round-3/` and so on.

## 5. Show the preview

Write the preview in your reply as normal markdown so the terminal renders it, and don't put the drafts in code blocks. In this order:

1. **One line on what you read and checked**, for example `Read: diff (+37/−2, 3 files) · PROJ-212 + 6 comments · 12 review comments · sibling PR #189 · Slack thread on the rollout`. Then up to five terse notes:
   - claims in the old description that are no longer true
   - open questions and facts you couldn't verify
   - what you deliberately left out
   - review questions the new text answers
2. **Each description option**:
   - a `#` banner line with the letter, the angle and an approximate word count (visible words, not URLs)
   - an italic line saying who it's for, and for A, why it's recommended
   - the description itself, then a `---` rule
   - Machine-managed lines don't render on GitHub, such as tracker link definitions and HTML comments. Keep them in the saved files, leave them out of the preview, and say so in the notes.
   - `python3 "${CLAUDE_SKILL_DIR}/scripts/count.py" <files>` gives the word and character counts.
3. **The titles**, after the descriptions so they aren't buried.
   - Show the current title, then the numbered options with each full title's character count.
   - When the title is what the user is stuck on, add a few words per option on its framing.
4. **One line on how to reply.**

```
Read: …
- …

---

# A · Concise (recommended) · 140 words
*Best for: reviewers who need the what and why in 30 seconds; recommended because …*

<description A>

---

# B · For the people it affects · 230 words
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

## 6. Handle the reply

- **Approval** of a description, a title or both: apply what was approved right away (step 7), even if the other part is still being revised. "Looks good, ship it" with no specific pick means your recommended options.
- **Feedback**: revise and preview again.
  - For a targeted change ("A, but drop the table"), show only the revised option.
  - For a change of direction ("too formal", "focus on rollout"), draft a fresh set.
  - Keep honoring earlier feedback in later rounds.
- **Keep the current one**: leave that field untouched.

## 7. Apply

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/apply.py" <PR URL> --snapshot <snapshot folder> \
  [--body-file <snapshot>/round-N/description-X.md] \
  [--title-file <snapshot>/round-N/titles.txt --title-line K]
```

The script refuses to run if the PR's title or description changed since the snapshot. If that happens, show the user what changed and ask how to proceed.

Otherwise it backs up the live version, applies the edit, verifies it, and prints a restore command. Confirm in one line with the PR link, and don't reprint the description.

Without the script:

- Use `gh pr edit <PR> --body-file <file>` for the description.
- For the title, use `gh pr edit <PR> --title "$(cat <file>)"`. Never paste a title containing backticks or `$` straight into a double-quoted shell string.

## Notes

- **A stack or series of PRs**: gather context for all of them, keep the framing consistent, and preview each PR.
- **New @mentions**: don't add any, because they notify people.
