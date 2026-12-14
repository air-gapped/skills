#!/usr/bin/env python3
"""Measure whether a skill helps a model do its tasks, with `claude plugin eval`.

Converts the skill's `evals/evals.json` (skill-creator format: prompt +
assertions) into plugin-eval cases, wraps the skill in a throwaway plugin under
`mktemp -d`, and runs every case with the skill and without it. With
`--against <git-ref|dir>` it also runs the other version of the skill (skill arm
only) and prints the three side by side.

Each assertion is one LLM grader, so a run scores the fraction of assertions it
passed. A run that errored is NO SCORE: excluded, never counted as 0.

By default every prompt starts with "Use the <name> skill for this." so the
measurement is about the skill's content, not its triggering (trigger mode
measures that). `--natural` drops the line.

    outcome-eval.py <skill-dir> [--against REF|DIR] [--runs 3] [--case GLOB]
        [--model sonnet] [--judge-model M] [--with-only] [--max-cost-usd 20]
        [--write-benchmark] [--natural] [--reasons]
    outcome-eval.py --selfcheck

Each `claude plugin eval` runs with TMPDIR set to a private folder and
`--keep-temp`; right after a phase ends the script copies what it needs from
each run log into the results and removes that folder (also on error or
Ctrl-C), so no `claude-eval-*` folder is left behind. From the logs it takes what the test cost: tokens per model for the answering runs
(grader calls excluded), and the plan's 5-hour and weekly usage before the first
run and after the last, from each log's `rate_limit_event`. Plan usage is whole
percents, includes anything else using the plan meanwhile, and is absent for
API-key logins.

One run per skill at a time: a second run for the same skill directory is
refused while the first holds its lock. The skill's content hash is taken at
start and checked before every phase and before the stamp is written; an edit
mid-run stops the run without writing `evals/last-run.json`. Each phase's
`claude plugin eval` runs in its own process group, and stopping this script
(`outcome-eval.py --stop <skill-dir>`, or Ctrl-C) stops that group with it.

`--write-benchmark` writes `evals/benchmark.plugin-eval.json` with
`with_skill` / `without_skill` pass rates, which `eval-evidence.py` reads for the
Dim 10 gate.

`claude plugin eval` stores each grader's PASS/FAIL votes but no reason: the
judge is told to answer one word. `--reasons` asks the judge model once more for
every scored with-skill assertion (verdict plus one or two sentences) and writes
`<results dir>/reasons.json` in full; the weak-case report prints each failing
run's reason cut to 300 characters. `evals/last-run.json` is unchanged.
"""

import argparse
import fcntl
import fnmatch
import hashlib
import json
import os
import re
import shutil
import signal
import statistics as st
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_content import content_hash, frozen  # noqa: E402

HEAD = "---\nmax_turns: 20\ntimeout_seconds: 600\nallowed_tools: [Read, Glob, Grep, Skill]\n---\n\n"


DMI = re.compile(r"^disable-model-invocation:\s*[\"']?true[\"']?\s*$", re.I)


def enable_invocation(skill_md: Path) -> bool:
    """Drop `disable-model-invocation: true` from a copied SKILL.md's frontmatter.

    With it the with-skill arm never loads the skill. Only the copy is edited;
    the content hash skips frontmatter, so the stamp is unchanged."""
    lines = skill_md.read_text().splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return False
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            break
        if DMI.match(lines[i].rstrip("\n")):
            del lines[i]
            skill_md.write_text("".join(lines))
            return True
    return False


def build_plugin(skill: Path, evals: list, name: str, natural: bool) -> Path:
    root = Path(tempfile.mkdtemp(prefix=f"outcome-eval-{name}."))
    (root / ".claude-plugin").mkdir()
    (root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps(
            {"name": "outcome-eval", "version": "0.0.1", "description": "outcome eval"}
        )
    )
    # evals/ is excluded: it holds the assertions the run is graded on.
    shutil.copytree(
        skill, root / "skills" / name, ignore=shutil.ignore_patterns("evals")
    )
    if enable_invocation(root / "skills" / name / "SKILL.md"):
        print(
            "plugin copy: dropped disable-model-invocation: true from "
            f"{name}/SKILL.md so the with-skill arm can load it"
        )
    lead = "" if natural else f"Use the {name} skill for this.\n\n"
    for e in evals:
        d = root / "evals" / f"{e['id']:02d}-{e['name']}"
        (d / "graders").mkdir(parents=True)
        (d / "prompt.md").write_text(HEAD + lead + e["prompt"] + "\n")
        for i, a in enumerate(e["assertions"]):
            text = a if isinstance(a, str) else a.get("text") or json.dumps(a)
            (d / "graders" / f"a{i}.md").write_text(
                "---\ntype: llm\nweight: 1\n---\n\nPASS only if this holds for the final answer: "
                + text
                + "\nJudge content only; ignore formatting and extra correct detail.\n"
            )
        (d / "graders" / "skill.md").write_text(
            "---\ntype: tool_used\ntool: Skill\n---\n"
        )
    return root


def remove_tree(p: Path) -> None:
    """Remove a run folder; its sealed/ parts are mode 000, so open them first."""
    if not p.exists():
        return
    subprocess.run(["chmod", "-R", "u+rwx", str(p)], check=False)
    try:
        shutil.rmtree(p)
    except OSError as e:
        print(f"outcome-eval: could not remove {p}: {e}", file=sys.stderr)


