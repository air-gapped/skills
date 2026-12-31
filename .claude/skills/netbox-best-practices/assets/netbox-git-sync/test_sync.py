"""Whole runs without network: a real git repository on disk, and NetBox and GitLab in memory."""

import copy
import json
import subprocess

import pytest

import sync
from netbox import JOB_USER, KINDS, NetBox, Stop, setting

ROWS = {
    "ipam/vlans/": "ipam.vlan",
    "ipam/prefixes/": "ipam.prefix",
    "dcim/cables/": "dcim.cable",
}


class Answer:
    def __init__(self, status, body=None):
        self.status_code, self.body, self.ok = status, body, status < 400
        self.content, self.text = body is not None, json.dumps(body)
        self.headers = {"ETag": (body or {}).get("last_updated")}

    def json(self):
        return copy.deepcopy(self.body)


class FakeNetBox(NetBox):
    """Answers like NetBox's API. log and rows live on between runs."""

    def __init__(self, rows, log):
        super().__init__("http://netbox.invalid", "none")
        self.rows, self.log, self.user, self.before = (
            rows,
            log,
            JOB_USER,
            lambda method, path: None,
        )

    def note(self, path, number, action, old, new, message=""):
        self.log.append(
            copy.deepcopy(
                {
                    "id": len(self.log) + 1,
                    "user_name": self.user,
                    "action": {"value": action},
                    "message": message,
                    "changed_object_type": ROWS[path],
                    "changed_object_id": number,
                    "time": "2026-01-01T00:00:00",
                    "prechange_data": old,
                    "postchange_data": new,
                }
            )
        )

    def call(self, method, path, params=None, json=None, headers=None):
        early = self.before(method, path)
        if early:
            return early
        base, _, number = path.rstrip("/").rpartition("/")
        if path == "core/object-changes/":
            found = [
                c
                for c in self.log
                if c["id"] > params.get("id__gt", 0)
                and c["changed_object_type"]
                == params.get("changed_object_type", c["changed_object_type"])
                and str(c["changed_object_id"])
                == str(params.get("changed_object_id", c["changed_object_id"]))
                and c["action"]["value"] == params.get("action", c["action"]["value"])
            ]
            found = found[::-1] if params["ordering"] == "-id" else found
            return Answer(
                200,
                {
                    "results": found[: params.get("limit", 500)],
                    "count": len(found),
                    "next": None,
                },
            )
        if number.isdigit():
            path, number = base + "/", int(number)
            if number not in self.rows[path]:
                return Answer(404, {})
            if method == "GET":
                return Answer(200, self.seen(self.rows[path][number]))
            return self.edit(path, number, None if method == "DELETE" else json)
        if method == "POST":
            return self.edit(
                path, 1 + max([c["changed_object_id"] for c in self.log] + [100]), json
            )
        found = [self.seen(o) for _, o in sorted(self.rows.get(path, {}).items())]
        return Answer(200, {"results": found, "count": len(found), "next": None})

    def seen(self, row):
        row = copy.deepcopy(row)
        if row.get("vlan"):
            row["vlan"] = {"vid": self.rows["ipam/vlans/"][row["vlan"]]["vid"]}
        return row

    def edit(self, path, number, body, user=None):
        """What a person or the job does. body None is a deletion."""
        keep, self.user = self.user, user or self.user
        old, body = self.rows[path].get(number), body and dict(body)
        message = (body or {}).pop("changelog_message", "")
        if body is None:
            del self.rows[path][number]
            self.note(path, number, "delete", old, None)
        else:
            if "status" in body:
                body["status"] = {"value": body["status"]}
            new = (
                old
                or {
                    "id": number,
                    "group": None,
                    "role": None,
                    "description": "",
                    "scope": None,
                    "vlan": None,
                    "is_pool": False,
                    "mark_utilized": False,
                }
            ) | body
            if path == "dcim/cables/" and new["length"] is None:
                new["length_unit"] = None
            self.note(path, number, "update" if old else "create", old, new, message)
            self.rows[path][number] = new | {"last_updated": f"at {len(self.log)}"}
        self.user = keep
        return Answer(204) if body is None else Answer(200, self.rows[path][number])


