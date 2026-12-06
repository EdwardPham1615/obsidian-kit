#!/usr/bin/env python3
"""Generate the `obsidian` Claude Code plugin from the vault skills.

Usage: python3 -I build-plugin.py           write plugin/skills/
       python3 -I build-plugin.py --check   exit 1 if plugin/skills/ is out of date

Each plugin skill keeps the real skill's name and description, so it triggers the
same way and is called `obsidian:<skill>`, but its body only points at the copy
inside the vault. Updating the plugin is needed only when a name or description
changes; the procedure itself is read from the vault every time.
"""
import os, re, shutil, sys

KIT = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(KIT, ".agents", "skills")
OUT = os.path.join(KIT, "plugin", "skills")
PREFIX = "vault-"  # only vault skills belong to the obsidian plugin
BODY = """
# obsidian:{name}

The procedure lives in the vault, so every machine runs the same version:

```bash
VAULT="${{OBSIDIAN_VAULT:-$HOME/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault}}"
cat "$VAULT/.agents/skills/{name}/SKILL.md"
```

Read that file in full and follow it as this skill's instructions; files it
mentions are relative to its folder. If it is missing, say that obsidian-kit has
not been applied on this machine (`python3 -I apply.py` in the obsidian-kit repo),
or that `OBSIDIAN_VAULT` must point at the vault, and stop.
"""


def render():
    out = {}
    for name in sorted(os.listdir(SKILLS)):
        src = os.path.join(SKILLS, name, "SKILL.md")
        if not name.startswith(PREFIX) or not os.path.isfile(src):
            continue
        head = re.match(r"---\n.*?\n---\n", open(src).read(), re.S)
        assert head and f"name: {name}\n" in head.group(0), f"{src}: frontmatter must name {name}"
        out[name] = head.group(0) + BODY.format(name=name)
    return out


def main():
    want = render()
    if sys.argv[1:] == ["--check"]:
        have = {}
        if os.path.isdir(OUT):
            for n in os.listdir(OUT):
                p = os.path.join(OUT, n, "SKILL.md")
                if os.path.isfile(p):
                    have[n] = open(p).read()
        if have != want:
            sys.exit("plugin/skills is out of date: run python3 -I build-plugin.py")
        print("plugin/skills is up to date")
        return
    shutil.rmtree(OUT, ignore_errors=True)
    for name, text in want.items():
        os.makedirs(os.path.join(OUT, name))
        open(os.path.join(OUT, name, "SKILL.md"), "w").write(text)
        print("built", f"plugin/skills/{name}/SKILL.md")


if __name__ == "__main__":
    main()
