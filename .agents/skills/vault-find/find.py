#!/usr/bin/env python3
"""Find the vault note for a code repo and say how far the repo has moved since.

Usage: python3 -I find.py [repo path | note name]   default: the git repo of the cwd
       python3 -I find.py [target] --section "<text>"   print matching sections verbatim
       python3 -I find.py --index                        one line per note
       python3 -I find.py --selftest
Vault root: $OBSIDIAN_VAULT, else the iCloud Obsidian vault. Exit 2 when no note matches.
"""
import os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vault-check"))
from check import LINK, TYPES, frontmatter, hub_of, tag_list  # noqa: E402

DEFAULT_VAULT = "~/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault"
SEARCHED = ("Projects", "Imported")  # where repo notes live: kit notes and notes kept from an old vault
TLDR_MAX = 2500
FIELDS = ("summary", "project", "path", "scanned_at", "scanned_commit", "scanned_ref", "updated")


def vault_root():
    return os.path.expanduser(os.environ.get("OBSIDIAN_VAULT") or DEFAULT_VAULT)


def all_notes(root, tops=None):
    """Relative paths of every note, skipping hidden folders and Templates/."""
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and not (d == root and x == "Templates"))
        rel_d = os.path.relpath(d, root)
        if tops and rel_d != "." and rel_d.split(os.sep)[0] not in tops:
            continue
        out += [os.path.join(rel_d, f) if rel_d != "." else f for f in sorted(files) if f.endswith(".md")]
    return [r for r in out if not tops or r.split(os.sep)[0] in tops]


class Note:
    def __init__(self, root, rel):
        self.rel, self.name = rel, os.path.basename(rel)[:-3]
        self.text = open(os.path.join(root, rel), encoding="utf-8").read()
        raw = frontmatter(self.text) or {}
        self.fm = {k: v.strip().strip("'\"") for k, v in raw.items()}
        self.tags = tag_list(self.text) if raw else []
        self.types = [t for t in self.tags if t in TYPES]
        end = self.text.find("\n---", 4) if raw else -1
        self.body = self.text[end + 4:].lstrip("\n") if raw else self.text


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def real(p):
    return os.path.realpath(os.path.expanduser(p))


def locate(root, target):
    """(note, repo dir or None, other matches) for a repo path or a note name; note None if none."""
    repo = None
    if os.path.isdir(os.path.expanduser(target)):
        repo = git(os.path.expanduser(target), "rev-parse", "--show-toplevel") or real(target)
        name = os.path.basename(repo)
    else:
        name = target[:-3] if target.endswith(".md") else target
    notes = [Note(root, r) for r in all_notes(root, SEARCHED)]
    if repo:
        hits = [n for n in notes if "repo" in n.tags and n.fm.get("path") and real(n.fm["path"]) == real(repo)]
        if hits:
            return hits[0], repo, hits[1:]
    want = {name.lower(), name.lower() + " repo"}
    # a hub shares its project's name, which is often the repo's: never take it for the repo note
    hits = sorted((n for n in notes if n.name.lower() in want and "hub" not in n.tags),
                  key=lambda n: ("repo" not in n.tags, n.name.lower() != name.lower() + " repo", n.rel))
    if not repo and hits and hits[0].fm.get("path") and os.path.isdir(os.path.expanduser(hits[0].fm["path"])):
        repo = real(hits[0].fm["path"])
    return (hits[0] if hits else None), repo, hits[1:]


def staleness(note, repo):
    lines = []
    path = note.fm.get("path")
    if path and os.path.isdir(os.path.expanduser(path)):
        repo = real(path)
    if not repo:
        return ["- cannot compare: the note's `path` is missing or not on this machine"]
    if git(repo, "rev-parse", "--git-dir") is None:
        return [f"- cannot compare: {repo} is not a git repo"]
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    dirty = git(repo, "status", "--porcelain")
    lines.append(f"- repo: {repo}, branch {branch}, "
                 + (f"{len(dirty.splitlines())} uncommitted change(s)" if dirty else "no uncommitted changes"))
    c = note.fm.get("scanned_commit")
    if not c:
        return lines + ["- cannot compare: the note has no `scanned_commit`"]
    if git(repo, "cat-file", "-e", c + "^{commit}") is None:
        return lines + [f"- cannot compare: scanned_commit {c} is not in this clone (fetch, or history was rewritten)"]
    lines.append(f"- {git(repo, 'rev-list', '--count', c + '..HEAD')} commit(s) from scanned_commit to HEAD")
    ref = note.fm.get("scanned_ref")
    if ref:
        n = git(repo, "rev-list", "--count", f"{c}..{ref}")
        lines.append(f"- {n} commit(s) from scanned_commit to {ref} (as of the last fetch; nothing was fetched)"
                     if n is not None else f"- cannot compare with {ref}: no such ref in this clone")
    return lines