class Lab:
    def __init__(self, path, monkeypatch):
        self.path, self.log, self.rows, self.requests, self.posted = (
            path,
            [],
            {p: {} for p in ROWS},
            [],
            [],
        )
        self.before, self.pushed_by = (lambda method, path: None), {}
        self.git("init", "-q", "--bare", "-b", "main", "origin.git", at=path)
        self.git(
            "config", "receive.advertisePushOptions", "true", at=path / "origin.git"
        )
        self.git("clone", "-q", "origin.git", "job", at=path)
        self.git("clone", "-q", "origin.git", "person", at=path)
        monkeypatch.chdir(path / "job")
        monkeypatch.setattr(sync, "LOGIN", [])
        monkeypatch.setattr(sync.Run, "push_url", lambda run: str(path / "origin.git"))
        monkeypatch.setattr(sync.Run, "copy_devices", lambda run: None)
        monkeypatch.setattr(sync, "gitlab", self.gitlab)
        monkeypatch.setattr(sync, "NetBox", lambda url, token: self.netbox())
        monkeypatch.setenv("GITLAB_USER_ID", "1")
        monkeypatch.setenv("NETBOX_URL", "http://netbox.invalid")
        monkeypatch.setenv("NETBOX_TOKEN_FILE", "/dev/null")
        monkeypatch.delenv("MAX_OBJECTS", raising=False)
        monkeypatch.setattr("sys.argv", ["sync.py"])

    def git(self, *args, at=None):
        r = subprocess.run(
            ["git", "-c", "user.name=p", "-c", "user.email=p@localhost", *args],
            cwd=at or self.path / "person",
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def netbox(self):
        fake = FakeNetBox(self.rows, self.log)
        fake.before = lambda method, path: self.before(method, path)
        return fake

    def page(self, number, body, path="ipam/vlans/"):
        """An edit by a person on NetBox's page."""
        self.netbox().edit(path, number, body, user="anna")

    def push(self, message="edit", **files):
        """A plain push by a person: {name: text}, or a function from the old text to the new."""
        if self.git("ls-remote", "origin", "main"):
            self.git("fetch", "-q")
            self.git("switch", "-q", "-C", "main", "origin/main")
        for name, new in files.items():
            file = self.path / "person" / f"{name}.yml"
            file.write_text(new if isinstance(new, str) else new(file.read_text()))
            self.git("add", file.name)
        self.git("commit", "-q", "-m", message)
        self.git("push", "-q", "origin", "HEAD:main")
        return self.git("rev-parse", "HEAD")

    def main(self, name="vlans"):
        return self.git("show", f"main:{name}.yml", at=self.path / "origin.git") + "\n"

    def gitlab(self, method, path, gone_ok=False, params=None, json=None):
        if method == "GET" and path == "merge_requests":
            return [
                r
                for r in self.requests
                if params.get("source_branch", r["source_branch"]) == r["source_branch"]
                and params["state"] in ("all", r["state"])
                and (
                    params.get("scope") != "created_by_me"
                    or r.get("author") == {"id": 9}
                )
            ]
        if method == "GET" and path.startswith("repository/commits/"):
            return [r for r in self.requests if r.get("sha") == path.split("/")[2]]
        if method == "GET":
            return next(r for r in self.requests if str(r["iid"]) == path.split("/")[1])
        self.posted.append((method, path, json))
        if (method, path) == ("POST", "merge_requests"):
            self.requests.append(
                json
                | {
                    "iid": len(self.requests) + 1,
                    "state": "opened",
                    "web_url": "url",
                    "author": {"id": 9},
                }
            )
            return self.requests[-1]

    def merged(self, sha):
        self.requests.append(
            {
                "iid": len(self.requests) + 1,
                "state": "merged",
                "target_branch": "main",
                "sha": sha,
                "source_branch": "mine",
                "head_pipeline": {"status": "success"},
            }
        )

    def run(self):
        """0 done, 3 waits, or the STOP sentence."""
        try:
            sync.main()
        except SystemExit as e:
            return e.code
        return 0

    def names(self):
        return {n: o["name"] for n, o in self.rows["ipam/vlans/"].items()}


def vlan(vid, name, **more):
    return {"vid": vid, "name": name, "status": "active", **more}


@pytest.fixture
def lab(tmp_path, monkeypatch):
    """VLANs 7, 8 and 9 (numbers 10, 20, 90), the same on both sides."""
    lab = Lab(tmp_path, monkeypatch)
    for number, vid, name in ((7, 10, "lab"), (8, 20, "guest"), (9, 90, "printers")):
        lab.page(number, vlan(vid, name))
    lab.push(vlans="# vlans\n", prefixes="# prefixes\n", cables="# cables\n")
    assert lab.run() == 0
    assert "name: lab" in lab.main()
    return lab


def swap(old, new):
    def change(text):
        assert old in text
        return text.replace(old, new)

    return change


def without(vid):
    return lambda text: "- ".join(
        e for e in text.split("- ") if f"vid: {vid}\n" not in e
    )


def dies_at(lab, stop_method, stop_path):
    def before(method, path):
        if (method, path) == (stop_method, stop_path):
            raise RuntimeError("the job died here")

    lab.before = before


def test_text_after_a_hash_is_never_dropped(lab):
    lab.push(vlans=swap("name: lab", "name: lab port #5"))
    assert "quotes" in str(lab.run())
    assert lab.names()[7] == "lab"
    lab.push(vlans=swap("name: lab port #5", "name: 'lab port #5'"))
    assert lab.run() == 0
    assert lab.names()[7] == "lab port #5"


def test_merge_settles_only_the_fields_the_question_names(lab):
    lab.push(vlans=swap("name: lab\n", "name: git\n  description: keep me\n"))
    lab.page(7, {"name": "web"})
    assert lab.run() == 3
    offered = next(j for m, p, j in lab.posted if p == "repository/commits")["actions"][
        0
    ]["content"]
    assert "name: web" in offered and "description: keep me" in offered
    lab.push(vlans=offered)
    assert lab.run() == 0
    assert lab.rows["ipam/vlans/"][7]["description"] == "keep me"


def undo_after_a_lost_push(lab, monkeypatch):
    """The job writes git's name to NetBox and dies before it can say so in git."""
    lab.push(vlans=swap("name: lab", "name: git"))
    with monkeypatch.context() as m:
        m.setattr(sync.Run, "check", lambda *a: (_ for _ in ()).throw(Stop("died")))
        assert "died" in str(lab.run())
    assert lab.names()[7] == "git"


def test_revert_of_what_the_job_wrote_before_it_died_wins(lab, monkeypatch):
    undo_after_a_lost_push(lab, monkeypatch)
    lab.push(vlans=swap("name: git", "name: lab"))
    assert lab.run() == 0
    assert (lab.names()[7], "name: lab" in lab.main()) == ("lab", True)


def test_a_person_wrote_over_the_dead_jobs_value_so_it_asks(lab, monkeypatch):
    undo_after_a_lost_push(lab, monkeypatch)
    lab.page(7, {"name": "web"})
    lab.push(vlans=swap("name: git", "name: lab"))
    assert lab.run() == 3
    assert (lab.names()[7], "name: lab" in lab.main()) == ("web", True)


def test_edit_on_the_page_while_the_job_reads_is_not_taken_for_its_own(
    lab, monkeypatch
):
    undo_after_a_lost_push(lab, monkeypatch)
    lab.push(vlans=swap("name: git", "name: other"))

    def before(method, path):
        if path == "ipam/vlans/":
            lab.before = lambda *a: None
            lab.page(7, {"name": "web"})

    lab.before = before
    assert lab.run() == 3
    assert (lab.names()[7], "name: other" in lab.main()) == ("web", True)


def test_revert_pushed_while_the_job_writes_starts_over_and_wins(lab):
    lab.push(vlans=swap("name: lab", "name: git"))

    def before(method, path):
        if method == "PATCH":
            lab.before = lambda *a: None
            lab.push(vlans=swap("name: git", "name: lab"))

    lab.before = before
    assert lab.run() == 0
    assert (lab.names()[7], "name: lab" in lab.main()) == ("lab", True)


def test_created_then_died_then_taken_out_of_git_asks(lab, monkeypatch):
    lab.push(vlans=lambda t: t + "\n- vid: 30\n  name: new\n  status: active\n")
    with monkeypatch.context() as m:
        m.setattr(sync.Run, "check", lambda *a: (_ for _ in ()).throw(Stop("died")))
        lab.run()
    assert "new" in lab.names().values()
    lab.push(vlans=without(30))
    assert lab.run() == 3
    assert "name: new" not in lab.main() and "new" in lab.names().values()


def test_deleted_by_the_job_then_reverted_comes_back(lab, monkeypatch):
    lab.merged(lab.push(vlans=without(10)))
    with monkeypatch.context() as m:
        m.setattr(sync.Run, "check", lambda *a: (_ for _ in ()).throw(Stop("died")))
        lab.run()
    assert 7 not in lab.names()
    lab.push(
        vlans=lambda t: t + "\n- id: 7\n  vid: 10\n  name: lab\n  status: active\n"
    )
    assert lab.run() == 0
    assert "lab" in lab.names().values() and "name: lab" in lab.main()


def test_recreated_after_close_is_made_only_once(lab, monkeypatch):
    lab.page(7, None)
    lab.push(vlans=swap("name: lab", "name: git"))
    assert lab.run() == 3
    lab.requests[-1] |= {"state": "closed", "closed_by": {"id": 1}}
    with monkeypatch.context() as m:
        m.setattr(sync.Run, "check", lambda *a: (_ for _ in ()).throw(Stop("died")))
        lab.run()
    assert list(lab.names().values()).count("git") == 1
    assert lab.run() == 0
    assert list(lab.names().values()).count("git") == 1
    assert lab.main().count("name: git") == 1


def test_only_the_merge_request_that_took_the_id_away_approves(lab):
    lab.merged(lab.push(vlans=swap("- id: 7\n  vid: 10\n", "- vid: 10\n  id: 7\n")))
    assert lab.run() == 0
    lab.push(vlans=without(10))
    assert lab.run() == 3
    assert 7 in lab.names()


def test_deletion_through_a_merge_request(lab):
    lab.merged(lab.push(vlans=without(10)))
    assert lab.run() == 0
    assert 7 not in lab.names()


@pytest.mark.parametrize("status", [401, 403, 500, 503])
def test_no_deletion_when_the_look_before_it_fails(lab, status):
    lab.merged(lab.push(vlans=without(10)))
    lab.before = lambda method, path: (
        Answer(status, {}) if (method, path) == ("GET", "ipam/vlans/7/") else None
    )
    assert "STOP" in str(lab.run())
    assert 7 in lab.names()


def test_undo_on_the_page_just_before_the_write_is_seen(lab):
    lab.push(vlans=swap("name: lab", "name: git"))

    def before(method, path):
        if path == "ipam/vlans/7/":
            lab.before = lambda *a: None
            lab.page(7, {"name": "x"})
            lab.page(7, {"name": "lab"})

    lab.before = before
    assert lab.run() == 3
    assert lab.names()[7] == "lab"


def test_what_netbox_only_stopped_showing_is_not_deleted_in_git(lab):
    hidden = lab.rows["ipam/vlans/"].pop(7)
    lab.push(vlans=swap("name: guest", "name: guests"))
    assert "VLAN 10" in str(lab.run())
    assert "name: lab" in lab.main() and lab.names()[8] == "guest"
    lab.rows["ipam/vlans/"][7] = hidden
    assert lab.run() == 0
    lab.page(7, None)
    assert lab.run() == 0
    assert "name: lab" not in lab.main()


def test_question_about_a_deleted_object_can_wait_for_many_runs(lab):
    lab.page(7, None)
    lab.push(vlans=swap("name: lab", "name: git"))
    assert [lab.run(), lab.run(), lab.run()] == [3, 3, 3]


def test_new_vlan_and_its_prefix_in_one_push(lab):
    lab.push(
        vlans=lambda t: t + "\n- vid: 30\n  name: new\n  status: active\n",
        prefixes=lambda t: t + "- prefix: 10.0.30.0/24\n  status: active\n  vlan: 30\n",
    )
    assert lab.run() == 0
    (prefix,) = lab.rows["ipam/prefixes/"].values()
    assert lab.names()[prefix["vlan"]] == "new"
    lab.push(vlans=swap("vid: 30", "vid: 31"), prefixes=swap("vlan: 30", "vlan: 31"))
    assert lab.run() == 0
    assert "vlan: 31" in lab.main("prefixes")
    lab.push(prefixes=swap("vlan: 31", "vlan: 99"))
    assert "no vlan called 99" in str(lab.run())


def test_several_of_the_same_in_netbox_need_an_id(lab):
    for number, text in ((1, "office"), (2, "warehouse")):
        lab.page(
            number,
            {"prefix": "10.1.0.0/16", "status": "active", "description": text},
            "ipam/prefixes/",
        )
    assert lab.run() == 0
    lab.merged(
        lab.push(
            prefixes="- prefix: 10.1.0.0/16\n  status: active\n  description: office\n"
        )
    )
    assert "id" in str(lab.run())
    assert len(lab.rows["ipam/prefixes/"]) == 2


def test_unreadable_base_is_not_an_empty_one(lab, monkeypatch):
    lab.page(7, None)
    real = sync.git
    monkeypatch.setattr(
        sync,
        "git",
        lambda *a, may_fail=False, **kw: (
            (None if may_fail else (_ for _ in ()).throw(Stop("git show failed")))
            if a[0] == "show" and "base.json" in a[1]
            else real(*a, may_fail=may_fail, **kw)
        ),
    )
    assert "STOP" in str(lab.run())
    assert "lab" not in lab.names().values()


def test_missing_base_is_a_first_run(lab):
    lab.git("push", "-q", "origin", "--delete", "netbox-base")
    lab.push(vlans=swap("name: lab", "name: git"))  # differs: asked
    lab.page(8, None)  # deleted on one side: comes back
    lab.push(vlans=without(90))  # and on the other
    assert lab.run() == 3
    assert lab.names()[7] == "lab" and "name: git" in lab.main()
    assert "guest" in lab.names().values()
    assert "name: printers" in lab.main() and lab.names()[9] == "printers"


def test_a_persons_branch_and_request_are_never_cleared_away(lab):
    for branch in "choose/site-move", "choose/vlans-7-0123abcd":
        lab.git("commit", "-q", "--allow-empty", "-m", "work of a person")
        lab.git("push", "-q", "origin", f"HEAD:refs/heads/{branch}")
        lab.requests.append(
            {"iid": 1, "state": "opened", "source_branch": branch, "author": {"id": 1}}
        )
    lab.page(7, {"name": "new"})
    assert lab.run() == 0
    assert lab.posted == []


def test_its_own_settled_question_is_cleared_away(lab):
    lab.push(vlans=swap("name: lab", "name: git"))
    lab.page(7, {"name": "web"})
    assert lab.run() == 3
    branch = lab.requests[-1]["source_branch"]
    lab.git("fetch", "-q")
    lab.git(
        "-c",
        "user.email=netbox-git@localhost",
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "question",
    )
    lab.git("push", "-q", "origin", f"HEAD:refs/heads/{branch}")
    lab.page(7, {"name": "git"})
    assert lab.run() == 0
    assert [(m, p) for m, p, _ in lab.posted[-2:]] == [
        ("PUT", "merge_requests/1"),
        ("DELETE", "repository/branches/" + branch.replace("/", "%2F")),
    ]


def test_an_old_approval_does_not_cover_a_later_plain_deletion(lab):
    original = lab.main()
    lab.merged(lab.push(vlans=without(10)))
    lab.push(
        vlans=original.replace("id: 7", r'id: "\x37"')
    )  # YAML reads 7, a search for the text does not
    assert lab.run() == 0
    lab.push(vlans=without(10))
    assert lab.run() == 3
    assert 7 in lab.names()


PREFIX = {"prefix": "10.0.0.0/24", "status": "active"}


def test_vlan_renumbered_on_the_page_before_a_replay_asks(lab, monkeypatch):
    lab.page(40, PREFIX | {"vlan": 7}, "ipam/prefixes/")
    assert lab.run() == 0
    lab.push(prefixes=swap("vlan: 10", "vlan: 20"))
    with monkeypatch.context() as m:
        m.setattr(sync.Run, "check", lambda *a: (_ for _ in ()).throw(Stop("died")))
        lab.run()
    lab.page(8, {"vid": 21})
    lab.page(11, vlan(20, "different"))
    assert lab.run() == 3
    assert lab.rows["ipam/prefixes/"][40]["vlan"] == 8


def test_vlan_renumbered_on_the_page_just_before_the_write_asks(lab):
    lab.page(40, PREFIX | {"vlan": 7}, "ipam/prefixes/")
    assert lab.run() == 0
    lab.push(prefixes=swap("vlan: 10", "vlan: 20"))

    def before(method, path):
        if (method, path) == ("GET", "ipam/prefixes/40/"):
            lab.before = lambda *a: None
            lab.page(7, {"vid": 30})

    lab.before = before
    assert lab.run() == 3
    assert lab.rows["ipam/prefixes/"][40]["vlan"] == 7


@pytest.mark.parametrize("edit", [None, {"vid": 31}])
def test_new_vlan_deleted_or_renumbered_on_the_page_before_a_restart_asks(lab, edit):
    lab.page(40, PREFIX, "ipam/prefixes/")
    assert lab.run() == 0
    lab.push(
        vlans=lambda t: t + "\n- vid: 30\n  name: new\n  status: active\n",
        prefixes=swap("status: active", "status: active\n  description: git"),
    )

    def before(method, path):
        if (method, path) == ("GET", "ipam/prefixes/40/"):
            lab.before = lambda *a: None
            lab.page(next(n for n, name in lab.names().items() if name == "new"), edit)
            lab.page(
                40, {"is_pool": True}, "ipam/prefixes/"
            )  # makes the job start over

    lab.before = before
    assert [lab.run(), lab.run()] == [3, 3]
    made = [
        c
        for c in lab.log
        if c["action"]["value"] == "create"
        and c["postchange_data"].get("name") == "new"
    ]
    assert len(made) == 1 and lab.main().count("name: new") == 1
    lab.requests[-1] |= {"state": "closed", "closed_by": {"id": 1}}  # keep git's
    assert lab.run() == 0
    assert [
        o["vid"] for o in lab.rows["ipam/vlans/"].values() if o["name"] == "new"
    ] == [30]


def test_last_of_a_kind_deleted_by_a_job_that_died(lab, monkeypatch):
    lab.page(40, PREFIX, "ipam/prefixes/")
    assert lab.run() == 0
    lab.merged(lab.push(prefixes="# prefixes\n"))
    with monkeypatch.context() as m:
        m.setattr(sync.Run, "check", lambda *a: (_ for _ in ()).throw(Stop("died")))
        lab.run()
    lab.push(vlans=swap("name: lab", "name: git"))
    assert lab.run() == 0
    assert lab.names()[7] == "git"


def test_netbox_that_shows_nothing_stops_everything(lab):
    before, lab.rows["ipam/vlans/"] = lab.main(), {}
    lab.push(prefixes="# prefixes, one more line\n")
    assert "VLAN 10" in str(lab.run())
    assert lab.main() == before


def test_vlan_number_that_becomes_free_in_the_same_push(lab):
    lab.page(7, {"group": {"name": "west"}})
    lab.page(8, {"group": {"name": "east"}, "vid": 10})
    assert lab.run() == 0
    lab.push(
        vlans=swap("vid: 10\n  group: east", "vid: 20\n  group: east"),
        prefixes="- prefix: 10.0.0.0/24\n  status: active\n  vlan: 10\n",
    )
    assert lab.run() == 0
    (prefix,) = lab.rows["ipam/prefixes/"].values()
    assert prefix["vlan"] == 7


@pytest.mark.parametrize("wrong", ["2.5", "many"])
def test_faults_end_with_one_sentence(lab, monkeypatch, wrong):
    monkeypatch.setenv("MAX_OBJECTS", wrong)
    assert str(lab.run()).startswith("STOP: ")


def test_a_fault_in_the_job_itself_is_a_stop_too(lab):
    lab.push(vlans=swap("name: lab", "name: git"))
    dies_at(lab, "PATCH", "ipam/vlans/7/")
    assert str(lab.run()).startswith("STOP: ")


def test_refused_push_says_what_to_do_about_the_token(lab, monkeypatch):
    lab.push(vlans=swap("name: lab", "name: git"))
    real = sync.git

    def refuse(*a, **kw):
        if "push" in a:
            raise Stop("git push failed: remote: HTTP Basic: Access denied")
        return real(*a, **kw)

    monkeypatch.setattr(sync, "git", refuse)
    assert "token" in str(lab.run())


@pytest.mark.parametrize("value", [None, "", " "])
def test_a_missing_setting_stops_with_its_name(monkeypatch, value):
    monkeypatch.delenv("NETBOX_URL", raising=False)
    if value is not None:
        monkeypatch.setenv("NETBOX_URL", value)
    with pytest.raises(SystemExit, match="NETBOX_URL"):
        setting("NETBOX_URL")


@pytest.mark.parametrize(
    "extra, told",
    [
        ({"custom_fields": {"a": None}, "tags": []}, False),
        ({"custom_fields": {"a": "x"}}, True),
        ({"tags": [{"name": "t"}]}, True),
    ],
)
def test_the_log_names_only_what_is_filled_in(lab, capsys, extra, told):
    lab.rows["ipam/vlans/"][7].update(extra)
    FakeNetBox(lab.rows, lab.log).read(KINDS[0])
    assert ("which the YAML does not carry" in capsys.readouterr().out) is told
