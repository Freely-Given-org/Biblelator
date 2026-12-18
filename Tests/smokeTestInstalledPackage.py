#!/usr/bin/env python3
# -\*- coding: utf-8 -\*-
# SPDX-License-Identifier: MPL-2.0
#
# smokeTestInstalledPackage.py
#
# Check that the installed Biblelator package can be imported and its programs started
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""
Check that the installed Biblelator package can be imported and its programs started.

This is for testing a built package before it's published to PyPI,
    so it must only find the installed package, not this repository's source files.
Hence run it with Python's -I (isolated) option.

It needs a display, so on a server use xvfb-run, i.e.,
    xvfb-run -a python -I Tests/smokeTestInstalledPackage.py

The programs use a temporary home folder, so your own settings aren't touched.
"""
from importlib import import_module
from importlib.metadata import metadata
import os
from pathlib import Path
import pkgutil
import subprocess
import sys
import tempfile


PROGRAM_NAMES = ( 'Biblelator', 'BiblelatorSettingsEditor', 'BOSManager', 'SwordManager' )
NUM_SECONDS = 15 # A program that's still running after this has started successfully


def checkImports() -> int:
    """
    Import every module, and return the number of them.
    """
    import Biblelator
    if not Path( Biblelator.__file__ ).resolve().is_relative_to( Path( sys.prefix ).resolve() ):
        raise SystemExit( f"Biblelator was loaded from {Biblelator.__file__}, not from {sys.prefix}" )
    moduleNames = [moduleInfo.name for moduleInfo in pkgutil.walk_packages( Biblelator.__path__, 'Biblelator.' )]
    for moduleName in moduleNames: import_module( moduleName )

    from Biblelator.BiblelatorGlobals import DATAFILES_FOLDERPATH
    for filename in ( 'Biblelator.gif', 'BiblelatorLogoSmall.gif' ):
        if not Path( DATAFILES_FOLDERPATH, filename ).is_file(): raise SystemExit( f"{filename} is missing from the package" )
    return len( moduleNames )
# end of checkImports


def checkStarts( programName:str ) -> None:
    """
    Start the program, and fail if it stops by itself.
    """
    programFilepath = Path( sys.executable ).parent.joinpath( programName )
    with tempfile.TemporaryDirectory() as folder:
        environment = os.environ | { 'HOME':folder, 'USERPROFILE':folder }
        with open( Path( folder, 'output.txt' ), 'w+', encoding='utf-8' ) as outputFile:
            process = subprocess.Popen( [programFilepath], cwd=folder, env=environment,
                                        stdin=subprocess.DEVNULL, stdout=outputFile, stderr=subprocess.STDOUT )
            try: process.wait( NUM_SECONDS )
            except subprocess.TimeoutExpired: # Good -- it's still running
                process.terminate(); process.wait()
                outputFile.seek( 0 ); output = outputFile.read()
                if 'Traceback' not in output: return
            else: outputFile.seek( 0 ); output = outputFile.read()
    raise SystemExit( f"{programName} failed:\n{output}" )
# end of checkStarts


if __name__ == '__main__':
    packageMetadata = metadata( 'biblelator' )
    print( 'biblelator', packageMetadata['Version'], packageMetadata['License-Expression'] )
    print( f"Imported all {checkImports()} modules" )
    for programName in PROGRAM_NAMES:
        checkStarts( programName )
        print( f"{programName} starts" )
    print( f"Biblelator works with Python {sys.version.split()[0]} on {sys.platform}" )
# end of smokeTestInstalledPackage.py
