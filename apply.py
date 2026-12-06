#!/usr/bin/env python3
"""Apply this kit's structure (agent rules, skills, templates) to an Obsidian vault.

Usage: python3 -I apply.py [vault]   (default: $OBSIDIAN_VAULT, else the iCloud Obsidian vault)
       python3 -I apply.py --selftest

Notes are never touched, nor are your own skills and templates. The kit's files
win: a vault file the kit replaces, or a stale file inside one of the kit's skill
folders, is moved to ~/.obsidian-kit-backups/<time>/ first, so nothing is lost.
"""
import filecmp, os, shutil, sys, tempfile, time

KIT = os.path.dirname(os.path.abspath(__file__))
FOLDERS = ["Projects", "Knowledge", "Practices"]
IGNORE = {".DS_Store", "__pycache__", "settings.local.json"}  # local Claude settings stay per machine
DEFAULT_VAULT = os.path.expanduser("~/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault")


def managed(vault):
    """Kit paths apply owns: whole skill folders, single files everywhere else."""
    skills = sorted(os.listdir(os.path.join(KIT, ".agents", "skills")))
    paths = [".claude/CLAUDE.md", "Plans.base"] + [f".agents/skills/{s}" for s in skills if s not in IGNORE]
    paths += [os.path.join("Templates", t) for t in sorted(os.listdir(os.path.join(KIT, "Templates"))) if t not in IGNORE]
    link = os.path.join(vault, ".claude", "skills")
    if os.path.isdir(link) and not os.path.islink(link):
        print("note: .claude/skills is a folder of your own; left as is. Link the kit's skills"
              " with: ln -s ../../.agents/skills/<name> .claude/skills/<name>")
    else:
        paths.append(".claude/skills")
    return paths


def walk(root, rel):
    """Relative paths of files and symlinks under root/rel (rel itself if it is a file)."""
    top = os.path.join(root, rel)
    if os.path.islink(top) or os.path.isfile(top):
        return {rel}
    out = set()
    for d, dirs, files in os.walk(top):
        dirs[:] = [x for x in dirs if x not in IGNORE and not os.path.islink(os.path.join(d, x))]
        links = [x for x in os.listdir(d) if os.path.islink(os.path.join(d, x))]
        for f in set(files) | set(links):
            if f not in IGNORE:
                out.add(os.path.relpath(os.path.join(d, f), root))
    return out


def same(a, b):
    if os.path.islink(a) or os.path.islink(b):
        return os.path.islink(a) and os.path.islink(b) and os.readlink(a) == os.readlink(b)
    return os.path.isfile(b) and filecmp.cmp(a, b, shallow=False)


def apply(vault, backup):
    if not os.path.isdir(vault):
        sys.exit(f"no vault at {vault}")
    paths = managed(vault)
    kit = set().union(*(walk(KIT, m) for m in paths))
    old = set().union(*(walk(vault, m) for m in paths if os.path.lexists(os.path.join(vault, m))))
    moved, written = [], []

    def stash(rel):
        dst = os.path.join(backup, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(os.path.join(vault, rel), dst)
        moved.append(rel)

    for rel in sorted(old - kit):
        stash(rel)
    for rel in sorted(kit):
        src, dst = os.path.join(KIT, rel), os.path.join(vault, rel)
        if os.path.lexists(dst) and same(src, dst):
            continue
        if os.path.lexists(dst):
            stash(rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.islink(src):
            os.symlink(os.readlink(src), dst)
        else:
            shutil.copy2(src, dst)
        written.append(rel)
    for f in FOLDERS:
        os.makedirs(os.path.join(vault, f), exist_ok=True)
    if not os.path.exists(os.path.join(vault, "Home.md")):
        shutil.copy2(os.path.join(KIT, "skeleton", "Home.md"), os.path.join(vault, "Home.md"))
        written.append("Home.md")
    return written, moved


def main():
    vault = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("OBSIDIAN_VAULT", DEFAULT_VAULT))
    backup = os.path.expanduser(f"~/.obsidian-kit-backups/{time.strftime('%Y%m%d-%H%M%S')}")
    written, moved = apply(vault, backup)
    for r in written:
        print("updated ", r)
    for r in moved:
        print("replaced", r)
    if moved:
        print(f"\n{len(moved)} vault file(s) differed from the kit; old versions are in {backup}")
    if not written and not moved:
        print("vault already matches the kit")


def selftest():
    with tempfile.TemporaryDirectory() as t:
        v, b = os.path.join(t, "vault"), os.path.join(t, "bak")
        os.makedirs(os.path.join(v, ".claude"))
        os.makedirs(os.path.join(v, ".agents/skills/local-only"))
        os.makedirs(os.path.join(v, ".agents/skills/vault-check"))
        os.makedirs(os.path.join(v, "Templates"))
        os.makedirs(os.path.join(v, "Knowledge"))
        open(os.path.join(v, ".claude/CLAUDE.md"), "w").write("old rules")
        open(os.path.join(v, ".claude/settings.local.json"), "w").write("{}")
        open(os.path.join(v, ".agents/skills/local-only/SKILL.md"), "w").write("x")
        open(os.path.join(v, ".agents/skills/vault-check/stale.py"), "w").write("x")
        open(os.path.join(v, "Templates/My own.md"), "w").write("mine")
        open(os.path.join(v, "Knowledge/a note.md"), "w").write("keep me")

        written, moved = apply(v, b)
        assert open(os.path.join(v, "Knowledge/a note.md")).read() == "keep me"
        assert filecmp.cmp(os.path.join(KIT, ".claude/CLAUDE.md"), os.path.join(v, ".claude/CLAUDE.md"), shallow=False)
        assert open(os.path.join(b, ".claude/CLAUDE.md")).read() == "old rules"
        assert os.path.exists(os.path.join(v, ".agents/skills/local-only/SKILL.md"))  # user's own skill stays
        assert os.path.exists(os.path.join(v, "Templates/My own.md"))  # user's own template stays
        assert os.path.exists(os.path.join(b, ".agents/skills/vault-check/stale.py"))  # stale kit-skill file moved
        assert not os.path.exists(os.path.join(v, ".agents/skills/vault-check/stale.py"))
        assert os.path.exists(os.path.join(v, ".claude/settings.local.json"))
        assert os.path.islink(os.path.join(v, ".claude/skills"))
        assert os.path.isfile(os.path.join(v, ".claude/skills/vault-check/check.py"))
        assert os.path.isfile(os.path.join(v, "Home.md")) and os.path.isdir(os.path.join(v, "Projects"))

        open(os.path.join(v, "Home.md"), "w").write("my index")
        assert apply(v, b) == ([], [])  # second run is a no-op and keeps an existing Home
        assert open(os.path.join(v, "Home.md")).read() == "my index"
    print("selftest ok")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else main()
