"""Who changed what: base, git and NetBox, field by field. No network, no files.

An object is a dict of fields, or None where it does not exist.
The base is what both sides had when they were last equal.
"""

from dataclasses import dataclass, field


@dataclass
class Decision:
    action: str = "change"  # or: create / delete, in git / in NetBox
    to_git: dict = field(default_factory=dict)  # field: NetBox's value
    to_netbox: dict = field(default_factory=dict)  # field: git's value
    ask: str = ""  # why a person must choose; then nothing is written
    fields: list = field(default_factory=list)  # the fields with two values


def decide(base, git, netbox, touched=(), approved=False, git_wins=False):
    """touched: fields a person changed in NetBox since the last run, even if the value looks the same.
    approved: the deletion in git came through a merge request. git_wins: a person chose git's value."""
    if git == netbox:
        return None
    if git is None:
        if base is None:
            return Decision("create in git", to_git=netbox)
        if not approved:
            return Decision(ask="gone from git")
        if (netbox != base or touched) and not git_wins:
            return Decision(ask="two values")
        return Decision("delete in NetBox")
    if netbox is None:
        if base is not None and git == base:
            return Decision("delete in git")
        if base is not None and not git_wins:
            return Decision(ask="two values")
        return Decision("create in NetBox", to_netbox=git)
    result = Decision()
    for name in git:
        mine, theirs = git[name], netbox[name]
        if mine == theirs:
            continue
        known = base is not None and name in base
        if known and mine == base[name]:
            result.to_git[name] = theirs
        elif git_wins or (known and theirs == base[name] and name not in touched):
            result.to_netbox[name] = mine
        else:
            result.fields.append(name)
    if result.fields:
        return Decision(ask="two values", fields=result.fields)
    return result


def after_own_writes(base, netbox, log, references=()):
    """The base moves with what the job itself wrote, also when it died before it could save that.

    log: (by the job, fields) for each change in NetBox since the base, oldest first. Where the job wrote last,
    NetBox's value came from git, so it is the base. Where a person wrote over the job's value, nobody knows
    what the two sides agreed on: the field leaves the base, and a difference there becomes a question.
    So do references: they show the other object's name of today, which a person may have changed since.
    Gives the base and the fields a person changed last."""
    own, last = set(), {}
    for by_job, fields in log:
        own |= set(fields) if by_job else set()
        last |= dict.fromkeys(fields, by_job)
    if own and (
        netbox or base is None
    ):  # made by the job and gone again: nothing is known, so it asks
        base = {f: v for f, v in (base or {}).items() if f not in own} | {
            f: netbox[f] for f in own - set(references) if netbox and last[f]
        }
    return base, {f for f, by_job in last.items() if not by_job}


def new_base(base, git, netbox, asked=None):
    """The one rule that moves the base: where git and NetBox are equal, that value is the base.

    asked: {number: fields} that wait for a person; no fields means the whole object. If the base there equals
    NetBox it is forgotten, or the next run would take git's value without waiting for the answer."""
    asked, result = asked or {}, {}
    for key in git.keys() | netbox.keys():
        old, mine, theirs = base.get(key), git.get(key), netbox.get(key)
        if mine is None or theirs is None:
            if old is not None:
                result[key] = {} if key in asked and old == theirs else old
            continue
        old = {
            f: v
            for f, v in (old or {}).items()
            if f not in asked.get(key, ()) or v != theirs[f]
        }
        result[key] = {
            f: mine[f] if mine[f] == theirs[f] else old[f]
            for f in mine
            if mine[f] == theirs[f] or f in old
        }
    return result
