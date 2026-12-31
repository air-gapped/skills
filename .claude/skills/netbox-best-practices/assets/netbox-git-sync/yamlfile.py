"""vlans.yml, prefixes.yml and cables.yml: a list of entries, each starting with "- " in the first column.

Only the entry that changes is rewritten, so comments and order elsewhere in the file stay.
"""

import re

import yaml

from netbox import Stop


def comment_lines(part):
    """The numbers of the lines in an entry that are only a comment. A comment behind a value raises ValueError:
    YAML drops what stands after " #" without a word, and that may have been meant as text."""
    ends, inside = {}, set()
    for token in yaml.scan(part, yaml.BaseLoader):
        start, end = token.start_mark, token.end_mark
        if start.index < end.index:
            inside |= set(range(start.line, end.line))
            ends[end.line] = end.column
    found = [
        n
        for n, line in enumerate(part.split("\n"))
        if n not in inside and line[ends.get(n, 0) :].lstrip().startswith("#")
    ]
    for n in found:
        if ends.get(n):
            raise ValueError(n)
    return found


def split_tail(part):
    """An entry, and the blank lines and comments after its last field."""
    lines, comments = part.split("\n"), comment_lines(part)
    n = len(lines)
    while n - 1 in comments or not lines[n - 1].strip():
        n -= 1
    return "\n".join(lines[:n]) + "\n", "\n".join(lines[n:])


def with_comments(old, new):
    """The new text of an entry, with the comment lines of the old one above the same fields."""
    comments, held, above = comment_lines(old), [], {}
    for n, line in enumerate(old.split("\n")):
        key = re.match(r"[- ] *(\w+):", line)
        if n in comments:
            held.append(line)
        elif held and key:
            above[key[1]], held = held, []
    lines = []
    for n, line in enumerate(new.rstrip("\n").split("\n")):
        key = re.match(r"[- ] (\w+):", line)
        mine = above.pop(key[1], []) if key else []
        lines += mine + [line] if n else [line] + mine
    return "\n".join(lines + sum(above.values(), [])) + "\n"


KEY = 150  # so much of an entry's key fits in NetBox's change-log message


