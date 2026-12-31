"""NetBox over its API: what is read, how it looks in YAML, and how it is written back."""

import math
import os
import sys

import requests


def setting(name):
    """A setting from the environment. There is no default: a wrong address is worse than a stop."""
    value = os.environ.get(name, "").strip()
    if not value:
        sys.exit(
            f'STOP: the setting {name} is missing; README.md, "Set it up", says what it is'
        )
    return value


JOB_USER = setting("NETBOX_JOB_USER")


class Stop(Exception):
    """The run cannot go on. The text is the one sentence a person reads."""


class Moved(Exception):
    """Somebody changed NetBox or main while the job ran: start over from the fetch."""


class Refused(Exception):
    """NetBox said no to one object. The others go on."""


class Field:
    """One field. raw: its name in NetBox. table: where a name is looked up when git points at something."""

    def __init__(self, raw, cast=str, table=None, required=False, read=None):
        self.raw, self.cast, self.table, self.required = raw, cast, table, required
        self.read = read or (
            lambda o: o[raw]["value"] if isinstance(o[raw], dict) else o[raw]
        )

    def from_netbox(self, obj):
        value = self.read(obj)
        return value if value != "" else None

    def from_yaml(self, value):
        if self.cast is bool:
            if value not in (None, "", "false", "true"):
                raise ValueError(value)
            return value == "true"
        if value is None or value == "":
            return None
        if self.cast is list:
            value = (
                [v.strip() for v in value]
                if isinstance(value, list)
                else [value.strip()]
            )
            return value[0] if len(value) == 1 else sorted(value)
        value = self.cast(value.strip())
        if self.cast is float and not math.isfinite(value):
            raise ValueError(value)
        return value

    def to_netbox(self, value, tables):
        if self.table:
            if self.cast is list:
                names = value if isinstance(value, list) else [value]
                return {
                    self.raw: [
                        dict(zip(("object_type", "object_id"), tables.find("port", n)))
                        for n in names
                    ]
                }
            if self.raw == "scope_id":
                kind, number = tables.find("scope", value) if value else (None, None)
                return {"scope_type": kind, "scope_id": number}
            return {self.raw: tables.find(self.table, value)[1] if value else None}
        return {self.raw: "" if value is None and self.cast is str else value}


def named(raw):
    return lambda o: o[raw] and o[raw]["name"]


def port(kind, obj):
    owner = f"{obj['device']['name']} / " if obj.get("device") else ""
    return f"{owner}{obj['name']} ({kind.split('.')[1]})"


def end(side):
    def read(o):
        names = sorted(port(t["object_type"], t["object"]) for t in o[side])
        return names[0] if len(names) == 1 else names or None

    return read


class Kind:
    def __init__(self, name, path, title, key, sort, fields, left_out):
        self.name, self.file, self.path, self.title = name, f"{name}.yml", path, title
        self.key, self.sort, self.fields, self.left_out = key, sort, fields, left_out
        self.type = {
            "vlans": "ipam.vlan",
            "prefixes": "ipam.prefix",
            "cables": "dcim.cable",
        }[name]

    def entry(self, obj):
        return {name: f.from_netbox(obj) for name, f in self.fields.items()}


