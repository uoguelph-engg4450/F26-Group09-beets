"""Tests for the 'autonumber' plugin (beets issue #3733)."""

from typing import ClassVar

import pytest
from mediafile import MediaFile

from beets.exceptions import UserError
from beets.library import Item
from beets.test.helper import IOMixin, PluginTestHelper
from beets.util import syspath
from beetsplug.autonumber import AutonumberPlugin, TrackNumberer, autonumber_cmd


class TestTrackNumberer:
    """Unit tests for TrackNumberer: no library or files needed.

    Aim for 100% branch coverage of this class:
    pytest test/plugins/test_autonumber.py --cov=beetsplug.autonumber
    --cov-branch --cov-report=term-missing
    """

    @staticmethod
    def make_items(count, **values):
        return [Item(title=f"song {n}", **values) for n in range(count)]

    def test_numbers_from_one_by_default(self):
        """FR4: three items are numbered 1, 2, 3 in the order given."""
        items = self.make_items(3)

        TrackNumberer().number(items)

        assert [i.track for i in items] == [1, 2, 3]

    def test_numbers_from_custom_start(self):
        """FR4 / UC3 A2: start=5 numbers the items 5, 6, 7."""
        items = self.make_items(3)

        TrackNumberer(start=5).number(items)

        assert [i.track for i in items] == [5, 6, 7]

    def test_sets_total_when_given(self):
        """FR5 / UC4: total=10 sets tracktotal on every item."""
        items = self.make_items(3)

        TrackNumberer(total=10).number(items)

        assert [i.tracktotal for i in items] == [10, 10, 10]

    def test_leaves_total_unchanged_when_not_given(self):
        """UC4 A2: no total keeps each item's existing tracktotal."""
        items = self.make_items(3, tracktotal=12)

        TrackNumberer().number(items)

        assert [i.tracktotal for i in items] == [12, 12, 12]

    def test_returns_only_changed_items(self):
        """An item that already has the right number is not returned."""
        items = self.make_items(3)
        items[1].track = 2

        changed = TrackNumberer().number(items)

        assert changed == [items[0], items[2]]

    def test_total_change_alone_counts_as_changed(self):
        """An item whose number is right but total is new is returned."""
        items = self.make_items(1, track=1)

        changed = TrackNumberer(total=4).number(items)

        assert changed == items

    def test_empty_list_returns_empty(self):
        """No items means nothing to number and no error from number()."""
        assert TrackNumberer(total=1).number([]) == []

    @pytest.mark.parametrize("start", [0, -1])
    def test_rejects_non_positive_start(self, start):
        """UC3 E1: start=0 or negative raises UserError."""
        with pytest.raises(UserError, match="start"):
            TrackNumberer(start=start).number(self.make_items(1))

    @pytest.mark.parametrize("total", [0, -3])
    def test_rejects_non_positive_total(self, total):
        """UC4 E1: total=0 or negative raises UserError."""
        with pytest.raises(UserError, match="total"):
            TrackNumberer(total=total).number(self.make_items(1))

    def test_rejects_total_smaller_than_last_number(self):
        """UC4 E2: 5 items from start=1 with total=3 raises UserError."""
        items = self.make_items(5)

        with pytest.raises(UserError, match="smaller than"):
            TrackNumberer(total=3).number(items)

        assert [i.track for i in items] == [0] * 5

    def test_total_equal_to_last_number_is_allowed(self):
        """Boundary of UC4 E2: start=3 with 3 items allows total=5."""
        items = self.make_items(3)

        TrackNumberer(start=3, total=5).number(items)

        assert [i.track for i in items] == [3, 4, 5]


