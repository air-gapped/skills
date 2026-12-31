"""An edit is lost in silence only if the comparison is wrong. So it is tried here, without network."""

import pytest

from compare import decide, new_base
from netbox import KINDS, Stop
from yamlfile import YamlFile

BASE = {"name": "lab", "description": "old", "role": None}


def with_(**fields):
    return BASE | fields


def after(base, git, netbox):
    """The base after a run that ended here."""
    return new_base(
        {"1": base} if base else {},
        {"1": git} if git else {},
        {"1": netbox} if netbox else {},
    ).get("1")


def test_equal_sides_need_nothing():
    assert decide(BASE, with_(name="new"), with_(name="new")) is None


def test_one_side_changed():
    assert decide(BASE, with_(name="g"), BASE).to_netbox == {"name": "g"}
    assert decide(BASE, BASE, with_(name="n")).to_git == {"name": "n"}


def test_emptied_field_is_a_change():
    assert decide(BASE, with_(description=None), BASE).to_netbox == {
        "description": None
    }


def test_different_fields_of_one_object_go_both_ways():
    d = decide(BASE, with_(name="g"), with_(role="LAN"))
    assert (d.to_netbox, d.to_git, d.ask) == ({"name": "g"}, {"role": "LAN"}, "")


def test_same_field_on_both_sides_holds_the_whole_object():
    d = decide(BASE, with_(name="g", description="g"), with_(name="n"))
    assert (d.ask, d.fields, d.to_git, d.to_netbox) == ("two values", ["name"], {}, {})


def test_closed_question_writes_gits_value():
    assert decide(BASE, with_(name="g"), with_(name="n"), git_wins=True).to_netbox == {
        "name": "g"
    }


def test_no_base_and_two_values_is_a_question():
    assert decide(None, with_(name="g"), with_(name="n")).ask == "two values"


def test_created_on_one_side():
    assert decide(None, None, BASE).action == "create in git"
    assert decide(None, BASE, None).action == "create in NetBox"


def test_deleted_in_git_needs_approval():
    assert decide(BASE, None, BASE).ask == "gone from git"
    assert decide(BASE, None, with_(name="n")).ask == "gone from git"
    assert decide(BASE, None, BASE, git_wins=True).ask == "gone from git"
    assert decide(BASE, None, BASE, approved=True).action == "delete in NetBox"


def test_deleted_on_one_side_changed_on_the_other():
    assert decide(BASE, None, with_(name="n"), approved=True).ask == "two values"
    assert decide(BASE, None, BASE, touched={"name"}, approved=True).ask == "two values"
    assert decide(BASE, with_(name="g"), None).ask == "two values"
    assert decide(BASE, BASE, None).action == "delete in git"
    assert (
        decide(BASE, with_(name="g"), None, git_wins=True).action == "create in NetBox"
    )


def test_half_a_run_mends_itself():
    # git changed two fields; the run died when one had arrived, before the base moved.
    git, netbox = with_(name="g", description="g"), with_(name="g")
    assert decide(BASE, git, netbox).to_netbox == {"description": "g"}


def test_edit_turned_back_by_a_person_after_half_a_run():
    # The run wrote "g" and died; a person then put the old value back. That is an edit, not "unchanged".
    assert decide(BASE, with_(name="g"), BASE, touched={"name"}).ask == "two values"


def test_undo_by_revert():
    # A web edit came to git; the base followed. The revert must go to NetBox, not be fetched back again.
    base = after(BASE, with_(name="n"), with_(name="n"))
    assert decide(base, BASE, with_(name="n")).to_netbox == {"name": "lab"}


def test_undo_of_a_web_deletion_creates_it_again():
    assert after(BASE, None, None) is None
    assert decide(None, BASE, None).action == "create in NetBox"


def test_base_stands_still_where_the_sides_differ():
    assert after(
        BASE, with_(name="g", role="LAN"), with_(name="n", role="LAN")
    ) == with_(role="LAN")
    assert after(BASE, None, BASE) == BASE


def test_a_question_stays_until_it_is_answered():
    # A person put the old value back; the next run no longer sees that in the change log.
    base = new_base({"1": BASE}, {"1": with_(name="g")}, {"1": BASE}, {"1": ["name"]})[
        "1"
    ]
    assert decide(base, with_(name="g"), BASE).ask == "two values"
    assert decide(base, with_(name="g"), BASE, git_wins=True).to_netbox == {"name": "g"}
    base = new_base({"1": BASE}, {}, {"1": BASE}, {"1": []})["1"]
    assert decide(base, None, BASE, approved=True).ask == "two values"
    assert (
        decide(base, None, BASE, approved=True, git_wins=True).action
        == "delete in NetBox"
    )


