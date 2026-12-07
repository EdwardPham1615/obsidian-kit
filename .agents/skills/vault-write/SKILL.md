---
name: vault-write
description: Add or update a note in the Obsidian vault — a Knowledge note (a durable fact or mechanism), a Practice note (a working habit or check), a project hub, or a verbatim snapshot of an outside document. Use when asked to "save this to the vault", "note this down", "remember this", "write up what we learned", "update the project hub", or after a session measured or decided something worth keeping.
---

# vault-write

Vault root: `$VAULT`; set it first (another location: export `OBSIDIAN_VAULT`):
```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
```
Rules live in `.claude/CLAUDE.md`; this is the procedure.

## 1. Decide where it goes
| Folder | Test |
|---|---|
| `Knowledge/` | Still worth reading if the project were deleted? |
| `Practices/` | Advice about *method*, not a fact about the world? |
| project hub | Only matters for re-entering this project? |
| `Projects/<p>/` repo note | What one code repo is, who calls it, how to run it, its traps? One per repo, from `Templates/Repo.md`. |
| `Projects/<p>/` snapshot | A verbatim copy of an outside document (Confluence page, vendor spec) the vault must cite? |
| a plan | Belongs to one step of a project → use `vault-plan` instead. |

## 2. Update before you create
Run `vault-recall` on the topic. If a note already covers it, add a section or
correct it there and bump `updated:`. Two notes on one mechanism drift apart.

## 3. Create from the template
Every note type has a template in `Templates/` (`Knowledge.md`, `Practice.md`,
`Project hub.md`, `Repo.md`, `Snapshot.md`). Copy it, then fill it in:

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
cd "$VAULT"; T="Knowledge/<title>.md"
sed -e "s/{{date}}/$(date +%F)/g" -e "s/{{title}}/<title>/g" Templates/Knowledge.md > "$T"
```

- Title = the claim in plain English, so the file name alone answers the question:
  "Keycloak logout does not revoke a locally validated token", not "Keycloak notes".
  No `/ \ : # ^ [ ] |`; keep it under ~90 characters.
- Replace every `<…>` placeholder and delete the `<!-- … -->` hints.
- `tags`: the type tag the template already has, the project folder name for a
  note inside `Projects/<p>/`, and 1–4 area tags from the list in `.claude/CLAUDE.md`.
  Nothing else; `vault-check` rejects any other tag.
- `measured` + `verified-against` with exact versions when you ran something;
  delete both when nothing was measured.
- Snapshots: never edit the copied text later; take a new snapshot instead.
- Repo notes: name the file after the repo folder, or `<repo> repo` when that is
  the project's name (the hub has it). Fill `path` (`~/…` is fine), `remote`,
  `summary` (one sentence) and `scanned_commit` (`git rev-parse HEAD`); add
  `scanned_ref` if you read a branch other than HEAD. Each time you update the note
  from the repo, set `scanned_commit`, `scanned_at` and `updated` again.

## 4. Wire it in — a note nobody links to is lost
1. Knowledge / Practice: add `- [[title]] — what it answers` to `Home.md` under
   the matching `**Category**` in `## Knowledge` (or `## Practices`). New category
   only if none fits.
2. Snapshot or other note inside `Projects/<p>/`: list it in that hub, not in Home;
   a repo note goes under the hub's `## Repos`.
3. The project hub it came from: add it to `## Related`.
4. Link back from the new note to the project.

## 5. Project hubs
The hub is what the next session reads to re-enter the project, so keep it
current and under ~30 KB (`vault-check` warns above that):
- Rewrite `## State as of YYYY-MM-DD` (one row per step: status, commit, date);
  do not append dated paragraphs below it.
- `## Plans` lists every plan, oldest first (`vault-plan` maintains it).
- When an item in `## Open items` is done, delete it from the hub. If its story
  matters, move it verbatim into `archive/<p> history.md` (create it with
  `tags: [project, history, <p>]`), and keep any part that is still open as a
  short line in the hub.
- New project: `mkdir Projects/<name>`, create `Projects/<name>/<name>.md` from
  `Templates/Project hub.md`, and add one line to Home `## Projects`.

## 6. Check
`python3 -I .agents/skills/vault-check/check.py` must report 0 errors.
