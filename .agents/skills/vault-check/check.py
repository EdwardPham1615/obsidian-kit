#!/usr/bin/env python3
"""Lint the vault against the conventions in Home.md and .claude/CLAUDE.md.

Usage: python3 check.py [vault_root]    (default: the vault this file lives in)
       python3 check.py --links [vault_root]   only unresolvable links, Imported/ included
       python3 check.py --selftest
Exit 1 if any ERROR; WARN lines never fail.
"""
import os, re, sys, tempfile

STATUSES = {"draft", "approved", "done", "implemented"}
REQUIRED = ("tags", "created")
BIG = 50_000  # bytes; an agent loading more than this to answer one question is wasting context
HUB_BIG = 30_000  # a hub is read at the start of every session on its project
# Top-level folders not linted: Templates hold no notes; Imported holds notes kept as they
# were by vault-migrate. Links into them still count as valid.
SKIP_DIRS = {"Templates", "Imported"}
VIEW_EXTS = (".base",)  # Obsidian Bases views: vault files, not attachments
ATTACHMENTS = "Attachments"  # the one top-level folder where images, PDFs and other files may live
LINK = re.compile(r"!?\[\[([^\]|#^]+)")

# Tag vocabulary; keep in step with .claude/CLAUDE.md. A new tag is a decision: add it
# here and there, do not just use it. Project tags are the folder names under Projects/.
TYPES = {"hub", "plan", "history", "review", "snapshot", "repo", "knowledge", "practice"}
REPO_REQUIRED = ("path", "scanned_commit")  # a repo note must say which repo, and as of which commit
AREAS = {"agents", "api-design", "architecture", "auth", "background-jobs", "books", "database",
         "dependencies", "frontend", "infra", "legal", "media", "observability", "payments",
         "release", "security", "testing"}
TECH = {"python", "go", "fastapi", "nextjs"}


