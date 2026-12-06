---
name: vault-migrate
description: Move an existing Obsidian vault with another layout (PARA, Zettelkasten, daily notes, folders by topic, an older version of this kit) into this kit's structure, in place and without losing a note or a link — backup, inventory, a move list the user approves, batched moves, then cleanup. Use when asked to "migrate my vault", "convert this vault", "import my old notes", "bring this vault to the kit structure", or when vault-check reports hundreds of errors on a vault that never followed the kit.
---

# obsidian:vault-migrate

The procedure lives in the vault, so every machine runs the same version:

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
cat "$VAULT/.agents/skills/vault-migrate/SKILL.md"
```

Read that file in full and follow it as this skill's instructions; files it
mentions are relative to its folder. If it is missing, say that obsidian-kit has
not been applied on this machine (`python3 -I apply.py` in the obsidian-kit repo),
or that `OBSIDIAN_VAULT` must point at the vault, and stop.
