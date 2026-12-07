---
name: vault-migrate
description: Move an existing Obsidian vault with another layout (PARA, Zettelkasten, daily notes, folders by topic, an older version of this kit) into this kit's structure, in place and without losing a note or a link — backup, inventory, a move list the user approves, batched moves, then cleanup. Use when asked to "migrate my vault", "convert this vault", "import my old notes", "bring this vault to the kit structure", or when vault-check reports hundreds of errors on a vault that never followed the kit.
---

# vault-migrate

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
WORK="$HOME/obsidian-migrate-$(date +%F)"   # backup, inventory and move list; never inside the vault
CHECK="$VAULT/.agents/skills/vault-check/check.py"
```

The kit must already be applied (`python3 -I apply.py` in the obsidian-kit repo):
it adds the rules, templates and `check.py` and leaves notes alone.

**Rules for the whole migration**
- Nothing is deleted. Notes move, or stay where they are.
- No move before the user has approved the move list (step 4).
- The goal is not to rewrite every note. Notes that are clearly a project, a fact
  or a habit get promoted; everything else moves as it is to `Imported/`, which
  `vault-check` does not lint and `vault-recall` still searches.
- After every batch the broken-link count must not go up. If it does, stop and
  report; do not fix forward.

## 1. Back up
```bash
find "$VAULT" -name '.*.icloud' | head    # iCloud placeholders: files not downloaded yet
```
Any output: stop and ask the user to make the vault folder "Keep Downloaded" in
Finder, because a copy would miss those notes. Then:
```bash
mkdir -p "$WORK" && cp -Rp "$VAULT" "$WORK/backup"
diff -rq --no-dereference "$VAULT" "$WORK/backup" && echo "backup identical"
```
If the vault is a git repo, also commit its current state. Tell the user where the
backup is; it is how they undo the migration.

## 2. Inventory (read only)
```bash
cd "$VAULT"
N=(-not -path './.*' -not -path './Templates/*')    # skip hidden folders and the kit's templates
find . -name '*.md' "${N[@]}" | sed 's|^\./||; s|/.*||' | sort | uniq -c | sort -rn   # notes per top folder
find . -type f -not -name '*.md' -not -name '*.base' "${N[@]}" | sed 's/.*\.//' | sort | uniq -c | sort -rn  # other files by type
find . -name '*.md' "${N[@]}" -exec basename {} \; | sort -f | uniq -di          # duplicate note names
grep -rhoE '^tags:.*|(^|[ (])#[A-Za-z][A-Za-z0-9_/-]+' --include='*.md' --exclude-dir=Templates --exclude-dir='.*' . \
  | sed -E 's/^[ (]//' | sort | uniq -c | sort -rn | head -60                    # tags, frontmatter and inline
