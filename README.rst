ENGG*4450 Group 9: beets Fork
=============================

This repository is Group 9's fork of beets, the command-line music library
manager, for ENGG*4450 at the University of Guelph (Fall 2026). We fixed two
bugs, in the duplicates and lyrics plugins, and added a new autonumber plugin.
This section explains how to install, set up, run and test it.

**Note:** the original beets README further down says to install beets with
``pip install beets``. That installs the official beets release, which does not
include our changes. Use the steps below instead.

Install
-------

You need Git and uv_. uv installs beets and everything it needs into a virtual
environment inside the project folder, and downloads a supported Python (3.10
to 3.14) if you don't already have one.

Install uv (or see the `uv installation guide`_):

.. code-block:: sh

    # macOS or Linux
    curl -LsSf https://astral.sh/uv/install.sh | sh

    # Windows (PowerShell)
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

Then download this repository and install it:

.. code-block:: sh

    git clone https://github.com/uoguelph-engg4450/F26-Group09-beets.git
    cd F26-Group09-beets
    uv sync --extra lyrics

``uv sync`` creates a ``.venv`` folder with this fork of beets (installed in
editable mode, so it runs the code in this folder), the test and lint tools, and
the extra packages the lyrics plugin needs. Check that it worked:

.. code-block:: sh

    uv run beet version

Put ``uv run`` in front of every ``beet`` and ``pytest`` command in this README.
It runs the command inside the virtual environment.

.. _uv: https://docs.astral.sh/uv/

.. _uv installation guide: https://docs.astral.sh/uv/getting-started/installation/

Set Up
------

beets reads its settings from a ``config.yaml`` file. To see where that file
goes on your computer, run:

.. code-block:: sh

    uv run beet config -p

Create that file and add the settings below. They keep the test library in its
own folder and turn on the three plugins we changed:

.. code-block:: yaml

    directory: ~/beets-demo/music
    library: ~/beets-demo/library.db

    plugins: duplicates lyrics autonumber

    duplicates:
        tiebreak:
            items: [lossless, bitrate]

``lossless`` is not a real beets field. It is there on purpose: before our fix,
this setting made ``beet duplicates`` crash.

Run ``uv run beet version`` again. Its last line should now list the
autonumber, duplicates and lyrics plugins.

Run beets
---------

Add some music to the test library. ``-A`` imports the files as they are,
without looking them up online. beets copies them into the ``directory`` folder
and leaves the originals alone.

.. code-block:: sh

    uv run beet import -A path/to/some/music
    uv run beet ls

Then try each change. Replace ``album:Downloads`` and ``artist:Bonobo`` with
queries that match your own music.

.. code-block:: sh

    # autonumber: preview new track numbers for an album, sorted by title
    uv run beet autonumber --pretend album:Downloads title+

    # autonumber: number the tracks for real (asks before saving)
    uv run beet autonumber album:Downloads title+

    # duplicates: list songs that share an artist and title, with format
    # and bitrate; the higher bitrate copy is listed first
    uv run beet duplicates -k artist -k title -F -f '$format $bitrate'

    # lyrics: fetch and print lyrics for an artist's songs
    uv run beet lyrics -p artist:Bonobo

The lyrics fix only matters when a site blocks beets, which can't be triggered
on demand, so the tests below check it with simulated redirects instead.

Run the Tests
-------------

These tests run offline and need no music files or configuration. From the
project folder:

.. code-block:: sh

    # tests for everything we changed
    uv run pytest test/plugins/test_autonumber.py test/plugins/test_duplicates.py test/plugins/test_lyrics.py

    # only the regression tests for the two bug fixes (2 + 6 = 8 tests)
    uv run pytest test/plugins/test_duplicates.py -k tiebreak
    uv run pytest test/plugins/test_lyrics.py -k redirect

    # autonumber tests with a line-by-line coverage report
    uv run pytest test/plugins/test_autonumber.py --cov=beetsplug.autonumber --cov-report=term-missing

    # the full beets test suite
    uv run pytest

Some lyrics tests are reported as skipped. That is expected: they contact real
lyrics websites, so beets only runs them when the environment variable
``LYRICS_UPDATED`` is ``true``, which its CI sets when the lyrics code changes.


Original beets README
---------------------

Everything below is the README from the upstream beets project, unchanged.

.. image:: https://img.shields.io/pypi/v/beets.svg
    :target: https://pypi.python.org/pypi/beets

.. image:: https://img.shields.io/codecov/c/github/beetbox/beets.svg
    :target: https://app.codecov.io/github/beetbox/beets

.. image:: https://img.shields.io/github/actions/workflow/status/beetbox/beets/ci.yaml
    :target: https://github.com/beetbox/beets/actions

.. image:: https://repology.org/badge/tiny-repos/beets.svg
    :target: https://repology.org/project/beets/versions

