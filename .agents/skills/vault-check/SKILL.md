---
name: vault-check
description: Lint the Obsidian vault — broken wikilinks, orphan notes, notes missing from Home or from their project hub, missing frontmatter, non-standard status values, done plans outside archive/, attachments inside the vault, oversized hubs and notes. Use after any change to the vault, or when asked to "check the vault", "lint the vault", "vault health", "is the vault consistent".
---

# vault-check

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
python3 -I "$VAULT/.agents/skills/vault-check/check.py"      # exit 1 on any ERROR
python3 -I "$VAULT/.agents/skills/vault-check/check.py" --selftest
```

Reads files directly; the Obsidian app does not need to be running. `Templates/`
is skipped.

## Fixing what it reports
| Report | Fix |
|---|---|
| broken link | Find the intended note (`vault-recall`), correct the name. Never create an empty note to satisfy it. |
| orphan / not indexed in Home | Hubs, Knowledge and Practices: add a line to `Home.md` (`vault-write` step 4). |
| not listed in its hub | A plan, history, review or snapshot in `Projects/<p>/`: add a line to that hub's `## Plans` (or `## Related` for non-plans). |
| no frontmatter / missing field | Add `tags` and `created` (`created` = the file's first date in its body or `stat -f %SB`, not today). `tags: []` counts as missing. |
| tag not in the vocabulary | Replace it with the nearest area tag from `.claude/CLAUDE.md`, or drop it if the title already says it. A genuinely new area: ask the user, then add it to `CLAUDE.md` and `AREAS` in `check.py`. |
| type tag / project tag / area tag | One type tag that matches where the note lives (`knowledge` in `Knowledge/`, `hub` for `Projects/<p>/<p>.md`, …); the folder name on every note in `Projects/<p>/`; at least one area tag on Knowledge and Practices. |
| non-standard `status` | `property:set name=status value=<word>`, and move the date/commit into `approved:` / `implemented:` / `commit:`. |
| done plan not in archive | `vault-plan` step 4. |
| non-note file outside Attachments/ | Embedded by a note: move it into `Attachments/` with the Obsidian CLI, which rewrites the embeds. A work file nothing embeds: move it out to `~/Workspace/my-projects/<project>-design/` (copy, `diff -rq`, then delete) and rewrite paths in notes that mention it. Ask first: it deletes from the vault. |
| hub over 30 KB (WARN) | Move finished narratives, old verification runs and closed open items verbatim into `archive/<p> history.md` (`vault-write` step 5). Ask before cutting anything that may still be open. |
| big note (WARN) | Not an error. Read it by section. |

Run the check again after fixing; report the final counts.