def trace_usage(p: Path) -> dict:
    """{"tokens": {model: [in, out, cache_read, cache_write]}, "windows": last
    unifiedWindows or None} from one run log."""
    tokens: dict = {}
    last = None
    for line in p.read_text(errors="replace").splitlines():
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if e.get("type") == "rate_limit_event":
            last = (e.get("rate_limit_info") or {}).get("unifiedWindows") or last
        elif e.get("type") == "result":
            for m, u in (e.get("modelUsage") or {}).items():
                t = tokens.setdefault(m, [0, 0, 0, 0])
                for i, k in enumerate(
                    (
                        "inputTokens",
                        "outputTokens",
                        "cacheReadInputTokens",
                        "cacheCreationInputTokens",
                    )
                ):
                    t[i] += u.get(k) or 0
    return {"tokens": tokens, "windows": last}


def harvest(result: dict) -> None:
    """Copy each run log's usage into its run entry ("usage"; None when the log
    is missing), so the logs can be removed."""
    for c in result["cases"]:
        for runs in c["arms"].values():
            for r in runs:
                if "usage" in r:
                    continue
                p = Path(r.get("tracePath") or "")
                r["usage"] = trace_usage(p) if p.is_file() else None


def run(plugin: Path, out: Path, a, ablation: str) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="outcome-eval-tmp."))
    try:
        res = run_in(plugin, out, a, ablation, tmp)
        harvest(res)
        out.write_text(json.dumps(res, indent=2) + "\n")
        return res
    finally:
        remove_tree(tmp)


def run_in(plugin: Path, out: Path, a, ablation: str, tmp: Path) -> dict:
    cmd = [
        "claude",
        "plugin",
        "eval",
        str(plugin),
        "--trust-plugin",
        "--no-publish",
        "--model",
        a.model,
        "--judge-model",
        a.judge_model,
        "-j",
        str(a.jobs),
        "--threshold",
        "0",
        "--max-cost-usd",
        str(a.max_cost_usd),
        "--runs",
        str(a.runs),
        "--ablation",
        ablation,
        "--keep-temp",
        "--json",
        str(out),
    ]
    print("running:", " ".join(cmd), flush=True)
    global CHILD
    CHILD = subprocess.Popen(
        cmd, start_new_session=True, env={**os.environ, "TMPDIR": str(tmp)}
    )
    try:
        CHILD.wait()
    finally:
        if CHILD.poll() is None:  # interrupted: let the stopped group exit first
            try:
                CHILD.wait(30)
            except subprocess.TimeoutExpired:
                pass
        CHILD = None
    return json.loads(out.read_text())


CHILD: subprocess.Popen | None = None


