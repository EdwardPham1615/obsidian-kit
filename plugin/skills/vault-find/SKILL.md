---
name: vault-find
description: Find the Obsidian vault's note for the code repo you are in (or one you name) and how stale it is — commits since the note was written, branch, uncommitted changes — plus its TL;DR, outline, related notes, open plans and project hub. Use at the start of a task inside a code repo, when asked "what does this repo do", "who calls it / what does it call", "do we have notes on this repo", or before trusting what a repo note says.
---

# obsidian:vault-find

The procedure lives in the vault, so every machine runs the same version:

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
cat "$VAULT/.agents/skills/vault-find/SKILL.md"
```

Read that file in full and follow it as this skill's instructions; files it
mentions are relative to its folder. If it is missing, say that obsidian-kit has
not been applied on this machine (`python3 -I apply.py` in the obsidian-kit repo),
or that `OBSIDIAN_VAULT` must point at the vault, and stop.
