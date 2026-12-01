AutoNumber Plugin
=================

The ``autonumber`` plugin numbers a group of tracks in an order you choose. It
is useful for music that has no track numbers, such as songs saved from
SoundCloud or YouTube, which beets cannot match against MusicBrainz. The
:ref:`modify-cmd` command can set a field, but it gives every track the same
value, so it cannot number tracks in sequence.

Usage
-----

Enable the ``autonumber`` plugin in your configuration (see
:ref:`using-plugins`), then run:

::

    beet autonumber [options] QUERY [SORT]

The query picks the tracks, and an optional sort term at the end sets the order
they are numbered in. Sort terms work the same as in :ref:`list-cmd`: a field
name followed by ``+`` for ascending or ``-`` for descending. For example, to
number a folder of downloads in the order you added them:

::

    $ beet autonumber 'path:~/soundcloud' added+
    Numbering 3 tracks.
    DJ Shadow - Downloads - Midnight in a Perfect World
      track: 00 -> 01
    Burial - Downloads - Archangel
      track: 00 -> 02
    Bonobo - Downloads - Kerala
      track: 00 -> 03
    Really number? (Yes/no/select)

Nothing is saved until you answer. Answer ``y`` to save every change, ``n`` to
cancel, or ``s`` to go through the tracks one by one and choose which to keep.
Tracks that already have the right number are skipped.

If you leave out the sort term, the ``sort`` option below is used, which numbers
tracks in the order they were added to the library unless you change it. If no
track has the sort field you give (for example, a typo such as ``titel+``), the
command stops with an error and nothing is changed.

Command-Line Options
--------------------

- ``-s N``, ``--start=N``: Number for the first track. The rest count up from
  it. Must be 1 or more.
- ``-t N``, ``--total=N``: Also set the track total of every track to ``N``. It
  must be at least the last number given out.
- ``-p``, ``--pretend``: Show the new numbers without saving anything.
- ``-y``, ``--yes``: Save without asking for confirmation.
- ``-w``, ``--write`` and ``-W``, ``--nowrite``: Write, or don't write, the new
  numbers into the files' tags. The default follows the ``import.write``
  setting.
- ``-m``, ``--move`` and ``-M``, ``--nomove``: Move, or don't move, files whose
  path depends on the track number (for example with the default ``$track
  $title`` path format). By default files are moved when the importer is set to
  move or copy files, as with :ref:`modify-cmd`.

Options given on the command line override the configuration below.

Configuration
-------------

To configure the plugin, make an ``autonumber:`` section in your configuration
file. The available options are:

- **start**: Number given to the first track. Default: ``1``.
- **sort**: Sort term used when the query has none, such as ``title+``. Default:
  ``added+``.
- **total**: Track total to set on every numbered track. ``0`` leaves the track
  total unchanged. Default: ``0``.

For example, to number tracks by title unless you give another sort term:

.. code-block:: yaml

    autonumber:
        sort: title+

Errors
------

The command stops without saving anything when:

- no tracks match the query,
- no matching track has the sort field (usually a typo, such as ``titel+``),
- the start number or total is 0 or negative, or
- the total is smaller than the last number that would be given out.
