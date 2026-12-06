---
name: vault-plan
description: Manage a project plan note in the Obsidian vault through its lifecycle — create the plan for a step or fix, mark it approved, record changes and execution results, then mark it done and archive it. Use for "write a plan for step X", "plan this fix", "the plan is approved", "record the results", "step X is done/committed", or when executing an approved plan (e.g. "execute plan 6d-2").
---

# obsidian:vault-plan

The procedure lives in the vault, so every machine runs the same version:

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
cat "$VAULT/.agents/skills/vault-plan/SKILL.md"
```

Read that file in full and follow it as this skill's instructions; files it
mentions are relative to its folder. If it is missing, say that obsidian-kit has
not been applied on this machine (`python3 -I apply.py` in the obsidian-kit repo),
or that `OBSIDIAN_VAULT` must point at the vault, and stop.