def frontmatter(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end < 0:
        return None
    # "key: value" or "key:" followed by an indented "- item" list (how Obsidian writes lists)
    return {k: v or ("list" if block else "")
            for k, v, block in re.findall(r"^([\w-]+):[ \t]*(.*)$(\n[ \t]+- )?", text[4:end], re.M)}


def tag_list(text):
    """Tags from `tags: [a, b]` or an indented `- a` list in the frontmatter."""
    fm = text[4:text.find("\n---", 4)]
    m = re.search(r"^tags:[ \t]*\[(.*)\][ \t]*$", fm, re.M)
    if m:
        return [s.strip().strip("'\"") for s in m.group(1).split(",") if s.strip()]
    m = re.search(r"^tags:[ \t]*\n((?:[ \t]+-.*(?:\n|$))+)", fm, re.M)
    return re.findall(r"-[ \t]*(\S+)", m.group(1)) if m else []


def expected_type(rel, name):
    top = rel.split(os.sep)[0]
    if top == "Knowledge":
        return {"knowledge"}
    if top == "Practices":
        return {"practice"}
    if top == "Projects":
        if hub_of(rel) == name:
            return {"hub"}
        return {"plan"} if " plan " in name else {"history", "review", "snapshot", "repo"}
    return TYPES


def hub_of(rel):
    """Projects/<p>/... or Projects/<p>.md -> <p>; anything else -> None."""
    parts = rel.split(os.sep)
    if parts[0] != "Projects" or len(parts) < 2:
        return None
    return parts[1][:-3] if len(parts) == 2 else parts[1]


def check(root):
    notes, other, attached, skipped = {}, [], [], set()
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".")]
        for f in files:
            if f.startswith(".") or f.endswith(VIEW_EXTS):
                continue
            rel = os.path.relpath(os.path.join(d, f), root)
            if rel.split(os.sep)[0] in SKIP_DIRS:
                skipped.add(f[:-3] if f.endswith(".md") else f)
            elif f.endswith(".md"):
                notes[f[:-3]] = rel
            else:
                (attached if rel.split(os.sep)[0] == ATTACHMENTS else other).append(rel)
    names = set(notes) | skipped | {os.path.basename(p) for p in other + attached}
    projects = {hub_of(r) for r in notes.values()} - {None}
    errors, warns, inbound = [], [], {n: 0 for n in notes}
    links_from, repos = {}, set()

    for name, rel in sorted(notes.items()):
        text = open(os.path.join(root, rel), encoding="utf-8").read()
        targets = {t.strip() for t in LINK.findall(text)}
        links_from[name] = targets
        for target in targets:
            if target in notes:
                inbound[target] += name != target
            elif "/" in target and any(os.path.exists(os.path.join(root, target + e)) for e in (".md", "")):
                base = os.path.basename(target)
                inbound[base] = inbound.get(base, 0) + (base in notes)
                errors.append(f"path link [[{target}]] in {rel} (link by note name; a move breaks it)")
            elif target not in names:
                errors.append(f"broken link [[{target}]] in {rel}")
        if name == "Home":
            continue
        fm = frontmatter(text)
        if fm is None:
            errors.append(f"no frontmatter: {rel}")
            continue
        for k in REQUIRED:
            if fm.get(k, "").strip() in ("", "[]", '""'):
                errors.append(f"frontmatter missing `{k}`: {rel}")
        tags = tag_list(text)
        for tg in tags:
            if tg not in TYPES | AREAS | TECH | projects:
                errors.append(f"tag `{tg}` not in the vocabulary (.claude/CLAUDE.md): {rel}")
        types = [tg for tg in tags if tg in TYPES]
        if types == ["repo"]:
            repos.add(name)
        want = expected_type(rel, name)
        if len(types) != 1 or types[0] not in want:
            errors.append(f"needs exactly one type tag from {sorted(want)}, has {types}: {rel}")
        project = hub_of(rel)
        for tg in set(tags) & projects:
            if tg != project:
                errors.append(f"project tag `{tg}` on a note outside Projects/{tg}/: {rel}")
        if project and project not in tags:
            errors.append(f"missing project tag `{project}`: {rel}")
        if types == ["repo"]:
            for k in REPO_REQUIRED:
                if fm.get(k, "").strip() in ("", '""'):
                    errors.append(f"repo note missing `{k}`: {rel}")
        if types and types[0] in ("knowledge", "practice") and not set(tags) & (AREAS | TECH):
            errors.append(f"needs at least one area tag: {rel}")
        status = fm.get("status", "").strip()
        if status and status not in STATUSES:
            errors.append(f"status `{status}` not in {sorted(STATUSES)} (dates/commits go in their own fields): {rel}")
        archived = "/archive/" in f"/{rel}"
        if " plan " in name and status == "done" and not archived:
            errors.append(f"done plan not in archive/: {rel}")
        if archived and " plan " in name and status != "done":
            errors.append(f"archived plan is not `status: done`: {rel}")
        size = len(text.encode())
        if hub_of(rel) == name and size > HUB_BIG:
            warns.append(f"hub is {size // 1000} KB; move finished history to archive/{name} history: {rel}")
        elif size > BIG and not archived:
            warns.append(f"{size // 1000} KB, read it by section: {rel}")

    for f in other:
        errors.append(f"non-note file outside {ATTACHMENTS}/: {f}")
    for n, c in sorted(inbound.items()):
        if n != "Home" and c == 0:
            errors.append(f"orphan (nothing links here): {notes[n]}")
        if n == "Home":
            continue
        hub = hub_of(notes[n])
        if hub and hub != n:  # a plan, history or other note inside a project folder
            if n not in links_from.get(hub, ()):
                where = "## Repos" if n in repos else "## Plans"
                warns.append(f"not listed in its hub [[{hub}]] (add it under {where}): {notes[n]}")
        elif n not in links_from.get("Home", ()):
            warns.append(f"not indexed in Home: {notes[n]}")
    return errors, warns


