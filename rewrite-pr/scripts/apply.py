#!/usr/bin/env python3
"""Apply an approved title and/or description to a GitHub pull request, safely.

Usage:
  apply.py PR [--repo OWNER/NAME] [--body-file FILE] [--title-file FILE [--title-line N]]
           [--snapshot DIR_OR_JSON] [--dry-run] [--force]

  --body-file    the approved description, exactly as previewed (markdown)
  --title-file   a file holding the approved title; with --title-line N, take line N of a
                 file that lists one title option per line (for example titles.txt)
  --snapshot     the folder (or original.json) that pr_context.py saved. If the live title
                 or description no longer matches it, someone edited the PR after the drafts
                 were written: stop and show the user instead of overwriting their edit.
  --dry-run      show what would change, and change nothing
  --force        apply even if the PR changed since the snapshot

Before editing, it saves the live title and description to backup files and prints the
command that restores them. Reading the title from a file avoids shell-quoting problems:
titles often contain backticks, quotes or $, which a shell would otherwise interpret.
"""
import argparse
import difflib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone


def norm(text):
    return "\n".join(line.rstrip() for line in (text or "").replace("\r\n", "\n").split("\n")).strip()


def gh(args):
    r = subprocess.run(["gh"] + args, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"gh {' '.join(args[:3])} failed: {r.stderr.strip()[:800]}")
    return r.stdout


def read_title(path, line_no):
    lines = [l.strip() for l in open(path, encoding="utf-8").read().splitlines()]
    if line_no:
        if not 1 <= line_no <= len(lines) or not lines[line_no - 1]:
            sys.exit(f"--title-line {line_no} is not a non-empty line of {path}")
        title = lines[line_no - 1]
    else:
        nonempty = [l for l in lines if l]
        if len(nonempty) != 1:
            sys.exit(f"{path} must hold exactly one title (found {len(nonempty)} non-empty lines); use --title-line")
        title = nonempty[0]
    if len(title) > 256:
        sys.exit("Title is longer than GitHub's 256-character limit")
    return title


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pr", help="PR URL, or number with --repo")
    ap.add_argument("--repo", "-R")
    ap.add_argument("--body-file")
    ap.add_argument("--title-file")
    ap.add_argument("--title-line", type=int)
    ap.add_argument("--snapshot")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if not (a.body_file or a.title_file):
        sys.exit("Nothing to apply: pass --body-file and/or --title-file")

    target = [a.pr] + (["-R", a.repo] if a.repo else [])
    live = json.loads(gh(["pr", "view"] + target + ["--json", "url,number,title,body,updatedAt"]))
    new_title = read_title(a.title_file, a.title_line) if a.title_file else None
    new_body = open(a.body_file, encoding="utf-8").read().strip() + "\n" if a.body_file else None
    if new_body is not None and not new_body.strip():
        sys.exit(f"{a.body_file} is empty")

    # Did someone edit the PR after the drafts were written?
    if a.snapshot:
        snap_path = os.path.join(a.snapshot, "original.json") if os.path.isdir(a.snapshot) else a.snapshot
        snap = json.load(open(snap_path, encoding="utf-8"))
        changed = []
        if new_title is not None and norm(snap.get("title")) != norm(live["title"]):
            changed.append(("title", snap.get("title"), live["title"]))
        if new_body is not None and norm(snap.get("body")) != norm(live["body"]):
            changed.append(("description", snap.get("body"), live["body"]))
        if changed and not a.force:
            print(f"STOPPED: the PR's {' and '.join(c[0] for c in changed)} changed since the drafts were written "
                  f"(snapshot {snap.get('fetchedAt')}). Nothing was applied.\n")
            for field, old, new in changed:
                diff = difflib.unified_diff(norm(old).splitlines(), norm(new).splitlines(),
                                            f"{field} (snapshot)", f"{field} (live now)", lineterm="", n=1)
                print("\n".join(diff))
            print("\nShow the user these changes. Fold them into the draft, or rerun with --force to overwrite.")
            sys.exit(2)

    title_changes = new_title is not None and norm(new_title) != norm(live["title"])
    body_changes = new_body is not None and norm(new_body) != norm(live["body"])
    if not (title_changes or body_changes):
        what = " and ".join(x for x, given in (("title", new_title is not None), ("description", new_body is not None)) if given)
        print(f"No change: {live['url']} already has this {what}.")
        return

    if a.dry_run:
        print(f"DRY RUN for {live['url']} (nothing changed)")
        if title_changes:
            print(f"- title: {live['title']!r}\n      →  {new_title!r}")
        if body_changes:
            print(f"- description: {len((live['body'] or '').split())} words → {len(new_body.split())} words")
        return

    # Back up what is live now, then edit.
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bdir = (a.snapshot if a.snapshot and os.path.isdir(a.snapshot)
            else os.path.dirname(a.snapshot) if a.snapshot
            else os.path.join(tempfile.gettempdir(), "rewrite-pr", f"pr-{live['number']}"))
    os.makedirs(bdir, exist_ok=True)
    b_title, b_body = os.path.join(bdir, f"backup-{stamp}-title.txt"), os.path.join(bdir, f"backup-{stamp}-body.md")
    open(b_title, "w", encoding="utf-8").write(live["title"] + "\n")
    open(b_body, "w", encoding="utf-8").write(live["body"] or "")

    args = ["pr", "edit", live["url"]]
    if title_changes:
        args += ["--title", new_title]
    body_tmp = None
    if body_changes:
        fd, body_tmp = tempfile.mkstemp(suffix=".md")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(new_body)
        args += ["--body-file", body_tmp]
    gh(args)
    if body_tmp:
        os.unlink(body_tmp)

    after = json.loads(gh(["pr", "view", live["url"], "--json", "title,body"]))
    ok_title = not title_changes or norm(after["title"]) == norm(new_title)
    ok_body = not body_changes or norm(after["body"]) == norm(new_body)
    what = " and ".join(x for x, c in (("title", title_changes), ("description", body_changes)) if c)
    if ok_title and ok_body:
        print(f"Updated the {what} of {live['url']}")
    else:
        print(f"WARNING: GitHub accepted the edit, but the live {what} doesn't match the approved text. Check {live['url']}")
    me = os.path.abspath(__file__)
    print(f"Previous version saved. To restore it:\n  python3 {me} {live['url']} --title-file {b_title} --body-file {b_body}")


if __name__ == "__main__":
    main()