grep -rlE '\[\[[^]|]*/[^]|]*\]\]|\]\([^)]+\.md\)' --include='*.md' --exclude-dir='.*' . | wc -l   # notes with path or markdown links
cat .obsidian/app.json; ls .obsidian/plugins 2>/dev/null; cat .obsidian/daily-notes.json 2>/dev/null
python3 -I "$CHECK" > "$WORK/check-before.txt"; tail -1 "$WORK/check-before.txt"
python3 -I "$CHECK" --links > "$WORK/links-before.txt"; tail -1 "$WORK/links-before.txt"   # the guard
sed -E 's/: [^:]*$//' "$WORK/check-before.txt" | sort | uniq -c | sort -rn | head -20     # errors grouped by kind
```
`links-before.txt` is the baseline for step 5: links Obsidian cannot resolve,
counted in every note, `Imported/` included. Path links show up in
`check-before.txt` as `ERROR path link`; they work now but break when their
target moves. Name the layout you found (PARA, daily journal,
topic folders, …) in one line.

## 3. Draft the move list
Decide each folder (or note, where a folder is mixed) with this table:

| What it is | Goes to |
|---|---|
| One piece of work with an end: a product, client, course, renovation | `Projects/<name>/`; its overview or MOC note becomes `<name>.md`, the hub |
| A note whose point is one durable fact or mechanism | `Knowledge/` |
| A note about how to work: a habit, checklist, lesson | `Practices/` |
| A note describing one code repo (architecture, who calls it, how to run it) | `Projects/<p>/<repo>.md` (`<repo> repo.md` if it would clash with the hub); step 6 makes it type `repo` with `path` and `scanned_commit` |
| Embedded images, PDFs and other files | `Attachments/`, keeping subfolders |
| Daily notes, journals, clippings, inbox, anything unsure | `Imported/<old top folder>/…`, unchanged |
| `Templates/`, `.obsidian/`, `Home.md` | stay; an old index note becomes a candidate for `Home.md` content |

When unsure, choose `Imported/`: a note can be promoted later with `vault-write`
when it proves useful, but a wrong promotion costs a rewrite now.

Write the list as tab-separated `old path<TAB>new path`, one line per moved file
or folder, to `$WORK/moves.tsv`. A move keeps the file name: links are by name,
so a rename is a separate step done with the CLI (step 6). A folder whose new name
differs only in case (`attachments` → `Attachments`) cannot be moved file by file
on macOS, where the disk ignores case: list it as two folder lines,
`attachments<TAB>_tmp` then `_tmp<TAB>Attachments`. Then a short summary for the
user: how many notes go to each destination, which hubs will be created, which
names collide (two `Ideas.md`: links to that name are already ambiguous; renaming
one is a step-6 CLI rename), and the old tags mapped to the kit's
area tags (`.claude/CLAUDE.md`). A new area tag is the user's decision; it is
added in their fork of the kit (`CLAUDE.md` and `AREAS` in `check.py`), then
applied. Tags on notes in `Imported/` stay as they are.

## 4. Get approval
Show the summary and the path of `moves.tsv`. Wait for an explicit yes. Apply the
user's changes to `moves.tsv` and show the changed counts again.

## 5. Move, in batches
Pick the method from the inventory:

- **Bulk move with Obsidian closed** — only when no note uses path links or
  markdown links to `.md` files (count 0 in step 2) and no two notes share a name.
  Name-only wikilinks then survive any move. Ask the user to quit Obsidian, then:
  ```bash
  cd "$VAULT"
  while IFS=$'\t' read -r old new; do
    if [ -e "$new" ]; then echo "EXISTS $new"; continue; fi
    mkdir -p "$(dirname "$new")" && mv "$old" "$new" || echo "FAILED $old"
  done < "$WORK/moves.tsv"
  ```
  It never overwrites; any `EXISTS` or `FAILED` line is a stop.
- **Otherwise, through the Obsidian CLI**, which rewrites path links (Obsidian
  running, CLI enabled), one file at a time:
  `obsidian vault="$(basename "$VAULT")" move path="<old>" to="<new>"`.

Do one destination per batch: `Imported/` first (it is the bulk), then
`Attachments/`, `Projects/`, `Knowledge/`, `Practices/`. After each batch:
```bash
python3 -I "$CHECK" --links > "$WORK/links-after.txt"; tail -1 "$WORK/links-after.txt"
diff "$WORK/links-before.txt" "$WORK/links-after.txt"   # lines starting with > are new breaks
```
Any new broken link: stop, show it, and offer to restore that batch from
`$WORK/backup`. When all batches are done, remove the folders the moves emptied
(`find "$VAULT" -type d -empty -not -path '*/.*' -delete`); they hold nothing.

## 6. Bring promoted notes up to the kit
Follow `vault-write` for each promoted note:
- frontmatter `tags` (type, project, area) and `created` (the note's first date or
  `stat -f %SB`, not today);
- a hub for each project, from `Templates/Project hub.md`, linking its notes;
- `Home.md`: one line per hub, Knowledge and Practice note.

Renaming notes to state their claim is optional and done only with the CLI
(`rename`), because it rewrites links. Ask before renaming more than a handful.

## 7. Finish
```bash
python3 -I "$CHECK"    # target: 0 errors; warnings may remain
```
Tell the user to update Obsidian settings that point at old folders: Files and
links → default location for attachments = `Attachments`; Templates folder =
`Templates`; Daily notes folder (if they keep a journal) = `Imported/<journal folder>`.

Report: notes per destination, hubs created, errors before → after, broken links
before → after (`--links`), and where the backup is. Keep the backup until the user has used
the vault for a while; deleting it is their call.
