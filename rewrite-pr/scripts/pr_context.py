#!/usr/bin/env python3
"""Gather the context needed to rewrite a GitHub pull request's title and description.

Usage:
  pr_context.py [PR] [--repo OWNER/NAME] [--max-diff-lines N] [--no-diff] [--no-related]
                [--out-dir DIR]

PR can be a number, a URL, or a branch name. Leave it out to use the current branch's PR.

Prints one readable report: metadata, the current title and description, commits,
changed files, the diff (trimmed), the review conversation, ticket keys and referenced
PRs, other PRs that mention the same ticket, the repo's PR template and recent merged
PR titles. It also saves a snapshot of the current title and description, which apply.py
uses to back them up and to notice if someone else edits the PR in the meantime.

Needs only Python 3 and an authenticated `gh` CLI. It only reads from GitHub.
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

PR_FIELDS = [
    "url", "number", "title", "body", "state", "isDraft", "author", "createdAt", "updatedAt",
    "mergedAt", "baseRefName", "headRefName", "additions", "deletions", "changedFiles",
    "labels", "reviewRequests", "reviews", "comments", "commits", "files",
    "statusCheckRollup", "closingIssuesReferences",
]
OPTIONAL_FIELDS = {"statusCheckRollup", "closingIssuesReferences"}

NOISY_FILE = re.compile(
    r"(^|/)(package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|"
    r"poetry\.lock|uv\.lock|Pipfile\.lock|Cargo\.lock|go\.sum|Gemfile\.lock|composer\.lock|"
    r"mix\.lock|flake\.lock|\.terraform\.lock\.hcl|.*\.min\.(js|css)|.*\.map|.*\.snap)$"
    r"|(^|/)(vendor|node_modules|dist|build|__generated__|generated)/"
)
TICKET_KEY = re.compile(r"\b([A-Z][A-Z0-9]{1,9})-(\d{1,6})\b")
NOT_TICKETS = {
    "UTF", "SHA", "ISO", "RFC", "CVE", "GHSA", "PYSEC", "HTTP", "TLS", "SSL", "AES", "RSA",
    "MD", "PEP", "ECMA", "IEEE", "ANSI", "X", "COVID", "FIPS", "SOC", "PCI", "GPT", "LLAMA",
    "H", "V", "P", "R", "S", "T", "Q", "QWEN", "GEMMA", "MI", "SM", "GFX", "CPU", "GPU",
}
GH_REF = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+)/(pull|issues)/(\d+)")
SHORT_REF = re.compile(r"(?<![\w/])(?:([\w.-]+/[\w.-]+))?#(\d+)\b")


def gh(args, check=True):
    r = subprocess.run(["gh"] + args, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args)} failed: {r.stderr.strip()[:500]}")
    return r


def gh_json(args, check=True):
    r = gh(args, check=check)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    # `gh api --paginate` prints one JSON document per page; merge them.
    dec, text, pos, docs = json.JSONDecoder(), r.stdout, 0, []
    while pos < len(text):
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos >= len(text):
            break
        doc, pos = dec.raw_decode(text, pos)
        docs.append(doc)
    if len(docs) == 1:
        return docs[0]
    if all(isinstance(d, list) for d in docs):
        return [x for d in docs for x in d]
    return docs


def login(obj):
    return ((obj or {}).get("login") or (obj or {}).get("name") or "?")


def is_bot(name):
    n = (name or "").lower()
    return n.endswith("[bot]") or n.endswith("-bot") or n.endswith("bot") or n in {
        "copilot", "copilot-pull-request-reviewer", "github-actions", "dependabot", "renovate",
        "coderabbitai", "sonarqubecloud", "sonarcloud", "codecov", "atlassian", "linear"}


def clip(text, limit):
    text = (text or "").strip()
    return text if len(text) <= limit else text[:limit].rstrip() + f" …[+{len(text) - limit} chars]"


def visible_words(text):
    """Words as a reader sees them: link targets and bare URLs don't count."""
    t = re.sub(r"\]\([^)]*\)", "]", text or "")
    t = re.sub(r"<[^>]+>|https?://\S+", " ", t)
    return sum(1 for w in t.split() if re.search(r"[A-Za-z0-9]", w))