def stop_child(signum, _):
    """Take the running eval's whole process group down with this script."""
    if CHILD is not None and CHILD.poll() is None:
        try:
            os.killpg(CHILD.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    sys.exit(128 + signum)


def lock_path(skill: Path) -> Path:
    key = hashlib.sha256(str(skill).encode()).hexdigest()[:16]
    return Path(tempfile.gettempdir()) / f"outcome-eval-{skill.name}-{key}.lock"


def take_lock(skill: Path):
    """Hold an exclusive lock for this skill directory, or None when taken.

    The lock lives outside the repo, so `make stage` can never pick it up, and
    the kernel drops it when the process dies, however it dies.
    """
    fd = os.open(lock_path(skill), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        holder = os.read(fd, 64).decode(errors="replace").strip()
        os.close(fd)
        return None, holder
    os.ftruncate(fd, 0)
    os.write(fd, str(os.getpid()).encode())
    return fd, ""


def stop_run(skill: Path) -> int:
    """Stop the run that holds this skill's lock, and its eval with it."""
    fd, holder = take_lock(skill)
    if fd is not None:
        os.close(fd)
        print(f"outcome-eval: no run in progress for {skill.name}")
        return 0
    pid = int(holder) if holder.isdigit() else 0
    try:
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        cmdline = b""
    if not pid or b"outcome-eval.py" not in cmdline:
        print(f"outcome-eval: lock holder {holder!r} is not an outcome-eval run")
        return 1
    os.kill(pid, signal.SIGTERM)
    print(f"outcome-eval: stopped run {pid} for {skill.name}")
    return 0


class ContentChanged(Exception):
    pass


def guard(skill: Path, start_hash: str, phase: str) -> None:
    """Stop before spending on a phase when the skill changed since start."""
    now = content_hash(skill)
    if now != start_hash:
        raise ContentChanged(
            f"skill content changed during the run (before {phase}: "
            f"{start_hash} -> {now}). Stopped; evals/last-run.json not written. "
            "Finish all edits, then run once."
        )


def run_scores(result: dict, arm: str) -> dict:
    """{case: [score or None per run]} — score = fraction of assertion graders passed."""
    out = {}
    for c in result["cases"]:
        for r in c["arms"].get(arm, []):
            gs = [
                g
                for g in r["graders"]
                if g["name"].startswith("a")
                and g["name"][1:].isdigit()
                # A grader whose judge call failed measured nothing: NO SCORE, not FAIL.
                and not str(g.get("explanation") or "").startswith("grader threw")
            ]
            score = (
                None
                if r.get("error") or not gs
                else sum(g["passed"] for g in gs) / len(gs)
            )
            out.setdefault(c["name"], []).append(
                (
                    score,
                    r["costUsd"],
                    any(g["name"] == "skill" and g["passed"] for g in r["graders"]),
                )
            )
    return out


def run_usage(results: list) -> tuple[dict, list, int]:
    """Read every run's kept log: ({model: [in, out, cache_read, cache_write]},
    [(startedAt, unifiedWindows)], runs whose log is missing)."""
    tokens: dict = {}
    windows = []
    missing = 0
    for res in results:
        for c in res["cases"]:
            for runs in c["arms"].values():
                for r in runs:
                    if "usage" in r:
                        u = r["usage"]
                    else:
                        p = Path(r.get("tracePath") or "")
                        u = trace_usage(p) if p.is_file() else None
                    if u is None:
                        missing += 1
                        continue
                    for m, t4 in u["tokens"].items():
                        t = tokens.setdefault(m, [0, 0, 0, 0])
                        for i in range(4):
                            t[i] += t4[i]
                    last = u["windows"]
                    if last:
                        windows.append((r.get("startedAt") or "", last))
    return tokens, windows, missing


def usage_text(tokens: dict, windows: list, missing: int) -> str:
    total = sum(sum(v) for v in tokens.values())
    parts = ", ".join(
        f"{m} {sum(v) / 1e6:.2f}M (out {v[1] / 1e3:.0f}K)"
        for m, v in sorted(tokens.items(), key=lambda x: -sum(x[1]))
    )
    lines = [
        f"tokens, answering runs only: {total / 1e6:.2f}M — {parts or 'none read'}"
    ]
    if missing:
        lines.append(f"  {missing} run log(s) missing: their tokens are NOT counted")
    if not windows:
        lines.append("plan usage: not reported (API-key login, or no run logs)")
        return "\n".join(lines)
    windows.sort(key=lambda w: w[0])
    first, last = windows[0][1], windows[-1][1]
    cells = []
    for key, label in (("seven_day", "week"), ("five_hour", "5-hour window")):
        a, b = first.get(key) or {}, last.get(key) or {}
        if "utilization" not in a or "utilization" not in b:
            continue
        u0, u1 = round(a["utilization"] * 100), round(b["utilization"] * 100)
        note = (
            " (window reset during the test; not comparable)"
            if a.get("resetsAt") != b.get("resetsAt")
            else ""
        )
        cells.append(f"{label} {u0}% -> {u1}% ({u1 - u0:+d}){note}")
    lines.append(
        "plan usage: "
        + "; ".join(cells)
        + " — whole percents, includes other use of the plan meanwhile"
    )
    return "\n".join(lines)


def case_key(e: dict) -> str:
    return f"{e['id']:02d}-{e['name']}"


def baseline_id(e: dict, model: str, judge: str) -> str:
    """Changes whenever a stored without-skill score for this case stops being
    comparable: the case text, the answering model or the judge changed."""
    blob = json.dumps([e, model, judge], sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


def stored_baselines(
    stamp: dict, evals: list, model: str, judge: str
) -> tuple[dict, list]:
    """({case: stored entry}, [cases with no usable stored score])."""
    have, missing = {}, []
    for e in evals:
        b = (stamp.get("baselines") or {}).get(case_key(e))
        if b and b.get("id") == baseline_id(e, model, judge):
            have[case_key(e)] = b
        else:
            missing.append(case_key(e))
    return have, missing


def weak_names(
    result: dict, floor: float = 0.7, stored: dict | None = None
) -> list[str]:
    """Names of cases where the skill scores under `floor` or below the
    without-skill score (measured, else stored)."""
    out = []
    for c in result["cases"]:
        means = {}
        for arm in ("with", "without"):
            sc = [s for s, _, _ in run_scores({"cases": [c]}, arm).get(c["name"], [])]
            sc = [s for s in sc if s is not None]
            means[arm] = st.mean(sc) if sc else None
        w, wo = means["with"], means["without"]
        if wo is None and stored and c["name"] in stored:
            wo = stored[c["name"]]["score"]
        if w is not None and (w < floor or (wo is not None and w < wo)):
            out.append(c["name"])
    return out


def weak_cases(
    result: dict,
    evals: list,
    floor: float = 0.7,
    stored: dict | None = None,
    reasons: list | None = None,
) -> list[str]:
    """Cases where the skill loses to the without arm or scores under `floor`,
    with each failing assertion and how many runs failed it. `stored` supplies
    without-skill scores when this run had no without arm."""
    texts = {f"{e['id']:02d}-{e['name']}": e["assertions"] for e in evals}
    out = []
    for c in result["cases"]:

        def mean(arm):
            sc = [
                s
                for s, _, _ in run_scores({"cases": [c]}, arm).get(c["name"], [])
                if s is not None
            ]
            return st.mean(sc) if sc else None

        w, wo = mean("with"), mean("without")
        if wo is None and stored and c["name"] in stored:
            wo = stored[c["name"]]["score"]
        if w is None or not (w < floor or (wo is not None and w < wo)):
            continue
        fails: dict = {}
        why: dict = {}
        for e in reasons or []:
            if e["case"] == c["name"] and not e["passed"]:
                why.setdefault(int(e["assertion"][1:]), []).append(e)
        for r in c["arms"].get("with", []):
            for g in r["graders"]:
                if (
                    g["name"][1:].isdigit()
                    and g["name"].startswith("a")
                    and not g["passed"]
                ):
                    fails[int(g["name"][1:])] = fails.get(int(g["name"][1:]), 0) + 1
        out.append(
            f"{c['name']}: skill {w:.2f} vs without {'-' if wo is None else f'{wo:.2f}'}"
        )
        for i, n in sorted(fails.items()):
            a = texts.get(c["name"], [""] * (i + 1))[i]
            a = a if isinstance(a, str) else json.dumps(a)
            out.append(f"  failed {n}x: {a[:160]}")
            for e in why.get(i, []):
                out.append(f"    run {e['run'] + 1}: {e['reason'][:300]}")
    return out


REASON_PROMPT = """You are grading the final answer of an agent against a criterion.

Criterion:
{criterion}

Agent output:
{answer}

Reply in this form and nothing else:
VERDICT: PASS or FAIL
REASON: one or two sentences naming the part of the answer that decides it."""


def ask_judge(model: str, prompt: str) -> str:
    with tempfile.TemporaryDirectory(prefix="outcome-eval-reason.") as tmp:
        p = subprocess.run(
            ["claude", "-p", "--model", model, "--max-turns", "1"],
            input=prompt,
            capture_output=True,
            text=True,
            cwd=tmp,
            timeout=300,
        )
    if p.returncode:
        return f"VERDICT: ERROR\nREASON: judge call failed: {p.stderr.strip()[:200]}"
    return p.stdout


def parse_reason(text: str) -> tuple[str, str]:
    v = re.search(r"VERDICT:\s*(PASS|FAIL|ERROR)", text, re.I)
    r = re.search(r"REASON:\s*(.+)", text, re.I | re.S)
    return (v.group(1).upper() if v else "UNKNOWN"), (r.group(1) if r else text).strip()


def collect_reasons(result: dict, model: str, ask=ask_judge, workers: int = 4) -> list:
    """One entry per scored with-skill assertion: case, run, assertion, the stored
    votes and verdict, and the judge's reason. `ask(model, prompt)` returns text."""
    jobs = []
    for c in result["cases"]:
        crit = {
            g["name"]: g.get("graderMarkdown")
            or (g.get("config") or {}).get("criteria")
            for g in c.get("graders", [])
        }
        for n, r in enumerate(c["arms"].get("with", [])):
            for g in r["graders"]:
                if g.get("scored") is False or not g.get("evidence"):
                    continue
                jobs.append(
                    {
                        "case": c["name"],
                        "run": n,
                        "assertion": g["name"],
                        "passed": g["passed"],
                        "votes": g.get("judgeVotes"),
                        "prompt": REASON_PROMPT.format(
                            criterion=crit.get(g["name"]) or g["name"],
                            answer=g["evidence"],
                        ),
                    }
                )
    with ThreadPoolExecutor(workers) as ex:
        texts = list(ex.map(lambda j: ask(model, j["prompt"]), jobs))
    out = []
    for j, t in zip(jobs, texts):
        j.pop("prompt")
        j["verdict"], j["reason"] = parse_reason(t)
        out.append(j)
    return out


def summarize(cols: dict) -> tuple[str, dict]:
    """cols: {label: {case: [(score, cost, fired)]}} -> (table text, {label: mean pass rate})."""
    labels = list(cols)
    cases = sorted({c for col in cols.values() for c in col})
    lines = ["case".ljust(40) + "".join(f"{lab:>12}" for lab in labels)]
    means = {}
    for case in cases:
        cells = []
        for lab in labels:
            sc = [s for s, _, _ in cols[lab].get(case, []) if s is not None]
            cells.append(f"{st.mean(sc):12.2f}" if sc else f"{'NO SCORE':>12}")
        lines.append(case[:40].ljust(40) + "".join(cells))
    for lab in labels:
        runs = [x for v in cols[lab].values() for x in v]
        sc = [s for s, _, _ in runs if s is not None]
        means[lab] = st.mean(sc) if sc else None
        lines.append(
            f"{lab}: pass {means[lab] if means[lab] is None else round(means[lab], 3)}  "
            f"runs {len(sc)}/{len(runs)} scored  cost/run ${st.mean(c for _, c, _ in runs) if runs else 0:.3f}  "
            f"skill fired {sum(f for _, _, f in runs)}/{len(runs)}"
        )
    return "\n".join(lines), means


def selfcheck() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "references").mkdir()
        assert frozen(Path(d)) is None
        (Path(d) / "references" / "sources.md").write_text(
            "Freshened: 2026-01-01\nFrozen: 2026-02-03, facts as of this date\n"
        )
        assert frozen(Path(d)) == "2026-02-03"
    cols = {
        "with": {"x": [(1.0, 0.1, True), (None, 0.1, False)]},
        "without": {"x": [(0.0, 0.05, False), (0.5, 0.05, False)]},
    }
    text, means = summarize(cols)
    assert means == {"with": 1.0, "without": 0.25}, means  # errored run excluded, not 0
    assert "runs 1/2 scored" in text
    fake = {
        "cases": [
            {
                "name": "x",
                "arms": {
                    "with": [
                        {
                            "error": None,
                            "costUsd": 0.1,
                            "graders": [
                                {"name": "a0", "passed": True},
                                {"name": "a1", "passed": False},
                                {"name": "skill", "passed": True},
                            ],
                        }
                    ]
                },
            }
        ]
    }
    assert run_scores(fake, "with") == {"x": [(0.5, 0.1, True)]}
    threw = {
        "cases": [
            {
                "name": "x",
                "arms": {
                    "with": [
                        {
                            "error": None,
                            "costUsd": 0.1,
                            "graders": [
                                {
                                    "name": "a0",
                                    "passed": False,
                                    "explanation": "grader threw: judge call failed: API Error",
                                }
                            ],
                        }
                    ]
                },
            }
        ]
    }
    assert run_scores(threw, "with") == {
        "x": [(None, 0.1, False)]
    }  # judge failure is NO SCORE
    weak_res = {
        "cases": [
            {
                "name": "00-x",
                "arms": {
                    "with": [
                        {
                            "error": None,
                            "costUsd": 0,
                            "graders": [
                                {"name": "a0", "passed": False},
                                {"name": "a1", "passed": True},
                            ],
                        }
                    ],
                    "without": [
                        {
                            "error": None,
                            "costUsd": 0,
                            "graders": [
                                {"name": "a0", "passed": True},
                                {"name": "a1", "passed": True},
                            ],
                        }
                    ],
                },
            }
        ]
    }
    w = weak_cases(
        weak_res, [{"id": 0, "name": "x", "assertions": ["names the flag", "ok"]}]
    )
    assert (
        w[0].startswith("00-x: skill 0.50 vs without 1.00")
        and "failed 1x: names the flag" in w[1]
    ), w

    d = Path(tempfile.mkdtemp(prefix="outcome-eval-selfcheck."))

    def trace(name, util, resets, tok):
        p = d / name
        p.write_text(
            "\n".join(
                json.dumps(e)
                for e in (
                    {
                        "type": "rate_limit_event",
                        "rate_limit_info": {
                            "unifiedWindows": {
                                "seven_day": {"utilization": util, "resetsAt": 9},
                                "five_hour": {"utilization": util, "resetsAt": resets},
                            }
                        },
                    },
                    {
                        "type": "result",
                        "modelUsage": {
                            "claude-sonnet-5-5": {
                                "inputTokens": tok,
                                "outputTokens": 1,
                                "cacheReadInputTokens": 0,
                                "cacheCreationInputTokens": 0,
                            }
                        },
                    },
                )
            )
        )
        return str(p)

    res = {
        "cases": [
            {
                "name": "x",
                "arms": {
                    "with": [
                        {
                            "tracePath": trace("b", 0.18, 2, 10),
                            "startedAt": "2026-10-03T02",
                        },
                        {
                            "tracePath": trace("a", 0.16, 1, 5),
                            "startedAt": "2026-10-03T01",
                        },
                        {"tracePath": str(d / "gone"), "startedAt": "2026-10-03T03"},
                    ]
                },
            }
        ]
    }
    tokens, windows, missing = run_usage([res])
    assert tokens == {"claude-sonnet-5-5": [15, 2, 0, 0]} and missing == 1, (
        tokens,
        missing,
    )
    text = usage_text(tokens, windows, missing)
    assert (
        "week 16% -> 18% (+2)" in text
        and "not comparable" in text
        and "1 run log(s) missing" in text
    ), text
    # Each phase's claude-eval folders land in a private TMPDIR; their usage is
    # copied into the results and the folder removed, sealed parts included,
    # after success and after a failed or interrupted phase alike.
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "bin").mkdir()
        fake = t / "bin" / "claude"
        fake.write_text(
            "#!/bin/sh\n"
            'd=$(mktemp -d "$TMPDIR/claude-eval-XXXXXX")\n'
            'mkdir -p "$d/out" "$d/sealed/x" && echo s > "$d/sealed/x/f"\n'
            'chmod 000 "$d/sealed/x" "$d/sealed"\n'
            'echo "$TMPDIR" > ' + str(t / "seen") + "\n"
            '[ -n "$FAIL" ] && exit 1\n'
            "printf '%s\\n' '"
            + json.dumps({"type": "result", "modelUsage": {"m": {"inputTokens": 7}}})
            + '\' > "$d/out/trace.jsonl"\n'
            'for o; do [ "$prev" = --json ] && out=$o; prev=$o; done\n'
            'printf \'{"costUsd": 0, "cases": [{"name": "x", "arms": {"with": [{"tracePath": "%s"}]}}]}\' "$d/out/trace.jsonl" > "$out"\n'
        )
        fake.chmod(0o755)
        ns = argparse.Namespace(
            model="m", judge_model="j", jobs=1, max_cost_usd=1, runs=1
        )
        path0 = os.environ["PATH"]
        os.environ["PATH"] = f"{t / 'bin'}:{path0}"
        try:
            res = run(t, t / "r.json", ns, "none")
            assert not Path((t / "seen").read_text().strip()).exists()
            assert not Path(res["cases"][0]["arms"]["with"][0]["tracePath"]).exists()
            assert run_usage([res])[0] == {"m": [7, 0, 0, 0]}, run_usage([res])
            assert json.loads((t / "r.json").read_text()) == res
            os.environ["FAIL"] = "1"
            try:
                run(t, t / "r2.json", ns, "none")
                raise AssertionError("a phase without results must raise")
            except (OSError, ValueError):
                pass
            assert not Path((t / "seen").read_text().strip()).exists()
        finally:
            os.environ["PATH"] = path0
            os.environ.pop("FAIL", None)
    # A stored without-skill score is reused only for the same case text, model
    # and judge; a reworded case or another judge must be measured again.
    e1, e2 = (
        {"id": 1, "name": "a", "prompt": "p"},
        {"id": 2, "name": "b", "prompt": "q"},
    )
    stamp = {
        "baselines": {"01-a": {"score": 0.5, "id": baseline_id(e1, "sonnet", "haiku")}}
    }
    have, missing = stored_baselines(stamp, [e1, e2], "sonnet", "haiku")
    assert list(have) == ["01-a"] and missing == ["02-b"], (have, missing)
    assert stored_baselines(stamp, [e1], "sonnet", "sonnet")[1] == ["01-a"]
    assert stored_baselines(stamp, [dict(e1, prompt="x")], "sonnet", "haiku")[1] == [
        "01-a"
    ]

    # A case is doubted when the skill scores low or below the other arm,
    # measured or stored; a strong case is left alone.
    def arm(*scores):
        return [
            {"graders": [{"name": "a0", "passed": s}], "costUsd": 0} for s in scores
        ]

    doubt = {
        "cases": [
            {
                "name": "low",
                "arms": {"with": arm(True, False, False), "without": arm(False)},
            },
            {
                "name": "loses",
                "arms": {"with": arm(True, True, False), "without": arm(True)},
            },
            {
                "name": "fine",
                "arms": {"with": arm(True, True, True), "without": arm(False)},
            },
            {"name": "one-arm", "arms": {"with": arm(True, True, True)}},
        ]
    }
    assert weak_names(doubt) == ["low", "loses"], weak_names(doubt)
    assert weak_names(doubt, floor=0.5, stored={"one-arm": {"score": 1.0}}) == [
        "low",
        "loses",
    ]
    # One run per skill: a second lock on the same directory is refused and
    # names the holder; it is free again once the first is released.
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "some-skill"
        d.mkdir()
        fd, _ = take_lock(d)
        assert fd is not None
        again, holder = take_lock(d)
        assert again is None and holder == str(os.getpid()), (again, holder)
        os.close(fd)
        fd2, _ = take_lock(d)
        assert fd2 is not None
        os.close(fd2)

    # An edit during the run stops it before the next phase.
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "s"
        d.mkdir()
        subprocess.run(["git", "init", "-q", str(d)], check=True)
        (d / "SKILL.md").write_text("---\nname: s\n---\nbody one\n")
        h = content_hash(d)
        guard(d, h, "unchanged")
        (d / "SKILL.md").write_text("---\nname: s\n---\nbody two\n")
        try:
            guard(d, h, "the main run")
            raise AssertionError("guard missed a content change")
        except ContentChanged:
            pass

    # disable-model-invocation: true is dropped from the copy's frontmatter
    # only; the source file and the content hash stay the same.
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "s"
        d.mkdir()
        subprocess.run(["git", "init", "-q", str(d)], check=True)
        src = "---\nname: s\ndisable-model-invocation: true\n---\ndisable-model-invocation: true\n"
        (d / "SKILL.md").write_text(src)
        h = content_hash(d)
        root = build_plugin(d, [], "s", False)
        try:
            shutil.rmtree(root / "skills" / "s" / ".git")
            subprocess.run(
                ["git", "init", "-q", str(root / "skills" / "s")], check=True
            )
            copy = (root / "skills" / "s" / "SKILL.md").read_text()
            assert copy == "---\nname: s\n---\ndisable-model-invocation: true\n", copy
            assert (d / "SKILL.md").read_text() == src
            assert content_hash(root / "skills" / "s") == h
            assert not enable_invocation(root / "skills" / "s" / "SKILL.md")
        finally:
            shutil.rmtree(root)

    # Reasons: one per scored with-skill assertion, from output shaped like the
    # plugin eval JSON (case graders, run graders with votes and the answer).
    shaped = {
        "cases": [
            {
                "name": "00-x",
                "graders": [
                    {"name": "a0", "graderMarkdown": "PASS only if: names RAM"},
                    {"name": "a1", "config": {"criteria": "PASS only if: asks"}},
                ],
                "arms": {
                    "with": [
                        {
                            "error": None,
                            "costUsd": 0.1,
                            "graders": [
                                {
                                    "name": "a0",
                                    "passed": True,
                                    "scored": True,
                                    "judgeVotes": [True, True, True],
                                    "evidence": "answer one",
                                },
                                {
                                    "name": "a1",
                                    "passed": False,
                                    "scored": True,
                                    "judgeVotes": [False, True, False],
                                    "evidence": "answer one",
                                },
                                {"name": "skill", "passed": True, "scored": False},
                            ],
                        }
                    ],
                    "without": [],
                },
            }
        ]
    }
    seen = []

    def fake_ask(model, prompt):
        seen.append((model, prompt))
        return "VERDICT: FAIL\nREASON: no question list in the answer."

    got = collect_reasons(shaped, "sonnet", fake_ask)
    assert [(e["assertion"], e["votes"]) for e in got] == [
        ("a0", [True, True, True]),
        ("a1", [False, True, False]),
    ], got
    assert all(e["verdict"] == "FAIL" and e["reason"] for e in got), got
    assert "names RAM" in seen[0][1] and "PASS only if: asks" in seen[1][1], seen
    assert parse_reason("junk") == ("UNKNOWN", "junk")
    lines = weak_cases(
        shaped, [{"id": 0, "name": "x", "assertions": ["A", "B"]}], 0.9, None, got
    )
    assert any(x.startswith("    run 1: no question list") for x in lines), lines

    print("selfcheck: all assertions passed")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("skill", nargs="?", type=Path)
    ap.add_argument("--against")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--case", help="comma-separated globs over NN-name, e.g. 03-*,06-*")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument(
        "--judge-model",
        help="Default: sonnet with --write-benchmark, else haiku. A haiku-judged "
        "case that comes out weak is run again under sonnet, which decides it.",
    )
    ap.add_argument(
        "--with-only",
        action="store_true",
        help="Run only the with-skill arm and compare with the without-skill "
        "scores stored in evals/last-run.json. Refused when a selected case has "
        "no stored score for this model, judge and case text.",
    )
    ap.add_argument(
        "--weak-floor",
        type=float,
        default=0.7,
        help="A case scoring under this with the skill counts as weak (default 0.7).",
    )
    ap.add_argument("--max-cost-usd", type=float, default=20)
    ap.add_argument("-j", "--jobs", type=int, default=4)
    ap.add_argument("--natural", action="store_true")
    ap.add_argument("--write-benchmark", action="store_true")
    ap.add_argument(
        "--reasons",
        action="store_true",
        help="Ask the judge model for a reason for every scored with-skill "
        "assertion; written to <results dir>/reasons.json, failing ones printed.",
    )
    ap.add_argument("--selfcheck", action="store_true")
    ap.add_argument(
        "--frozen-ok",
        action="store_true",
        help="run even though the skill is frozen (sources.md Frozen: line)",
    )
    ap.add_argument(
        "--stop",
        action="store_true",
        help="Stop the run in progress for this skill, with its eval workers.",
    )
    a = ap.parse_args()
    if a.selfcheck:
        return selfcheck()
    if not a.skill:
        ap.error("skill directory required")
    if a.stop:
        return stop_run(a.skill.resolve())
    if not a.judge_model:
        a.judge_model = "sonnet" if a.write_benchmark else "haiku"
    skill = a.skill.resolve()
    if frozen(skill) and not a.frozen_ok:
        print(
            f"outcome-eval: {skill.name} is frozen since {frozen(skill)}; frozen "
            "skills get no evals (--frozen-ok overrides)",
            file=sys.stderr,
        )
        return 2
    name = skill.name
    evals = json.loads((skill / "evals" / "evals.json").read_text())["evals"]
    if a.case:
        # Selected here, not by plugin eval: its --case glob has no [..] classes
        # and silently runs zero cases when nothing matches.
        pats = [p.strip() for p in a.case.split(",") if p.strip()]
        evals = [
            e
            for e in evals
            if any(fnmatch.fnmatch(f"{e['id']:02d}-{e['name']}", p) for p in pats)
        ]
        if not evals:
            ap.error(f"--case {a.case!r} matches no case in evals.json")
    lock, holder = take_lock(skill)
    if lock is None:
        print(
            f"outcome-eval: another run for {name} is in progress (pid "
            f"{holder or '?'}). Wait for it, or stop it with: "
            f"{Path(__file__).name} --stop {skill}",
            file=sys.stderr,
        )
        return 2
    signal.signal(signal.SIGTERM, stop_child)
    signal.signal(signal.SIGINT, stop_child)
    start_hash = content_hash(skill)
    print(
        f"outcome-eval: pid {os.getpid()}, content {start_hash}; stop with: "
        f"{Path(__file__).name} --stop {skill}",
        flush=True,
    )
    try:
        return measure(a, ap, skill, name, evals, start_hash)
    except ContentChanged as e:
        print(f"outcome-eval: {e}", file=sys.stderr)
        return 3