def selftest():
    fm = lambda tags, extra="": f"---\ntags: {tags}\ncreated: 2026-01-01\n{extra}---\n"
    with tempfile.TemporaryDirectory() as t:
        for d in ("Projects/p/archive", "Knowledge", "Templates", "Attachments/img", "Imported/Daily"):
            os.makedirs(f"{t}/{d}")
        w = lambda path, s: open(f"{t}/{path}", "w").write(s)
        w("Home.md", "[[a]] [[ok]] [[p]] [[missing]] ![[shot.png]] [[2024-01-01]]")
        w("Attachments/img/shot.png", "")
        w("Imported/Daily/2024-01-01.md", "no frontmatter #oldtag [[gone]]")   # not linted, still a link target
        w("Imported/Daily/old.jpg", "")
        w("Knowledge/f.md", fm("[knowledge, python]") + "[[Knowledge/ok]] [[Knowledge/nope]]")
        w("Knowledge/a.md", fm("[knowledge, database]", "status: done 2026-01-02 — commit x\n"))
        w("Knowledge/ok.md", fm("\n  - knowledge\n  - python"))           # block list, all valid
        w("Knowledge/b.md", fm("[knowledge, pg_trgm]") + "[[a]]")         # unknown tag
        w("Knowledge/c.md", fm("[]"))                                     # empty
        w("Knowledge/d.md", fm("[knowledge, p]") + "[[a]]")               # project tag outside project
        w("Knowledge/e.md", fm("[knowledge]") + "[[a]]")                  # no area
        w("Templates/T.md", "no frontmatter [[nowhere]]")
        w("Projects/p/p.md", fm("[hub, p]") + "[[p history]]" + "x" * 31_000)
        w("Projects/p/archive/p history.md", fm("[history, p]") + "[[p]]")
        w("Projects/p/p plan 1 - x.md", fm("[plan]", "status: done\n") + "[[a]]")
        w("pic.png", "")
        w("Plans.base", "views: []\n")
        repo = lambda extra: fm("[repo, p]", extra) + "[[p]]"
        w("Projects/p/p repo.md", repo("path: ~/code/p\nscanned_commit: abc1234\n"))      # valid, listed nowhere
        w("Projects/p/svc.md", repo("path: ~/code/svc\n"))                               # no scanned_commit
        w("Projects/p/web.md", repo('path: ""\nscanned_commit: abc1234\n'))              # empty path
        w("Knowledge/r.md", fm("[repo, python]", "path: x\nscanned_commit: y\n") + "[[a]]")  # repo outside Projects/
        e, warns = check(t)
        blob = "\n".join(e + warns)
        for absent in ("Templates", "nowhere", "p history.md", "ok.md", "Projects/p/p.md:", "Plans.base",
                       "shot.png", "Imported", "2024-01-01", "gone", "old.jpg", "missing `path`: Projects/p/p repo", "missing `scanned_commit`: Projects/p/p repo",
                       "type tag from ['history', 'repo', 'review', 'snapshot'], has ['repo']"):
            assert absent not in "\n".join(e), (absent, blob)
        # --links covers Imported/ too and resolves path links by suffix, as Obsidian does
        w("Imported/Daily/clip.md", "[[Daily/2024-01-01]] [[Knowledge/ok]] [[2024-01-01]] [[a.md]] [[lost]]")
        assert sorted(t for _, t in broken_links(t)) == sorted(["gone", "lost", "missing", "Knowledge/nope"]), broken_links(t)
        for needle in ("broken link [[missing]]", "path link [[Knowledge/ok]]", "broken link [[Knowledge/nope]]", "status `done 2026", "done plan not in archive",
                       "non-note file", "orphan (nothing links here): Projects/p/p plan 1",
                       "not listed in its hub [[p]]", "missing `tags`: Knowledge/c.md",
                       "hub is 31 KB", "tag `pg_trgm` not in the vocabulary",
                       "missing project tag `p`: Projects/p/p plan 1",
                       "project tag `p` on a note outside", "needs at least one area tag: Knowledge/e.md",
                       "needs exactly one type tag from ['knowledge'], has []: Knowledge/c.md",
                       "repo note missing `scanned_commit`: Projects/p/svc.md", "repo note missing `path`: Projects/p/web.md",
                       "needs exactly one type tag from ['knowledge'], has ['repo']: Knowledge/r.md",
                       "not listed in its hub [[p]] (add it under ## Repos): Projects/p/p repo.md"):
            assert needle in blob, (needle, blob)
    print("selftest ok")


def broken_links(root):
    """(note, target) for every link Obsidian cannot resolve, in every note but Templates/.

    Used by vault-migrate as its before/after guard, so it covers Imported/ too and
    resolves `[[folder/note]]` by path suffix the way Obsidian does."""
    paths, notes = set(), []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".") and not (d == root and x == "Templates")]
        for f in files:
            rel = os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")
            paths.add(rel[:-3] if f.endswith(".md") else rel)
            if f.endswith(".md"):
                notes.append(rel)
    names = {p.rsplit("/", 1)[-1] for p in paths}
    out = []
    for rel in notes:
        for target in {t.strip() for t in LINK.findall(open(os.path.join(root, rel), encoding="utf-8").read())}:
            t = target[:-3] if target.endswith(".md") else target
            if not t or t in names or any(p == t or p.endswith("/" + t) for p in paths):
                continue
            out.append((rel, target))
    return sorted(out)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--links"]:
        root = sys.argv[2] if len(sys.argv) > 2 else os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
        bad = broken_links(root)
        for rel, target in bad:
            print(f"BROKEN [[{target}]] in {rel}")
        print(f"{len(bad)} broken links")
        sys.exit(1 if bad else 0)
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
    errors, warns = check(root)
    for e in errors:
        print("ERROR", e)
    for w in warns:
        print("WARN ", w)
    print(f"{len(errors)} errors, {len(warns)} warnings")
    sys.exit(1 if errors else 0)