class TestAutonumberCommand(IOMixin, PluginTestHelper):
    """Integration tests: run ``beet autonumber`` on a temporary library."""

    plugin: ClassVar[str] = "autonumber"

    @pytest.fixture(autouse=True)
    def songs(self):
        for title in ("c", "a", "b"):
            self.add_item(title=title, track=0, tracktotal=0)

    def numbers(self):
        """Return the stored track number of each song, keyed by title."""
        return {item.title: item.track for item in self.lib.items()}

    def test_plugin_registers_command(self):
        assert autonumber_cmd in AutonumberPlugin().commands()

    def test_numbers_in_sort_order(self):
        """FR1/FR2: ``autonumber -y title+`` numbers items by title."""
        self.run_command("autonumber", "-y", "-W", "title+")

        assert self.numbers() == {"a": 1, "b": 2, "c": 3}

    def test_descending_sort(self):
        """FR2: a ``-`` sort term numbers in descending order."""
        self.run_command("autonumber", "-y", "-W", "title-")

        assert self.numbers() == {"c": 1, "b": 2, "a": 3}

    def test_query_limits_the_songs(self):
        """FR1: only songs matching the query are numbered."""
        self.run_command("autonumber", "-y", "-W", "title:b")

        assert self.numbers() == {"a": 0, "b": 1, "c": 0}

    def test_uses_configured_default_sort(self):
        """FR3 / UC1 A1: with no sort term, autonumber.sort is used."""
        self.config["autonumber"]["sort"] = "title-"

        self.run_command("autonumber", "-y", "-W")

        assert self.numbers() == {"c": 1, "b": 2, "a": 3}

    def test_sort_term_beats_configured_sort(self):
        """FR3: a sort term on the command line replaces autonumber.sort."""
        self.config["autonumber"]["sort"] = "title-"

        self.run_command("autonumber", "-y", "-W", "title+")

        assert self.numbers() == {"a": 1, "b": 2, "c": 3}

    def test_default_sort_is_date_added(self):
        """FR3 / UC1 A1: with no sort term and no config, sort by added+.

        The artists are chosen so that beets' global ``sort_item``
        (``artist+ album+ disc+ track+``) would give a different order.
        """
        added_and_artist = {
            "a": (100, "Zed"),
            "b": (200, "Yak"),
            "c": (300, "Xen"),
        }
        for item in self.lib.items():
            item.added, item.artist = added_and_artist[item.title]
            item.store()

        self.run_command("autonumber", "-y", "-W")

        assert self.numbers() == {"a": 1, "b": 2, "c": 3}

    def test_unknown_sort_field_is_rejected(self):
        """FR10 / UC1 E3: a misspelled sort field stops with an error."""
        with pytest.raises(UserError, match="titel"):
            self.run_command("autonumber", "-y", "-W", "titel+")

        assert self.numbers() == {"a": 0, "b": 0, "c": 0}

    def test_unknown_configured_sort_field_is_rejected(self):
        """FR10 / UC5 E1: a misspelled autonumber.sort is also rejected."""
        self.config["autonumber"]["sort"] = "titel+"

        with pytest.raises(UserError, match="titel"):
            self.run_command("autonumber", "-y", "-W")

        assert self.numbers() == {"a": 0, "b": 0, "c": 0}

    def test_sort_field_on_some_songs_is_accepted(self):
        """FR2: a flexible field that only some songs have is still valid."""
        item = self.lib.items("title:b").get()
        item["mood"] = "happy"
        item.store()

        self.run_command("autonumber", "-y", "-W", "mood-", "title+")

        assert self.numbers() == {"b": 1, "a": 2, "c": 3}

    def test_uses_configured_start(self):
        """UC5: autonumber.start is used when --start is not given."""
        self.config["autonumber"]["start"] = 10

        self.run_command("autonumber", "-y", "-W", "title+")

        assert self.numbers() == {"a": 10, "b": 11, "c": 12}

    def test_command_line_overrides_config(self):
        """UC5 A2: --start beats the configured start value."""
        self.config["autonumber"]["start"] = 10

        self.run_command("autonumber", "-y", "-W", "--start", "2", "title+")

        assert self.numbers() == {"a": 2, "b": 3, "c": 4}

    def test_total_from_command_line(self):
        """FR5 / UC4: --total sets tracktotal on every song."""
        self.run_command("autonumber", "-y", "-W", "--total", "3")

        assert {i.tracktotal for i in self.lib.items()} == {3}

    def test_total_from_config(self):
        """UC5: autonumber.total is used when --total is not given."""
        self.config["autonumber"]["total"] = 7

        self.run_command("autonumber", "-y", "-W")

        assert {i.tracktotal for i in self.lib.items()} == {7}

    def test_pretend_saves_nothing(self):
        """FR7 / UC2: --pretend prints the changes and stores nothing."""
        output = self.run_with_output("autonumber", "-p", "title+")

        assert "track: 00 -> 01" in output
        assert self.numbers() == {"a": 0, "b": 0, "c": 0}

    def test_confirm_yes_saves(self):
        """FR6: answering yes at the prompt saves the new numbers."""
        self.io.addinput("y")

        self.run_command("autonumber", "-W", "title+")

        assert self.numbers() == {"a": 1, "b": 2, "c": 3}

    def test_confirm_no_saves_nothing(self):
        """FR6 / UC1 A5: answering no leaves every item unchanged."""
        self.io.addinput("n")

        self.run_command("autonumber", "-W", "title+")

        assert self.numbers() == {"a": 0, "b": 0, "c": 0}

    def test_select_some(self):
        """FR6 / UC1 A4: selecting some items saves only those."""
        for answer in ("s", "y", "n", "y"):
            self.io.addinput(answer)

        self.run_command("autonumber", "-W", "title+")

        assert self.numbers() == {"a": 1, "b": 0, "c": 3}

    def test_nothing_to_change(self):
        """Songs that already have the right numbers are left alone."""
        self.run_command("autonumber", "-y", "-W", "title+")

        output = self.run_with_output("autonumber", "-y", "-W", "title+")

        assert "No changes to make." in output

    def test_no_matching_items(self):
        """FR10 / UC1 E2: a query with no matches raises UserError."""
        with pytest.raises(UserError, match="No matching"):
            self.run_command("autonumber", "-y", "title:zzz")

    def test_invalid_start_from_command_line(self):
        """FR10 / UC3 E1: --start 0 raises UserError and saves nothing."""
        with pytest.raises(UserError, match="start"):
            self.run_command("autonumber", "-y", "--start", "0")

        assert self.numbers() == {"a": 0, "b": 0, "c": 0}

    def test_total_too_small_from_command_line(self):
        """FR10 / UC4 E2: a total below the last number saves nothing."""
        with pytest.raises(UserError, match="smaller than"):
            self.run_command("autonumber", "-y", "--total", "2")

        assert self.numbers() == {"a": 0, "b": 0, "c": 0}

    def test_writes_tags_to_file(self):
        """FR8: with writing on, the file's tags get the new number."""
        item = self.add_item_fixture(title="real file", track=0)

        self.run_command("autonumber", "-y", "-w", "title:real")

        assert MediaFile(syspath(item.path)).track == 1
