# NetBox data in git, changes both ways

Change VLANs, prefixes and cables on NetBox's page or in the YAML files here. The other side follows within
a minute or so. When both sides changed the same field, nothing is written and you are asked.

| File | Written from git? |
|---|---|
| `vlans.yml`, `prefixes.yml`, `cables.yml` | yes, both ways |
| `devices.yml` | no: a copy, for looking up the names of ports |

## Use it

- **Change:** edit a line, commit to `main`. The job `sync` writes it to NetBox.
- **Something new:** add an entry without `id`. The job fills the id in, so pull before you go on.
- **Empty a field:** take its line away.
- **See first, then decide:** push a branch and open a merge request. It shows what would change in NetBox.
- **Text with a #:** put it in quotes: `description: 'port #5'`. A comment goes on a line of its own.
- **Undo:** revert the commit. That also works for edits made on NetBox's page: each is a commit of its own.
- **Delete:** only through a merge request. Taken out by a plain push, nothing is deleted and you are asked.
  Undoing something *created* on NetBox's page is a deletion too.

## When it asks

You get a merge request assigned to you: "VLAN 12: choose a value".
**Merge** keeps NetBox's value. **Close** keeps git's value. An answer counts only for the two values it shows.

## When it stops

A red `sync` job ends with one sentence that begins with STOP. Nothing is lost: the next run goes on from what
really stands in NetBox and git. An orange one waits for your answer.

| It says | Do |
|---|---|
| a line in a file is wrong, a name does not exist | mend the file and push |
| NetBox no longer shows something, but has no deletion in its change log | see if the job's user may still read it; if it is really gone, take its entry out of git |
| more than 5 objects | if you meant it: Build > Pipelines > New pipeline, `max_objects` = the number it says |
| NetBox does not answer | mend NetBox; the next run is within 30 minutes |
| NetBox refused it | read NetBox's own words, mend the line, push |
| GitLab does not take the job's token | the project token has run out, see below |
| git push failed, changed twice while the job ran, a fault in the job itself | nothing at once: the next run is within 30 minutes. The same again? Then read the job's log |

Why 5: ordinary work is one or two objects. Keep it below the number of objects of your smallest kind, so that no run
can empty one. New and changed objects
from NetBox to git have no limit, since git forgets nothing; more than 5 deletions there stop too.

## How it works

```
NetBox page --webhook--> job "sync" <--push-- git
                           |  every 30 minutes too, in case a webhook is lost
        1. read main, NetBox and the base        2. compare field by field
        3. web edits -> main                     4. git's edits -> NetBox, one object at a time
        5. read NetBox again, move the base
```

- **The base** is what both sides had when they were last equal. It says who changed what. It lies on the branch
  `netbox-base`, which only the job writes. It is not on `main`, because a revert there would turn it back too.
- **If `netbox-base` is missing,** the run counts as a first one. What is equal stays as it is, and a field with two
  values becomes a question. But something deleted on one side only, since the last run, comes back there: without the
  base the job cannot tell a deletion from something new. So keep the branch protected.
- **A run that dies halfway** needs no cleaning up. NetBox's change log says which fields the job itself wrote, so its
  own writes are never taken for yours. Where it cannot be sure whose edit it sees, it asks. So never edit in NetBox
  as the job's own user.
- **Gone from NetBox** counts as a deletion only when NetBox's change log says so.
- **A deletion is approved** by the merge request that took that id out of the file, and by no other.
- **Somebody edits at the same moment:** the job sees that the object was saved since it read it, or git refuses the
  push. The run then starts over, once.
- **A deleted device** leaves its cable in NetBox with one end, and git shows it so. Deleting a device starts no job, so
  that comes with the next run.
- **Known gap:** NetBox has no such check for deletions, so an edit in the moment between the job's last look and an
  approved deletion goes with the object. To bring it back: open NetBox's change log, action Deleted. The entry shows
  every value as it last was; add the object again with them, on the page or in git. It gets a new id.
- **No circle:** the job's own writes start one more run, which finds nothing new.

| Part of our own | Why not something ready-made |
|---|---|
| `compare.py` | the heart: who changed what. Tools for NetBox write one way, or report without settling |
| `netbox.py` | Ansible's collection answers "ok" and does nothing when a field is emptied |
| `yamlfile.py` | keeps your comments and order, and refuses what YAML would accept without a word |
| `sync.py` | the order of the steps, git and the questions |
| `set_rights.py`, `make_webhook.py` | set-up, so that it can be done again |

`python -m pytest` tries the comparison and whole runs without network. It runs in merge requests that change the program.

**Not carried:** tags, tenant, comments, custom fields and the others in `left_out` in `netbox.py`. They stay in NetBox
untouched; when the job reads NetBox, its log notes the ones that are filled in. Two cables that swap ports in one push may be refused:
move one, push, move the other. The same prefix in several VRFs: write the `id` yourself, the job does not guess.
The job clears away only the questions and branches it made itself, and no branch that someone else has pushed to.

## Set it up

Needs NetBox 4.6 or later: the job uses its `ETag` header to see that nobody saved the object in between.
When `PUSH_TOKEN` runs out, make a new project token and put it in the variable; nothing is lost meanwhile.

1. A private project. Protect `main` and `netbox-base`: Developers may push, nobody may force.
   Settings: pipelines must succeed before a merge; no one may set pipeline variables
   (else the trigger token could send the NetBox token to another address).
2. A NetBox user of the job's own. Put its name in `NETBOX_JOB_USER` and NetBox's address in `NETBOX_URL`, then run
   `set_rights.py write` and `set_rights.py read`.
3. CI variables:

| Variable | What | Protected | Masked |
|---|---|---|---|
| `NETBOX_URL` | NetBox's address | no | no |
| `NETBOX_JOB_USER` | the name of the job's own NetBox user | no | no |
| `NETBOX_TOKEN_FILE` (file) | the token that writes | **yes** | yes |
| `NETBOX_READ_TOKEN_FILE` (file) | the token that only reads, for merge requests | no | yes |
| `PUSH_TOKEN` | project token, Developer, `api` + `write_repository` | **yes** | yes |

4. Data files with only their comment lines: the first run fills them in.
5. A trigger token, `make_webhook.py` (with `TRIGGER_URL`, the address that starts the job), and a schedule.
