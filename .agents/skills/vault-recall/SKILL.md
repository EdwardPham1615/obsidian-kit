---
name: vault-recall
description: Find what the Obsidian vault already knows about a topic, project, library, bug or decision before answering, planning or re-deriving it. Use when asked "what do we know about X", "did we hit this before", "where does project X stand", when starting work on a project that has a hub in the vault, or whenever a past measurement or decision may already be written down.
---

# vault-recall

Vault root: `$VAULT`; set it first (another location: export `OBSIDIAN_VAULT`):
```bash
VAULT="${OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}"
```
Use plain `grep`/`sed` for reading; it does not need the Obsidian app running.

## 1. Index first
Inside a code repo, run `vault-find` first: it finds the repo's note, says how
many commits it is behind, and lists its related notes and open plans.
```bash
python3 -I "$VAULT/.agents/skills/vault-find/find.py"
```
Then read `Home.md`. Each line is `[[note]] — what it answers`: project hubs,
Knowledge and Practices. If a line matches, open that note and stop searching.
Most questions end here. For a project's plans, open its hub's `## Plans`.

## 2. Then search, in both languages
Notes are in English, but older or personal notes may be in another language.
Search for the term itself (library names,
error strings, route names) and the same word in that language if the topic is
a feature:

```bash
grep -rli --include='*.md' -e 'iat' -e 'thu hồi' "$VAULT" | grep -v '/\.'
```

Also check frontmatter `aliases:` (`grep -rn '^aliases:.*term'`).
`Projects/*/archive/` holds finished plans: section 10 "Changes from the plan"
and 11 "Results" record what actually happened, which is often the
answer to "why is it like this". `archive/<project> history.md` holds what the
hub dropped: old verification runs, closed items, how a step got there.
`Imported/` holds older notes kept as they were: no fixed frontmatter or tags, but
search it like the rest. `Templates/` holds no facts; leave it out of searches.

## 3. Read big notes by section
Hubs run 5–40 KB and archived plans up to ~80 KB. Do not load one whole to
answer one question. List headings, then read only the section you need:

```bash
grep -n '^#' "$NOTE"                 # headings with line numbers
sed -n '32,96p' "$NOTE"              # e.g. "State as of …"
```

For "where does the project stand", read only the hub's `## State as of …`
and `## Open items`.

## 4. Follow links one hop
A note's `## Related` / `## Liên quan` lists its neighbours. Backlinks need the
app: `obsidian vault="$(basename "$VAULT")" backlinks file="<note>"`.

## 5. Judge freshness before relying on it
- `measured:` / `verified-against:` say when and against which version a claim
  was true. If the version in front of you differs and the claim is
  load-bearing, re-verify by running something (check the installed version, do not assume it).
- A hub's `State as of <date>` is a snapshot; check the repo (`git log`) before
  acting on it.
- An approved plan older than a few days: re-check its assumptions against the repo before acting on it.

## Report
Cite notes as `[[note name]]` and say what date the claim carries. If the vault
has nothing, say so plainly; and if you then establish the answer, offer to
record it with `vault-write`.