def one_line(text, limit=200):
    return clip(re.sub(r"\s+", " ", text or ""), limit)


def fetch_pr(pr, repo):
    fields = list(PR_FIELDS)
    base = ["pr", "view"] + ([pr] if pr else []) + (["-R", repo] if repo else [])
    for _ in range(3):
        r = gh(base + ["--json", ",".join(fields)], check=False)
        if r.returncode == 0:
            return json.loads(r.stdout)
        unknown = [f for f in OPTIONAL_FIELDS if f in fields and f in r.stderr]
        if not unknown:
            raise RuntimeError(r.stderr.strip() or "gh pr view failed")
        fields = [f for f in fields if f not in unknown]
    raise RuntimeError("could not read the pull request")


def split_diff(diff_text):
    files, cur = [], None
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/(.*?) b/(.*)$", line)
            cur = {"path": m.group(2) if m else line[11:], "lines": [line]}
            files.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    return files


def find_template(api, owner, name):
    for d in [".github", "", "docs"]:
        listing = gh_json(api + [f"repos/{owner}/{name}/contents" + (f"/{d}" if d else "")], check=False)
        if not isinstance(listing, list):
            continue
        for item in listing:
            nm = item.get("name", "")
            if re.fullmatch(r"pull_request_template(\.md|\.txt)?", nm, re.I) and item.get("type") == "file":
                f = gh_json(api + [f"repos/{owner}/{name}/contents/{item['path']}"], check=False)
                if f and f.get("content"):
                    return item["path"], base64.b64decode(f["content"]).decode("utf-8", "replace")
            if nm.lower() == "pull_request_template" and item.get("type") == "dir":
                sub = gh_json(api + [f"repos/{owner}/{name}/contents/{item['path']}"], check=False) or []
                names = ", ".join(s.get("name", "") for s in sub if isinstance(s, dict))
                return item["path"] + "/", f"(multiple templates: {names})"
    return None, None


def fetch_text(api, owner, name, path, ref):
    f = gh_json(api + [f"repos/{owner}/{name}/contents/{path}?ref={ref}"], check=False)
    if isinstance(f, dict) and f.get("content"):
        return base64.b64decode(f["content"]).decode("utf-8", "replace")
    return None


DEPLOY_HINTS = [("terraform apply", r"terraform\s+apply|tofu\s+apply"), ("helm", r"helm\s+(upgrade|install)"),
                ("kubectl apply", r"kubectl\s+apply"), ("docker push", r"docker\s+push|push:\s*true"),
                (":latest tag", r":latest\b"), ("deploy", r"\bdeploy"), ("publish/release", r"\b(publish|release)\b"),
                ("sync", r"\bsync\b")]