VLANS = KINDS[0]
TEXT = """# head
- id: 1
  vid: 1
  # why
  name: one
  status: active

# about nine
- id: 2
  vid: 9
  name: nine
  status: active
"""


def test_file_keeps_what_it_does_not_change():
    f = YamlFile(VLANS, TEXT)
    assert f.text() == TEXT
    f.put("2", "2", f.entries[1][1] | {"description": "x"})
    assert f.text() == TEXT + "  description: x\n"
    f.put("1", "1", f.entries[0][1] | {"name": "uno"})
    assert "# about nine\n- id: 2" in f.text()
    f.put(None, "3", f.entries[0][1] | {"vid": 5, "name": "five"})
    assert [e[0] for e in YamlFile(VLANS, f.text()).entries] == ["1", "3", "2"]


def test_comments_on_lines_of_their_own_stay():
    f = YamlFile(VLANS, TEXT)
    f.put("1", "1", f.entries[0][1] | {"name": "uno"})
    assert "  # why\n  name: uno\n" in f.text()
    f.remove("1")
    assert "# about nine\n- id: 2" in f.text()


@pytest.mark.parametrize("end", ["", "\n"])
def test_comment_after_the_last_field_stays(end):
    f = YamlFile(VLANS, TEXT + "  # reserve for tests" + end)
    f.put("2", "2", f.entries[1][1] | {"name": "new"})
    assert f.text().endswith("  status: active\n  # reserve for tests\n")
    f.remove("2")
    assert "# reserve for tests" in f.text()


def test_zero_is_a_value_and_null_is_none():
    f = YamlFile(KINDS[2], "")
    f.put(
        None,
        "1",
        dict.fromkeys(KINDS[2].fields)
        | {
            "a": "x",
            "b": "y",
            "status": "connected",
            "length": 0.0,
            "length_unit": "m",
        },
    )
    assert YamlFile(KINDS[2], f.text()).entries[0][1]["length"] == 0.0
    text = TEXT.replace("  vid: 9\n", "  vid: 9\n  description: null\n")
    assert YamlFile(VLANS, text).entries[1][1]["description"] is None
    assert (
        YamlFile(VLANS, text.replace("null", "'null'")).entries[1][1]["description"]
        == "null"
    )


def test_cable_that_lost_its_device_can_stand_in_the_file():
    f = YamlFile(KINDS[2], "- id: 1\n  a: x\n  status: connected\n")
    assert f.entries[0][1]["b"] is None
    with pytest.raises(Stop):
        YamlFile(KINDS[2], "- a: x\n  status: connected\n")


def test_entry_without_id_finds_the_same_thing_in_netbox():
    f = YamlFile(VLANS, TEXT.replace("- id: 2\n  vid", "- vid"))
    there = {"7": f.entries[1][1]}
    assert f.by_number(there, {"1": {}}, {}).keys() == {"1", "7"}
    assert f.entries[1][0] == "7"


@pytest.mark.parametrize(
    "wrong",
    [
        TEXT.replace(
            "  name: nine\n", "  name: nine\n   status active\n"
        ),  # would become part of the name
        TEXT.replace(
            "  name: nine\n", "  name: nine\n  name: ten\n"
        ),  # YAML would take the last one
        TEXT.replace("  name: nine\n", "  nam: nine\n"),
        TEXT.replace("  name: nine\n", ""),
        TEXT.replace("  vid: 9\n", "  vid: nine\n"),
        TEXT.replace("- id: 2\n", "- id: 1\n"),
        TEXT.replace("- id: 2\n", " - id: 2\n"),
        TEXT.replace("  name: nine\n", "  name: [nine\n"),
        TEXT.replace("  name: nine\n", "  name: nine # x\n"),
        TEXT.replace("  name: nine\n", "  name: nine\n  description: #x\n"),
        TEXT.replace("- id: 2\n", "- id: 2 # x\n"),
        TEXT + "- \n",
        "  - id: 1\n    vid: 1\n    name: one\n    status: active\n",  # valid YAML, but no entry was found
    ],
)
def test_file_that_is_wrong_stops_everything(wrong):
    with pytest.raises(Stop):
        YamlFile(VLANS, wrong)


@pytest.mark.parametrize(
    "kind, line", [(1, "is_pool: yes"), (2, "length_unit: m"), (2, "length: nan")]
)
def test_value_that_is_wrong_stops_everything(kind, line):
    start = (
        "- prefix: 10.0.0.0/8\n  status: active\n",
        "- a: x\n  b: y\n  status: connected\n",
    )[kind - 1]
    YamlFile(KINDS[kind], start)
    with pytest.raises(Stop):
        YamlFile(KINDS[kind], start + f"  {line}\n")
