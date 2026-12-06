---
name: vault-plan
description: Manage a project plan note in the Obsidian vault through its lifecycle — create the plan for a step or fix, mark it approved, record changes and execution results, then mark it done and archive it. Use for "write a plan for step X", "plan this fix", "the plan is approved", "record the results", "step X is done/committed", or when executing an approved plan (e.g. "execute plan 6d-2").
---

# vault-plan

Vault root: `$VAULT`; set it first (another location: export `OBSIDIAN_VAULT`):
```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
```
The rule: every step and every fix gets a written plan the user approves before
any code. The plan note is the record of what was agreed and what happened.

## Name and place
`Projects/<project>/<project> plan <id> - <short title>.md`, e.g.
`myapp plan 6d-2 - profile, settings`. Fixes: `<id>-fix - <title>`.
Every project already has a folder with its
hub at `Projects/<project>/<project>.md`.

## 1. Create (`status: draft`)
Start from `Templates/Plan.md`, the 13-section skeleton every project's plans
share (0. Instructions for Claude Code … 11. Results, Related). Older plans may
use the same numbered sections in another language.

```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
cd "$VAULT"; P="Projects/<project>/<project> plan <id> - <short title>.md"
sed "s/{{date}}/$(date +%F)/g" Templates/Plan.md > "$P"
```

Fill in the title line, `tags` (`plan`, the project folder name, and area tags
from `.claude/CLAUDE.md`), `aliases`
(`Plan <id>` and the feature name), and delete the `<!-- … -->` hints as you
fill each section. The newest plan of the same project shows the level of
detail expected.

Then list it in the hub under `## Plans`:
`- [[<plan>]] — <what it delivers>: drafted YYYY-MM-DD`.

## 2. Approved
Only when the user says so:
```bash
obsidian vault="$(basename "$VAULT")" property:set name=status value=approved path="<plan path>"
obsidian vault="$(basename "$VAULT")" property:set name=approved value=YYYY-MM-DD type=date path="<plan path>"
```
Record their answers in section 9, and change the plan's line in the hub's
`## Plans` to `approved YYYY-MM-DD`. Status stays one word; "waiting for Claude
Code" is implied by `approved` + `executor`.

## 3. While executing
- Before starting an approved plan, re-check its assumptions against the repo
  (files, versions and APIs it names may have moved since it was written).
- Every deviation goes in section 10 with the date and why, as it happens.
- Screenshots go to `~/Workspace/my-projects/<project>-design/step <id> screenshots/`,
  never into the vault. Mention the path in section 11.

## 4. Done
1. Section 11: checks run and their numbers, commit hash, what the user reviewed.
2. Frontmatter (`status`, then `implemented`, `commit`, `updated`) with
   `property:set` as above: `status=done`, `implemented=YYYY-MM-DD`, `commit=<short hash>`.
3. Hub: update the step's row in `## State as of …` (status, commit, date) and
   bump the heading date. Do not paste the results into the hub; they are in
   section 11. Anything still open from the plan becomes one short line in
   `## Open items`. Lessons that outlive the project → `vault-write`.
4. Hub `## Plans`: change the plan's line to `implemented YYYY-MM-DD (commit \`<hash>\`)`.
5. Archive:
   `obsidian vault="$(basename "$VAULT")" move path="Projects/<p>/<plan>.md" to="Projects/<p>/archive/<plan>.md"`.
   A move can take over a minute while Obsidian rewrites links; run it in the
   background rather than retrying.
6. `python3 -I .agents/skills/vault-check/check.py` → 0 errors.
