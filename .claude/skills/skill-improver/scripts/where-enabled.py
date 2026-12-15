#!/usr/bin/env python3
"""Print which plugins and skills are enabled where, and which were used. Read-only.

Claude Code merges 'enabledPlugins' key by key over these sources, lowest
precedence first: user (~/.claude/settings.json), project
(<dir>/.claude/settings.json), local (<dir>/.claude/settings.local.json),
managed. For each plugin id the highest source that names it wins. Plugin
skills ignore 'skillOverrides'; they go on or off only per plugin.

Traps this table makes visible:
  - A session started in ~ reads ~/.claude/settings.json as both the user and
    the project file, and ~/.claude/settings.local.json as its local file,
    which holds only for sessions started in ~ (marked HOME-LOCAL).
  - '/plugin uninstall' and '--scope local' installs touch one directory's
    record; the same plugin can stay enabled at user scope.
  - A local 'false' hides a user-scope plugin in that one directory only.

Tables:
  plugins  one row per plugin id: the user-scope value, every directory that
           sets it (+ on, - off; P project file, L local file), install
           records, skill count, and use in the last N days (sessions, and
           the directories they ran in).
  skills   personal (~/.claude/skills) and project (.claude/skills) skills:
           the skillOverrides value in user settings, and use.
Use is counted from transcripts under ~/.claude/projects: a session uses a
skill when the skill's "Base directory for this skill:" line appears in it.
Sessions whose working directory is a temp dir (eval and probe runs) count
apart, as "tmp".

Usage:
  where-enabled.py [--days N] [--roots DIR ...] [--no-usage] [--json]
  where-enabled.py --selfcheck
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

MARK = "Base directory for this skill: "
TMP_PREFIXES = tuple(
    {tempfile.gettempdir().rstrip("/") + "/", os.path.join(os.sep, "var", "tmp", "")}
)
MANAGED = Path("/etc/claude-code/managed-settings.json")


def load(p: Path) -> dict:
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def settings_files(
    home: Path, roots: list[Path], extra: set[str]
) -> list[tuple[str, Path, str]]:
    """(directory, file, kind) for each project (P) or local (L) settings file."""
    dirs = set(extra)
    for root in roots:
        for dirpath, dirnames, _ in os.walk(root):
            depth = len(Path(dirpath).relative_to(root).parts)
            dirnames[:] = [
                d for d in dirnames if d not in ("node_modules", ".git", ".venv")
            ]
            if ".claude" in dirnames:
                dirs.add(dirpath)
            if depth >= 4:
                dirnames[:] = []
    out = []
    for d in sorted(dirs):
        for name, kind in (("settings.json", "P"), ("settings.local.json", "L")):
            f = Path(d) / ".claude" / name
            if f.is_file() and not (Path(d) == home and kind == "P"):
                out.append((d, f, kind))
    return out


def skill_name(md: Path) -> str:
    try:
        head = md.read_text(errors="replace")[:2000]
    except OSError:
        return md.parent.name
    m = re.search(r"^name:\s*['\"]?([^'\"\n]+)", head, re.M)
    return m.group(1).strip() if m else md.parent.name


def plugin_skills(home: Path, pid: str, install_path: str | None) -> list[str]:
    name, _, mkt = pid.partition("@")
    listed = None
    mf = home / ".claude/plugins/marketplaces" / mkt / ".claude-plugin/marketplace.json"
    for p in load(mf).get("plugins", []):
        if p.get("name") == name and p.get("skills"):
            listed = p["skills"]
    if not install_path or not Path(install_path).is_dir():
        return sorted(Path(s).name for s in listed) if listed else []
    base = Path(install_path)
    if not listed:
        listed = load(base / ".claude-plugin/plugin.json").get("skills") or load(
            base / "plugin.json"
        ).get("skills")
    if isinstance(listed, str):
        listed = [listed]
    if listed:
        mds = [base / s / "SKILL.md" for s in listed]
    else:
        mds = list((base / "skills").glob("*/SKILL.md"))
    return sorted({skill_name(p) for p in mds if p.is_file()})


def scan_usage(home: Path, days: int, tmp: tuple = TMP_PREFIXES) -> dict:
    """skill base dir -> {"sessions": n, "dirs": {cwd: n}}."""
    proj = home / ".claude/projects"
    if not proj.is_dir():
        return {}
    cutoff = time.time() - days * 86400
    if shutil.which("rg"):
        r = subprocess.run(
            ["rg", "-l", "-F", "--glob", "*.jsonl", MARK, str(proj)],
            capture_output=True,
            text=True,
        )
        files = [Path(f) for f in r.stdout.split("\n") if f]
    else:
        files = list(proj.rglob("*.jsonl"))
    use: dict[str, dict] = defaultdict(
        lambda: {"sessions": 0, "dirs": defaultdict(int)}
    )
    pat = re.compile(re.escape(MARK) + r"([^\s\"\\]+)")
    for f in files:
        try:
            if f.stat().st_mtime < cutoff:
                continue
            text = f.read_text(errors="replace")
        except OSError:
            continue
        m = re.search(r'"cwd":\s*"([^"]+)"', text)
        cwd = m.group(1) if m else "?"
        if cwd.startswith(tmp):
            cwd = "tmp"
        for base in {b.rstrip("/") for b in pat.findall(text)}:
            use[base]["sessions"] += 1
            use[base]["dirs"][cwd] += 1
    return use


def usage_for(use: dict, pred) -> tuple[int, dict]:
    n, dirs = 0, defaultdict(int)
    for base, u in use.items():
        if pred(base):
            n += u["sessions"]
            for d, c in u["dirs"].items():
                dirs[d] += c
    return n, dirs


def short(p: str, home: Path) -> str:
    h = str(home)
    return "~" + p[len(h) :] if p == h or p.startswith(h + "/") else p


def fmt_dirs(dirs: dict, home: Path, k: int = 3) -> str:
    top = sorted(dirs.items(), key=lambda x: -x[1])[:k]
    s = ", ".join(short(d, home) + " " + str(c) for d, c in top)
    return s + (" +" + str(len(dirs) - k) if len(dirs) > k else "")


def build(
    home: Path,
    roots: list[Path],
    days: int,
    usage: bool,
    managed_file: Path = MANAGED,
    tmp: tuple = TMP_PREFIXES,
) -> dict:
    user = load(home / ".claude/settings.json")
    managed = load(managed_file)
    installed = load(home / ".claude/plugins/installed_plugins.json").get("plugins", {})
    extra = set(load(home / ".claude.json").get("projects", {}).keys())
    for recs in installed.values():
        for r in recs:
            if r.get("projectPath"):
                extra.add(r["projectPath"])
    sfiles = settings_files(home, roots, {d for d in extra if Path(d).is_dir()})
    per_dir: dict = defaultdict(list)
    overrides = []
    for d, f, kind in sfiles:
        s = load(f)
        for pid, v in (s.get("enabledPlugins") or {}).items():
            per_dir[pid].append((d, kind, bool(v)))
        if s.get("skillOverrides"):
            overrides.append((d, kind, s["skillOverrides"]))
    ids = (
        set(installed)
        | set(user.get("enabledPlugins", {}))
        | set(per_dir)
        | set(managed.get("enabledPlugins", {}))
    )
    use = scan_usage(home, days, tmp) if usage else {}
    plugins = []
    for pid in sorted(ids):
        recs = installed.get(pid, [])
        rec = next(
            (r for r in recs if r.get("scope") == "user"), recs[0] if recs else {}
        )
        name, _, mkt = pid.partition("@")
        cache = str(home / ".claude/plugins/cache" / mkt / name) + "/"
        n, dirs = usage_for(use, lambda b, c=cache: b.startswith(c))
        plugins.append(
            {
                "id": pid,
                "user": user.get("enabledPlugins", {}).get(pid),
                "managed": managed.get("enabledPlugins", {}).get(pid),
                "dirs": [
                    {"dir": d, "file": k, "on": v, "home_local": d == str(home)}
                    for d, k, v in per_dir.get(pid, [])
                ],
                "installs": [
                    {
                        "scope": r.get("scope"),
                        "dir": r.get("projectPath"),
                        "version": r.get("version"),
                    }
                    for r in recs
                ],
                "skills": plugin_skills(home, pid, rec.get("installPath")),
                "sessions": n,
                "used_in": dict(dirs),
            }
        )
    skills, seen = [], set()
    places = [("personal", home / ".claude/skills")] + [
        ("project:" + d, Path(d) / ".claude/skills")
        for d in sorted({d for d, _, _ in sfiles} | extra)
        if Path(d) != home
    ]
    for scope, root in places:
        if not root.is_dir():
            continue
        for md in sorted(root.glob("*/SKILL.md")):
            real = str(md.parent.resolve())
            if (scope, real) in seen:
                continue
            seen.add((scope, real))
            n, dirs = usage_for(use, lambda b, a=str(md.parent), r=real: b in (a, r))
            nm = skill_name(md)
            skills.append(
                {
                    "skill": nm,
                    "scope": scope,
                    "symlink": md.parent.is_symlink(),
                    "override": user.get("skillOverrides", {}).get(nm),
                    "sessions": n,
                    "used_in": dict(dirs),
                }
            )
    return {
        "days": days,
        "usage_scanned": usage,
        "plugins": plugins,
        "skills": skills,
        "overrides_outside_user": [
            {"dir": d, "file": k, "skillOverrides": o} for d, k, o in overrides
        ],
    }


def render(data: dict, home: Path) -> str:
    days = data["days"]
    U = {True: "on", False: "off", None: "-"}
    L = [
        "## Plugins (use = sessions in the last %d days)" % days,
        "",
        "| Plugin | User | Dirs that set it | Installs | Skills | Use | Used in |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in data["plugins"]:
        u = U[p["user"]] + (
            "" if p["managed"] is None else " (managed " + U[p["managed"]] + ")"
        )
        ds = [
            ("HOME-LOCAL " if d["home_local"] else "")
            + ("+" if d["on"] else "-")
            + short(d["dir"], home)
            + " "
            + d["file"]
            for d in p["dirs"]
        ]
        inst: dict = defaultdict(int)
        for i in p["installs"]:
            inst[i["scope"]] += 1
        L.append(
            "| %s | %s | %s | %s | %d | %s | %s |"
            % (
                p["id"],
                u,
                "<br>".join(ds) or "-",
                ", ".join("%s %d" % kv for kv in inst.items()) or "not installed",
                len(p["skills"]),
                p["sessions"] if data["usage_scanned"] else "?",
                fmt_dirs(p["used_in"], home) or "-",
            )
        )
    L += [
        "",
        "## Personal and project skills (use = sessions in the last %d days)" % days,
        "",
        "| Skill | Scope | Link | skillOverrides (user) | Use | Used in |",
        "|---|---|---|---|---|---|",
    ]
    for s in sorted(
        data["skills"], key=lambda s: (s["scope"] != "personal", s["scope"], s["skill"])
    ):
        L.append(
            "| %s | %s | %s | %s | %s | %s |"
            % (
                s["skill"],
                short(s["scope"].replace("project:", ""), home)
                if s["scope"] != "personal"
                else "personal",
                "symlink" if s["symlink"] else "",
                s["override"] or "on",
                s["sessions"] if data["usage_scanned"] else "?",
                fmt_dirs(s["used_in"], home) or "-",
            )
        )
    if data["overrides_outside_user"]:
        L += [
            "",
            "## skillOverrides outside ~/.claude/settings.json (hold only in that directory)",
            "",
        ]
        for o in data["overrides_outside_user"]:
            L.append(
                "- %s (%s): %s"
                % (short(o["dir"], home), o["file"], json.dumps(o["skillOverrides"]))
            )
    return "\n".join(L)


def selfcheck() -> int:
    with tempfile.TemporaryDirectory() as t:
        home = Path(t) / "home"
        proj = home / "work/repo"
        sk = home / ".claude/plugins/cache/m/p/1/skills/s1"
        sk.mkdir(parents=True)
        (sk / "SKILL.md").write_text("---\nname: s1\n---\n")
        (home / ".claude/skills/own").mkdir(parents=True)
        (home / ".claude/skills/own/SKILL.md").write_text("---\nname: own\n---\n")
        (proj / ".claude").mkdir(parents=True)
        (home / ".claude/settings.json").write_text(
            json.dumps(
                {
                    "enabledPlugins": {"p@m": True},
                    "skillOverrides": {"own": "name-only"},
                }
            )
        )
        (home / ".claude/settings.local.json").write_text(
            json.dumps({"enabledPlugins": {"p@m": False}})
        )
        (proj / ".claude/settings.local.json").write_text(
            json.dumps({"enabledPlugins": {"q@m": True}})
        )
        (home / ".claude/plugins/installed_plugins.json").write_text(
            json.dumps(
                {
                    "version": 2,
                    "plugins": {
                        "p@m": [
                            {
                                "scope": "user",
                                "installPath": str(
                                    home / ".claude/plugins/cache/m/p/1"
                                ),
                                "version": "1",
                            }
                        ]
                    },
                }
            )
        )
        tr = home / ".claude/projects/x"
        tr.mkdir(parents=True)
        (tr / "a.jsonl").write_text(
            json.dumps({"cwd": str(proj), "message": MARK + str(sk)}) + "\n"
        )
        (tr / "b.jsonl").write_text(
            json.dumps(
                {
                    "cwd": os.path.join(tempfile.gettempdir(), "eval"),
                    "message": MARK + str(home / ".claude/skills/own"),
                }
            )
            + "\n"
        )
        before = {p: p.stat().st_mtime_ns for p in home.rglob("*") if p.is_file()}
        d = build(
            home,
            [home],
            60,
            True,
            managed_file=Path(t) / "none.json",
            tmp=(os.path.join(tempfile.gettempdir(), "eval"),),
        )
        after = {p: p.stat().st_mtime_ns for p in home.rglob("*") if p.is_file()}
        p = {x["id"]: x for x in d["plugins"]}
        s = {x["skill"]: x for x in d["skills"]}
        checks = [
            ("read-only", before == after),
            ("user scope read", p["p@m"]["user"] is True),
            (
                "home local flagged",
                p["p@m"]["dirs"]
                == [{"dir": str(home), "file": "L", "on": False, "home_local": True}],
            ),
            ("project local found", p["q@m"]["dirs"][0]["dir"] == str(proj)),
            ("plugin skills listed", p["p@m"]["skills"] == ["s1"]),
            (
                "plugin use counted",
                p["p@m"]["sessions"] == 1 and p["p@m"]["used_in"] == {str(proj): 1},
            ),
            ("tmp cwd apart", s["own"]["used_in"] == {"tmp": 1}),
            ("override read", s["own"]["override"] == "name-only"),
            ("renders", "HOME-LOCAL -~ L" in render(d, home)),
        ]
        bad = [n for n, ok in checks if not ok]
        print("selfcheck: " + ("FAIL " + ", ".join(bad) if bad else "ok"))
        return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Print which plugins and skills are enabled where. Read-only."
    )
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument(
        "--roots",
        nargs="*",
        type=Path,
        help="dirs searched 4 levels deep for .claude/ (default: home)",
    )
    ap.add_argument("--no-usage", action="store_true", help="skip the transcript scan")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selfcheck", action="store_true")
    a = ap.parse_args()
    if a.selfcheck:
        return selfcheck()
    home = Path.home()
    data = build(home, a.roots or [home], a.days, not a.no_usage)
    print(json.dumps(data, indent=1) if a.json else render(data, home))
    return 0


if __name__ == "__main__":
    sys.exit(main())
