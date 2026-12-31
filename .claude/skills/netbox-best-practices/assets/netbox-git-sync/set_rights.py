#!/usr/bin/env python3
"""Give the job's NetBox user (NETBOX_JOB_USER) exactly the rights the job needs, and make one token for it.

Standard input: the administrator token. A second run gives the same rights and one more token.
set_rights.py write     prints a token that may write (the job on main)
set_rights.py read      prints a token that only reads (the dry run in a merge request)
set_rights.py list      shows the user's tokens by number, never the tokens themselves
set_rights.py drop 12   removes token number 12 of this user
"""

import sys

import requests

from netbox import JOB_USER as NAME, setting

URL = setting("NETBOX_URL") + "/api/users/"
WRITES = ["ipam.vlan", "ipam.prefix", "dcim.cable"]
READS = WRITES + [
    "ipam.vlangroup",
    "ipam.role",
    "dcim.site",
    "dcim.location",
    "dcim.device",
    "dcim.interface",
    "dcim.frontport",
    "dcim.rearport",
    "dcim.powerport",
    "dcim.poweroutlet",
    "dcim.powerfeed",
    "dcim.consoleport",
    "dcim.consoleserverport",
    "core.objectchange",
]
RIGHTS = {
    f"{NAME} view": (READS, ["view"]),
    f"{NAME} change": (WRITES, ["add", "change", "delete"]),
}


def call(session, method, path, **kw):
    r = session.request(method, URL + path, timeout=30, **kw)
    if not r.ok:
        # Only the status: a body could repeat what was sent.
        sys.exit(f"{method} {path}: HTTP {r.status_code}")
    return r.json() if r.content else {}


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what not in ("write", "read", "list", "drop"):
        sys.exit(__doc__)
    session = requests.Session()
    session.headers["Authorization"] = "Bearer " + sys.stdin.read().strip()
    found = call(session, "GET", f"users/?username={NAME}")["results"]
    if len(found) != 1:
        sys.exit(f"{len(found)} users are named {NAME}: nothing done")
    user = found[0]["id"]
    tokens = call(session, "GET", f"tokens/?user_id={user}&limit=100")["results"]
    if what == "list":
        for t in tokens:
            print(
                f"{t['id']}  writes: {t['write_enabled']}  made {t['created'][:16]}  {t['description']}"
            )
        return
    if what == "drop":
        number = int(sys.argv[2])
        if number not in [t["id"] for t in tokens]:
            sys.exit(f"token {number} is not one of {NAME}'s: nothing done")
        call(session, "DELETE", f"tokens/{number}/")
        print(f"token {number} removed")
        return
    for name, (kinds, actions) in RIGHTS.items():
        body = {
            "name": name,
            "enabled": True,
            "object_types": kinds,
            "actions": actions,
            "users": [user],
        }
        old = [
            p
            for p in call(session, "GET", "permissions/?limit=500")["results"]
            if p["name"] == name
        ]
        if old:
            call(session, "PATCH", f"permissions/{old[0]['id']}/", json=body)
        else:
            call(session, "POST", "permissions/", json=body)
    token = call(
        session,
        "POST",
        "tokens/",
        json={
            "user": user,
            "version": 2,
            "write_enabled": what == "write",
            "description": {
                "write": "git sync, the job on main",
                "read": "git dry run, reads only",
            }[what],
        },
    )
    print(f"rights set, token {token['id']} made", file=sys.stderr)
    print(f"nbt_{token['key']}.{token['token']}")


if __name__ == "__main__":
    main()
