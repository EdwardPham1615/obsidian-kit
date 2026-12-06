---
name: vault-check
description: Lint the Obsidian vault — broken wikilinks, orphan notes, notes missing from Home or from their project hub, missing frontmatter, non-standard status values, done plans outside archive/, attachments inside the vault, oversized hubs and notes. Use after any change to the vault, or when asked to "check the vault", "lint the vault", "vault health", "is the vault consistent".
---

# obsidian:vault-check

The procedure lives in the vault, so every machine runs the same version:

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
cat "$VAULT/.agents/skills/vault-check/SKILL.md"
```

Read that file in full and follow it as this skill's instructions; files it
mentions are relative to its folder. If it is missing, say that obsidian-kit has
not been applied on this machine (`python3 -I apply.py` in the obsidian-kit repo),
or that `OBSIDIAN_VAULT` must point at the vault, and stop.