def measure(a, ap, skill: Path, name: str, evals: list, start_hash: str) -> int:
    stamp_path = skill / "evals" / "last-run.json"
    try:
        stamp = json.loads(stamp_path.read_text())
    except (OSError, ValueError):
        stamp = {}
    stored: dict = {}
    if a.with_only and (a.write_benchmark or a.against):
        ap.error("--with-only measures one arm; drop --write-benchmark and --against")
    if a.with_only:
        stored, missing = stored_baselines(stamp, evals, a.model, a.judge_model)
        if missing:
            ap.error(
                "--with-only: no stored without-skill score for "
                + ", ".join(missing)
                + f" (model {a.model}, judge {a.judge_model}; a case decided by "
                "the sonnet judge is not reused under haiku). Run these cases once "
                "without --with-only."
            )
    work = Path(tempfile.mkdtemp(prefix=f"outcome-eval-{name}-results."))
    guard(skill, start_hash, "the main run")
    main_res = run(
        build_plugin(skill, evals, name, a.natural),
        work / "current.json",
        a,
        "none" if a.with_only else "with-without",
    )
    cost = main_res["costUsd"]
    results = [main_res]
    judges = {case_key(e): a.judge_model for e in evals}
    doubted = (
        weak_names(main_res, a.weak_floor, stored) if a.judge_model == "haiku" else []
    )
    if doubted:
        # The cheap judge fails long answers that meet a check. A weak case is
        # run again, both arms, and the sonnet-judged result replaces it.
        print(f"second opinion (sonnet judge) on: {', '.join(doubted)}")
        guard(skill, start_hash, "the second opinion")
        again = run(
            build_plugin(
                skill, [e for e in evals if case_key(e) in doubted], name, a.natural
            ),
            work / "second-opinion.json",
            argparse.Namespace(**{**vars(a), "judge_model": "sonnet"}),
            "with-without",
        )
        redone = {c["name"]: c for c in again["cases"]}
        main_res["cases"] = [redone.get(c["name"], c) for c in main_res["cases"]]
        judges.update(dict.fromkeys(redone, "sonnet"))
        cost += again["costUsd"]
        results.append(again)
    without = run_scores(main_res, "without")  # every case measured in this run
    measured = set(without)
    for k, b in stored.items():
        without.setdefault(k, [(b["score"], 0.0, False)])
    cols = {
        "stored" if a.with_only else "without": without,
        "current": run_scores(main_res, "with"),
    }
    if a.against:
        other = Path(a.against)
        if not other.is_dir():
            other = Path(tempfile.mkdtemp(prefix=f"outcome-eval-{name}-ref."))
            top = subprocess.run(
                ["git", "-C", str(skill), "rev-parse", "--show-toplevel"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            rel = skill.relative_to(top)
            arc = subprocess.run(
                ["git", "-C", top, "archive", a.against, "--", str(rel)],
                capture_output=True,
                check=True,
            ).stdout
            subprocess.run(
                ["tar", "-x", "-C", str(other), f"--strip-components={len(rel.parts)}"],
                input=arc,
                check=True,
            )
        guard(skill, start_hash, "the --against run")
        ref_res = run(
            build_plugin(other, evals, name, a.natural),
            work / "against.json",
            a,
            "none",
        )
        cols["against"] = run_scores(ref_res, "with")
        results.append(ref_res)
        cost += ref_res["costUsd"]
    text, means = summarize(cols)
    means["without"] = means.pop("stored") if a.with_only else means["without"]
    print(text)
    reasons = None
    if a.reasons:
        reasons = collect_reasons(main_res, a.judge_model)
        (work / "reasons.json").write_text(json.dumps(reasons, indent=2) + "\n")
        print(f"judge reasons for {len(reasons)} assertions: {work}/reasons.json")
    weak = weak_cases(main_res, evals, a.weak_floor, stored, reasons)
    if weak:
        print(f"\nweak cases (answers and grader evidence: {work}/current.json):")
        print("\n".join(weak))
    print(f"API-price estimate ${cost:.2f}; raw results in {work}")
    usage = run_usage(results)
    print(usage_text(*usage))
    resolved = sorted(usage[0])
    baselines = dict(stamp.get("baselines") or {})
    if a.with_only:
        were = sorted({m for b in stored.values() for m in b.get("models", [])})
        if were and were != resolved:
            print(
                f"warning: stored without-skill scores were measured on {were}, this "
                f"run answered on {resolved}. Run once without --with-only before "
                "trusting the comparison."
            )
    for e in evals:
        k = case_key(e)
        sc = [s for s, _, _ in without.get(k, []) if s is not None]
        if k in measured and sc:
            baselines[k] = {
                "score": round(st.mean(sc), 4),
                "id": baseline_id(e, a.model, judges[k]),
                "judge": judges[k],
                "models": resolved,
                "date": date.today().isoformat(),
            }
    if means["current"] is not None and means["without"] is not None:
        # Every measured run leaves a stamp tied to the content it ran against,
        # so a later check can tell whether the skill changed since. The hash is
        # the one measured, re-checked here: an edit after the last phase would
        # otherwise stamp text no run ever saw.
        guard(skill, start_hash, "writing the stamp")
        (skill / "evals" / "last-run.json").write_text(
            json.dumps(
                {
                    "date": date.today().isoformat(),
                    "content_hash": start_hash,
                    "cases": [case_key(e) for e in evals],
                    "runs_per_case": a.runs,
                    "model": a.model,
                    "models_resolved": resolved,
                    "judge_model": a.judge_model,
                    "judges": judges,
                    "with_skill": round(means["current"], 4),
                    "without_skill": round(means["without"], 4),
                    "without_from": "stored" if a.with_only else "this run",
                    "baselines": baselines,
                },
                indent=2,
            )
            + "\n"
        )
        print("wrote evals/last-run.json")
    if (
        a.write_benchmark
        and means["current"] is not None
        and means["without"] is not None
    ):
        (skill / "evals" / "benchmark.plugin-eval.json").write_text(
            json.dumps(
                {
                    "metadata": {
                        "tool": "claude plugin eval via outcome-eval.py",
                        "date": date.today().isoformat(),
                        "model": a.model,
                        # The alias moves with each release; the ids the
                        # answering runs reported are what the numbers rest on.
                        "models_resolved": sorted(usage[0]),
                        "judge_model": a.judge_model,
                        "runs_per_case": a.runs,
                        "cases": len(evals),
                        "forced_invocation": not a.natural,
                    },
                    "run_summary": {
                        "with_skill": {
                            "pass_rate": {"mean": round(means["current"], 4)}
                        },
                        "without_skill": {
                            "pass_rate": {"mean": round(means["without"], 4)}
                        },
                    },
                },
                indent=2,
            )
            + "\n"
        )
        print("wrote evals/benchmark.plugin-eval.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
