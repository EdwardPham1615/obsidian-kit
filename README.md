# obsidian-kit

Turn an Obsidian vault into long-term memory for Claude Code. The kit gives the
vault a fixed shape and gives Claude six skills to read and write it:

| Skill | What it does |
|---|---|
| `obsidian:vault-recall` | Finds what the vault already knows before Claude answers, plans or re-derives something |
| `obsidian:vault-find` | Inside a code repo, finds its note and says how many commits it is behind |
| `obsidian:vault-write` | Adds or updates a Knowledge note (a fact), a Practice note (a habit), a repo note or a project hub |
| `obsidian:vault-plan` | Takes a project plan from draft → approved → done → archived |
| `obsidian:vault-check` | Lints the vault: broken links, orphans, frontmatter, tags, sizes, stray attachments |
| `obsidian:vault-migrate` | Moves a vault with another layout into this structure: backup, move list you approve, batched moves |

The vault it sets up:

```
Home.md                 index: one line per hub, Knowledge and Practice note
Projects/<name>/        <name>.md hub, repo notes, active plans; archive/ for finished ones
Knowledge/              one durable fact per note, titled as the claim
Practices/              how to work: habits, checks, failure modes
Attachments/            images and PDFs notes embed
Imported/               older notes kept as they were (vault-migrate)
Templates/              Knowledge, Practice, Project hub, Plan, Repo, Snapshot
.claude/CLAUDE.md       the rules Claude follows inside the vault
.agents/skills/         the skills' procedures (and vault-check's check.py)
```

Notes stay yours: the kit never touches them, and they are not in this repo.

## Requirements
- [Obsidian](https://obsidian.md) with its CLI enabled (Settings → General →
  Advanced); the skills use it to move notes so links are rewritten.
- [Claude Code](https://claude.com/claude-code), `git`, `python3`.
- macOS or Linux.

## Install
1. Create (or pick) a vault in Obsidian. If it is not at the macOS iCloud
   default `~/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault`,
   tell the skills where it is, in `~/.zshrc` (or `~/.bashrc`):
   ```bash
   export OBSIDIAN_VAULT="$HOME/path/to/your-vault"
   ```
2. Apply the structure to the vault:
   ```bash
   git clone https://github.com/EdwardPham1615/obsidian-kit.git
   cd obsidian-kit && python3 -I apply.py
   ```
   It writes `.claude/CLAUDE.md`, the skills, `Templates/` and `Plans.base`,
   and creates `Home.md`, `Projects/`, `Knowledge/` and `Practices/` if missing.
   Anything it replaces is moved to `~/.obsidian-kit-backups/<time>/`.
3. Install the skills in Claude Code:
   ```bash
   claude plugin marketplace add EdwardPham1615/obsidian-kit
   claude plugin install obsidian@obsidian-kit
   ```
4. Start a new Claude Code session and try "check the vault". If the vault
   already has notes in another layout, ask Claude to "migrate my vault".

## Updating
```bash
cd obsidian-kit && git pull && python3 -I apply.py
claude plugin marketplace update obsidian-kit && claude plugin update obsidian@obsidian-kit
```
The plugin's skills only point Claude at the procedures inside your vault, so
most updates need just the first line.

## Make it yours
Fork the repo, change it there, and apply from your fork; an edit made only in
the vault is moved to a backup on the next apply. Things you will likely change:
- **Tags.** The area tags (`auth`, `payments`, `python`, …) are listed in
  `.claude/CLAUDE.md` and in `AREAS`/`TECH` in `.agents/skills/vault-check/check.py`.
  Keep the two in step.
- **Where screenshots and design files go.** The rules send them out of the vault
  to `~/Workspace/my-projects/<project>-design/`; search for `my-projects` to change it.
- **Note templates** in `Templates/`.

Your own skills in `.agents/skills/` and your own templates are left alone; only
the kit's files are replaced.

## How the pieces fit
- `apply.py` copies the kit into a vault. It owns only its own files and its
  skill folders.
- `build-plugin.py` generates `plugin/skills/` from the vault skills: same name
  and description, so they trigger the same way, but each only tells Claude to
  read the procedure from the vault. Run it (and bump the version in
  `plugin/.claude-plugin/plugin.json`) after adding a skill or changing a
  description.
- `.claude-plugin/marketplace.json` makes this repo a Claude Code plugin
  marketplace with one plugin, `obsidian`.

## Tests
```bash
python3 -I apply.py --selftest
python3 -I build-plugin.py --check
python3 -I .agents/skills/vault-check/check.py --selftest
python3 -I .agents/skills/vault-find/find.py --selftest
```

## License
MIT