class YamlFile:
    def __init__(self, kind, text):
        self.kind, self.original = kind, text
        parts = re.split(r"(?m)^(?=- )", text)
        self.head, self.entries = parts[0], []
        line = self.head.count("\n") + 1
        if re.search(r"(?m)^[ \t]*[^#\s]", self.head):
            raise Stop(
                f"{kind.file}: the first entry must start with '- ' at the start of a line"
            )
        for part in parts[1:]:
            self.entries.append([*self.parse(part, line), part])
            line += part.count("\n")
        self.before = [list(e) for e in self.entries]
        numbers = [number for number, _, _ in self.entries if number]
        for number in numbers:
            if numbers.count(number) > 1:
                raise Stop(f"{kind.file}: id {number} stands twice")

    def parse(self, part, line):
        where = f"{self.kind.file}, the entry on line {line}"
        try:
            # BaseLoader keeps every value as written: 000000 stays a colour, not the number 0.
            (raw,) = yaml.load(part, Loader=yaml.BaseLoader)  # nosec B506: BaseLoader only makes strings, lists and dicts
            pairs = yaml.compose(part, yaml.BaseLoader).value[0].value
        except (yaml.YAMLError, ValueError, AttributeError, TypeError) as e:
            mark = getattr(e, "problem_mark", None)
            at = f" (line {line + mark.line}: {e.problem})" if mark else ""
            raise Stop(f"{where} is not valid YAML{at}")
        if not isinstance(raw, dict):
            raise Stop(f"{where} is empty, or not a list of fields")
        try:
            comment_lines(part)
        except ValueError as e:
            raise Stop(
                f"{self.kind.file}, line {line + e.args[0]}: there is a # behind a value, and YAML drops what "
                "follows it: put the text in quotes, or the comment on a line of its own"
            )
        names = [key.value for key, _ in pairs]
        for key, value in pairs:
            # YAML joins a wrongly indented line to the value above it, without a word.
            if (
                isinstance(value, yaml.ScalarNode)
                and not value.style
                and value.start_mark.line != value.end_mark.line
            ):
                raise Stop(
                    f"{where}: {key.value} runs on to the next line; is line "
                    f"{line + value.start_mark.line + 1} indented wrongly?"
                )
            if (
                isinstance(value, yaml.ScalarNode)
                and not value.style
                and value.value in ("null", "~")
            ):
                raw[key.value] = None
        for name in names:
            if names.count(name) > 1:
                raise Stop(f"{where}: {name} stands twice")
            if name != "id" and name not in self.kind.fields:
                raise Stop(
                    f"{where}: there is no field {name}; the fields are {', '.join(self.kind.fields)}"
                )
        number = raw.pop("id", None)
        if number is not None and not number.isdigit():
            raise Stop(
                f"{where}: id must be a number; leave the line out for something new"
            )
        fields = {}
        for name, f in self.kind.fields.items():
            try:
                fields[name] = f.from_yaml(raw.get(name))
            except (ValueError, TypeError, AttributeError):
                raise Stop(f"{where}: {name} cannot be {raw[name]!r}")
            # A cable whose device was deleted in NetBox stays there with one end.
            if (
                f.required
                and fields[name] is None
                and not (number and f.table == "port")
            ):
                raise Stop(f"{where}: {name} is missing")
        if fields.get("length_unit") and fields["length"] is None:
            raise Stop(
                f"{where}: length_unit without length, which NetBox does not keep"
            )
        return number, fields

    def put(self, old_number, number, fields):
        """Write one entry: over the one that has old_number, or as a new one in its sorted place."""
        shown = {"id": int(number)} if number else {}
        shown |= {k: v for k, v in fields.items() if v is not None and v is not False}
        text = (
            yaml.safe_dump([shown], sort_keys=False, allow_unicode=True, width=10**6)
            + "\n"
        )
        for entry in self.entries:
            if entry[0] == old_number and (
                old_number or self.kind.key(entry[1]) == self.kind.key(fields)
            ):
                body, tail = split_tail(entry[2])
                entry[:] = [number, fields, with_comments(body, text) + tail]
                return
        place = sum(
            self.kind.sort(e[1]) <= self.kind.sort(fields) for e in self.entries
        )
        if place and not self.entries[place - 1][2].endswith("\n\n"):
            self.entries[place - 1][2] = (
                self.entries[place - 1][2].rstrip("\n") + "\n\n"
            )
        self.entries.insert(place, [number, fields, text])

    def remove(self, number):
        for n, entry in enumerate(self.entries):
            if entry[0] == number:
                tail = split_tail(entry[2])[1].lstrip("\n")  # belongs to the next entry
                if n:
                    self.entries[n - 1][2] += tail
                else:
                    self.head += tail
                del self.entries[n]
                return

    def text(self):
        if self.entries == self.before:
            return self.original
        text = (self.head + "".join(e[2] for e in self.entries)).rstrip("\n") + "\n"
        # Never write what the next run would stop on, or read as something else.
        for again, meant in zip(
            YamlFile(self.kind, text).entries, self.entries, strict=True
        ):
            if again[:2] != meant[:2]:
                raise Stop(
                    f"{self.kind.title(meant[1])} would read differently in {self.kind.file} than in NetBox: "
                    "nothing is written"
                )
        return text

    def by_number(self, netbox, base, made):
        """{number: fields}. A new entry has the key "new ...", or the number of the same thing in NetBox.
        made: {key: number} of what the job itself created since the base, perhaps without noting the number here."""
        mine, free = {e[0] for e in self.entries}, {}
        for number, fields in netbox.items():
            if number not in mine:
                free.setdefault(self.kind.key(fields), []).append(number)
        names = [self.kind.key(e[1]) for e in self.entries]
        result = {}
        for number, fields, _ in self.entries:
            name = self.kind.key(fields)
            same = [n for n in [made.get(name[:KEY])] if n and n not in mine]
            if number not in base:
                same = same or free.get(name, [])
            if number not in netbox and (number not in base or same):
                if names.count(name) > 1:
                    raise Stop(
                        f"{self.kind.file}: {self.kind.title(fields)} stands twice"
                    )
                if len(same) > 1:
                    raise Stop(
                        f"{self.kind.file}: NetBox has several of {self.kind.title(fields)}: write the id "
                        f"of the one you mean ({', '.join(same)})"
                    )
                if same:
                    self.put(number, same[0], fields)
                    number = same[0]
            result[number or f"new {name}"] = fields
        return result