def sections(body):
    """[(level, title, text)] for each heading, text running to the next heading of the same or higher level."""
    heads, fence = [], False
    lines = body.splitlines(keepends=True)
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"(#{1,6})\s+(.*)", ln)
        if m:
            heads.append((i, len(m.group(1)), m.group(2).strip()))
    out = []
    for j, (i, lvl, title) in enumerate(heads):
        end = next((k for k, l2, _ in heads[j + 1:] if l2 <= lvl), len(lines))
        out.append((lvl, title, "".join(lines[i:end])))
    return out


def tldr(note):
    for lvl, title, text in sections(note.body):
        if "tl;dr" in title.lower():
            s = text.split("\n", 1)[1].strip() if "\n" in text else ""
            break
    else:  # no TL;DR: the opening, after the H1, up to the first ## heading
        s = re.split(r"^##\s", re.sub(r"\A#\s.*\n", "", note.body), maxsplit=1, flags=re.M)[0].strip()
    return s if len(s) <= TLDR_MAX else s[:TLDR_MAX].rstrip() + " …"


def links_to(text, name):
    return name.lower() in {t.strip().lower() for t in LINK.findall(text)}


def related(root, note):
    """Notes naming this one in frontmatter `repos:` or under ## Related; open plans apart."""
    rel_notes, plans = [], []
    for r in all_notes(root):
        if r == note.rel:
            continue
        n = Note(root, r)
        fm_text = n.text[4:n.text.find("\n---", 4)] if n.fm else ""
        m = re.search(r"^repos:.*(?:\n[ \t]+.*)*", fm_text, re.M)
        rel_text = "".join(t for _, title, t in sections(n.body) if "related" in title.lower() or "liên quan" in title.lower())
        if not links_to((m.group(0) if m else "") + rel_text, note.name):
            continue
        is_plan = "plan" in n.types or " plan " in n.name
        if is_plan and n.fm.get("status") != "done" and "/archive/" not in f"/{r}":
            plans.append(f"{r} (status: {n.fm.get('status') or '-'})")
        else:
            rel_notes.append(r)
    return rel_notes, plans


def report(root, target):
    note, repo, others = locate(root, target)
    if note is None:
        name = os.path.basename(repo) if repo else target
        hub = f"Projects/{name}/{name}.md"
        msg = [f"No repo note for `{name}` in {' or '.join(d + '/' for d in SEARCHED)} of {root}.",
               "Create one from Templates/Repo.md with vault-write, in Projects/<project>/, named after the repo"
               " (`<repo> repo` if that is the project's name), and list it in the hub under ## Repos."]
        if os.path.exists(os.path.join(root, hub)):
            msg.append(f"A project hub with that name exists: {hub}")
        return 2, "\n".join(msg)
    project = hub_of(note.rel) or next((t for t in note.tags if os.path.isdir(os.path.join(root, "Projects", t))), None)
    out = [f"# {note.rel}"]
    fields = dict(note.fm, project=project or "")
    out += [f"- {k}: {fields.get(k) or '-'}" for k in FIELDS]
    if others:
        out.append("- also matches: " + ", ".join(o.rel for o in others))
    out += ["", "## Staleness"] + staleness(note, repo)
    out += ["", "## TL;DR", tldr(note) or "(empty)"]
    out += ["", "## Outline"] + [f"{'  ' * (lvl - 1)}- {title} ({len(text.encode()) / 1000:.1f} KB)"
                                 for lvl, title, text in sections(note.body)]
    rel_notes, plans = related(root, note)
    out += ["", "## Related notes"] + ([f"- {r}" for r in rel_notes] or ["- none"])
    out += ["", "## Open plans"] + ([f"- {p}" for p in plans] or ["- none"])
    hub = f"Projects/{project}/{project}.md" if project else None
    out += ["", "## Hub", hub if hub and os.path.exists(os.path.join(root, hub)) else "- none found"]
    return 0, "\n".join(out)


def section_text(root, target, needle):
    note, _, _ = locate(root, target)
    if note is None:
        return report(root, target)
    hits = [text for _, title, text in sections(note.body) if needle.lower() in title.lower()]
    return (0, "\n".join(h.rstrip() + "\n" for h in hits)) if hits else (1, f"no section matching `{needle}` in {note.rel}")


def index(root):
    out = []
    for r in all_notes(root):
        n = Note(root, r)
        s = n.fm.get("summary")
        if not s:
            m = re.search(r"^(?!#|<!--|\s*$)(.+)$", n.body, re.M)  # first line of text, e.g. the bold claim
            s = re.sub(r"^>\s*|\*\*", "", m.group(1)).strip() if m else ""
        s = s if len(s) <= 120 else s[:117] + "…"
        out.append(f"{r} [{n.types[0] if n.types else '-'}] — {s}")
    return "\n".join(out)


def main(argv):
    root = vault_root()
    if argv == ["--index"]:
        return 0, index(root)
    section = None
    if "--section" in argv:
        i = argv.index("--section")
        if i + 1 >= len(argv):
            return 2, "--section needs a text"
        section, argv = argv[i + 1], argv[:i] + argv[i + 2:]
    if argv:
        target = argv[0]
    else:
        target = git(os.getcwd(), "rev-parse", "--show-toplevel")
        if not target:
            return 2, "Not inside a git repo: pass a repo path or a note name."
    return section_text(root, target, section) if section else report(root, target)