COMMON_LEFT_OUT = ("tags", "tenant", "comments", "custom_fields", "owner")
KINDS = [
    Kind(
        "vlans",
        "ipam/vlans/",
        lambda e: f"VLAN {e['vid']}",
        key=lambda e: f"{e['group']} {e['vid']}",
        sort=lambda e: e["vid"],
        left_out=COMMON_LEFT_OUT + ("site", "qinq_role", "qinq_svlan"),
        fields={
            "vid": Field("vid", int, required=True),
            "group": Field("group", table="group", read=named("group")),
            "name": Field("name", required=True),
            "status": Field("status", required=True),
            "role": Field("role", table="role", read=named("role")),
            "description": Field("description"),
        },
    ),
    Kind(
        "prefixes",
        "ipam/prefixes/",
        lambda e: f"Prefix {e['prefix']}",
        key=lambda e: e["prefix"],
        sort=lambda e: e["prefix"],
        left_out=COMMON_LEFT_OUT + ("vrf",),
        fields={
            "prefix": Field("prefix", required=True),
            "status": Field("status", required=True),
            "vlan": Field(
                "vlan", int, table="vlan", read=lambda o: o["vlan"] and o["vlan"]["vid"]
            ),
            "role": Field("role", table="role", read=named("role")),
            "scope": Field(
                "scope_id",
                table="scope",
                read=lambda o: (
                    o["scope"]
                    and f"{o['scope']['name']} ({o['scope_type'].split('.')[1]})"
                ),
            ),
            "is_pool": Field("is_pool", bool),
            "mark_utilized": Field("mark_utilized", bool),
            "description": Field("description"),
        },
    ),
    Kind(
        "cables",
        "dcim/cables/",
        lambda e: f"Cable {e['a']} - {e['b']}",
        key=lambda e: str(sorted(map(str, (e["a"], e["b"])))),
        sort=lambda e: (str(e["a"]), str(e["b"])),
        left_out=COMMON_LEFT_OUT + ("profile", "bundle"),
        fields={
            "a": Field(
                "a_terminations",
                list,
                table="port",
                required=True,
                read=end("a_terminations"),
            ),
            "b": Field(
                "b_terminations",
                list,
                table="port",
                required=True,
                read=end("b_terminations"),
            ),
            "type": Field("type"),
            "status": Field("status", required=True),
            "label": Field("label"),
            "color": Field("color"),
            "length": Field("length", float),
            "length_unit": Field("length_unit"),
            "description": Field("description"),
        },
    ),
]
PORTS = {
    "dcim.interface": "interfaces",
    "dcim.frontport": "front-ports",
    "dcim.rearport": "rear-ports",
    "dcim.powerport": "power-ports",
    "dcim.poweroutlet": "power-outlets",
    "dcim.powerfeed": "power-feeds",
    "dcim.consoleport": "console-ports",
    "dcim.consoleserverport": "console-server-ports",
}


class Tables:
    """Names to numbers, read only when a write needs them."""

    def __init__(self, netbox, coming=()):
        self.netbox, self.tables = netbox, {}
        self.coming = coming  # the VLAN numbers as they will be when this run has written the VLANs

    def rows(self, table):
        if table == "port":
            for kind, path in PORTS.items():
                yield from (
                    (port(kind, o), kind, o["id"])
                    for o in self.netbox.all(f"dcim/{path}/")
                )
        elif table == "scope":
            for kind, path in (("site", "sites"), ("location", "locations")):
                yield from (
                    (f"{o['name']} ({kind})", f"dcim.{kind}", o["id"])
                    for o in self.netbox.all(f"dcim/{path}/")
                )
        else:
            path, name = {
                "group": ("ipam/vlan-groups/", "name"),
                "role": ("ipam/roles/", "name"),
                "vlan": ("ipam/vlans/", "vid"),
            }[table]
            yield from ((o[name], None, o["id"]) for o in self.netbox.all(path))

    def find(self, table, name):
        if table not in self.tables:
            self.tables[table] = list(self.rows(table))
        found = [
            (kind, number)
            for label, kind, number in self.tables[table]
            if label == name
        ]
        if table == "vlan" and self.coming.count(name) == 1:
            return None, None
        if len(found) != 1:
            raise Refused(f"NetBox has {len(found) or 'no'} {table} called {name!r}")
        return found[0]


