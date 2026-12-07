# Vault rules for agents

This vault is the user's long-term memory and yours. Notes are written to be
retrieved later by a session that knows nothing, so every rule below is about
keeping them findable and trustworthy.

**Start at `Home.md`.** It is the index: one line per project hub, Knowledge and
Practice note, saying what the note answers. A project's plans are listed in its
hub under `## Plans`. Pick notes from there before you open or grep anything.

## Layout
- `Projects/<name>/<name>.md` — one hub per project: what it is, current state,
  plans, decisions, open items. Keep it current and under ~30 KB: finished
  narratives, old verification runs and closed items go to
  `Projects/<name>/archive/<name> history.md`, verbatim.
- `Projects/<name>/` also holds active plans, reviews, snapshots of outside
  documents, and one repo note per code repo (`<repo>.md`, or `<repo> repo.md`
  when the repo shares the project's name), listed in the hub under `## Repos`;
  finished plans go to `Projects/<name>/archive/`.
- `Knowledge/` — one durable fact or mechanism per note, useful beyond its project.
- `Practices/` — how to work: habits, checks, failure modes.
- `Imported/` — notes brought in from an older layout by `vault-migrate`, kept as
  they were. Not linted and not indexed; search it, and promote a note out of it
  with `vault-write` when it proves useful.
- `Templates/` — the shape of every note type: `Knowledge`, `Practice`,
  `Project hub`, `Plan`, `Repo`, `Snapshot`. Start a new note from one; it is not a note itself.
- `Plans.base` — a Bases view of every plan (status, approved, implemented, commit)
  for the user to browse. It reads plan frontmatter, so keep those fields filled;
  agents use the hubs' `## Plans` instead.
- Files a note embeds (images, PDFs) live in `Attachments/` and nowhere else in the
  vault. Work screenshots and design sources stay outside the vault, in
  `~/Workspace/my-projects/<project>-design/`; notes mention the path in text.

## Hard rules
- Links are by note name only (`[[Keycloak aud vs azp]]`), never by path.
- Move, rename or delete notes only through the Obsidian CLI
  (`obsidian vault=<vault folder name> move path=… to=…`), never `mv`/`rm`.
  If the CLI is off, stop and ask the user to enable it (Settings → General → Advanced).
- Tags come from a fixed list, written `tags: [type, project?, area…]`:
  - **type**, exactly one: `hub`, `plan`, `history`, `review`, `snapshot`,
    `repo`, `knowledge`, `practice`;
  - **project**: the folder name, on every note inside `Projects/<name>/` and nowhere else;
  - **area**, at least one on Knowledge and Practices, 1–4 usually: `agents`,
    `api-design`, `architecture`, `auth`, `background-jobs`, `books`, `database`,
    `dependencies`, `frontend`, `infra`, `legal`, `media`, `observability`,
    `payments`, `release`, `security`, `testing`, and the stacks `python`, `go`, `fastapi`, `nextjs`.
  - No other tags: specifics like `pg_trgm` or `ninepay` belong in the title and
    text, where grep finds them. Need a new area? Ask the user, then add it here and
    to `AREAS` in `vault-check/check.py`.
- Frontmatter: `tags` and `created` always; `updated` when you edit.
  `status` is one word: `draft`, `approved`, `done` or `implemented`. Dates and
  commits go in their own fields (`approved:`, `implemented:`, `commit:`).
- A repo note has `path` (where the repo is; `~/…` is fine) and `scanned_commit`
  (the commit it describes), plus `remote`, `summary`, `scanned_at` and optionally
  `scanned_ref`. Update `scanned_commit` and `scanned_at` whenever you update it from the repo.
- A claim about the outside world says when and how it was established:
  `measured:` + `verified-against:` in frontmatter, or inline ("measured on …").
- Language: everything in English. Older notes may be in another language;
  search in both.
- After changing the vault, run `python3 -I .agents/skills/vault-check/check.py`.

## Where the structure comes from
`.claude/`, `.agents/`, `Templates/` and `Plans.base` are copied in from the
`obsidian-kit` git repo (https://github.com/EdwardPham1615/obsidian-kit, or the user's fork) and
overwritten on every apply. Change them there, commit, then run
`python3 -I apply.py` from the repo; an edit made only here is moved to a backup
on the next apply. That includes adding an area to `AREAS` in `check.py`.

## Skills (`.agents/skills/`)
- `vault-recall` — find what the vault already knows before answering or re-deriving.
- `vault-find` — inside a code repo: its note, how many commits stale, related notes and open plans.
- `vault-write` — add or update a Knowledge, Practice, repo or project hub note.
- `vault-plan` — a project plan's lifecycle: create, approve, record results, archive.
- `vault-check` — lint links, frontmatter, status, placement, indexes, sizes, attachments.
- `vault-migrate` — move a vault with another layout into this structure, with a backup
  and a move list the user approves.
