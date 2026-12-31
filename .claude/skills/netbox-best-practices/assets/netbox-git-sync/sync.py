#!/usr/bin/env python3
"""NetBox and git, changes both ways. One run: fetch, compare, web edits to git, git's edits to NetBox, check.

sync.py             the job on main
sync.py --dry-run   the job in a merge request: says what would change, writes nothing

Ends with 0 when all is done, 3 when something waits for a person, 1 with one sentence when it stopped.
"""

import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import traceback
from dataclasses import dataclass, field

import requests
import yaml

import compare
from netbox import JOB_USER, KINDS, Moved, NetBox, Refused, Stop, Tables
from yamlfile import KEY, YamlFile

BASE = "netbox-base"
NO_TOKEN = ". GitLab does not take the job's token PUSH_TOKEN: has it run out? The README says how to renew it"
MAIL = "netbox-git@localhost"
WHO = ["-c", "user.name=netbox-git", "-c", f"user.email={MAIL}"]
# The token reaches git through its environment, never on the command line or in a URL.
LOGIN = [
    "-c",
    "credential.helper=",
    "-c",
    'credential.helper=!f() { echo username=netbox-git; echo "password=$PUSH_TOKEN"; }; f',
]


def git(*args, give=None, may_fail=False):
    r = subprocess.run(["git", *args], input=give, capture_output=True, text=True)
    if r.returncode and not may_fail:
        name = next(
            a
            for a in args
            if a in ("push", "fetch", "commit")
            or not a.startswith("-")
            and "=" not in a
        )
        lines = [line for line in r.stderr.splitlines() if not line.startswith("hint:")]
        raise Stop(f"git {name} failed: {' '.join(' '.join(lines).split())[-400:]}")
    return None if r.returncode else r.stdout.strip()


def gitlab(method, path, gone_ok=False, **kw):
    headers = {"PRIVATE-TOKEN": os.environ["PUSH_TOKEN"]}
    url = f"{os.environ['CI_API_V4_URL']}/projects/{os.environ['CI_PROJECT_ID']}/{path}"
    try:
        r = requests.request(method, url, headers=headers, timeout=30, **kw)
    except requests.RequestException as e:
        raise Stop(f"GitLab does not answer ({type(e).__name__})")
    if not r.ok and not (gone_ok and r.status_code == 404):
        raise Stop(
            f"GitLab answered HTTP {r.status_code} to {method} {path}: {r.text[:200]}"
            + (NO_TOKEN if r.status_code == 401 else "")
        )
    return r.json() if r.content else None


def show(value):
    return "(empty)" if value is None or value is False else repr(value)


@dataclass
class Item:
    """One object that differs."""

    kind: object
    number: str
    mine: dict
    theirs: dict
    decision: compare.Decision
    git_wins: object  # gives the decision when a person chose git's value
    log: list = field(
        default_factory=list
    )  # what people did to it in NetBox since the last run

    @property
    def title(self):
        return self.kind.title(self.mine or self.theirs)

    def to_netbox(self):
        """Readable lines; none if NetBox is not to be changed."""
        d = self.decision
        if d.action in ("create in NetBox", "delete in NetBox"):
            return [f"{self.title}: {d.action.upper()}"]
        return [
            f"{self.title}: {f} {show(self.theirs[f])} -> {show(v)}"
            for f, v in d.to_netbox.items()
        ]