class NetBox:
    def __init__(self, url, token):
        self.url, self.session = url.rstrip("/"), requests.Session()
        self.session.headers["Authorization"] = f"Bearer {token}"
        self.updated = {}

    def call(self, method, path, **kw):
        try:
            return self.session.request(
                method, f"{self.url}/api/{path}", timeout=30, **kw
            )
        except requests.RequestException as e:
            raise Stop(f"NetBox at {self.url} does not answer ({type(e).__name__})")

    def get(self, path, **params):
        r = self.call("GET", path, params=params)
        if not r.ok:
            raise Stop(f"NetBox answered HTTP {r.status_code} when the job read {path}")
        return r.json()

    def all(self, path, **params):
        found = []
        while True:
            page = self.get(path, limit=500, offset=len(found), ordering="id", **params)
            found += page["results"]
            if not page["next"]:
                break
        if len(found) != page["count"]:
            raise Moved(f"{path}: read {len(found)} of {page['count']}")
        return found

    def read(self, kind):
        objects = self.all(kind.path)
        for o in objects:
            self.updated[kind.name, str(o["id"])] = o["last_updated"]
            for name in kind.left_out:
                value = o.get(name)
                if any(value.values()) if isinstance(value, dict) else value:
                    print(
                        f"Note: {kind.title(kind.entry(o))} has {name}, which the YAML does not carry"
                    )
        return {str(o["id"]): kind.entry(o) for o in objects}

    def devices(self):
        """A copy for reading: every device with its ports, named the way a cable names them."""
        found = {
            d["name"]: {
                "device": d["name"],
                "role": d["role"]["name"],
                "location": (d["location"] or d["site"])["name"],
                "ports": [],
            }
            for d in self.all("dcim/devices/")
        }
        for kind, path in PORTS.items():
            for o in self.all(f"dcim/{path}/"):
                name = o["device"]["name"] if o.get("device") else "(no device)"
                found.setdefault(name, {"device": name, "ports": []})["ports"].append(
                    port(kind, o)
                )
        return [found[name] for name in sorted(found, key=str)]

    def newest_change(self):
        rows = self.get("core/object-changes/", limit=1, ordering="-id")["results"]
        return rows[0]["id"] if rows else 0

    def changes(self, since):
        """(kind, number): the change-log entries since then, oldest first, each with "own", "note" and "fields"."""
        found = {}
        for kind in KINDS:
            for c in self.all(
                "core/object-changes/", changed_object_type=kind.type, id__gt=since
            ):
                before, after = c["prechange_data"] or {}, c["postchange_data"] or {}
                c["own"] = c["user_name"] == JOB_USER
                c["note"] = c["message"].partition(": ")[
                    2
                ]  # the job's own words, see sync.py
                if c["action"]["value"] == "create":
                    c["fields"] = list(kind.fields)
                elif c["own"]:
                    c["fields"] = [f for f in kind.fields if f in c["note"].split(", ")]
                else:
                    c["fields"] = [
                        n
                        for n, f in kind.fields.items()
                        if before.get(f.raw) != after.get(f.raw)
                    ]
                found.setdefault((kind.name, str(c["changed_object_id"])), []).append(c)
        return found

    def deletion(self, kind, number):
        """The change-log entry that says it was deleted, or None."""
        rows = self.get(
            "core/object-changes/",
            changed_object_type=kind.type,
            changed_object_id=number,
            action="delete",
            ordering="-id",
            limit=1,
        )["results"]
        return rows[0] if rows and str(rows[0]["changed_object_id"]) == number else None

    def payload(self, kind, fields, tables):
        body = {}
        for name, value in fields.items():
            if value is None and kind.fields[name].required:
                raise Refused(f"{name} is missing")
            body |= kind.fields[name].to_netbox(value, tables)
        return body

    def write(self, kind, number, action, body, title, expected):
        """One object. If it was saved since the job read it, or looks different, somebody was faster."""
        if action == "create in NetBox":
            r = self.call("POST", kind.path, json=body)
        else:
            path = f"{kind.path}{number}/"
            now = self.call("GET", path)
            if now.status_code not in (200, 404):
                raise Stop(
                    f"NetBox answered HTTP {now.status_code} when the job looked at {title} before writing"
                )
            if now.status_code == 404 or (
                now.json()["last_updated"],
                kind.entry(now.json()),
            ) != (self.updated[kind.name, number], expected):
                raise Moved(f"{title} was changed in NetBox")
            if action == "delete in NetBox":
                r = self.call("DELETE", path)
            else:
                r = self.call(
                    "PATCH", path, json=body, headers={"If-Match": now.headers["ETag"]}
                )
        if r.status_code == 412:
            raise Moved(f"{title} was changed in NetBox")
        if r.status_code >= 500:
            raise Stop(f"NetBox answered HTTP {r.status_code} to a write")
        if not r.ok:
            raise Refused(f"NetBox refused it: {r.text[:300]}")
        return str(r.json()["id"]) if r.content else number
