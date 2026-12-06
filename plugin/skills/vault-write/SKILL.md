---
name: vault-write
description: Add or update a note in the Obsidian vault — a Knowledge note (a durable fact or mechanism), a Practice note (a working habit or check), a project hub, or a verbatim snapshot of an outside document. Use when asked to "save this to the vault", "note this down", "remember this", "write up what we learned", "update the project hub", or after a session measured or decided something worth keeping.
---

# obsidian:vault-write

The procedure lives in the vault, so every machine runs the same version:

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
cat "$VAULT/.agents/skills/vault-write/SKILL.md"
```

Read that file in full and follow it as this skill's instructions; files it
mentions are relative to its folder. If it is missing, say that obsidian-kit has
not been applied on this machine (`python3 -I apply.py` in the obsidian-kit repo),
or that `OBSIDIAN_VAULT` must point at the vault, and stop.