class Run:
    def __init__(self, netbox, dry):
        self.netbox, self.dry, self.waiting = netbox, dry, []
        # A handful: ordinary work is one or two objects. Keep it below the number of objects of the smallest kind.
        try:
            self.limit = int(os.environ.get("MAX_OBJECTS") or 5)
        except ValueError:
            raise Stop("max_objects must be a whole number")

    # What stands where

    def fetch(self):
        git("fetch", "-q", "--prune", "origin", "+refs/heads/*:refs/remotes/origin/*")
        self.main = git("rev-parse", "origin/main")
        if self.dry:
            if (
                git(*WHO, "merge", "-q", "--no-edit", "origin/main", may_fail=True)
                is None
            ):
                raise Stop(
                    "this branch and main change the same lines: merge main into the branch first"
                )
        else:
            git("switch", "-q", "--force", "-C", "main", "origin/main")
        self.saved = {"change": 0, "main": "", "objects": {}}
        if git(
            "rev-parse", "-q", "--verify", f"origin/{BASE}", may_fail=True
        ):  # not there before the first run
            self.saved = json.loads(git("show", f"origin/{BASE}:base.json"))
        self.bases = self.saved["objects"]
        self.newest = self.netbox.newest_change()

    def nothing_new(self):
        return self.saved["main"] == self.main and self.saved["change"] == self.newest

    def base(self, kind):
        return self.bases.get(kind.name, {})

    def read(self):
        self.files, self.git, self.there = {}, {}, {}
        self.kinds = [k for k in KINDS if pathlib.Path(k.file).exists()]
        for kind in KINDS:
            if kind not in self.kinds:
                if self.base(kind):
                    raise Stop(f"{kind.file} is gone from git")
                continue
            self.there[kind.name] = self.netbox.read(kind)
        # After the objects: an edit in between is then in the log, and never taken for the job's own.
        self.changes = self.netbox.changes(self.saved["change"])
        for kind in self.kinds:
            self.files[kind.name] = YamlFile(kind, pathlib.Path(kind.file).read_text())
            # What the job made itself, unless it also took it away again.
            made = {
                c["note"]: number
                for (name, number), log in self.changes.items()
                for c in log
                if name == kind.name
                and c["own"]
                and c["action"]["value"] == "create"
                and not (log[-1]["own"] and log[-1]["action"]["value"] == "delete")
            }
            self.git[kind.name] = self.files[kind.name].by_number(
                self.there[kind.name], self.base(kind), made
            )

    # Who decides

    def compare(self):
        self.items, vanished = [], []
        self.bases = {kind.name: dict(self.base(kind)) for kind in self.kinds}
        for kind in self.kinds:
            base, mine, theirs = (
                self.base(kind),
                self.git[kind.name],
                self.there[kind.name],
            )
            references = [n for n, f in kind.fields.items() if f.table]
            for number in sorted(mine.keys() | theirs.keys()):
                log = self.changes.get((kind.name, number), [])
                now, touched = compare.after_own_writes(
                    base.get(number),
                    theirs.get(number),
                    [(c["own"], c["fields"]) for c in log],
                    references,
                )
                if number in base and number not in theirs:
                    deleted = self.netbox.deletion(kind, number)
                    if not deleted:
                        vanished.append(f"{kind.title(mine[number])} (id {number})")
                    elif (
                        deleted["user_name"] == JOB_USER
                    ):  # by git's wish, and now git has it again
                        now = None
                base.pop(number, None)
                if now is not None:
                    base[number] = now
                sides = now, mine.get(number), theirs.get(number)
                gone = number in base and number not in mine and number in theirs
                facts = (
                    *sides,
                    touched,
                    gone and (self.dry or self.deletion_approved(kind, number)),
                )
                decision = compare.decide(*facts)
                if decision:
                    self.items.append(
                        Item(
                            kind,
                            number,
                            *sides[1:],
                            decision,
                            lambda facts=facts: compare.decide(*facts, git_wins=True),
                            [c for c in log if not c["own"]],
                        )
                    )
        if vanished:
            more = f" and {len(vanished) - 5} more" if len(vanished) > 5 else ""
            raise Stop(
                f"NetBox no longer shows {', '.join(vanished[:5])}{more}, but its change log has no deletion: "
                f"nothing is written. May {JOB_USER} still see it? If it is really gone, take the entry out of git"
            )

    def too_many(self):
        count = sum(bool(i.decision.ask or i.to_netbox()) for i in self.items)
        return count > self.limit and (
            f"git would change or delete {count} objects in NetBox, more than {self.limit}: none is written. "
            f"Meant it? Run the pipeline by hand on main with max_objects={count}"
        )

    def questions(self):
        """Ask what is not asked, use the answers that have come, close questions that no longer apply."""
        asked = [self.answer(i) for i in self.items if i.decision.ask]
        for request in gitlab(
            "GET",
            "merge_requests",
            params={"scope": "created_by_me", "state": "opened", "per_page": 100},
        ):
            if request["source_branch"] not in asked:
                gitlab(
                    "PUT",
                    f"merge_requests/{request['iid']}",
                    json={"state_event": "close"},
                )
                self.delete_branch(request["source_branch"])

    def delete_branch(self, branch):
        """Only while the job's own commit is the last one on it."""
        if git("log", "-1", "--format=%ae", f"origin/{branch}", may_fail=True) == MAIL:
            gitlab(
                "DELETE",
                f"repository/branches/{branch.replace('/', '%2F')}",
                gone_ok=True,
            )

    def deletion_approved(self, kind, number):
        """Did the entry go away through a merged merge request whose dry run passed? Unsure is no."""
        # Back through the last changes to the file, to the one that took the id away.
        for sha in git(
            "log", "-100", "--first-parent", "--format=%H", "--", kind.file
        ).split():
            before, after = self.ids(f"{sha}^", kind), self.ids(sha, kind)
            if before is None or after is None:
                return False
            if number in before - after:
                break
        else:
            return False
        for found in gitlab("GET", f"repository/commits/{sha}/merge_requests"):
            if found["state"] == "merged" and found["target_branch"] == "main":
                request = gitlab("GET", f"merge_requests/{found['iid']}")
                if (request.get("head_pipeline") or {}).get("status") == "success":
                    return True
        return False

    def ids(self, commit, kind):
        """The ids in the file as it was then, or None if it cannot be read."""
        try:
            return {
                e.get("id")
                for e in yaml.load(  # nosec B506: BaseLoader only makes strings, lists and dicts
                    git("show", f"{commit}:{kind.file}"), Loader=yaml.BaseLoader
                )
                or []
            }
        except (Stop, yaml.YAMLError, AttributeError, TypeError):
            return None

    def answer(self, item):
        """One merge request for these two values and no others, so an old answer never settles a new question."""
        kind, number, decision = item.kind, item.number, item.decision
        stamp = [
            decision.ask,
            item.mine,
            item.theirs,
            self.netbox.updated.get((kind.name, number)),
        ]
        mark = hashlib.sha256(json.dumps(stamp, sort_keys=True).encode()).hexdigest()[
            :8
        ]
        branch = f"choose/{kind.name}-{number}-{mark}"
        found = gitlab(
            "GET",
            "merge_requests",
            params={"scope": "created_by_me", "source_branch": branch, "state": "all"},
        )
        last = found[0] if found else None
        by_job = (
            last and (last.get("closed_by") or {}).get("id") == last["author"]["id"]
        )
        if (
            last
            and last["state"] == "closed"
            and not by_job
            and decision.ask == "two values"
        ):
            item.decision = item.git_wins()
            self.delete_branch(branch)
            return branch
        if not last or last["state"] == "merged" or by_job:
            last = self.ask(item, branch)
        self.waiting.append(f"{item.title}: {decision.ask}, see {last['web_url']}")
        return branch

    def ask(self, item, branch):
        kind, mine, theirs = item.kind, item.mine, item.theirs
        if item.decision.ask == "gone from git":
            title, text = (
                f"{item.title} is gone from git: put it back?",
                (
                    "The entry was taken out of git by a plain push. **Nothing is deleted in NetBox.**\n\n"
                    "- **Merge** = the entry comes back in git.\n"
                    "- To delete it for real: merge this, then take the entry out in a merge request of your own.\n"
                    "- **Close** = nothing happens; git and NetBox stay different."
                ),
            )
        else:
            there, here = (
                "deleted" if side is None else "still there" for side in (theirs, mine)
            )
            rows = [
                (f, show(theirs[f]), show(mine[f])) for f in item.decision.fields
            ] or [("all of it", there, here)]
            title, text = (
                f"{item.title}: choose a value",
                "\n".join(
                    [
                        "Changed on both sides. Nothing is written on either side until you choose.",
                        "",
                        *(
                            f"- **Merge** = keep NetBox's {f}: {there}\n- **Close** = keep git's {f}: {here}"
                            for f, there, here in rows
                        ),
                        "",
                        "A merge is seen at once. A close is seen at the next run, within 30 minutes; "
                        "sooner with Build > Pipelines > New pipeline.",
                    ]
                ),
            )
        file = YamlFile(kind, git("show", f"{self.main}:{kind.file}") + "\n")
        if theirs:
            # Only what the question names: the rest of git's entry lives on.
            chosen = (
                mine | {f: theirs[f] for f in item.decision.fields} if mine else theirs
            )
            file.put(item.number if mine else None, item.number, chosen)
        else:
            file.remove(item.number)
        self.delete_branch(branch)  # left by a run that died here
        # Over the API: right after a git push GitLab may still say that the branch does not exist.
        gitlab(
            "POST",
            "repository/commits",
            json={
                "branch": branch,
                "start_sha": self.main,
                "commit_message": title,
                "author_email": MAIL,
                "actions": [
                    {"action": "update", "file_path": kind.file, "content": file.text()}
                ],
            },
        )
        return gitlab(
            "POST",
            "merge_requests",
            json={
                "source_branch": branch,
                "target_branch": "main",
                "title": title,
                "description": text,
                "remove_source_branch": True,
                "assignee_id": int(os.environ["GITLAB_USER_ID"]),
            },
        )  # who started the run

    # What is written

    def web_edits_to_git(self):
        edits = [
            i
            for i in self.items
            if i.decision.to_git or i.decision.action == "delete in git"
        ]
        gone = sum(i.decision.action == "delete in git" for i in edits)
        if gone > self.limit:
            raise Stop(
                f"{gone} objects are deleted in NetBox, more than {self.limit}: git keeps them and nothing is "
                f"written. Meant it? Run the pipeline by hand on main with max_objects={gone}"
            )
        for i in edits:
            file, mine, new = (
                self.files[i.kind.name],
                self.git[i.kind.name],
                (i.mine or {}) | i.decision.to_git,
            )
            if i.decision.action == "delete in git":
                file.remove(i.number)
                del mine[i.number]
            else:
                file.put(i.number if i.mine else None, i.number, new)
                mine[i.number] = new
            by = (
                f" by {i.log[-1]['user_name']} {i.log[-1]['time'][:16].replace('T', ' ')}"
                if i.log
                else ""
            )
            what = {
                "change": ", ".join(i.decision.to_git) + " changed",
                "create in git": "created",
                "delete in git": "deleted",
            }[i.decision.action]
            if self.base(i.kind):  # a kind that is new here comes in one commit, below
                self.commit(
                    f"{i.title}: {what} in NetBox{by}",
                    [
                        f"{f}: {show(i.mine[f])} -> {show(v)}"
                        for f, v in i.decision.to_git.items()
                        if i.mine
                    ],
                )
        self.commit("Filled in from NetBox")
        if "cables" in self.files:
            self.copy_devices()
        self.push()

    def copy_devices(self):
        blocks = [
            yaml.safe_dump([d], sort_keys=False, allow_unicode=True, width=10**6)
            for d in self.netbox.devices()
        ]
        path = pathlib.Path("devices.yml")
        path.write_text(
            "# A copy of NetBox, for the names of ports. An edit here changes nothing and is overwritten.\n"
            + "\n".join(blocks)
        )
        git("add", str(path))
        if git("status", "--porcelain", "--", str(path)):
            git(
                *WHO,
                "commit",
                "-q",
                "-m",
                "devices.yml copied from NetBox",
                "--",
                str(path),
            )
            print("git: devices.yml copied from NetBox")

    def commit(self, title, lines=()):
        for kind in self.kinds:
            pathlib.Path(kind.file).write_text(self.files[kind.name].text())
        names = [k.file for k in self.kinds]
        if git("status", "--porcelain", "--", *names):
            git(
                *WHO,
                "commit",
                "-q",
                "-m",
                title,
                *(["-m", "\n".join(lines)] if lines else []),
                "--",
                *names,
            )
            print(f"git: {title}")

    def git_edits_to_netbox(self):
        def order(i):
            """A prefix points at a VLAN: VLANs are written first and deleted last."""
            if i.decision.action == "delete in NetBox":
                return len(KINDS) if i.kind.name == "vlans" else -1
            return KINDS.index(i.kind)

        edits, refused = sorted((i for i in self.items if i.to_netbox()), key=order), []
        tables = Tables(
            self.netbox, coming=[v["vid"] for v in self.git.get("vlans", {}).values()]
        )
        for i in edits:
            try:
                self.netbox.payload(i.kind, i.decision.to_netbox, tables)
            except Refused as e:
                refused.append(f"{i.title}: {e}")
        if refused:
            raise Stop("; ".join(refused) + ". Nothing is written to NetBox")
        tables.coming = ()
        for i in edits:
            if self.dry:
                print(
                    *(f"NetBox would change: {line}" for line in i.to_netbox()),
                    sep="\n",
                )
                continue
            lines = i.to_netbox()
            # The next run reads this in NetBox's change log, to know what the job wrote if this run dies.
            note = (
                i.kind.key(i.mine)[:KEY]
                if i.decision.action == "create in NetBox"
                else ", ".join(i.decision.to_netbox)
            )
            try:
                body = self.netbox.payload(i.kind, i.decision.to_netbox, tables)
                body["changelog_message"] = f"git {self.main[:8]}: {note}"
                number = self.netbox.write(
                    i.kind, i.number, i.decision.action, body, i.title, i.theirs
                )
            except Refused as e:
                refused.append(f"{i.title}: {e}")
                continue
            print(*(f"NetBox: {line}" for line in lines), sep="\n")
            if i.kind.name == "vlans":
                tables.tables.pop("vlan", None)
            if number != i.number:
                old = None if i.number.startswith("new ") else i.number
                self.files[i.kind.name].put(old, number, i.mine)
                i.number = number
        if edits and not self.dry:
            self.commit("New in NetBox: id filled in")
            self.check(edits, refused)

    def check(self, written, refused):
        """Read NetBox again: a write that did not land is never passed over in silence."""
        newest = self.netbox.newest_change()
        # Has a person changed something meanwhile, the next run must still see who it was.
        if all(
            c["own"] for log in self.netbox.changes(self.newest).values() for c in log
        ):
            self.newest = newest
        for kind in self.kinds:
            self.there[kind.name] = self.netbox.read(kind)
            self.git[kind.name] = self.files[kind.name].by_number(
                self.there[kind.name], self.base(kind), {}
            )
        self.push()
        for i in written:
            now = self.there[i.kind.name].get(i.number)
            wrong = (
                now
                if i.decision.action == "delete in NetBox"
                else not now
                or [f for f, v in i.decision.to_netbox.items() if now[f] != v]
            )
            if wrong and not any(r.startswith(f"{i.title}:") for r in refused):
                refused.append(f"{i.title}: NetBox said yes but shows something else")
        if refused:
            raise Stop("; ".join(refused))

    # Where both are remembered

    def push_url(self):
        # With a user name in it, or the runner's own job token, which may not push, is used instead.
        return os.environ["CI_PROJECT_URL"].replace("://", "://netbox-git@", 1) + ".git"

    def push(self):
        """main and the base together, or neither."""
        head = git("rev-parse", "HEAD")
        asked = {
            k.name: {
                i.number: i.decision.fields
                for i in self.items
                if i.kind is k and i.decision.ask == "two values"
            }
            for k in self.kinds
        }
        objects = {
            k.name: compare.new_base(
                self.base(k), self.git[k.name], self.there[k.name], asked[k.name]
            )
            for k in self.kinds
        }
        equal = all(self.git[k.name] == self.there[k.name] for k in self.kinds)
        saved = {
            "change": self.newest,
            "main": head if equal else "",
            "objects": objects,
        }
        if saved == self.saved and head == self.main:
            return
        blob = git(
            "hash-object",
            "-w",
            "--stdin",
            give=json.dumps(saved, indent=1, sort_keys=True) + "\n",
        )
        tree = git("mktree", give=f"100644 blob {blob}\tbase.json\n")
        parent = git("rev-parse", "-q", "--verify", f"origin/{BASE}", may_fail=True)
        new = git(
            *WHO,
            "commit-tree",
            tree,
            *(["-p", parent] if parent else []),
            "-m",
            f"main {head[:8]}",
        )
        try:
            git(
                *LOGIN,
                "push",
                "-q",
                "--atomic",
                "-o",
                "ci.skip",
                self.push_url(),
                "HEAD:refs/heads/main",
                f"{new}:refs/heads/{BASE}",
            )
        except Stop as e:
            git("fetch", "-q", "origin", "+refs/heads/*:refs/remotes/origin/*")
            if (
                git("rev-parse", "origin/main"),
                git("rev-parse", "-q", "--verify", f"origin/{BASE}", may_fail=True),
            ) != (self.main, parent):
                raise Moved("somebody pushed to main while the job ran")
            refused = re.search(
                "Access denied|Authentication failed|error: 40[13]", str(e)
            )
            raise Stop(f"{e}{NO_TOKEN if refused else ''}")
        git("update-ref", f"refs/remotes/origin/{BASE}", new)
        self.saved, self.bases, self.main = saved, objects, head

    def go(self):
        self.fetch()
        if not self.dry and self.nothing_new():
            print("Nothing new in NetBox or in git")
            return
        self.read()
        self.compare()
        if not self.dry:
            self.web_edits_to_git()
            if self.too_many():
                raise Stop(self.too_many())
            self.questions()
            self.git_edits_to_netbox()
            if not self.items:
                print("NetBox and git are equal")
            return
        self.waiting = [
            f"{i.title} is changed in NetBox too: after the merge you are asked which value to keep"
            for i in self.items
            if i.decision.ask
        ]
        if self.too_many():
            self.waiting.append(self.too_many())
        self.git_edits_to_netbox()
        if not any(i.decision.ask or i.to_netbox() for i in self.items):
            print("Nothing would change in NetBox")


def main():
    dry = sys.argv[1:] == ["--dry-run"]
    if sys.argv[1:] and not dry:
        sys.exit(__doc__)
    try:
        token = pathlib.Path(os.environ["NETBOX_TOKEN_FILE"]).read_text().strip()
        for _ in 1, 2:
            run = Run(NetBox(os.environ["NETBOX_URL"], token), dry)
            try:
                run.go()
                break
            except Moved as e:
                print(f"{e}: starting over from the fetch")
        else:
            raise Stop(
                "NetBox or main changed twice while the job ran: the next run goes on from there"
            )
    except Stop as e:
        sys.exit(f"STOP: {e}")
    except Exception as e:  # its own text is left out: it could hold a token
        at = traceback.extract_tb(e.__traceback__)[-1]
        sys.exit(
            f"STOP: a fault in the job itself ({type(e).__name__}, {pathlib.Path(at.filename).name} "
            f"line {at.lineno}). The next run goes on from what really stands in NetBox and git"
        )
    if run.waiting:
        print("WAITS FOR YOU:", *run.waiting, sep="\n  ")
        sys.exit(3)


if __name__ == "__main__":
    main()