def merge_workflows(api, owner, name, base, changed_paths, default=None):
    """Workflows that run when this PR merges (into its base, and into the default branch if it's
    stacked on another PR's branch), with hints about what they do."""
    targets = [base] + ([default] if default and default != base else [])
    ref = default or base
    listing = gh_json(api + [f"repos/{owner}/{name}/contents/.github/workflows?ref={ref}"], check=False)
    if not isinstance(listing, list):
        return []
    paths = [i["path"] for i in listing if i.get("type") == "file" and i.get("name", "").endswith((".yml", ".yaml"))][:40]
    with ThreadPoolExecutor(max_workers=8) as ex:
        texts = list(ex.map(lambda pth: fetch_text(api, owner, name, pth, ref), paths))
    found = []
    for pth, text in zip(paths, texts):
        if not text:
            continue
        on = re.search(r"(?ms)^on:\s*(.*?)(?=^\S)", text + "\nzz:")
        trig = on.group(1) if on else ""
        if re.match(r"^on:\s*\[?.*\bpush\b", text, re.M):
            trig += " push"
        why = []
        if re.search(r"\bpush\b", trig):
            br = re.search(r"push:\s*\n\s+branches(?:-ignore)?:\s*\[?([^\]\n]*)\]?((?:\n\s+-\s*\S+)*)", trig)
            names = (br.group(1) + " " + br.group(2)) if br else ""
            hit = [t for t in targets if not br or re.search(rf"(^|[\s,'\"\[]){re.escape(t)}($|[\s,'\"\]])", names) or "*" in names]
            if hit:
                why.append("push to " + " or ".join(hit))
        if re.search(r"\bschedule\b", trig):
            why.append("schedule")
        if not why:
            continue
        pf = re.search(r"push:[\s\S]*?paths:\s*\n((?:\s+-\s*.+\n)+)", trig)
        if pf and "push" in " ".join(why):
            pats = [x.strip().lstrip("- ").strip("'\"") for x in pf.group(1).splitlines() if x.strip()]
            pref = [x.split("*")[0] for x in pats if not x.startswith("!")]
            if pref and not any(cp.startswith(pr) for cp in changed_paths for pr in pref):
                why = [w for w in why if not w.startswith("push")]
                if not why:
                    continue
        hints = [h for h, rx in DEPLOY_HINTS if re.search(rx, text, re.I)]
        title = re.search(r"(?m)^name:\s*(.+)$", text)
        found.append(f"- {title.group(1).strip() if title else pth} ({pth}): runs on {', '.join(why)}"
                     + (f"; mentions {', '.join(hints)}" if hints else ""))
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pr", nargs="?", help="PR number, URL or branch (default: current branch's PR)")
    ap.add_argument("--repo", "-R", help="OWNER/NAME, if PR is a number or branch outside a clone")
    ap.add_argument("--max-diff-lines", type=int, default=1500)
    ap.add_argument("--no-diff", action="store_true", help="skip the diff (e.g. for title-only work)")
    ap.add_argument("--no-related", action="store_true", help="skip searching for PRs with the same ticket key")
    ap.add_argument("--out-dir", help="where to save the snapshot (default: a temp folder)")
    a = ap.parse_args()

    try:
        pr = fetch_pr(a.pr, a.repo)
    except RuntimeError as e:
        sys.exit(f"Could not read the PR: {e}\nPass a PR URL, or a number with --repo OWNER/NAME.")

    m = re.match(r"https://([^/]+)/([^/]+)/([^/]+)/pull/(\d+)", pr["url"])
    host, owner, name, number = m.group(1), m.group(2), m.group(3), int(m.group(4))
    repo = f"{owner}/{name}"
    repo_arg = repo if host == "github.com" else f"{host}/{repo}"  # gh -R form
    api = ["api"] if host == "github.com" else ["api", "--hostname", host]
    author = login(pr.get("author"))
    out = []
    p = out.append

    # When was the description last edited? Commits after that are where it's likely stale.
    q = ("query($o:String!,$n:String!,$num:Int!){repository(owner:$o,name:$n){pullRequest(number:$num)"
         "{lastEditedAt createdAt mergeCommit{oid}}}}")
    meta = gh_json(api + ["graphql", "-f", f"query={q}", "-f", f"o={owner}", "-f", f"n={name}",
                          "-F", f"num={number}"], check=False) or {}
    prmeta = (((meta.get("data") or {}).get("repository") or {}).get("pullRequest") or {}) if isinstance(meta, dict) else {}
    body_edited = prmeta.get("lastEditedAt") or prmeta.get("createdAt") or pr.get("createdAt") or ""

    # Snapshot for apply.py
    snap_dir = a.out_dir or os.path.join(tempfile.gettempdir(), "rewrite-pr", f"{owner}-{name}-{number}")
    os.makedirs(snap_dir, exist_ok=True)
    snapshot = {"url": pr["url"], "repo": repo, "number": number, "title": pr["title"],
                "body": pr.get("body") or "", "updatedAt": pr.get("updatedAt"),
                "fetchedAt": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with open(os.path.join(snap_dir, "original.json"), "w") as f:
        json.dump(snapshot, f, indent=1)
    with open(os.path.join(snap_dir, "original-body.md"), "w") as f:
        f.write(snapshot["body"])

    # Header
    state = "MERGED" if pr.get("mergedAt") else pr.get("state")
    if pr.get("isDraft"):
        state += " (draft)"
    requested = [login(r) for r in (pr.get("reviewRequests") or [])]
    reviewed = {}
    for r in pr.get("reviews") or []:
        reviewed[login(r.get("author"))] = r.get("state")
    checks = {}
    for c in pr.get("statusCheckRollup") or []:
        k = (c.get("conclusion") or c.get("state") or c.get("status") or "UNKNOWN").upper()
        checks[k] = checks.get(k, 0) + 1
    p(f"# PR context: {repo}#{number}")
    p(f"- URL: {pr['url']}")
    p(f"- State: {state} · author: {author} · created {pr.get('createdAt', '')[:10]} · updated {pr.get('updatedAt', '')[:10]}")
    p(f"- Branches: {pr.get('headRefName')} → {pr.get('baseRefName')}"
      + (f" · merged {pr['mergedAt'][:10]}" if pr.get("mergedAt") else ""))
    p(f"- Description last edited: {body_edited[:16].replace('T', ' ') or 'unknown'} UTC"
      + (" (never edited since the PR was opened)" if not prmeta.get("lastEditedAt") and prmeta else ""))
    p(f"- Size: +{pr.get('additions')}/−{pr.get('deletions')} in {pr.get('changedFiles')} files, "
      f"{len(pr.get('commits') or [])} commits")
    if pr.get("labels"):
        p("- Labels: " + ", ".join(l.get("name", "") for l in pr["labels"]))
    p("- Reviewers: " + (", ".join(f"{k} ({v.lower()})" for k, v in reviewed.items() if not is_bot(k)) or "none yet")
      + ("; requested: " + ", ".join(requested) if requested else ""))
    if checks:
        p("- Checks: " + ", ".join(f"{v} {k.lower()}" for k, v in sorted(checks.items())))
    p(f"- Snapshot of the current title and description: {snap_dir}/original.json")
    p("")

    body = pr.get("body") or ""
    rollup = pr.get("statusCheckRollup") or []
    if rollup:
        def ck_state(c):
            return (c.get("conclusion") or c.get("state") or c.get("status") or "?").lower()
        order = {"failure": 0, "error": 0, "timed_out": 0, "cancelled": 1, "action_required": 1,
                 "pending": 2, "in_progress": 2, "queued": 2, "success": 3, "neutral": 4, "skipped": 5}
        shown_checks = sorted(rollup, key=lambda c: order.get(ck_state(c), 3))
        shown_checks = [c for c in shown_checks if ck_state(c) not in ("skipped", "neutral")][:12]
        if shown_checks:
            p("## Checks")
            for c in shown_checks:
                nm = c.get("name") or c.get("context") or "?"
                wf = c.get("workflowName")
                url = c.get("detailsUrl") or c.get("targetUrl") or ""
                p(f"- {ck_state(c)}: {(wf + ' / ') if wf else ''}{nm} {url}".rstrip())
            p("")
    p("## Current title")
    p(pr["title"])
    p("")
    p(f"## Current description ({visible_words(body)} words, verbatim between the ~~~~ lines)")
    p("~~~~markdown")
    p(body if body.strip() else "(empty)")
    p("~~~~")
    p("")

    # Commits
    commits = pr.get("commits") or []
    p(f"## Commits ({len(commits)})")
    later = 0
    for c in commits[:60]:
        when = c.get("committedDate") or c.get("authoredDate") or ""
        newer = bool(body_edited and when and when > body_edited)
        later += newer
        p(f"- {when[:10]} {c.get('messageHeadline', '').strip()}" + ("  [after the description's last edit]" if newer else ""))
        mb = (c.get("messageBody") or "").strip()
        mb = re.sub(r"(?im)^(co-authored-by|signed-off-by):.*$", "", mb).strip()
        if mb:
            p("  " + clip(mb, 600).replace("\n", "\n  "))
    if len(commits) > 60:
        p(f"- … {len(commits) - 60} more")
    if later:
        p(f"{later} commit(s) landed after the description was last edited: check its claims against them.")
    p("")

    # Files
    files = pr.get("files") or []
    p(f"## Files changed ({pr.get('changedFiles')})")
    for f in sorted(files, key=lambda f: -(f.get("additions", 0) + f.get("deletions", 0)))[:150]:
        flag = "  (lockfile/generated: diff not shown)" if NOISY_FILE.search(f.get("path", "")) else ""
        p(f"- +{f.get('additions', 0)}/−{f.get('deletions', 0)} {f.get('path')}{flag}")
    if len(files) > 150:
        p(f"- … {len(files) - 150} more")
    p("")

    # Diff
    if not a.no_diff:
        r = gh(["pr", "diff", str(number), "-R", repo_arg], check=False)
        if r.returncode != 0:
            p("## Diff\n(could not fetch: " + one_line(r.stderr, 300) + ")\n")
        else:
            chunks = split_diff(r.stdout)
            # Behavior lives in non-test files: show those first, then tests, so the line budget goes to what matters.
            test_rx = re.compile(r"(^|/)(tests?|__tests__|spec|testdata|fixtures)/|[._-](test|spec)\.[A-Za-z0-9]+$|(^|/)test_[^/]+$", re.I)
            chunks.sort(key=lambda c: bool(test_rx.search(c["path"])))
            shown, skipped, total, budget, cut = [], [], 0, a.max_diff_lines, []
            for ch in chunks:
                if NOISY_FILE.search(ch["path"]):
                    skipped.append(ch["path"])
                    continue
                total += len(ch["lines"])
                if budget <= 0:
                    cut.append(ch["path"])
                    continue
                take = ch["lines"][:budget]
                budget -= len(take)
                shown.extend(take)
                if len(take) < len(ch["lines"]):
                    shown.append(f"… [{len(ch['lines']) - len(take)} more lines in {ch['path']}]")
            p(f"## Diff ({total} lines" + (f", showing the first {a.max_diff_lines}" if total > a.max_diff_lines else "") + ")")
            if skipped:
                p("Not shown (lockfiles/generated): " + ", ".join(skipped))
            if cut:
                p("Not shown (over the line budget): " + ", ".join(cut))
                p(f"See more with: gh pr diff {number} -R {repo_arg}  (or read the files in a local checkout)")
            p("```diff")
            p("\n".join(shown))
            p("```")
            p("")

    # Conversation
    p("## Conversation")
    reviews = [r for r in (pr.get("reviews") or []) if (r.get("body") or "").strip()]
    comments = pr.get("comments") or []
    inline = gh_json(api + [f"repos/{repo}/pulls/{number}/comments", "--paginate"], check=False) or []
    if not (reviews or comments or inline):
        p("(no comments or reviews yet)")
    for r in reviews:
        who = login(r.get("author"))
        if is_bot(who):
            p(f"- [review] {who} (bot, {r.get('state', '').lower()}): {one_line(r.get('body'), 400)}")
        else:
            p(f"- [review] {who} ({r.get('state', '').lower()}, {(r.get('submittedAt') or r.get('createdAt') or '')[:10]}): {clip(r.get('body'), 1500)}")
    latest_bot = {}
    for c in comments:  # keep only the latest of near-identical bot comments
        who = login(c.get("author"))
        if is_bot(who):
            latest_bot[(who, one_line(c.get("body"), 120))] = c
    for c in comments:
        who = login(c.get("author"))
        if is_bot(who):
            if latest_bot.get((who, one_line(c.get("body"), 120))) is not c:
                continue
            p(f"- [comment] {who} (bot): {one_line(c.get('body'), 800)}")
        else:
            p(f"- [comment] {who} ({c.get('createdAt', '')[:10]}): {clip(c.get('body'), 1500)}")
    for c in inline if isinstance(inline, list) else []:
        who = login(c.get("user"))
        where = f"{c.get('path')}:{c.get('line') or c.get('original_line') or '?'}"
        if is_bot(who):
            p(f"- [inline] {who} (bot) on {where}: {one_line(c.get('body'), 160)}")
        else:
            reply = " (reply)" if c.get("in_reply_to_id") else ""
            p(f"- [inline] {who}{reply} on {where} ({(c.get('created_at') or '')[:10]}): {clip(c.get('body'), 1000)}")
    p("")

    # Tickets and references
    p("## Tickets and references")
    closing = pr.get("closingIssuesReferences") or []
    if closing:
        p("- Closes: " + ", ".join(f"#{i.get('number')} {i.get('title', '')}".strip() for i in closing))
    sources = {"title": pr["title"], "branch": pr.get("headRefName") or "", "description": body,
               "commits": "\n".join((c.get("messageHeadline") or "") + "\n" + (c.get("messageBody") or "") for c in commits)}
    keys = {}
    for where, text in sources.items():
        for prefix, num in TICKET_KEY.findall(text.upper() if where == "branch" else text):
            if prefix in NOT_TICKETS:
                continue
            keys.setdefault(f"{prefix}-{num}", []).append(where)
    if keys:
        p("- Ticket keys: " + "; ".join(f"{k} (in {', '.join(sorted(set(v)))})" for k, v in keys.items()))
        p("  Read these tickets with whatever access you have (issue-tracker CLI, API or MCP tools).")
    else:
        p("- Ticket keys: none found")
    refs = set()
    for text in (body, sources["commits"]):
        for o, n, kind, num in GH_REF.findall(text):
            refs.add(f"{o}/{n}#{num}")
        for rp, num in SHORT_REF.findall(text):
            refs.add(f"{rp or repo}#{num}")
    refs.discard(f"{repo}#{number}")
    if refs:
        p("- PRs/issues referenced in the description or commits: " + ", ".join(sorted(refs)))
    links = sorted(set(re.findall(r"https?://[^\s)>\]]+", body)) - {pr["url"]})
    other_links = [u for u in links if "github.com" not in u]
    if other_links:
        p("- Other links in the description: " + ", ".join(other_links[:20]))
    p("")

    if keys and not a.no_related:
        p("## Other PRs that mention the same ticket")
        found = False
        for k in list(keys)[:3]:
            res = gh_json(["search", "prs", k, "--owner", owner, "--json", "number,title,url,state,repository,isDraft,body",
                           "--limit", "20"], check=False) or []
            for s in res:
                if s.get("url") == pr["url"]:
                    continue
                if not re.search(rf"\b{re.escape(k)}\b", f"{s.get('title', '')}\n{s.get('body') or ''}", re.I):
                    continue  # search matched the key's parts, not the key
                found = True
                rn = (s.get("repository") or {}).get("nameWithOwner") or ""
                p(f"- [{k}] {rn}#{s.get('number')} ({s.get('state', '').lower()}{', draft' if s.get('isDraft') else ''}): {s.get('title')}")
        if not found:
            p("(none found)")
        p("")

    # What runs on merge, and who owns the code
    base = pr.get("baseRefName") or "main"
    changed = [f.get("path", "") for f in files]
    repo_info = gh_json(api + [f"repos/{owner}/{name}"], check=False) or {}
    default = repo_info.get("default_branch") if isinstance(repo_info, dict) else None
    wf = merge_workflows(api, owner, name, base, changed, default)
    p("## What runs when this merges")
    if default and default != base:
        auto_del = repo_info.get("delete_branch_on_merge") if isinstance(repo_info, dict) else None
        p(f"This PR targets `{base}`, not `{default}`: it's stacked on another branch."
          + (" The repo doesn't delete branches on merge, so GitHub won't retarget this PR when its base merges."
             if auto_del is False else ""))
    if wf:
        p("Workflows on the base branch that run on push or on a schedule (check what merging deploys, syncs or publishes):")
        for line in wf:
            p(line)
    else:
        p("(no push-triggered or scheduled workflows found)")
    for cpath in (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS", None):
        if cpath is None:
            p("### CODEOWNERS: none found")
            break
        co = fetch_text(api, owner, name, cpath, base)
        if co:
            rules = [l for l in co.splitlines() if l.strip() and not l.lstrip().startswith("#")]
            rel = [l for l in rules if any(c.startswith(l.split()[0].lstrip("/").split("*")[0]) for c in changed)] or rules
            p(f"### CODEOWNERS ({cpath}), rules that match the changed files" if rel is not rules else f"### CODEOWNERS ({cpath})")
            for l in rel[:15]:
                p("- " + l.strip())
            break
    p("")

    # Conventions
    p("## Repo conventions")
    tpath, tpl = find_template(api, owner, name)
    if tpath:
        p(f"### PR template ({tpath})")
        p(clip(tpl, 3000))
    else:
        p("### PR template: none found")
    recent = gh_json(["pr", "list", "-R", repo_arg, "--state", "merged", "--limit", "30", "--json", "number,title,author"], check=False) or []
    if recent:
        p("### Recently merged PR titles (★ = this PR's author)")
        for r in recent:
            if r.get("number") == number:
                continue
            who = login(r.get("author"))
            p(f"- {'★ ' if who == author else ''}{r.get('title')}  ({who})")
    # Closest precedents: recently merged PRs that touched the same files.
    cur_paths = {f.get("path") for f in files}
    near = gh_json(["pr", "list", "-R", repo_arg, "--state", "merged", "--limit", "40",
                    "--json", "number,title,author,body,files"], check=False) or []
    scored = []
    for r in near:
        if r.get("number") == number:
            continue
        shared = len(cur_paths & {f.get("path") for f in (r.get("files") or [])})
        if shared:
            scored.append((shared, r))
    scored.sort(key=lambda x: -x[0])
    if scored:
        p("### Recently merged PRs that touched the same files (closest precedents for length and shape)")
        for shared, r in scored[:3]:
            b = r.get("body") or ""
            p(f"- #{r.get('number')} by {login(r.get('author'))}, shares {shared} file(s), {len(b.split())} words: "
              f"{r.get('title')}: {one_line(b, 200) or '(empty)'}")
    mine = gh_json(["pr", "list", "-R", repo_arg, "--state", "merged", "--author", author, "--limit", "7",
                    "--json", "number,title,body"], check=False) or []
    mine = [r for r in mine if r.get("number") != number][:5]
    if mine:
        p(f"### {author}'s recent merged descriptions in this repo (for conventions like ticket links and length;")
        p("### they may be agent-written themselves, so don't treat them as models of good writing)")
        for r in mine:
            b = r.get("body") or ""
            p(f"- #{r.get('number')} ({len(b.split())} words): {one_line(b, 160) or '(empty)'}")
    p("")

    report = "\n".join(out) + "\n"
    with open(os.path.join(snap_dir, "context.md"), "w") as f:
        f.write(report)
    sys.stdout.write(report)


if __name__ == "__main__":
    main()