def selftest():
    with tempfile.TemporaryDirectory() as t:
        t = os.path.realpath(t)
        v, home = os.path.join(t, "vault"), os.path.join(t, "home")
        repo = os.path.join(home, "code", "p")
        g = lambda *a: subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t",
                                       "-c", "commit.gpgsign=false", *a], check=True, capture_output=True, text=True)
        os.makedirs(repo)
        g("init", "-q")
        open(os.path.join(repo, "a"), "w").write("1")
        g("add", "a"); g("commit", "-qm", "one")
        first = g("rev-parse", "HEAD").stdout.strip()
        open(os.path.join(repo, "a"), "w").write("2")
        g("commit", "-qam", "two")
        open(os.path.join(repo, "dirty"), "w").write("x")
        os.makedirs(os.path.join(repo, "sub"))

        for d in ("Projects/p/archive", "Knowledge", "Imported/old", "Templates", ".obsidian"):
            os.makedirs(os.path.join(v, d))
        w = lambda p, s: open(os.path.join(v, p), "w").write(s)
        w("Projects/p/p.md", "---\ntags: [hub, p]\ncreated: 2026-01-01\n---\n# p\n## Repos\n- [[p repo]]\n")
        w("Projects/p/p repo.md", f"---\ntags: [repo, p]\ncreated: 2026-01-01\npath: \"~/code/p\"\n"
          f"summary: The p service.\nscanned_commit: {first}\nscanned_at: 2026-01-01\nscanned_ref: nope/main\n---\n"
          "# p repo\n\n## TL;DR\n\n> **p does things.**\n\n## Architecture\n\nx" + "y" * 1500 + "\n\n### Inner\n\nz\n"
          "\n```\n# not a heading\n```\n\n## Related\n\n- [[p]]\n")
        w("Projects/p/p plan 2 - next.md", "---\ntags: [plan, p]\ncreated: 2026-01-01\nstatus: approved\n"
          "repos:\n  - \"[[p repo]]\"\n---\n# plan\n")
        w("Projects/p/archive/p plan 1 - old.md", "---\ntags: [plan, p]\ncreated: 2026-01-01\nstatus: done\n---\n"
          "# old\n## Related\n- [[p repo|the repo]]\n")
        w("Knowledge/k.md", "---\ntags: [knowledge, python]\ncreated: 2026-01-01\n---\n# k\n> **K holds.**\n"
          "## Related\n- [[p repo]]\n")
        w("Knowledge/mention.md", "---\ntags: [knowledge, python]\ncreated: 2026-01-01\n---\nbody [[p repo]] only\n")
        w("Imported/old/svc.md", "old note about svc, no frontmatter\n\n## More\n")
        w("Templates/Repo.md", "---\ntags: [repo]\n---\n")
        w(".obsidian/x.md", "")

        old = dict(os.environ)
        os.environ.update(HOME=home, OBSIDIAN_VAULT=v)
        try:
            for target in (repo, os.path.join(repo, "sub"), "p repo", "P"):
                code, out = main([target])
                assert code == 0 and out.startswith("# Projects/p/p repo.md"), (target, out)
            code, out = main([repo])
            for needle in ("- summary: The p service.", "- project: p", "branch ", "1 uncommitted change(s)",
                           "1 commit(s) from scanned_commit to HEAD", "cannot compare with nope/main",
                           "> **p does things.**", "- Architecture (1.6 KB)", "  - Inner (", "- Knowledge/k.md",
                           "- Projects/p/archive/p plan 1 - old.md", "- Projects/p/p plan 2 - next.md (status: approved)",
                           "## Hub\nProjects/p/p.md"):
                assert needle in out, (needle, out)
            assert "not a heading" not in out.split("## Outline")[1] and "mention.md" not in out, out
            assert "- Projects/p/p plan 2" not in out.split("## Open plans")[0], out  # open plan listed apart

            code, out = main(["svc"])  # untagged note from an old vault, matched by name
            assert code == 0 and "Imported/old/svc.md" in out and "cannot compare" in out, out
            code, out = main([repo, "--section", "arch"])
            assert code == 0 and out.startswith("## Architecture") and "### Inner" in out and "Related" not in out, out
            assert main(["p repo", "--section", "nothing"])[0] == 1

            nope = os.path.join(home, "code", "q")
            os.makedirs(nope)
            code, out = main([nope])
            assert code == 2 and "No repo note for `q`" in out and "Templates/Repo.md" in out, out
            code, out = main(["p"])  # the hub has the repo's name but is not its note
            assert code == 0 and out.startswith("# Projects/p/p repo.md"), out

            code, out = main(["--index"])
            assert "Projects/p/p repo.md [repo] — The p service." in out and "Knowledge/k.md [knowledge] — K holds." in out, out
            assert "Templates" not in out and ".obsidian" not in out and "Imported/old/svc.md [-] — old note" in out, out
        finally:
            os.environ.clear()
            os.environ.update(old)
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        sys.exit(0)
    code, text = main(sys.argv[1:])
    print(text)
    sys.exit(code)
