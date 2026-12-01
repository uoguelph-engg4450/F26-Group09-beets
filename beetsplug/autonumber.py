"""Number a group of tracks in a chosen sort order (beets issue #3733).

Example::

    beet autonumber 'path:~/soundcloud' added+
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from beets import config, ui
from beets.dbcore.sort import NullSort
from beets.exceptions import UserError
from beets.library import Item
from beets.library.queries import parse_query_parts
from beets.plugins import BeetsPlugin

if TYPE_CHECKING:
    from collections.abc import Sequence

    from beets.library import Library


class AutonumberCLIOpts(Protocol):
    start: int | None
    total: int | None
    pretend: bool
    yes: bool
    write: bool | None
    move: bool | None


class TrackNumberer:
    """Assign consecutive track numbers to items in the order given.

    Kept free of library and UI code so it can be unit tested on its own.
    This is the class chosen for 100% white-box coverage.
    """

    def __init__(self, start: int = 1, total: int | None = None) -> None:
        self.start = start
        self.total = total

    def validate(self, count: int) -> None:
        """Raise ``UserError`` if the start or total is invalid.

        Covers UC3 E1 (bad start) and UC4 E1-E2 (bad or too-small total).
        """
        if self.start < 1:
            raise UserError(
                f"start must be a positive number, not {self.start}"
            )
        if self.total is None:
            return
        if self.total < 1:
            raise UserError(
                f"total must be a positive number, not {self.total}"
            )
        last = self.start + count - 1
        if self.total < last:
            raise UserError(
                f"total {self.total} is smaller than the last track "
                f"number {last}"
            )

    def number(self, items: Sequence[Item]) -> list[Item]:
        """Set ``track`` (and ``tracktotal``) on each item, in memory only.

        Returns the items whose values actually changed. Nothing is saved
        here; saving happens only after the user approves (FR6, FR8).
        """
        self.validate(len(items))
        changed = []
        for index, item in enumerate(items):
            new_values = {"track": self.start + index}
            if self.total is not None:
                new_values["tracktotal"] = self.total
            if any(item.get(k) != v for k, v in new_values.items()):
                item.update(new_values)
                changed.append(item)
        return changed


def build_query(args: list[str]) -> list[str]:
    """Add the configured default sort when the query has no sort term."""
    default_sort = config["autonumber"]["sort"].as_str()
    _, sort = parse_query_parts(args, Item)
    if default_sort and isinstance(sort, NullSort):
        return [*args, *default_sort.split()]
    return args


def check_sort_fields(query_args: list[str], items: Sequence[Item]) -> None:
    """Raise ``UserError`` for a sort field that none of the tracks has.

    beets accepts any sort field name, so a typo such as ``titel+`` would
    otherwise number the tracks in an arbitrary order (UC1 E3).
    """
    _, sort = parse_query_parts(query_args, Item)
    for field in sorted(sort.field_names):
        if not any(field in item for item in items):
            raise UserError(f"unknown sort field: {field}")


def build_numberer(opts: AutonumberCLIOpts) -> TrackNumberer:
    """Take start and total from the command line, else from the config."""
    start = opts.start
    if start is None:
        start = config["autonumber"]["start"].get(int)
    total = opts.total
    if total is None:
        total = config["autonumber"]["total"].get(int) or None
    return TrackNumberer(start, total)


def autonumber_func(
    lib: Library, opts: AutonumberCLIOpts, args: list[str]
) -> None:
    """Run ``beet autonumber [options] QUERY [SORT]``."""
    numberer = build_numberer(opts)
    query_args = build_query(args)
    items = list(lib.items(query_args))
    if not items:
        raise UserError("No matching tracks to number.")
    check_sort_fields(query_args, items)

    ui.print_(f"Numbering {len(items)} tracks.")
    changed = numberer.number(items)
    for item in changed:
        ui.show_model_changes(item)
    if not changed:
        ui.print_("No changes to make.")
        return
    if opts.pretend:
        return

    selected: Sequence[Item] = changed
    if not opts.yes:
        selected = ui.input_select_objects(
            "Really number", changed, ui.show_model_changes
        )

    write = ui.should_write(opts.write)
    move = ui.should_move(opts.move)
    with lib.transaction():
        for item in selected:
            item.try_sync(write, move)


autonumber_cmd = ui.Subcommand(
    "autonumber", help="number tracks in a chosen sort order"
)
autonumber_cmd.parser.add_option(
    "-s",
    "--start",
    type="int",
    default=None,
    help="number for the first track (default: 1)",
)
autonumber_cmd.parser.add_option(
    "-t",
    "--total",
    type="int",
    default=None,
    help="also set the track total to this value",
)
autonumber_cmd.parser.add_option(
    "-p",
    "--pretend",
    action="store_true",
    default=False,
    help="show the new numbers without saving them",
)
autonumber_cmd.parser.add_option(
    "-y", "--yes", action="store_true", help="skip confirmation"
)
autonumber_cmd.parser.add_option(
    "-w",
    "--write",
    action="store_true",
    default=None,
    help="write new numbers to files' tags (default)",
)
autonumber_cmd.parser.add_option(
    "-W",
    "--nowrite",
    action="store_false",
    dest="write",
    help="don't write tags to files",
)
autonumber_cmd.parser.add_option(
    "-m",
    "--move",
    action="store_true",
    dest="move",
    help="move files in the library directory",
)
autonumber_cmd.parser.add_option(
    "-M",
    "--nomove",
    action="store_false",
    dest="move",
    help="don't move files in library",
)
autonumber_cmd.func = autonumber_func


class AutonumberPlugin(BeetsPlugin):
    """Adds the ``autonumber`` command."""

    def __init__(self) -> None:
        super().__init__()
        # UC5 defaults. total 0 means "leave tracktotal unchanged".
        # The default sort is set here, not left to beets' global sort_item,
        # which orders by the old track numbers we are replacing.
        self.config.add({"start": 1, "sort": "added+", "total": 0})

    def commands(self) -> list[ui.Subcommand]:
        return [autonumber_cmd]
