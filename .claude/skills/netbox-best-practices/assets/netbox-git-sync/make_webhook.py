#!/usr/bin/env python3
"""Make NetBox start the job: one webhook and one event rule. A second run sets them right again.

Standard input: NetBox's administrator token. The trigger token is read from ~/.config/netbox-git/trigger.
make_webhook.py            make or mend
make_webhook.py --remove   take both away
"""

import json
import pathlib
import sys

import requests

from netbox import setting

URL = setting("NETBOX_URL") + "/api/extras/"
# https://GITLAB/api/v4/projects/NUMBER/trigger/pipeline
GITLAB = setting("TRIGGER_URL")
NAME = "git sync"


def main():
    session = requests.Session()
    session.headers["Authorization"] = "Bearer " + sys.stdin.read().strip()

    def call(method, path, **kw):
        r = session.request(method, URL + path, timeout=30, **kw)
        if not r.ok:
            # Only the status: a body could repeat the token.
            sys.exit(f"{method} {path}: HTTP {r.status_code}")
        return r.json() if r.content else {}

    def put(path, body):
        found = call("GET", path, params={"name": NAME})["results"]
        if found:
            return call("PATCH", f"{path}{found[0]['id']}/", json=body)["id"]
        return call("POST", path, json=body)["id"]

    if sys.argv[1:] == ["--remove"]:
        for path in "event-rules/", "webhooks/":
            for found in call("GET", path, params={"name": NAME})["results"]:
                call("DELETE", f"{path}{found['id']}/")
                print(f"{path}{found['id']} removed")
        return
    trigger = (
        pathlib.Path("~/.config/netbox-git/trigger").expanduser().read_text().strip()
    )
    if not trigger or trigger == "null":
        sys.exit("the trigger file holds no token: nothing done")
    hook = put(
        "webhooks/",
        {
            "name": NAME,
            "payload_url": GITLAB,
            "http_method": "POST",
            "http_content_type": "application/json",
            "body_template": json.dumps({"token": trigger, "ref": "main"}),
            "ssl_verification": True,
        },
    )
    rule = put(
        "event-rules/",
        {
            "name": NAME,
            "enabled": True,
            "object_types": ["ipam.vlan", "ipam.prefix", "dcim.cable"],
            "event_types": ["object_created", "object_updated", "object_deleted"],
            "action_type": "webhook",
            "action_object_type": "extras.webhook",
            "action_object_id": hook,
        },
    )
    print(f"webhook {hook} and event rule {rule} are in place")


if __name__ == "__main__":
    main()
