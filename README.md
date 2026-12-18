# Biblelator

[![Python checks](https://github.com/Freely-Given-org/Biblelator/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Freely-Given-org/Biblelator/actions/workflows/checks.yml)
[![PyPI version](https://img.shields.io/pypi/v/Biblelator)](https://pypi.org/project/Biblelator/)
[![Python version](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2FFreely-Given-org%2FBiblelator%2Fmain%2Fpyproject.toml&label=python)](https://github.com/Freely-Given-org/Biblelator/blob/main/pyproject.toml)
[![Licence](https://img.shields.io/github/license/Freely-Given-org/Biblelator?label=licence)](https://github.com/Freely-Given-org/Biblelator/blob/main/LICENSE)

A (hackable) multi-window Bible editor written in Python with Tkinter

See https://Freely-Given.org/Software/Biblelator

## Getting started

Biblelator requires Python 3.12+ with Tkinter. (Tkinter is included with most Python installs, but Debian and Ubuntu have it in a separate package: `sudo apt install python3-tk`.)

```bash
# Install from PyPI (older versions there don't work with the current BibleOrgSys)
python3 -m pip install "Biblelator>=0.1.0"

# Start the program
Biblelator

# View the command line options
Biblelator --help
```

The other programs included are `BiblelatorSettingsEditor`, `BOSManager` (for inspecting Bible Organisational Systems), and `SwordManager` (for viewing and downloading [Sword](https://crosswire.org/sword/index.jsp) modules).
All three are at various stages of incompleteness.

### Working on the code

Biblelator uses [uv](https://docs.astral.sh/uv/) for project management, and expects the [BibleOrgSys](https://github.com/Freely-Given-org/BibleOrgSys) folder to be next to this one. (Building its Rust extensions needs [Rust](https://www.rust-lang.org/tools/install).)

```bash
git clone https://github.com/Freely-Given-org/BibleOrgSys.git
git clone https://github.com/Freely-Given-org/Biblelator.git
cd Biblelator
uv run Biblelator
```

See [Publishing.md](https://github.com/Freely-Given-org/Biblelator/blob/main/Documentation/Publishing.md) for how the package is tested and published to PyPI.

## Settings

Biblelator reads or creates a `BiblelatorData` folder in your home folder.
Log files are stored in a subfolder there and may be useful for reporting errors.

Because some Bible users need to remain anonymous, Biblelator defaults to no internet use.
However this reduces functionality, so most users will want to run the program once,
then close it and edit the `Biblelator.ini` file created in the `BiblelatorData/BiblelatorSettings` folder
to change `internetAccess` to `Enabled`.
While there, you might as well update `currentUserName` and the other entries under `[Users]`.

## Introduction

Biblelator was used daily by the developer as a production Bible editor for a few years
from February 2016 as an alternative to Paratext for editing Paratext USFM Bible files
(on Ubuntu Linux).
The first alpha release (v0.30) was advertised in mid-March 2016.

By including the [Bible Organisational System](https://github.com/Freely-Given-org/BibleOrgSys) (BibleOrgSys), Biblelator is able
to display most unencrypted Bibles that you have on your computer as translation
resources, and is also able to export Bibles into a large number of formats.

No memory or speed optimisations have been applied to make Biblelator run more efficiently yet —
the focus is still on experimentation and adding features.

Biblelator is developed and tested on Linux (Ubuntu) but should also run on Windows and macOS (although not so well tested).

## Known limitations

- The paths for resources such as Hebrew and Greek lexicons are hard-coded.
- On Linux, Tk 8.6 and 9.0 don't display right-to-left text in the correct order. Biblelator reverses the Hebrew in some windows to work around this, but not in the edit windows.

## Documentation

See the [Documentation](https://github.com/Freely-Given-org/Biblelator/tree/main/Documentation) folder, including
[Installation](https://github.com/Freely-Given-org/Biblelator/blob/main/Documentation/Installation.md),
[Getting Started](https://github.com/Freely-Given-org/Biblelator/blob/main/Documentation/GettingStarted.md),
[Keyboard Shortcuts](https://github.com/Freely-Given-org/Biblelator/blob/main/Documentation/KeyboardShortcuts.md),
[Development Principles](https://github.com/Freely-Given-org/Biblelator/blob/main/Documentation/DevelopmentPrinciples.md),
and [For Programmers](https://github.com/Freely-Given-org/Biblelator/blob/main/Documentation/ForProgrammers.md).

## Licence

Biblelator is licensed under the [Mozilla Public License 2.0](https://github.com/Freely-Given-org/Biblelator/blob/main/LICENSE).
(Versions up to 0.0.8 were licensed under the GPLv3.)
