---
name: vault-recall
description: Find what the Obsidian vault already knows about a topic, project, library, bug or decision before answering, planning or re-deriving it. Use when asked "what do we know about X", "did we hit this before", "where does project X stand", when starting work on a project that has a hub in the vault, or whenever a past measurement or decision may already be written down.
---

# obsidian:vault-recall

The procedure lives in the vault, so every machine runs the same version:

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
cat "$VAULT/.agents/skills/vault-recall/SKILL.md"
```

Read that file in full and follow it as this skill's instructions; files it
mentions are relative to its folder. If it is missing, say that obsidian-kit has
not been applied on this machine (`python3 -I apply.py` in the obsidian-kit repo),
or that `OBSIDIAN_VAULT` must point at the vault, and stop.
