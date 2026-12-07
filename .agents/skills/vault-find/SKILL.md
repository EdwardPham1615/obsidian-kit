---
name: vault-find
description: Find the Obsidian vault's note for the code repo you are in (or one you name) and how stale it is — commits since the note was written, branch, uncommitted changes — plus its TL;DR, outline, related notes, open plans and project hub. Use at the start of a task inside a code repo, when asked "what does this repo do", "who calls it / what does it call", "do we have notes on this repo", or before trusting what a repo note says.
---

# vault-find

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
FIND="$VAULT/.agents/skills/vault-find/find.py"
```

A repo note (type `repo`, from `Templates/Repo.md`) lives in `Projects/<project>/`,
named after the repo folder, or `<repo> repo` when that is also the project's name.
Its frontmatter says where the repo is (`path`, `~` allowed) and which commit it
describes (`scanned_commit`, optional `scanned_ref` such as `origin/develop`).

## 1. Find the note
```bash
python3 -I "$FIND"                     # the git repo of the current directory
python3 -I "$FIND" ~/code/other-repo   # or a repo path, or a note name
```
It matches `path` first, then a note named like the repo folder, in `Projects/`
and `Imported/`. It prints the note's fields, staleness, `## TL;DR`, an outline
with each section's size, related notes (via frontmatter `repos:` or `## Related`),
open plans apart, and the project hub. Exit 2: there is no note; say so, and offer
to create one from `Templates/Repo.md` with `vault-write`.

## 2. Read only what you need
```bash
python3 -I "$FIND" --section "Dependencies"   # sections whose title contains the text, verbatim
```
`python3 -I "$FIND" --index` lists every note as `path [type] — summary`, for
when you do not know which note to open.

## 3. Judge staleness before trusting the note
If commits since `scanned_commit` is above 0, read what changed before relying on
any detail in the note, especially Architecture and Dependencies:
```bash
git log --oneline <scanned_commit>..    # and git diff --stat <scanned_commit>.. for the files touched
```
Nothing is fetched, so the count against `scanned_ref` is as of the last
`git fetch`. "cannot compare" means the repo is not on this machine at `path`, or
the commit is not in this clone: say so rather than guessing.

## 4. After updating the note from the repo
Set `scanned_commit` to `git rev-parse HEAD` (or the ref you read), `scanned_at`
and `updated` to today, then run `vault-check`.