beets
=====

Beets is the media library management system for obsessive music geeks.

The purpose of beets is to get your music collection right once and for all. It
catalogs your collection, automatically improving its metadata as it goes. It
then provides a suite of tools for manipulating and accessing your music.

Here's an example of beets' brainy tag corrector doing its thing:

::

    $ beet import ~/music/ladytron
    Tagging:
        Ladytron - Witching Hour
    (Similarity: 98.4%)
     * Last One Standing      -> The Last One Standing
     * Beauty                 -> Beauty*2
     * White Light Generation -> Whitelightgenerator
     * All the Way            -> All the Way...

Because beets is designed as a library, it can do almost anything you can
imagine for your music collection. Via plugins_, beets becomes a panacea:

- Fetch or calculate all the metadata you could possibly need: `album art`_,
  lyrics_, genres_, tempos_, ReplayGain_ levels, or `acoustic fingerprints`_.
- Get metadata from MusicBrainz_, Discogs_, and Beatport_. Or guess metadata
  using songs' filenames or their acoustic fingerprints.
- `Transcode audio`_ to any format you like.
- Check your library for `duplicate tracks and albums`_ or for `albums that are
  missing tracks`_.
- Clean up crufty tags left behind by other, less-awesome tools.
- Embed and extract album art from files' metadata.
- Browse your music library graphically through a Web browser and play it in any
  browser that supports `HTML5 Audio`_.
- Analyze music files' metadata from the command line.
- Listen to your library with a music player that speaks the MPD_ protocol and
  works with a staggering variety of interfaces.

If beets doesn't do what you want yet, `writing your own plugin`_ is shockingly
simple if you know a little Python.

.. _acoustic fingerprints: https://beets.readthedocs.org/page/plugins/chroma.html

.. _album art: https://beets.readthedocs.org/page/plugins/fetchart.html

.. _albums that are missing tracks: https://beets.readthedocs.org/page/plugins/missing.html

.. _beatport: https://www.beatport.com

.. _discogs: https://www.discogs.com/

.. _duplicate tracks and albums: https://beets.readthedocs.org/page/plugins/duplicates.html

.. _genres: https://beets.readthedocs.org/page/plugins/lastgenre.html

.. _html5 audio: https://html.spec.whatwg.org/multipage/media.html#the-audio-element

.. _lyrics: https://beets.readthedocs.org/page/plugins/lyrics.html

.. _mpd: https://www.musicpd.org/

.. _musicbrainz: https://musicbrainz.org/

.. _musicbrainz music collection: https://musicbrainz.org/doc/Collections/

.. _plugins: https://beets.readthedocs.org/page/plugins/

.. _replaygain: https://beets.readthedocs.org/page/plugins/replaygain.html

.. _tempos: https://beets.readthedocs.org/page/plugins/acousticbrainz.html

.. _transcode audio: https://beets.readthedocs.org/page/plugins/convert.html

.. _writing your own plugin: https://beets.readthedocs.org/page/dev/plugins/index.html

Install
-------

You can install beets by typing ``pip install beets`` or directly from Github
(see details here_). Beets has also been packaged in the `software
repositories`_ of several distributions. Check out the `Getting Started`_ guide
for more information.

.. _getting started: https://beets.readthedocs.org/page/guides/main.html

.. _here: https://beets.readthedocs.io/en/latest/faq.html#run-the-latest-source-version-of-beets

.. _software repositories: https://repology.org/project/beets/versions

Contribute
----------

Thank you for considering contributing to ``beets``! Whether you're a programmer
or not, you should be able to find all the info you need at CONTRIBUTING.rst_.

.. _contributing.rst: https://github.com/beetbox/beets/blob/master/CONTRIBUTING.rst

Read More
---------

Learn more about beets at `its Web site`_. Follow `@b33ts`_ on Mastodon for news
and updates.

.. _@b33ts: https://fosstodon.org/@beets

.. _its web site: https://beets.io/

Contact
-------

- Encountered a bug you'd like to report? Check out our `issue tracker`_!

  - If your issue hasn't already been reported, please `open a new ticket`_ and
    we'll be in touch with you shortly.
  - If you'd like to vote on a feature/bug, simply give a :+1: on issues you'd
    like to see prioritized over others.
  - Need help/support, would like to start a discussion, have an idea for a new
    feature, or would just like to introduce yourself to the team? Check out
    `GitHub Discussions`_!

.. _github discussions: https://github.com/beetbox/beets/discussions

.. _issue tracker: https://github.com/beetbox/beets/issues

.. _open a new ticket: https://github.com/beetbox/beets/issues/new/choose

Authors
-------

Beets is by `Adrian Sampson`_ with a supporting cast of thousands.

.. _adrian sampson: https://www.cs.cornell.edu/~asampson/
