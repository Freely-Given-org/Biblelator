#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-License-Identifier: MPL-2.0
#
# CSVEditWindow.py
#
# The edit windows for Biblelator CSV table editing
#
# Copyright (C) 2020-2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+Biblelator@gmail.com>
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""
A general window with one text box that has full editing functions,
    i.e., load, save, save-as, font resizing, etc.

The add-on can be used to build other editing windows.
"""
from curses.ascii import isdigit
from gettext import gettext as _
import os.path
import logging
import shutil
from datetime import datetime
from collections import defaultdict

import tkinter as tk
from tkinter import font
from tkinter.filedialog import asksaveasfilename
from tkinter.ttk import Frame, Scrollbar, Button, Label, Entry, Style

# BibleOrgSys imports
from BibleOrgSys import BibleOrgSysGlobals
from BibleOrgSys.BibleOrgSysGlobals import fnPrint, vPrint, dPrint
from BibleOrgSys.Reference.VerseReferences import SimpleVerseKey
from BibleOrgSys.Reference.BibleOrganisationalSystems import BibleOrganisationalSystem
import bos_books_codes_py

# Biblelator imports
if __name__ == '__main__':
    import sys
    aboveAboveFolderpath = os.path.dirname( os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )
    if aboveAboveFolderpath not in sys.path:
        sys.path.insert( 0, aboveAboveFolderpath )
from Biblelator import BiblelatorGlobals
from Biblelator.BiblelatorGlobals import APP_NAME, makeSafeProgramName, tkSTART, tkBREAK, DEFAULT, \
                                DATA_SUBFOLDER_NAME, BIBLE_GROUP_CODES
from Biblelator.Widgets.WrappingLabel import WrappingLabel
from Biblelator.Dialogs.BiblelatorSimpleDialogs import showError, showInfo
from Biblelator.Dialogs.BiblelatorDialogs import YesNoDialog, OkCancelDialog
from Biblelator.Windows.TextBoxes import BEntry, CustomText, TRAILING_SPACE_SUBSTITUTE, MULTIPLE_SPACE_SUBSTITUTE, \
                                DOUBLE_SPACE_SUBSTITUTE, ALL_POSSIBLE_SPACE_CHARS
from Biblelator.Windows.ChildWindows import ChildWindow, BibleWindowAddon
from Biblelator.Helpers.AutocorrectFunctions import setDefaultAutocorrectEntries # setAutocorrectEntries
from Biblelator.Helpers.AutocompleteFunctions import getCharactersBeforeCursor, \
                                getWordCharactersBeforeCursor, getCharactersAndWordBeforeCursor, \
                                getWordBeforeSpace, addNewAutocompleteWord, acceptAutocompleteSelection


LAST_MODIFIED_DATE = '2026-12-18' # by Claude for RJH
SHORT_PROGRAM_NAME = "BiblelatorCSVEditWindow"
PROGRAM_NAME = "Biblelator CSV Edit Window"
PROGRAM_VERSION = '0.48'
PROGRAM_NAME_VERSION = f'{PROGRAM_NAME} v{PROGRAM_VERSION}'

DEBUGGING_THIS_MODULE = False


REFRESH_TITLE_TIME = 991999 # msecs
CHECK_DISK_CHANGES_TIME = 33444 # msecs
NO_TYPE_TIME = 6000 # msecs
NUM_AUTOCOMPLETE_POPUP_LINES = 6
MAX_PSEUDOVERSES = 200 # In non-books or non-chapters (like introductions) -- what should this really be?


class CollationRowFrame( Frame ):
    """
    Class to display the CNTR Collation table CSV rows before or after the current row.

    It only displays a vital subset of the row data.
    """
    def __init__( self, parent ) -> None:
        """
        Create the widgets.
        """
        # fnPrint( DEBUGGING_THIS_MODULE, "CollationRowFrame.__init__()" )
        self.parent = parent
        super().__init__( parent )

        self.rowNumberLabel = Label( self, relief=tk.SUNKEN )
        self.referenceLabel = Label( self, relief=tk.SUNKEN )
        self.wordNumberLabel = Label( self, relief=tk.SUNKEN )
        self.medievalLabel = Label( self, relief=tk.SUNKEN, style='GreekWord.TLabel' )
        self.probabilityLabel = Label( self, relief=tk.SUNKEN )
        self.glossPreLabel = Label( self, relief=tk.SUNKEN, width=8 )
        self.glossHelperLabel = Label( self, relief=tk.SUNKEN, width=15 )
        self.glossWordLabel = Label( self, relief=tk.SUNKEN, width=10, style='GlossWord.TLabel' )
        self.glossPostLabel = Label( self, relief=tk.SUNKEN, width=8 )
        self.glossPunctLabel = Label( self, relief=tk.SUNKEN, width=4 )
        self.glossCapsLabel = Label( self, relief=tk.SUNKEN, width=3 )
        self.glossOrderLabel = Label( self, relief=tk.SUNKEN, width=4 )
        self.glossInsertLabel = Label( self, relief=tk.SUNKEN, width=4 )

        padX, padY = 2, 2
        self.rowNumberLabel.pack( side=tk.LEFT, padx=padX, pady=padY )
        self.referenceLabel.pack( side=tk.LEFT, padx=padX, pady=padY )
        self.wordNumberLabel.pack( side=tk.LEFT, padx=padX, pady=padY )
        self.medievalLabel.pack( side=tk.LEFT, padx=padX, pady=padY )
        self.probabilityLabel.pack( side=tk.LEFT, padx=padX, pady=padY )
        self.glossPreLabel.pack( side=tk.LEFT, fill=tk.X, padx=padX, pady=padY )
        self.glossHelperLabel.pack( side=tk.LEFT, fill=tk.X, padx=padX, pady=padY )
        self.glossWordLabel.pack( side=tk.LEFT, fill=tk.X, expand=tk.YES, padx=padX, pady=padY )
        self.glossPostLabel.pack( side=tk.LEFT, fill=tk.X, padx=padX, pady=padY )
        self.glossPunctLabel.pack( side=tk.LEFT, padx=padX, pady=padY )
        self.glossCapsLabel.pack( side=tk.LEFT, padx=padX, pady=padY )
        self.glossOrderLabel.pack( side=tk.LEFT, padx=padX, pady=padY )
        self.glossInsertLabel.pack( side=tk.LEFT, padx=padX, pady=padY )
    # end of CollationRowFrame.__init__ function


    def fill( self, rowNumber:int, rowData:list[str]|None ) -> None:
        """
        """
        # fnPrint( DEBUGGING_THIS_MODULE, f"CollationRowFrame.fill( {rowNumber}, {str(rowData)[:100]}… )" )

        if rowData is None:
            self.rowNumberLabel['text'] = ''
            self.referenceLabel['text'] = ''
            self.wordNumberLabel['text'] = ''
            self.medievalLabel['text'] = ''
            self.probabilityLabel['text'] = ''
            self.glossPreLabel['text'] = ''
            self.glossHelperLabel['text'] = ''
            self.glossWordLabel['text'] = ''
            self.glossPostLabel['text'] = ''
            self.glossPunctLabel['text'] = ''
            self.glossCapsLabel['text'] = ''
            self.glossOrderLabel['text'] = ''
            self.glossInsertLabel['text'] = ''

        else:
            self.rowNumberLabel['text'] = rowNumber
            self.referenceLabel['text'] = f"{rowData[self.parent.collationIdColumnNumber][2:5].lstrip('0')}:{rowData[self.parent.collationIdColumnNumber][5:8].lstrip('0')}"
            self.wordNumberLabel['text'] = f"{rowData[self.parent.collationIdColumnNumber][8:].lstrip('0')}"
            self.medievalLabel['text'] = rowData[self.parent.medievalColumnNumber]
            self.probabilityLabel['text'] = rowData[self.parent.probabilityColumnNumber]
            self.glossPreLabel['text'] = rowData[self.parent.glossPreColumnNumber]
            self.glossHelperLabel['text'] = rowData[self.parent.glossHelperColumnNumber]
            self.glossWordLabel['text'] = rowData[self.parent.glossWordColumnNumber]
            self.glossPostLabel['text'] = rowData[self.parent.glossPostColumnNumber]
            self.glossPunctLabel['text'] = rowData[self.parent.glossPunctColumnNumber]
            self.glossCapsLabel['text'] = rowData[self.parent.glossCapsColumnNumber]
            self.glossOrderLabel['text'] = rowData[self.parent.glossOrderColumnNumber]
            self.glossInsertLabel['text'] = rowData[self.parent.glossInsertColumnNumber]
    # end of CollationRowFrame.fill function
# end of CollationRowFrame class


# The following is specific to the SR GNT -- code copied from CNTR-GNT/Scripts/cross_check_and_file_export.py
def adjustLemma(given_lemma:str, given_greekWord:str) -> str:
    """
    We need the actual Greek word as well
        because the rough breathing is not indicated on the given_lemma form.
    """
    # print(f"adjustLemma({given_lemma=}, {given_greekWord=})…")
    if not given_lemma or not given_greekWord: return given_lemma

    adjusted_lemma = given_lemma.replace('h','ē').replace('w','ō').replace('q','th').replace('gg','ŋg').replace('y','ps').replace('c','χ') # .replace('f','ph')
    # Gloss word 'the' appears with 37 Greek words: {'τοὺς': 724, 'τὸν': 1247, 'ὁ': 1930, 'τῆς': 1006, 'τὴν': 1313, 
    #       'αἱ': 130, 'τοῦ': 1720, 'ἡ': 813, 'τὸ': 1477, 'τῶν': 1158, 'τῇ': 690, 'τοῖς': 619, 'τὰ': 802, 'οἱ': 1029, 
    #       'τὰς': 310, 'τῷ': 955, 'ταῖς': 177, 'τοῦς': 2, 'τόν': 4, 'τῶ': 1, 'τῆν': 1, 'τό': 5, 'τοὺ': 1, 'ἠ': 1, 
    #       'τὴς': 2, 'οἳ': 4, 'του': 1, 'ἧ': 1, 'οἷ': 1, 'τὴ': 2, 'οἵ': 4, 'ᾧ': 1, 'τά': 2, 'ἥ': 3, 'τήν': 3, 'ὅ': 3, 'ἃ': 5}
    if given_lemma == 'o' \
    and given_greekWord in ('ὁ','τοῦ','τὸ','τὸν','τῶν','τὴν','τῆς','οἱ','τῷ','τοὺς','ἡ','τῇ','τοῖς','τὰ','τὰς','αἱ','ταῖς','τοῦς','τό',
                'τόν','τῶ','τῆν','τοὺ','ἠ','τὴς','οἳ','του','ἧ','οἷ','τὴ','οἵ','ᾧ','τά','ἥ','τήν','ὅ','ἃ'):
        adjusted_lemma = 'ho' # article
    elif given_lemma == 'os' \
    and given_greekWord in ('ὃς','ὁ','ἃ','ἡ','οὓς','οἱ','οἳ','αἳ','ὅς','ἣ','ὃν','οἷς','αἱ','ὃ','ὅ','οἵ','οὖ','οὗ'):
        adjusted_lemma = 'hos' # relative pronoun
    elif given_greekWord[0] in 'ἁἅἑἡἣἧἵὁὅὃὑὡὥὧᾧ' \
    or given_greekWord.startswith('αἷ') \
    or given_greekWord.startswith('οἱ') or given_greekWord.startswith('οἷ') \
    or given_greekWord.startswith('οὓ') or given_greekWord.startswith('οὗ') or given_greekWord.startswith('οὕ') \
    or given_greekWord.startswith('υἱ'):
        adjusted_lemma = f'h{adjusted_lemma}'
    elif given_greekWord[0] in 'ἙἝὙ':
        adjusted_lemma = f'H{adjusted_lemma}'
    elif given_greekWord[0] == 'ῥ' and adjusted_lemma.startswith('r'): # Don't understand ῥηθὲν,legw
        adjusted_lemma = adjusted_lemma.replace('r','rh',1)
    return adjusted_lemma
# end of adjustLemma function


class CSVEditWindowAddon:
    """
    """
    def __init__( self, windowType:str, filepath:str ):
        """
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon.__init__( {windowType}, {filepath} )" )
        self.windowType, self.filepath = windowType, filepath
        BiblelatorGlobals.theApp.logUsage( PROGRAM_NAME, DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon __init__ {windowType} {filepath}" )

        self.loading = True

        self.protocol( 'WM_DELETE_WINDOW', self.doClose ) # Catch when window is closed

        self.folderpath, self.filename = os.path.split( self.filepath )
        # Set-up our Bible system and our callables
        self.BibleOrganisationalSystem = BibleOrganisationalSystem( 'GENERIC-KJV-66-ENG' )
        self.getNumChapters = self.BibleOrganisationalSystem.getNumChapters
        self.getNumVerses = lambda BBB,C: MAX_PSEUDOVERSES if BBB=='UNK' or C=='-1' or C==-1 \
                                        else self.BibleOrganisationalSystem.getNumVerses( BBB, C )

        self.BBB = None
        self.currentRowNumber = None
        self.numDataRows = 0
        self.columnSeparator = None
        self.columnEscapeChar = '"'

        self.hadBOM = False
        self.csvHeaders:list[str] = []
        self.fullCsvTable:list[list] = []

        self.onTextNoChangeID = None
        self.editStatus = 'Editable'

        # # Make our own custom textBox which allows a callback function
        # #   Delete these lines and the callback line if you don't need either autocorrect or autocomplete
        # self.textBox.destroy() # from the ChildWindow default
        # self.myKeyboardBindingsList = []
        # if BibleOrgSysGlobals.debugFlag: self.myKeyboardShortcutsList = []

        # self.customFont = tk.font.Font( family="sans-serif", size=12 )
        # self.customFontBold = tk.font.Font( family="sans-serif", size=12, weight='bold' )
        # self.textBox = CustomText( self, yscrollcommand=self.vScrollbar.set, wrap='word', font=self.customFont )

        self.defaultBackgroundColour = 'gold2'
        # self.textBox.configure( background=self.defaultBackgroundColour )
        # self.textBox.configure( selectbackground='blue' )
        # self.textBox.configure( highlightbackground='orange' )
        # self.textBox.configure( inactiveselectbackground='green' )
        # self.textBox.configure( wrap='word', undo=True, autoseparators=True )
        # # self.textBox.pack( side=tk.TOP, fill=tk.BOTH, expand=tk.YES )
        # self.vScrollbar.configure( command=self.textBox.yview ) # link the scrollbar to the text box
        # self.textBox.setTextChangeCallback( self.onTextChange )
        # self._createEditorKeyboardBindings()
        # #self._createMenuBar()
        # self.createContextMenu() # Enable right-click menu

        self.lastFiletime = self.lastFilesize = None
        # self.clearText()

        self.markMultipleSpacesFlag = True
        self.markTrailingSpacesFlag = True

        self.autocorrectEntries = []
        # Temporarily include some default autocorrect values
        setDefaultAutocorrectEntries( self )
        #setAutocorrectEntries( self, ourAutocorrectEntries )

        self.autocompleteBox, self.autocompleteWords, self.existingAutocompleteWordText = None, {}, ''
        self.autocompleteWordChars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_'
        # Note: I guess we could have used non-word chars instead (to stop the backwards word search)
        self.autocompleteMinLength = 3 # Show the normal window after this many characters have been typed
        self.autocompleteMaxLength = 15 # Remove window after this many characters have been typed
        self.autocompleteMode = None # None or Dictionary1 or Dictionary2 (or Bible or BibleBook)
        self.addAllNewWords = False

        self.invalidCombinations = [] # characters or character combinations that shouldn't occur
        # Temporarily include some default invalid values
        self.invalidCombinations = [',,',' ,',] # characters or character combinations that shouldn't occur

        self.patternsToHighlight = []
        # Temporarily include some default values -- simplistic demonstration examples
        self.patternsToHighlight.append( (True, r'rc://en/ta/[^ \]\)]+','blue',{'foreground':'blue'}) )
        self.patternsToHighlight.append( (True, r'rc://en/tw/[^ \]\)]+','orange',{'foreground':'orange', 'background':'grey'}) )
        self.patternsToHighlight.append( (True, r'rc://[^ \]\)]+','blue',{'foreground':'blue'}) )
        self.patternsToHighlight.append( (True,'#.*?\\n','grey',{'foreground':'grey'}) )
        self.patternsToHighlight.append( (False,'...','error',{'background':'red'}) )
        self.patternsToHighlight.append( (False,'Introduction','intro',{'foreground':'green'}) )
        self.patternsToHighlight.append( (False,'Who ','who',{'foreground':'green'}) )
        self.patternsToHighlight.append( (False,'What ','what',{'foreground':'green'}) )
        self.patternsToHighlight.append( (False,'How ','how',{'foreground':'green'}) )
        self.patternsToHighlight.append( (True, r'\d','digits',{'foreground':'blue'}) )
        # boldDict = {'font':self.customFontBold } #, 'background':'green'}
        # for pythonKeyword in ( 'from','import', 'class','def', 'if','and','or','else','elif',
        #                       'for','while', 'return', 'try','accept','finally', 'assert', ):
        #     self.patternsToHighlight.append( (True,'\\y'+pythonKeyword+'\\y','bold',boldDict) )

        Style().configure( 'GreekWord.TLabel', background='lightgreen' )
        Style().configure( 'GreekLemma.TLabel', background='pink' )
        Style().configure( 'GlossWord.TLabel', background='lightyellow' )

        self.saveChangesAutomatically = False # different from AutoSave (which is in different files)
        self.autosaveTime = 2*60*1000 # msecs (zero is no autosaves)
        self.autosaveScheduled = False

        # self.thisBookNumber = None
        self._loadDataFromDisk()
        self._buildWidgets()
        # self._gotoRow()
        # self._validateCSVTable() # _gotoRow() sets self.thisBookNumber needed by _validateCSVTable()

        self.after( CHECK_DISK_CHANGES_TIME, self._checkForDiskChanges )
        self.after( REFRESH_TITLE_TIME//2, self.refreshTitle )
        self.loading = self.hadTextWarning = False
        #self.lastTextChangeTime = time()

        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 5:
            vPrint( 'Never', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.__init__ finished." )
    # end of CSVEditWindowAddon.__init__


    def updateShownBCV( self, newReferenceVerseKey:SimpleVerseKey, originator:str|None=None ) -> None:
        """
        The main call from outside this class.
        Updates self.textBox in various ways depending on the contextViewMode held by the enclosing window.

        If newReferenceVerseKey is None: clears the window

        Otherwise, basically does the following steps (depending on the contextViewMode):
            1/ Saves any changes in the editor to self.bookText
            2/ If we've changed book:
                if changes to self.bookText, save them to disk
                load the new book text
            3/ Load the appropriate verses into the editor according to the contextViewMode.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon.updateShownBCV( {newReferenceVerseKey.getShortText()}, originator={originator} ) from {self.currentVerseKey.getShortText()} for {self.moduleID}" )
        # dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.updateShownBCV( {}, {} ) from {} for".format( newReferenceVerseKey.getShortText(), originator, self.currentVerseKey.getShortText() ), self.moduleID )
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "contextViewMode", self._contextViewMode )
            #assert self._formatViewMode == 'Unformatted' # Only option done so far

        # Check the book
        if not newReferenceVerseKey or newReferenceVerseKey==self.currentVerseKey: return

        if self.currentRowNumber: # The last row might have changed
            self._retrieveCurrentRowData( updateTable=True ) # in case current row was edited

        oldVerseKey = self.currentVerseKey
        oldBBB, oldC, oldV = (None,None,None) if oldVerseKey is None else oldVerseKey.getBCV()

        BBB, C, V = newReferenceVerseKey.getBCV()
        self.thisBookNumber = bos_books_codes_py.get_reference_number( BBB )
        if self.thisBookNumber < 40 or self.thisBookNumber > 66:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"TSV window can only display NT books (not {BBB} (#{self.thisBookNumber}))" )
            self.BBB = None
            self.rowNumberVar.set( 0 ) # Headers
            self.currentRowNumber = None
            self._gotoRow( notifyMain=False ) # Don't notify up or it gets recursive
            return # We only have NT books 40..66
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 1:
            dPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon.updateShownBCV got {BBB} {C}:{V} was {oldBBB} {oldC}:{oldV}" )
        
        if BBB != oldBBB:
            # dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  updateShownBCV switching from {oldBBB} to {BBB}" )
            # if oldBBB and oldBBB != 'UNK':
                # self._retrieveCurrentRowData( updateTable=True ) # in case current row was edited
                # self.doSave() # Save existing file if necessary
            self.BBB = BBB
            self.rowNumberVar.set( 1 ) # In case we're loading a shorter book
            self.currentRowNumber = None
            # self._loadDataFromDisk( BBB )
            # self._buildWidgets() # again coz columns could be different now???
            # self._validateCSVTable() # _gotoRow() sets self.thisBookNumber needed by _validateCSVTable()

        # Go through all our rows to find if this verse occurs in the table
        # NOTE: The present code doesn't change the row if there's no entry for that BCV ref
        #       What would the user want here?
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 4:
            dPrint( 'Verbose', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.updateShownBCV finding correct row in table…" )
        for j, row in enumerate( self.fullCsvTable ):
            if j==0: continue # Skip header row
            cID = row[self.collationIdColumnNumber]
            if self.thisBookNumber==int(cID[:2]) and C==cID[2:5].lstrip('0') and V==cID[5:8].lstrip('0'):
                self.rowNumberVar.set( j )
                self._gotoRow( notifyMain=False ) # Don't notify up or it gets recursive
                break
        else: logging.critical( f"CSVEditWindowAddon.updateShownBCV: unable to find row(s) for {BBB} {C}:{V}" )
    # end of CSVEditWindowAddon.updateShownBCV function


    # def updateShownBCV( self, newReferenceVerseKey, originator=None ):
    #     """
    #     Updates self.textBox in various ways depending on the contextViewMode held by the enclosing window.

    #     If newReferenceVerseKey is None: clears the window

    #     Otherwise, basically does the following steps (depending on the contextViewMode):
    #         1/ Saves any changes in the editor to self.bookText
    #         2/ If we've changed book:
    #             if changes to self.bookText, save them to disk
    #             load the new book text
    #         3/ Load the appropriate verses into the editor according to the contextViewMode.
    #     """
    #     logging.debug( "CSVEditWindowAddon.updateShownBCV( {}, {} ) from {} for".format( newReferenceVerseKey, originator, self.currentVerseKey ), self.moduleID )
    #     if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
    #         vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.updateShownBCV( {}, {} ) from {} for".format( newReferenceVerseKey, originator, self.currentVerseKey ), self.moduleID )
    #         #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "contextViewMode", self._contextViewMode )
    #         #assert self._formatViewMode == 'Unformatted' # Only option done so far

    #     if self.autocompleteBox is not None: self.removeAutocompleteBox()
    #     self.textBox.configure( background=self.defaultBackgroundColour ) # Go back to default background
    #     if self._formatViewMode != 'Unformatted': # Only option done so far
    #         if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
    #             vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Ignoring {!r} mode for CSVEditWindowAddon".format( self._formatViewMode ) )
    #         return

    #     oldVerseKey = self.currentVerseKey
    #     oldBBB, oldC, oldV = (None,None,None) if oldVerseKey is None else oldVerseKey.getBCV()

    #     if newReferenceVerseKey is None:
    #         newBBB = None
    #         self.setCurrentVerseKey( None )
    #     else: # it must be a real verse key
    #         assert isinstance( newReferenceVerseKey, SimpleVerseKey )
    #         refBBB, refC, refV, refS = newReferenceVerseKey.getBCVS()
    #         newBBB, C, V, S = self.BibleOrganisationalSystem.convertFromReferenceVersification( refBBB, refC, refV, refS )
    #         newVerseKey = SimpleVerseKey( newBBB, C, V, S )
    #         self.setCurrentVerseKey( newVerseKey )
    #         #if newBBB == 'PSA': assert False, "We want to stop here"
    #         if newBBB != oldBBB: self.numTotalVerses = calculateTotalVersesForBook( newBBB, self.getNumChapters, self.getNumVerses )
    #         if C != oldC and self.saveChangesAutomatically and self.modified(): self.doSave( 'Auto from chapter change' )

    #     if originator is self: # We initiated this by clicking in our own edit window
    #         # Don't do everything below because that makes the window contents move around annoyingly when clicked
    #         vPrint( 'Never', DEBUGGING_THIS_MODULE, "Seems to be called from self--not much to do here" )
    #         self.refreshTitle()
    #         return

    #     if self.textBox.edit_modified(): # we need to extract the changes into self.bookText
    #         assert self.bookTextModified
    #         self.bookText = self._getEntireText()
    #         if newBBB == oldBBB: # We haven't changed books -- update our book cache
    #             self.cacheBook( newBBB )

    #     if newReferenceVerseKey is None:
    #         if oldVerseKey is not None:
    #             if self.bookTextModified: self.doSave() # resets bookTextModified flag
    #             self.clearText() # Leaves the text box enabled
    #             self.textBox.configure( state=tk.DISABLED ) # Don't allow editing
    #             self.textBox.edit_modified( False ) # clear modified flag (otherwise we could empty the book file)
    #             self.refreshTitle()
    #         return

    #     savedCursorPosition = self.textBox.index( tk.INSERT ) # Something like 55.6 for line 55, before column 6
    #     #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "savedCursorPosition", savedCursorPosition )   #   Beginning of file is 1.0

    #     # Now check if the book they're viewing has changed since last time
    #     #       If so, save the old book if necessary
    #     #       then either load or create the new book
    #     #markAsUnmodified = True
    #     if newBBB != oldBBB: # we've switched books
    #         if self.bookTextModified: self.doSave() # resets bookTextModified flag
    #         self.editStatus = 'Editable'
    #         self.bookText = self.getBookDataFromDisk( newBBB )
    #         if self.bookText is None:
    #             uNumber, uAbbrev = bos_books_codes_py.bos_book_code_to_usfm_num_str(newBBB), bos_books_codes_py.usfm_abbrev_to_bos_book_code(newBBB)
    #             if uNumber is None or uAbbrev is None: # no use asking about creating the book
    #                 # NOTE: I think we've already shown this error in getBookDataFromDisk()
    #                 #showError( self, APP_NAME, _("Couldn't determine USFM filename for {!r} book").format( newBBB ) )
    #                 self.clearText() # Leaves the text box enabled
    #                 self.textBox.edit_modified( tk.FALSE ) # clear Tkinter modified flag
    #                 self.bookTextModified = False
    #                 self.textBox.configure( state=tk.DISABLED ) # Don't allow editing
    #                 self.editStatus = 'DISABLED'
    #             else:
    #                 #showError( self, _("USFM Editor"), _("We need to create the book: {} in {}").format( newBBB, self.internalBible.sourceFolder ) )
    #                 ocd = OkCancelDialog( self, _("We need to create the book: {} in {}".format( newBBB, self.internalBible.sourceFolder ) ), title=_('Create?') )
    #                 #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Need to create USFM book ocdResult", repr(ocd.result) )
    #                 if ocd.result == True: # Ok was chosen
    #                     self.setFilename( '{}-{}.USFM'.format( uNumber, uAbbrev ), createFile=True )
    #                     self.bookText = createEmptyUSFMBookText( newBBB, self.getNumChapters, self.getNumVerses )
    #                     #markAsUnmodified = False
    #                     self.bookTextModified = True
    #                     #self.doSave() # Save the chapter/verse markers (blank book outline) ## Doesn't work -- saves a blank file
    #         else: self.cacheBook( newBBB )

    #     # Now load the desired part of the book into the edit window
    #     #   while at the same time, setting self.bookTextBefore and self.bookTextAfter
    #     #   (so that combining these three components, would reconstitute the entire file).
    #     if self.bookText is not None:
    #         self.loading = True # Turns off CSVEditWindowAddon onTextChange notifications for now
    #         self.clearText() # Leaves the text box enabled
    #         startingFlag = True

    #         elif self._contextViewMode == 'ByBook':
    #             vPrint( 'Never', DEBUGGING_THIS_MODULE, 'CSVEditWindowAddon.updateShownBCV', 'ByBook2' )
    #             self.bookTextBefore = self.bookTextAfter = ''
    #             BBB, intC, intV = newVerseKey.getBBB(), newVerseKey.getChapterNumberInt(), newVerseKey.getVerseNumberInt()
    #             for thisC in range( -1, self.getNumChapters( BBB ) + 1 ):
    #                 try: numVerses = self.getNumVerses( BBB, thisC )
    #                 except KeyError: numVerses = 0
    #                 for thisV in range( numVerses+1 ):
    #                     thisVerseKey = SimpleVerseKey( BBB, thisC, thisV )
    #                     thisVerseData = self.getCachedVerseData( thisVerseKey )
    #                     #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'tVD', repr(thisVerseData) )
    #                     self.displayAppendVerse( startingFlag, thisVerseKey, thisVerseData,
    #                                             currentVerseFlag=thisC==intC and thisV==intV )
    #                     startingFlag = False

    #     self.textBox.highlightAllPatterns( self.patternsToHighlight )

    #     self.textBox.edit_reset() # clear undo/redo stks
    #     self.textBox.edit_modified( tk.FALSE ) # clear modified flag
    #     self.loading = False # Turns onTextChange notifications back on
    #     self.lastCVMark = None

    #     # Make sure we can see what we're supposed to be looking at
    #     desiredMark = 'C{}V{}'.format( newVerseKey.getChapterNumber(), newVerseKey.getVerseNumber() )
    #     try: self.textBox.see( desiredMark )
    #     except tk.TclError: vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.updateShownBCV couldn't find {} mark {!r} for {}".format( newVerseKey.getBBB(), desiredMark, self.moduleID ) )
    #     self.lastCVMark = desiredMark

    #     # Put the cursor back where it was (if necessary)
    #     self.loading = True # Turns off CSVEditWindowAddon onTextChange notifications for now
    #     self.textBox.mark_set( tk.INSERT, savedCursorPosition )
    #     self.loading = False # Turns onTextChange notifications back on

    #     self.refreshTitle()
    #     if self._showStatusBarVar.get(): self.setReadyStatus()
    # # end of CSVEditWindowAddon.updateShownBCV


    def _loadDataFromDisk( self) -> bool:
        """
        Fetches and returns the table
            by reading the CSV source file completely
            and saving the row and columns.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon._loadDataFromDisk()" )
        logging.debug( f"CSVEditWindowAddon._loadDataFromDisk()…" )

        # if BBB == self.BBB: return False # No need to load anything
        # self.BBB = BBB

        # Read the entire file contents at the beginning (assumes lots of RAM)
        # self.thisBookNumber = bos_books_codes_py.get_reference_number( BBB )
        # if self.thisBookNumber < 40 or self.thisBookNumber > 66:
        #     return False # We only have NT books 40..66

        # thisBookNumberString = str( self.thisBookNumber )
        # assert len(thisBookNumberString) == 2
        # USFMnn = bos_books_codes_py.bos_book_code_to_usfm_num_str( BBB )
        try:
            with open( self.filepath, 'rt', encoding='utf-8' ) as input_file:
                self.original_text = input_file.read()
        except FileNotFoundError:
            showError( self, _('CSV Window'), _("Could not open and read '{}'").format( self.filepath ) )
            return False
        if not self.original_text:
            showError( self, _('CSV Window'), _("Could not read {}").format( self.filepath ) )
            return False
        if self.original_text[0]==BibleOrgSysGlobals.BOM:
            logging.info( f"CSVEditWindowAddon._loadDataFromDisk: Detected UTF-16 Byte Order Marker in {self.filepath}" )
            self.hadBOM = True
        fileLines = self.original_text.split( '\n' )
        if fileLines and fileLines[-1] == '':
            # dPrint( 'Info', DEBUGGING_THIS_MODULE, "Deleting final blank line" )
            fileLines = fileLines[:-1]
            self.hadTrailingNL = True
        else:
            self.hadTrailingNL = False
        self.numOriginalLines = len( fileLines )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
            vPrint( 'Info', DEBUGGING_THIS_MODULE, f"  {len(self.original_text):,} bytes ({self.numOriginalLines:,} lines) read from {self.filepath}" )
        if self.numOriginalLines < 2:
            showError( self, APP_NAME, f'Not enough ({self.numOriginalLines}) preexisting lines in file ' + self.filepath )
        # We keep self.original_text and self.numOriginalLines to determine later if we have any changes

        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, "Extracting loaded SR-GNT CSV table…" )
        self.numColumns = None
        self.fullCsvTable = []
        for j, line in enumerate( fileLines, start=1 ):
            line = line.rstrip( '\n\r' ) # Remove trailing nl
            if not self.columnSeparator:
                if line.count( ',' ) >= 1: self.columnSeparator = ','
                elif line.count( '\t' ) >= 1: self.columnSeparator = '\t'
            # columns = line.split( self.columnSeparator )
            # Load the columns but allow for escaped fields (containing commas)
            columns = []
            currentField = ''
            currentEscapeChar = None
            for char in line:
                # print( f"{char=} {currentField=} {currentEscapeChar=} {columns=}" )
                if char == self.columnEscapeChar:
                    if currentEscapeChar is None:
                        assert not currentField
                        currentEscapeChar = char # Started a quoted column
                    elif currentEscapeChar: # it could be the end of the quoted field or an escaped (double) self.columnEscapeChar
                        # We don't know, so let's just append it to our field
                        assert currentEscapeChar
                        currentField = f'{currentField}{char}' # Append the char
                    else: should_not_happen_I_think
                elif char == self.columnSeparator: # could be end of column or inside an escape
                    if currentField.endswith( self.columnEscapeChar ):
                        assert currentEscapeChar
                        if currentField.count( self.columnEscapeChar ) % 2 == 0: # we have an EVEN number, so we're still inside the field!
                            currentField = f'{currentField}{char}' # Append the char
                        else: # we have an ODD number, so must be at the end of the field
                            columns.append( currentField[:-1].replace( self.columnEscapeChar*2, self.columnEscapeChar ) ) # Adjust escaped double-quotes
                            currentField = ''
                            currentEscapeChar = None
                    elif currentEscapeChar is None: # must be end of a normal column
                        columns.append( currentField )
                        currentField = ''
                    else: # must still be inside the escape
                        currentField = f'{currentField}{char}' # Append the char
                else: # an ordinary character
                    currentField = f'{currentField}{char}' # Append the char
            # Save last column
            assert currentEscapeChar is None # Otherwise more work to do here at the end
            columns.append( currentField )

            if self.numColumns is None: # Set the width by the number of the first/header line columns
                self.numColumns = len( columns )
                # dPrint( 'Info', DEBUGGING_THIS_MODULE, f"  Have {self.numColumns} columns")
            elif len(columns) != self.numColumns:
                logging.critical( f"Expected {self.numColumns} columns but found {len(columns)} in row {j:,} of {self.filepath}" )
            # if columns[0].startswith(thisBookNumberString) or not columns[0].isdigit():
            # if columns[0] == '42009050023': print( columns ); assert False, "We want to stop here"
            # if columns[0] == '42011031035': print( columns ); assert False, "We want to stop here"
            # if columns[0] == '46015005003': print( columns ); assert False, "We want to stop here"
            self.fullCsvTable.append( columns )
        self.csvHeaders = self.fullCsvTable[0]
        if self.hadBOM: self.csvHeaders[0] = self.csvHeaders[0][1:]
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 3:
            dPrint( 'Info', DEBUGGING_THIS_MODULE, f"  Have table headers ({self.numColumns}): {self.csvHeaders}" )
        self.numDataRows = len(self.fullCsvTable) - 2 # (-1 for headers, -1 for last 999999999 row)
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 3:
            dPrint( 'Info', DEBUGGING_THIS_MODULE, f"  Have {self.numDataRows:,} CSV rows" )

        self._processLexicalData()
        return True
    # end of CSVEditWindowAddon._loadDataFromDisk


    def _processLexicalData( self ) -> None:
        """
        Using self.csvTable, evaluate use of Greek words and lexeme, and English glosses. 
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon._processLexicalData()" )

        self.greek_word_count_dict = defaultdict(int)
        self.greek_lemma_count_dict = defaultdict(int)
        self.lemma_word_count_dict = defaultdict(lambda: defaultdict(int))

        self.sense_count_dict = defaultdict(lambda: defaultdict(int))
        self.morphology_count_dict = defaultdict(lambda: defaultdict(int))
        self.word_morphology_set_dict = defaultdict(set)
        self.word_sense_set_dict = defaultdict(set)
        self.word_morphology_sense_count_dict = defaultdict(lambda: defaultdict(int))
        self.gloss_greek_word_count_dict = defaultdict(lambda: defaultdict(int))
        self.gloss_greek_lemma_count_dict = defaultdict(lambda: defaultdict(int))

        for j, row in enumerate( self.fullCsvTable ): # NOTE: First row is the headers
            if j==0:
                # self.collationIdColumnNumber = row.index('CollationID')
                # self.probabilityColumnNumber = row.index('Probability')
                self.greekWordColumnNumber = row.index('Medieval')
                self.originalLemmaColumnNumber =  row.index('Lemma')
                self.roleColumnNumber = row.index('Role')
                self.morphologyColumnNumber =  row.index('Morphology')
                self.senseColumnNumber = row.index('Sense')
                self.glossPreColumnNumber = row.index('GlossPre')
                self.glossHelperColumnNumber = row.index('GlossHelper')
                self.glossWordColumnNumber = row.index('GlossWord')
                self.glossPostColumnNumber = row.index('GlossPost')
                # self.glossCapsColumnNumber = row.index('GlossCapitalization')
                # self.glossPunctColumnNumber = row.index('GlossPunctuation')
                # self.glossOrderColumnNumber = row.index('GlossOrder')
                # self.glossInsertColumnNumber = row.index('GlossInsert')
                continue # First row is the headers
            # cID = row[self.collationIdColumnNumber]
            # bookNumber, rowC, rowV = int(cID[:2]), cID[2:5].lstrip( '0' ), cID[5:8].lstrip( '0' )
            greekWord = row[self.greekWordColumnNumber]
            lemma = adjustLemma( row[self.originalLemmaColumnNumber], greekWord )
            morphology = row[self.morphologyColumnNumber]
            role = row[self.roleColumnNumber]
            sense = row[self.senseColumnNumber]

            self.greek_word_count_dict[greekWord] += 1
            self.greek_lemma_count_dict[lemma] += 1
            self.lemma_word_count_dict[lemma][greekWord] += 1

            our_morphology = f"{role if role else '-'}/{morphology}"
            self.morphology_count_dict[greekWord][our_morphology] += 1
            self.morphology_count_dict[lemma][our_morphology] += 1

            self.sense_count_dict[greekWord][sense] += 1
            self.sense_count_dict[lemma][sense] += 1

            glossPre, glossHelper, glossWord, glossPost = row[self.glossPreColumnNumber], row[self.glossHelperColumnNumber], row[self.glossWordColumnNumber], row[self.glossPostColumnNumber]
            self.gloss_greek_word_count_dict[glossWord][greekWord] += 1
            self.gloss_greek_lemma_count_dict[glossWord][lemma] += 1
            preformed_gloss_string = f"{'˱'+glossPre+'˲ ' if glossPre else ''}{'/'+glossHelper+'/ ' if glossHelper else ''}" \
                                    f"{glossWord}{' ‹'+glossPost+'›' if glossPost else ''}"
            self.word_morphology_set_dict[f'{greekWord}/{our_morphology}'].add(preformed_gloss_string)
            self.word_sense_set_dict[f'{greekWord}/{sense}'].add(preformed_gloss_string)
            self.word_morphology_sense_count_dict[f'{greekWord}/{our_morphology}/{sense}'][preformed_gloss_string] += 1
    # end of CSVEditWindowAddon._processLexicalData


    def _buildWidgets( self ):
        """
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon._buildWidgets() for {self.BBB}" )

        # Delete old widgets so we can rebuild without problems (for each new book)
        for widget in self.pack_slaves():
            widget.destroy()

        Style().configure( 'good.TLabel', background='white' )
        Style().configure( 'bad.TLabel', background='red' )

        # self.createStatusBar()
        Style().configure( '{}.ChildStatusBar.TLabel'.format( self ), background='purple' )
        #Style().map("Halt.TButton", foreground=[('pressed', 'red'), ('active', 'yellow')],
                                            #background=[('pressed', '!disabled', 'black'), ('active', 'pink')] )

        #self.statusBar = Frame( self, cursor='hand2', relief=tk.RAISED, style='ChildWindowStatusBar.TFrame' )

        # self.textBox.pack_forget() # Make sure the status bar gets the priority at the bottom of the window
        # self.vScrollbar.pack_forget()
        self.statusTextLabel = Label( self, relief=tk.SUNKEN,
                                    textvariable=self._statusTextVar, style='{}.ChildStatusBar.TLabel'.format( self ) )
                                    #, font=('arial',16,tk.NORMAL) )
        self.statusTextLabel.pack( side=tk.BOTTOM, fill=tk.X )
        # self.vScrollbar.pack( side=tk.RIGHT, fill=tk.Y )
        # self.textBox.pack( side=tk.TOP, fill=tk.BOTH, expand=tk.YES )

        self.prevFrame1 = CollationRowFrame( self )
        self.prevFrame2 = CollationRowFrame( self )
        self.prevFrame3 = CollationRowFrame( self )
        self.prevFrame4 = CollationRowFrame( self )
        self.prevFrame5 = CollationRowFrame( self )
        self.prevFrame6 = CollationRowFrame( self )
        self.prevFrame7 = CollationRowFrame( self )
        self.prevFrame8 = CollationRowFrame( self )
        self.prevFrame9 = CollationRowFrame( self )
        self.prevFrame1.pack( side=tk.TOP, fill=tk.X, expand=tk.YES )
        self.prevFrame2.pack( side=tk.TOP, fill=tk.X, expand=tk.YES )
        self.prevFrame3.pack( side=tk.TOP, fill=tk.X, expand=tk.YES )
        self.prevFrame4.pack( side=tk.TOP, fill=tk.X, expand=tk.YES )
        self.prevFrame5.pack( side=tk.TOP, fill=tk.X, expand=tk.YES )
        self.prevFrame6.pack( side=tk.TOP, fill=tk.X, expand=tk.YES )
        self.prevFrame7.pack( side=tk.TOP, fill=tk.X, expand=tk.YES )
        self.prevFrame8.pack( side=tk.TOP, fill=tk.X, expand=tk.YES )
        self.prevFrame9.pack( side=tk.TOP, fill=tk.X, expand=tk.YES )

        self.nextFrame1 = CollationRowFrame( self )
        self.nextFrame2 = CollationRowFrame( self )
        self.nextFrame3 = CollationRowFrame( self )
        self.nextFrame4 = CollationRowFrame( self )
        self.nextFrame5 = CollationRowFrame( self )
        self.nextFrame6 = CollationRowFrame( self )
        self.nextFrame7 = CollationRowFrame( self )
        self.nextFrame8 = CollationRowFrame( self )
        self.nextFrame9 = CollationRowFrame( self )
        self.nextFrame9.pack( side=tk.BOTTOM, fill=tk.X, expand=tk.YES )
        self.nextFrame8.pack( side=tk.BOTTOM, fill=tk.X, expand=tk.YES )
        self.nextFrame7.pack( side=tk.BOTTOM, fill=tk.X, expand=tk.YES )
        self.nextFrame6.pack( side=tk.BOTTOM, fill=tk.X, expand=tk.YES )
        self.nextFrame5.pack( side=tk.BOTTOM, fill=tk.X, expand=tk.YES )
        self.nextFrame4.pack( side=tk.BOTTOM, fill=tk.X, expand=tk.YES )
        self.nextFrame3.pack( side=tk.BOTTOM, fill=tk.X, expand=tk.YES )
        self.nextFrame2.pack( side=tk.BOTTOM, fill=tk.X, expand=tk.YES )
        self.nextFrame1.pack( side=tk.BOTTOM, fill=tk.X, expand=tk.YES )

        # ButtonFrame = Frame( self )
        # ButtonFrame.pack( side=tk.TOP, fill=tk.X, expand=True )

        # self.moveUpButton = Button( ButtonFrame, text=_('Move row up'), command=self._doMoveUp )
        # self.moveUpButton.pack( side=tk.LEFT, padx=4, pady=2 )
        # self.moveDownButton = Button( ButtonFrame, text=_('Move row down'), command=self._doMoveDown )
        # self.moveDownButton.pack( side=tk.LEFT, padx=4, pady=2 )
        # self.addBeforeButton = Button( ButtonFrame, text=_('Add row before'), command=self._doAddBefore )
        # self.addBeforeButton.pack( side=tk.LEFT, padx=4, pady=2 )
        # self.addAfterButton = Button( ButtonFrame, text=_('Add row after'), command=self._doAddAfter )
        # self.addAfterButton.pack( side=tk.LEFT, padx=4, pady=2 )
        # self.deleteRowButton = Button( ButtonFrame, text=_('Delete row'), command=self._doDeleteRow )
        # self.deleteRowButton.pack( side=tk.LEFT, padx=12, pady=2 )

        idFrame = Frame( self ) # Row number, Book, C, V, ID
        idFrame.pack( side=tk.TOP, fill=tk.X )
        currentRowFrame = Frame( self )
        currentRowFrame.pack( side=tk.TOP, fill=tk.X, expand=True )
        extraFrame = Frame( self )
        extraFrame.pack( side=tk.TOP, fill=tk.X, expand=True )
        wordInfoFrame1 = Frame( self )
        wordInfoFrame1.pack( side=tk.TOP, fill=tk.X, expand=True )
        wordInfoFrame2 = Frame( self )
        wordInfoFrame2.pack( side=tk.TOP, fill=tk.X, expand=True )
        wordInfoFrame3 = Frame( self )
        wordInfoFrame3.pack( side=tk.TOP, fill=tk.X, expand=True )
        wordInfoFrame4 = Frame( self )
        wordInfoFrame4.pack( side=tk.TOP, fill=tk.X, expand=True )

        Label( idFrame, text=_('Row') ).pack( side=tk.LEFT, padx=(4,1), pady=2 )
        self.topButton = Button( idFrame, text='◄', width=1, command=self._gotoTop )
        self.topButton.pack( side=tk.LEFT, padx=(2,0), pady=2 )
        self.rowNumberVar = tk.IntVar()
        self.rowNumberVar.set( 1 )
        self.rowSpinbox = tk.Spinbox( idFrame, from_=1.0, to=max(2, self.numDataRows),
                                textvariable=self.rowNumberVar, width=6, command=self._spinToNewRow )
        self.rowSpinbox.bind( '<Return>', self._spinToNewRow )
        self.rowSpinbox.pack( side=tk.LEFT, padx=0, pady=2 )
        self.bottomButton = Button( idFrame, text='►', width=1, command=self._gotoBottom )
        self.bottomButton.pack( side=tk.LEFT, padx=(0,4), pady=2 )

        self.widgets = []
        for j, headerText in enumerate( self.csvHeaders, start=1 ):
            # dPrint( 'Info', DEBUGGING_THIS_MODULE, f"{j:2}/ '{headerText}'")
            if headerText == 'CollationID':
                self.collationIdColumnNumber = j-1
                widgetFrame = Frame( idFrame )
                headerWidget = Label( widgetFrame, text=headerText )
                dataWidget = Label( widgetFrame )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, padx=6, pady=2 )
                var = None
            elif headerText == 'Classic':
                self.classicColumnNumber = j-1
                widgetFrame = Frame( idFrame )
                headerWidget = Label( widgetFrame, width=8, text=headerText )
                dataWidget = Label( widgetFrame )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, padx=(4,1), pady=2 )
                var = None
            elif headerText == 'Koine':
                self.koineColumnNumber = j-1
                widgetFrame = Frame( idFrame )
                headerWidget = Label( widgetFrame, width=6, text=headerText )
                dataWidget = Label( widgetFrame )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, padx=(1,4), pady=2 )
                var = None
            elif headerText == 'Medieval':
                self.medievalColumnNumber = j-1
                widgetFrame = Frame( idFrame )
                headerWidget = Label( widgetFrame, text=headerText )
                dataWidget = Label( widgetFrame, style='GreekWord.TLabel' )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, padx=6, pady=2 )
                var = None
            elif headerText == 'Probability':
                self.probabilityColumnNumber = j-1
                widgetFrame = Frame( idFrame )
                headerWidget = Label( widgetFrame, text=headerText )
                dataWidget = Label( widgetFrame )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, padx=6, pady=2 )
                var = None
            elif headerText == 'Lemma':
                self.lemmaColumnNumber = j-1
                widgetFrame = Frame( idFrame )
                headerWidget = Label( widgetFrame, text=headerText )
                dataWidget = Label( widgetFrame, style='GreekLemma.TLabel' )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, padx=6, pady=2 )
                var = None
            elif headerText == 'GlossPre':
                self.glossPreColumnNumber = j-1
                widgetFrame = Frame( currentRowFrame )
                headerWidget = Label( widgetFrame, width=10, text=headerText )
                var = tk.StringVar()
                dataWidget = Entry( widgetFrame, width=10, textvariable=var )
                headerWidget.pack()
                dataWidget.pack( fill=tk.X, expand=tk.YES )
                widgetFrame.pack( side=tk.LEFT, fill=tk.X, padx=4, pady=2 ) # , expand=tk.YES
            elif headerText == 'GlossHelper':
                self.glossHelperColumnNumber = j-1
                widgetFrame = Frame( currentRowFrame )
                headerWidget = Label( widgetFrame, width=12, text=headerText )
                var = tk.StringVar()
                dataWidget = Entry( widgetFrame, width=12, textvariable=var )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, expand=tk.YES, padx=(4,2), pady=2 ) # , fill=tk.X
            elif headerText == 'GlossWord':
                self.glossWordColumnNumber = j-1
                widgetFrame = Frame( currentRowFrame )
                headerWidget = Label( widgetFrame, width=15, text=headerText )
                var = tk.StringVar()
                dataWidget = Entry( widgetFrame, width=15, textvariable=var, style='GlossWord.TLabel' )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, fill=tk.X, expand=tk.YES, padx=(2,4), pady=2 )
            elif headerText == 'GlossPost':
                self.glossPostColumnNumber = j-1
                widgetFrame = Frame( currentRowFrame )
                headerWidget = Label( widgetFrame, width=10, text=headerText )
                var = tk.StringVar()
                dataWidget = Entry( widgetFrame, width=10, textvariable=var )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, fill=tk.X, expand=tk.YES, padx=4, pady=2 )
            elif headerText == 'GlossPunctuation':
                self.glossPunctColumnNumber = j-1
                widgetFrame = Frame( currentRowFrame )
                headerWidget = Label( widgetFrame, width=5, text='Punct' )
                var = tk.StringVar()
                dataWidget = Entry( widgetFrame, width=4, textvariable=var )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, fill=tk.X, expand=tk.YES, padx=4, pady=2 )
            elif headerText == 'GlossCapitalization':
                self.glossCapsColumnNumber = j-1
                widgetFrame = Frame( currentRowFrame )
                headerWidget = Label( widgetFrame, width=4, text='Caps' )
                var = tk.StringVar()
                dataWidget = Entry( widgetFrame, width=4, textvariable=var )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, fill=tk.X, expand=tk.YES, padx=4, pady=2 )
            elif headerText == 'GlossOrder':
                self.glossOrderColumnNumber = j-1
                widgetFrame = Frame( currentRowFrame )
                headerWidget = Label( widgetFrame, width=5, text='Order' )
                var = tk.StringVar()
                dataWidget = Entry( widgetFrame, width=5, textvariable=var )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, fill=tk.X, expand=tk.YES, padx=4, pady=2 )
            elif headerText == 'GlossInsert':
                self.glossInsertColumnNumber = j-1
                widgetFrame = Frame( currentRowFrame )
                headerWidget = Label( widgetFrame, width=3, text='Ins' )
                var = tk.StringVar()
                dataWidget = Entry( widgetFrame, width=3, textvariable=var )
                headerWidget.pack()
                dataWidget.pack()
                widgetFrame.pack( side=tk.LEFT, fill=tk.X, expand=tk.YES, padx=4, pady=2 )
            else: # it's not one we recognise / usually expect
                adjHeaderText = f'{headerText[:6]}…' if len(headerText)>8 else headerText
                widgetFrame = Frame( extraFrame )
                headerWidget = Label( widgetFrame, text=adjHeaderText )
                dataWidget = Label( widgetFrame )
                if headerText == 'Lemma': dataWidget.configure( style='GreekLemma.TLabel' )
                headerWidget.pack()
                dataWidget.pack( side=tk.TOP, fill=tk.BOTH ) # , expand=tk.YES
                widgetFrame.pack( side=tk.LEFT, padx=4, pady=2 )
                var = None
            # Doesn't work to bind KeyPress coz the text hasn't changed yet!
            dataWidget.bind( '<KeyRelease>', self._checkCurrentDisplayedRowData )
            dataWidget.bind( '<FocusIn>', self._checkCurrentDisplayedRowData )
            dataWidget.bind( '<FocusOut>', self._checkCurrentDisplayedRowData )
            self.widgets.append( (var,dataWidget) )

        self.numLabel = Label( idFrame )
        self.numLabel.pack( side=tk.RIGHT, padx=8, pady=2 ) # Goes to right of some data widgets

        self.lexiconWidgets:list[tuple[str,Label,Label]] = []
        for headerText,frame,wrapping in (
                                ('Lemma',wordInfoFrame1,False), ('LSenses',wordInfoFrame2,True),
                                ('Word',wordInfoFrame1,False), ('WSenses',wordInfoFrame2,True),
                                ('Words from lemma',wordInfoFrame1,True),
                                ('GlossL',wordInfoFrame3,True),
                                ('GlossW',wordInfoFrame3,True),
                                ):
            widgetFrame = Frame( frame )
            headerWidget = Label( widgetFrame, text=headerText )
            dataWidget = WrappingLabel( widgetFrame, relief=tk.SUNKEN ) if wrapping \
                            else Label( widgetFrame, relief=tk.SUNKEN )
            if headerText == 'Lemma': headerWidget.configure( style='GreekLemma.TLabel' )
            elif headerText == 'LSenses': dataWidget.configure( style='GreekLemma.TLabel' )
            elif headerText == 'Word': headerWidget.configure( style='GreekWord.TLabel' )
            elif headerText == 'WSenses': dataWidget.configure( style='GreekWord.TLabel' )
            elif headerText == 'GlossL': headerWidget.configure( style='GlossWord.TLabel' ); dataWidget.configure( style='GreekLemma.TLabel' )
            elif headerText == 'GlossW': headerWidget.configure( style='GlossWord.TLabel' ); dataWidget.configure( style='GreekWord.TLabel' )
            elif headerText == 'Words from lemma': dataWidget.configure( style='GreekWord.TLabel' )
            
            headerWidget.pack()
            dataWidget.pack( side=tk.TOP, fill=tk.X, expand=tk.YES if wrapping else tk.NO ) # , expand=tk.YES
            widgetFrame.pack( side=tk.LEFT, fill=tk.X, expand=tk.YES if wrapping else tk.NO, padx=4, pady=2 )
            self.lexiconWidgets.append( (headerText,headerWidget,dataWidget) )

        self.setStatus() # Clear it
        # TODO: Why did we have to disable this line (which calls update???)
        # BiblelatorGlobals.theApp.setReadyStatus() # So it doesn't get left with an error message on it
        # dPrint( 'Verbose', DEBUGGING_THIS_MODULE, "  CSVEditWindowAddon._buildWidgets finished." )
    # end of CSVEditWindowAddon._buildWidgets function


    def _spinToNewRow( self, event=None ) -> None:
        """
        Handle a new row number from the row spinbox.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"_spinToNewRow( {event} ) from {self.currentRowNumber}" )
        if self.currentRowNumber: # The last row might have changed
            self._retrieveCurrentRowData( updateTable=True ) # in case current row was edited
        self._gotoRow()
    # end of CSVEditWindowAddon._spinToNewRow function

    def _gotoRow( self, event=None, force:bool=False, notifyMain:bool=True ) -> None:
        """
        Handle a new row number already set in self.rowNumberVar
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon._gotoRow( {event}, f={force}, nM={notifyMain} ) from {self.currentRowNumber}" )
        #dPrint( 'Never', DEBUGGING_THIS_MODULE, dir(event) )

        rowNumber = self.rowNumberVar.get()
        # dPrint( 'Info', DEBUGGING_THIS_MODULE, f"  CSVEditWindowAddon._gotoRow got {rowNumber} (was {self.currentRowNumber})" )
        # Check for bad numbers (they must have manually entered them as spinner doesn't allow this)
        if rowNumber < 1:
            self.rowNumberVar.set( 1 ); return
        if rowNumber > self.numDataRows:
            self.rowNumberVar.set( self.numDataRows ); return
        assert 1 <= rowNumber <= self.numDataRows
        if rowNumber==self.currentRowNumber and not force: return # Nothing to do here

        currentRowData = self.fullCsvTable[rowNumber]
        self.numLabel.configure( text=f'Have {self.numDataRows:,} rows (plus header)' )

        # if self.thisBookNumber is None:
        self.thisBookNumber = int( currentRowData[self.collationIdColumnNumber][:2] )
        self.BBB = bos_books_codes_py.get_bos_book_code_from_reference_number( self.thisBookNumber )
        # elif int(currentRowData[self.collationIdColumnNumber][:2]) != self.thisBookNumber:
        #     logging.critical( f"Row {rowNumber} seems to have a different book code '{currentRowData[self.collationIdColumnNumber]}' from expected '{self.thisBookNumber}'" )
        C = currentRowData[self.collationIdColumnNumber][2:5].lstrip('0') or '0'
        V = currentRowData[self.collationIdColumnNumber][5:8].lstrip('0') or '0'
        # dPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"We got {rowNumber=} {self.thisBookNumber=} {self.BBB}_{C}:{V} from {currentRowData[self.collationIdColumnNumber]}")
        newVerseKey = SimpleVerseKey( self.BBB,C,V )
        if newVerseKey != self.currentVerseKey: # we've changed
            self.currentVerseKey = SimpleVerseKey( self.BBB,C,V )
            if notifyMain and not self.loading:
                BiblelatorGlobals.theApp.gotoBCV( self.BBB, C,V, 'CSVEditWindowAddon._gotoRow' ) # Update main window (and from there, other child windows)

        assert len(currentRowData) == self.numColumns
        for j, (var,dataWidget) in enumerate( self.widgets ):
            # dPrint( 'Info', DEBUGGING_THIS_MODULE, f"{j}/ {dir(dataWidget) if j==0 else dataWidget.winfo_name}")
            if var=='TB': self.setAllText( currentRowData[j].replace( '<br>', '\n' ) ) # For TextBox
            elif var: var.set( currentRowData[j] ) # For Entries
            else: dataWidget.configure( text=currentRowData[j] ) # For Labels

        greekWord = currentRowData[self.greekWordColumnNumber]
        lemma = adjustLemma( currentRowData[self.originalLemmaColumnNumber], greekWord )
        # morphology = currentRowData[self.morphologyColumnNumber]
        # role = currentRowData[self.roleColumnNumber]
        # sense = currentRowData[self.senseColumnNumber]
        glossWord = currentRowData[self.glossWordColumnNumber]
        for headerText,headerWidget,dataWidget in self.lexiconWidgets:
            if headerText == 'Word':
                headerWidget.configure( text=greekWord )
                dataWidget.configure( text=f"{self.greek_word_count_dict[greekWord]}" )
            elif headerText == 'WSenses':
                dataWidget.configure( text=f"""{str(self.sense_count_dict[greekWord]).replace("defaultdict(<class 'int'>, {",'').replace('})','').replace("'",'').replace(': ',':')}""" )
            elif headerText == 'Lemma':
                headerWidget.configure( text=f"'{lemma}'" )
                dataWidget.configure( text=f"{self.greek_lemma_count_dict[lemma]}" )
            elif headerText == 'LSenses':
                dataWidget.configure( text=f"""{str(self.sense_count_dict[lemma]).replace("defaultdict(<class 'int'>, {",'').replace('})','').replace("'",'').replace(': ',':')}""" )
            elif headerText == 'Words from lemma':
                dataWidget.configure( text=f"""{str(self.lemma_word_count_dict[lemma]).replace("defaultdict(<class 'int'>, {",'').replace('})','').replace("'",'').replace(': ',':')}""" )
            elif headerText == 'GlossW':
                headerWidget.configure( text=f"'{glossWord}'" )
                dataWidget.configure( text=f"""W: {str(self.gloss_greek_word_count_dict[glossWord]).replace("defaultdict(<class 'int'>, {",'').replace('})','').replace("'",'').replace(': ',':')}""" )
            elif headerText == 'GlossL':
                headerWidget.configure( text=f"'{glossWord}'" )
                dataWidget.configure( text=f"""L: {str(self.gloss_greek_lemma_count_dict[glossWord]).replace("defaultdict(<class 'int'>, {",'').replace('})','').replace("'",'').replace(': ',':')}""" )
            else: dPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon._gotoRow unexpected lexicon header '{headerText}'" )
            
        self.prevFrame1.fill( rowNumber-9, self.fullCsvTable[rowNumber-9] if rowNumber>9 else None )
        self.prevFrame2.fill( rowNumber-8, self.fullCsvTable[rowNumber-8] if rowNumber>8 else None )
        self.prevFrame3.fill( rowNumber-7, self.fullCsvTable[rowNumber-7] if rowNumber>7 else None )
        self.prevFrame4.fill( rowNumber-6, self.fullCsvTable[rowNumber-6] if rowNumber>6 else None )
        self.prevFrame5.fill( rowNumber-5, self.fullCsvTable[rowNumber-5] if rowNumber>5 else None )
        self.prevFrame6.fill( rowNumber-4, self.fullCsvTable[rowNumber-4] if rowNumber>4 else None )
        self.prevFrame7.fill( rowNumber-3, self.fullCsvTable[rowNumber-3] if rowNumber>3 else None )
        self.prevFrame8.fill( rowNumber-2, self.fullCsvTable[rowNumber-2] if rowNumber>2 else None )
        self.prevFrame9.fill( rowNumber-1, self.fullCsvTable[rowNumber-1] if rowNumber>1 else None )
        self.nextFrame1.fill( rowNumber+1, self.fullCsvTable[rowNumber+1] if rowNumber<self.numDataRows else None )
        self.nextFrame2.fill( rowNumber+2, self.fullCsvTable[rowNumber+2] if rowNumber<self.numDataRows-1 else None )
        self.nextFrame3.fill( rowNumber+3, self.fullCsvTable[rowNumber+3] if rowNumber<self.numDataRows-2 else None )
        self.nextFrame4.fill( rowNumber+4, self.fullCsvTable[rowNumber+4] if rowNumber<self.numDataRows-3 else None )
        self.nextFrame5.fill( rowNumber+5, self.fullCsvTable[rowNumber+5] if rowNumber<self.numDataRows-4 else None )
        self.nextFrame6.fill( rowNumber+6, self.fullCsvTable[rowNumber+6] if rowNumber<self.numDataRows-5 else None )
        self.nextFrame7.fill( rowNumber+7, self.fullCsvTable[rowNumber+7] if rowNumber<self.numDataRows-6 else None )
        self.nextFrame8.fill( rowNumber+8, self.fullCsvTable[rowNumber+8] if rowNumber<self.numDataRows-7 else None )
        self.nextFrame9.fill( rowNumber+9, self.fullCsvTable[rowNumber+9] if rowNumber<self.numDataRows-8 else None )

        self.currentRowNumber = rowNumber

        # Update button states
        self.setStatus() # Clear it
        # self.topButton.configure( state=tk.NORMAL if row>1 else tk.DISABLED )
        # self.bottomButton.configure( state=tk.NORMAL if row<self.numDataRows else tk.DISABLED )
        # self.moveUpButton.configure( state=tk.NORMAL if row>1 else tk.DISABLED )
        # self.moveDownButton.configure( state=tk.NORMAL if row<self.numDataRows else tk.DISABLED )
        # self.deleteRowButton.configure( state=tk.NORMAL if self.numDataRows else tk.DISABLED )
        self._checkCurrentDisplayedRowData() # Update field states
    # end of CSVEditWindowAddon._gotoRow function


    def setCurrentVerseKey( self, newVerseKey:SimpleVerseKey ) -> None:
        """
        Called to set self.currentVerseKey.

        Note that newVerseKey can be None.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"setCurrentVerseKey( {newVerseKey.getShortText()} )" )
        if DEBUGGING_THIS_MODULE or BibleOrgSysGlobals.debugFlag:
            BiblelatorGlobals.theApp.setDebugText( "BRW setCurrentVerseKey…" )

        if newVerseKey is None:
            self.currentVerseKey = None
            self.maxChaptersThisBook = self.maxVersesThisChapter = 0
            return

        # If we get this far, it must be a real verse key
        assert isinstance( newVerseKey, SimpleVerseKey )
        self.currentVerseKey = newVerseKey

        BBB = self.currentVerseKey.getBBB()
        self.maxChaptersThisBook = self.getNumChapters( BBB )
        self.maxVersesThisChapter = self.getNumVerses( BBB, self.currentVerseKey.getChapterNumber() )
    # end of BibleResourceWindowAddon.setCurrentVerseKey


    def _gotoTop( self, event=None ) -> None:
        """
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"_gotoTop( {event} )" )
        assert self.currentRowNumber > 1
        self._retrieveCurrentRowData( updateTable=True ) # in case current row was edited
        self.rowNumberVar.set( 1 )
        self._gotoRow() # Refresh
    # end of CSVEditWindowAddon._gotoTop function

    def _gotoBottom( self, event=None ) -> None:
        """
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"_gotoBottom( {event} )" )
        assert self.currentRowNumber < self.numDataRows
        self._retrieveCurrentRowData( updateTable=True ) # in case current row was edited
        self.rowNumberVar.set( self.numDataRows )
        self._gotoRow() # Refresh
    # end of CSVEditWindowAddon._gotoBottom function


    # def _doMoveUp( self, event=None ) -> None:
    #     """
    #     """
    #     fnPrint( DEBUGGING_THIS_MODULE, f"_doMoveUp( {event} )" )
    #     assert self.current_row > 1
    #     currentRowData = self._retrieveCurrentRowData( updateTable=False ) # in case current row was edited
    #     self.csvTable[self.current_row-1], self.csvTable[self.current_row] = currentRowData, self.csvTable[self.current_row-1]
    #     self.rowNumberVar.set( self.current_row - 1 ) # Stay on the same (moved-up) row
    #     self._gotoRow() # Refresh
    # # end of CSVEditWindowAddon._doMoveUp function

    # def _doMoveDown( self, event=None ) -> None:
    #     """
    #     """
    #     fnPrint( DEBUGGING_THIS_MODULE, f"_doMoveDown( {event} )" )
    #     assert self.current_row < self.numDataRows
    #     currentRowData = self._retrieveCurrentRowData( updateTable=False ) # in case current row was edited
    #     self.csvTable[self.current_row], self.csvTable[self.current_row+1] = self.csvTable[self.current_row+1], currentRowData
    #     self.rowNumberVar.set( self.current_row + 1 ) # Stay on the same (moved-up) row
    #     self._gotoRow() # Refresh
    # # end of CSVEditWindowAddon._doMoveDown function

    # def _doAddBefore( self, event=None ) -> None:
    #     """
    #     """
    #     fnPrint( DEBUGGING_THIS_MODULE, f"_doAddBefore( {event} )" )
    #     currentRowData = self._retrieveCurrentRowData( updateTable=True ) # in case current row was edited
    #     newRowData = currentRowData.copy()
    #     newRowData[self.medievalColumnNumber] = self.generateID()
    #     newRowData[self.glossWordColumnNumber] = '1'
    #     newRowData[self.glossPreColumnNumber] = newRowData[self.glossHelperColumnNumber] = ''
    #     newRowData[self.GLQuoteColumnNumber] = newRowData[self.glossPostColumnNumber] = ''
    #     self.csvTable.insert( self.current_row, newRowData )
    #     self.numDataRows += 1
    #     assert len(self.csvTable) == self.numDataRows + 1
    #     self._gotoRow( force=True ) # Stay on the same row number (which is the new row), but cause refresh
    # # end of CSVEditWindowAddon._doAddBefore function

    # def _doAddAfter( self, event=None ) -> None:
    #     """
    #     """
    #     fnPrint( DEBUGGING_THIS_MODULE, f"_doAddAfter( {event} )" )
    #     currentRowData = self._retrieveCurrentRowData( updateTable=True ) # in case current row was edited
    #     newRowData = currentRowData.copy()
    #     newRowData[self.medievalColumnNumber] = self.generateID()
    #     newRowData[self.glossWordColumnNumber] = '1'
    #     newRowData[self.glossPreColumnNumber] = newRowData[self.glossHelperColumnNumber] = ''
    #     newRowData[self.GLQuoteColumnNumber] = newRowData[self.glossPostColumnNumber] = ''
    #     self.csvTable.insert( self.current_row+1, newRowData )
    #     self.numDataRows += 1
    #     assert len(self.csvTable) == self.numDataRows + 1
    #     self.rowNumberVar.set( self.current_row + 1 ) # Go to the new (=next) row
    #     self._gotoRow() # Refresh
    # # end of CSVEditWindowAddon._doAddAfter function

    # def _doDeleteRow( self, event=None ) -> None:
    #     """
    #     """
    #     fnPrint( DEBUGGING_THIS_MODULE, f"_doDeleteRow( {event} )" )
    #     assert self.numDataRows
    #     self.deletedRow = self.csvTable.pop( self.current_row )
    #     self.numDataRows -= 1
    #     assert len(self.csvTable) == self.numDataRows + 1
    #     self._gotoRow( force=True ) # Stay on the same row, but cause refresh
    # # end of CSVEditWindowAddon._doDeleteRow function


    def _retrieveCurrentRowData( self, updateTable:bool ) -> list[str]:
        """
        Get the data out of the displayed boxes and return it.

        If updateTable is True, also put any changed data back into the table.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon._retrieveCurrentRowData( uT={updateTable}) for {self.currentRowNumber}" )

        if not self.currentRowNumber: return # Still setting up -- nothing to do here yet

        # Extract the data out of the various Label, Entry, and TextBox widgets
        retrievedRowData = [''] * self.numColumns # Create blank row first
        for j, (var,dataWidget) in enumerate( self.widgets ):
            # dPrint( 'Info', DEBUGGING_THIS_MODULE, f"{j}/ {dir(dataWidget) if j==0 else dataWidget.winfo_name}")
            if var=='TB': retrievedRowData[j] = self.getAllText().replace( '\n', '<br>' ) # For TextBox
            elif var: retrievedRowData[j] = var.get() # For Entries
            else: retrievedRowData[j] = dataWidget['text'] # For Labels
        assert len(retrievedRowData) == self.numColumns
        # dPrint( 'Quiet', DEBUGGING_THIS_MODULE, f" got _retrieveCurrentRowData: {retrievedRowData}" )

        if retrievedRowData == [''] * self.numColumns:
            logging.critical( f"WHAT WENT WRONG HERE: {self.currentRowNumber}" )
            return retrievedRowData

        # Now we can replace that row in the table (if requested)
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 5:
            vPrint( 'Never', DEBUGGING_THIS_MODULE, f"  Row {self.currentRowNumber} has changed: {retrievedRowData != self.fullCsvTable[self.currentRowNumber]}" )
        if updateTable and retrievedRowData != self.fullCsvTable[self.currentRowNumber]:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"\nRow {self.currentRowNumber}: replace {self.fullCsvTable[self.currentRowNumber]}\n   with {retrievedRowData}" )
            self.fullCsvTable[self.currentRowNumber] = retrievedRowData

        return retrievedRowData
    # end of CSVEditWindowAddon._retrieveCurrentRowData


    def _checkCurrentDisplayedRowData( self, event=None ) -> bool:
        """
        Checks the data in the display window for basic errors and warnings,
            e.g., missing book code, verse numbers out of sequence, etc., etc.

        Called when keys are pressed and when focus changes between widgets.

        Updates widget colours and the status bar to signal to the user.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "_checkCurrentDisplayedRowData()" )
        # if self.loading: return

        currentRowData = self._retrieveCurrentRowData( updateTable=False )

        self.maxChaptersThisBook = self.getNumChapters( self.BBB )
        currentC = self.currentVerseKey.getChapterNumber()
        self.maxVersesThisChapter = self.getNumVerses( self.BBB, currentC )

        errorList = []
        for j, (fieldData,(var,widget)) in enumerate( zip( currentRowData, self.widgets ) ):
            haveError = False
            if j == self.collationIdColumnNumber: # Label
                if not fieldData:
                    errorList.append( f"Missing book (name) field: '{fieldData}'" ); haveError = True
                elif int(fieldData[:2]) != self.thisBookNumber:
                    errorList.append( f"Wrong '{fieldData[:2]}' book number field -- expected '{self.thisBookNumber}'" ); haveError = True
            elif j == self.classicColumnNumber: # Label
                if not fieldData:
                    errorList.append( f"Missing Classic field" ); haveError = True
            elif j == self.koineColumnNumber: # Label
                if not fieldData:
                    errorList.append( f"Missing Koine field" ); haveError = True
            elif j == self.medievalColumnNumber: # Label
                if not fieldData:
                    errorList.append( f"Missing Medieval field" ); haveError = True
            elif j == self.probabilityColumnNumber: # Label
                if fieldData:
                    if fieldData.isdigit():
                        if 0 > int(fieldData) > 100:
                            errorList.append( f"Probability '{fieldData}' is out of range" ); haveError = True
                    else:
                        errorList.append( f"Probability '{fieldData}' should be a number" ); haveError = True
            elif j == self.glossCapsColumnNumber: # Entry
                pass
            elif j == self.glossPreColumnNumber: # Label
                pass
            elif j == self.glossHelperColumnNumber: # Entry
                pass
            elif j == self.glossWordColumnNumber: # Entry
                if not fieldData:
                    errorList.append( f"Missing GlossWord field" ); haveError = True
            elif j == self.glossPostColumnNumber: # Entry
                pass
            elif j == self.glossPunctColumnNumber: # Entry
                pass

            if haveError:
                if var == 'TB':
                    widget.configure( bg='orange' )
                else: # ttk Label or Entry
                    widget.configure( style='bad.TLabel' )
                anyErrors = True
            else: # no error
                if var == 'TB':
                    widget.configure( bg=self.defaultBackgroundColour )
                # else: # ttk Label or Entry
                #     widget.configure( style='good.TLabel' )
        currentRowData = self._retrieveCurrentRowData( updateTable=False )

        if errorList:
            if errorList:
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                    vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Found {len(errorList)} errors: {errorList[0]}" )
            self.setErrorStatus( errorList[0] )
            return True
        self.setStatus() # Clear it
        return False
    # end of CSVEditWindowAddon._checkCurrentDisplayedRowData function


    def _validateCSVTable( self ) -> int:
        """
        Checks the entire table (other than headers)

        Returns the number of errors
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon._validateCSVTable() for {self.BBB}" )
        if 'fullCsvTable' not in self.__dict__ or not self.fullCsvTable:
            return 0

        num_errors = 0
        self.allExistingIDs = set()
        for j, row in enumerate( self.fullCsvTable[1:], start=2 ):
            collationID = row[self.collationIdColumnNumber]
            # if not bkCode:
            #     print( f"  Missing USFM book id (expected '{self.thisBookNumber}') in row {j}: {row}" )
            #     num_errors += 1
            # elif bkCode != self.thisBookNumber:
            #     print( f"  Bad USFM book id '{bkCode}' (expected '{self.thisBookNumber}') in row {j}: {row}" )
            #     num_errors += 1
            # if not C:
            #     print( f"  Missing chapter field in row {j}: {row}" )
            #     num_errors += 1
            # if not V:
            #     print( f"  Missing verse field in row {j}: {row}" )
            #     num_errors += 1
            # if thisID in self.allExistingIDs:
            #     print( f"  Already had ID='{thisID}'" )
            #     num_errors += 1
            # else:
            #     self.allExistingIDs.add( thisID )
        if num_errors > 0:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 2:
                dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  validateCSV returning {num_errors} errors" )
        return num_errors
    # end of CSVEditWindowAddon._validateCSVTable()



    def _createEditorKeyboardBindings( self ):
        """
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._createEditorKeyboardBindings()" )

        for name,commandFunction in ( #('Paste',self.doPaste), ('Cut',self.doCut),
                             #('Undo',self.doUndo), ('Redo',self.doRedo),
                             ('Find',self.doBoxFind), ('Refind',self.doBoxRefind),
                             ('Save',self.doSave),
                             ('ShowMain',self.doShowMainWindow),
                             ):
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "TEW CheckLoop", (name,BiblelatorGlobals.theApp.keyBindingDict[name][0],BiblelatorGlobals.theApp.keyBindingDict[name][1],) )
            assert (name,BiblelatorGlobals.theApp.keyBindingDict[name][0],) not in self.myKeyboardBindingsList
            if name in BiblelatorGlobals.theApp.keyBindingDict:
                for keyCode in BiblelatorGlobals.theApp.keyBindingDict[name][1:]:
                    #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "  TEW Bind {} for {}".format( repr(keyCode), repr(name) ) )
                    self.textBox.bind( keyCode, commandFunction )
                    if BibleOrgSysGlobals.debugFlag:
                        assert keyCode not in self.myKeyboardShortcutsList
                        self.myKeyboardShortcutsList.append( keyCode )
                self.myKeyboardBindingsList.append( (name,BiblelatorGlobals.theApp.keyBindingDict[name][0],) )
            else: logging.critical( 'No key binding available for {}'.format( repr(name) ) )
    # end of CSVEditWindowAddon._createEditorKeyboardBindings()


    def _createMenuBar( self ):
        """
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._createMenuBar()" )

        self.menubar = tk.Menu( self )
        #self['menu'] = self.menubar
        self.configure( menu=self.menubar ) # alternative

        fileMenu = tk.Menu( self.menubar, tearoff=False )
        self.menubar.add_cascade( menu=fileMenu, label=_('File'), underline=0 )
        fileMenu.add_command( label=_('Save'), underline=0, command=self.doSave, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Save')][0] )
        fileMenu.add_command( label=_('Save as…'), underline=5, command=self.doSaveAs )
        #fileMenu.add_separator()
        #subfileMenuImport = tk.Menu( fileMenu, tearoff=False )
        #subfileMenuImport.add_command( label=_('USX'), underline=0, command=self.notWrittenYet )
        #fileMenu.add_cascade( label=_('Import'), underline=0, menu=subfileMenuImport )
        #subfileMenuExport = tk.Menu( fileMenu, tearoff=False )
        #subfileMenuExport.add_command( label=_('USX'), underline=0, command=self.notWrittenYet )
        #subfileMenuExport.add_command( label=_('HTML'), underline=0, command=self.notWrittenYet )
        #fileMenu.add_cascade( label=_('Export'), underline=0, menu=subfileMenuExport )
        fileMenu.add_separator()
        fileMenu.add_command( label=_('Info…'), underline=0, command=self.doShowInfo, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Info')][0] )
        fileMenu.add_separator()
        fileMenu.add_command( label=_('Close'), underline=0, command=self.doClose, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Close')][0] )

        editMenu = tk.Menu( self.menubar )
        self.menubar.add_cascade( menu=editMenu, label=_('Edit'), underline=0 )
        editMenu.add_command( label=_('Undo'), underline=0, command=self.doUndo, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Undo')][0] )
        editMenu.add_command( label=_('Redo'), underline=0, command=self.doRedo, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Redo')][0] )
        editMenu.add_separator()
        editMenu.add_command( label=_('Cut'), underline=2, command=self.doCut, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Cut')][0] )
        editMenu.add_command( label=_('Copy'), underline=0, command=self.doCopy, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Copy')][0] )
        editMenu.add_command( label=_('Paste'), underline=0, command=self.doPaste, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Paste')][0] )
        editMenu.add_separator()
        editMenu.add_command( label=_('Delete'), underline=0, command=self.doDelete )
        editMenu.add_command( label=_('Select all'), underline=0, command=self.doSelectAll, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('SelectAll')][0] )

        searchMenu = tk.Menu( self.menubar )
        self.menubar.add_cascade( menu=searchMenu, label=_('Search'), underline=0 )
        searchMenu.add_command( label=_('Goto line…'), underline=0, command=self.doGotoWindowLine, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Line')][0] )
        searchMenu.add_separator()
        searchMenu.add_command( label=_('Find…'), underline=0, command=self.doBoxFind, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Find')][0] )
        searchMenu.add_command( label=_('Find again'), underline=5, command=self.doBoxRefind, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Refind')][0] )
        searchMenu.add_command( label=_('Replace…'), underline=0, command=self._doBoxFindReplace )
        #searchMenu.add_separator()
        #searchMenu.add_command( label=_('Grep…'), underline=0, command=self.onGrep )

##        gotoMenu = tk.Menu( self.menubar )
##        self.menubar.add_cascade( menu=gotoMenu, label=_('Goto'), underline=0 )
##        gotoMenu.add_command( label=_('Previous book'), underline=0, command=self.notWrittenYet )
##        gotoMenu.add_command( label=_('Next book'), underline=0, command=self.notWrittenYet )
##        gotoMenu.add_command( label=_('Previous chapter'), underline=0, command=self.notWrittenYet )
##        gotoMenu.add_command( label=_('Next chapter'), underline=0, command=self.notWrittenYet )
##        gotoMenu.add_command( label=_('Previous verse'), underline=0, command=self.notWrittenYet )
##        gotoMenu.add_command( label=_('Next verse'), underline=0, command=self.notWrittenYet )
##        gotoMenu.add_separator()
##        gotoMenu.add_command( label=_('Forward'), underline=0, command=self.notWrittenYet )
##        gotoMenu.add_command( label=_('Backward'), underline=0, command=self.notWrittenYet )
##        gotoMenu.add_separator()
##        gotoMenu.add_command( label=_('Previous list item'), underline=0, command=self.notWrittenYet )
##        gotoMenu.add_command( label=_('Next list item'), underline=0, command=self.notWrittenYet )
##        gotoMenu.add_separator()
##        gotoMenu.add_command( label=_('Book'), underline=0, command=self.notWrittenYet )

        viewMenu = tk.Menu( self.menubar, tearoff=False )
        self.menubar.add_cascade( menu=viewMenu, label=_('View'), underline=0 )
        viewMenu.add_command( label=_('Larger text'), underline=0, command=self._onFontBigger )
        viewMenu.add_command( label=_('Smaller text'), underline=1, command=self._onFontSmaller )
        viewMenu.add_separator()
        viewMenu.add_checkbutton( label=_('Status bar'), underline=9, variable=self._showStatusBarVar, command=self.doToggleStatusBar )

        toolsMenu = tk.Menu( self.menubar, tearoff=False )
        self.menubar.add_cascade( menu=toolsMenu, label=_('Tools'), underline=0 )
        toolsMenu.add_command( label=_('Options…'), underline=0, command=self.notWrittenYet )

        windowMenu = tk.Menu( self.menubar, tearoff=False )
        self.menubar.add_cascade( menu=windowMenu, label=_('Window'), underline=0 )
        windowMenu.add_command( label=_('Bring in'), underline=0, command=self.notWrittenYet )
        windowMenu.add_separator()
        windowMenu.add_command( label=_('Show main window'), underline=0, command=self.doShowMainWindow, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('ShowMain')][0] )

        if BibleOrgSysGlobals.debugFlag:
            debugMenu = tk.Menu( self.menubar, tearoff=False )
            self.menubar.add_cascade( menu=debugMenu, label=_('Debug'), underline=0 )
            #debugMenu.add_command( label=_('View settings…'), underline=5, command=self._doViewSettings )
            #debugMenu.add_separator()
            debugMenu.add_command( label=_('View log…'), underline=5, command=self._doViewLog )

        helpMenu = tk.Menu( self.menubar, name='help', tearoff=False )
        self.menubar.add_cascade( menu=helpMenu, label=_('Help'), underline=0 )
        helpMenu.add_command( label=_('Help…'), underline=0, command=self._doHelp, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Help')][0] )
        helpMenu.add_separator()
        helpMenu.add_command( label=_('About…'), underline=0, command=self._doAbout, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('About')][0] )
    # end of CSVEditWindowAddon._createMenuBar


    def setWindowGroup( self, newGroup:str ) -> None:
        """
        Set the Bible group for the window.

        Ideally we wouldn't need this info to be stored in both of these class variables.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, _("BibleWindowAddon.setWindowGroup( {} ) for {}").format( newGroup, self.genericWindowType ) )
        if DEBUGGING_THIS_MODULE or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.strictCheckingFlag:
            assert newGroup==DEFAULT or newGroup in BIBLE_GROUP_CODES

        self._groupCode = BIBLE_GROUP_CODES[0] if newGroup==DEFAULT else newGroup
        # self._groupRadioVar.set( BIBLE_GROUP_CODES.index( self._groupCode ) + 1 )
    # end of BibleWindowAddon.setWindowGroup


    # def createContextMenu( self ) -> None:
    #     """
    #     """
    #     fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.createContextMenu()" )

    #     self.contextMenu = tk.Menu( self, tearoff=False )
    #     self.contextMenu.add_command( label=_('Cut'), underline=2, command=self.doCut, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Cut')][0] )
    #     self.contextMenu.add_command( label=_('Copy'), underline=0, command=self.doCopy, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Copy')][0] )
    #     self.contextMenu.add_command( label=_('Paste'), underline=0, command=self.doPaste, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Paste')][0] )
    #     self.contextMenu.add_separator()
    #     self.contextMenu.add_command( label=_('Select all'), underline=7, command=self.doSelectAll, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('SelectAll')][0] )
    #     #self.contextMenu.add_separator()
    #     #self.contextMenu.add_command( label=_('Close'), underline=1, command=self.doClose, accelerator=BiblelatorGlobals.theApp.keyBindingDict[_('Close')][0] )

    #     self.bind( '<Button-3>', self.showContextMenu ) # right-click
    # # end of CSVEditWindowAddon.createContextMenu


    #def showContextMenu( self, e):
        #self.contextMenu.post( e.x_root, e.y_root )
    ## end of CSVEditWindowAddon.showContextMenu


    #def createToolBar( self ):
        #toolbar = Frame( self, cursor='hand2', relief=tk.SUNKEN ) # bd=2
        #toolbar.pack( side=tk.BOTTOM, fill=tk.X )
        #Button( toolbar, text='Halt',  command=self.quit ).pack( side=tk.RIGHT )
        #Button( toolbar, text='Hide Resources', command=self.hideResources ).pack(side=tk.LEFT )
        #Button( toolbar, text='Hide All', command=self.hideAll ).pack( side=tk.LEFT )
        #Button( toolbar, text='Show All', command=self.showAll ).pack( side=tk.LEFT )
        #Button( toolbar, text='Bring All', command=self.bringAll ).pack( side=tk.LEFT )
    ## end of CSVEditWindowAddon.createToolBar


    def refreshTitle( self ):
        """
        Refresh the title of the window,
            put an asterisk if it's modified.
        """
        # fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.refreshTitle()" )

        self.title( "{}[{}] {} ({}) {}".format( '*' if self.modified() else '',
                                            self.BBB, self.filename, self.folderpath, self.editStatus ) )
        self._refreshTitleContinue()
    # end if CSVEditWindowAddon.refreshTitle

    def _refreshTitleContinue( self ):
        """
        Check if an autosave is needed,
            and schedule the next refresh.
        """
        # fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._refreshTitleContinue()" )

        self.after( REFRESH_TITLE_TIME, self.refreshTitle ) # Redo it so we can put up the asterisk if the text is changed
        try:
            if self.autosaveTime and self.modified() and not self.autosaveScheduled:
                self.after( self.autosaveTime, self._doAutosave ) # Redo it so we can put up the asterisk if the text is changed
                self.autosaveScheduled = True
        except AttributeError:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Autosave not set-up properly yet" )
    # end if CSVEditWindowAddon._refreshTitleContinue


    def _onFontBigger( self ):
        """
        Make the font one point bigger
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._onFontBigger()" )

        size = self.customFont['size']
        self.customFont.configure( size=size+1 )
    # end if CSVEditWindowAddon._onFontBigger

    def _onFontSmaller( self ):
        """
        Make the font one point smaller
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._onFontSmaller()" )

        size = self.customFont['size']
        self.customFont.configure( size=size-1 )
    # end if CSVEditWindowAddon._onFontSmaller


    def getAllText( self ) -> str:
        """
        Returns all the TextBox text as a string.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.getAllText()" )

        allText = self.textBox.get( tkSTART, tk.END+'-1c' )
        #if self.markMultipleSpacesFlag:
        allText = allText.replace( MULTIPLE_SPACE_SUBSTITUTE, ' ' )
        #if self.markTrailingSpacesFlag:
        allText = allText.replace( TRAILING_SPACE_SUBSTITUTE, ' ' )

        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 5:
            vPrint( 'Never', DEBUGGING_THIS_MODULE, f"  CSVEditWindowAddon.getAllText returning ({len(allText)}) {allText!r}" )
        return allText
    # end of CSVEditWindowAddon.getAllText


    def _makeAutocompleteBox( self ) -> None:
        """
        Create a pop-up listbox in order to be able to display possible autocomplete words.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._makeAutocompleteBox()" )
        if DEBUGGING_THIS_MODULE or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.strictCheckingFlag:
            assert self.autocompleteBox is None

        # Create the pop-up listbox
        x, y, cx, cy = self.textBox.bbox( tk.INSERT ) # Get canvas coordinates
        topLevel = tk.Toplevel( self.textBox.master )
        topLevel.wm_overrideredirect(1) # Don't display window decorations (close button, etc.)
        topLevel.wm_geometry( '+{}+{}' \
            .format( x + self.textBox.winfo_rootx() + 2, y + cy + self.textBox.winfo_rooty() ) )
        frame = tk.Frame( topLevel, highlightthickness=1, highlightcolor='darkgreen' )
        frame.pack( fill=tk.BOTH, expand=tk.YES )
        autocompleteScrollbar = tk.Scrollbar( frame, highlightthickness=0 )
        autocompleteScrollbar.pack( side=tk.RIGHT, fill=tk.Y )
        self.autocompleteBox = tk.Listbox( frame, highlightthickness=0,
                                    relief='flat',
                                    yscrollcommand=autocompleteScrollbar.set,
                                    width=20, height=NUM_AUTOCOMPLETE_POPUP_LINES )
        autocompleteScrollbar.configure( command=self.autocompleteBox.yview )
        self.autocompleteBox.pack( side=tk.LEFT, fill=tk.BOTH )
        #self.autocompleteBox.select_set( '0' )
        #self.autocompleteBox.focus()
        self.autocompleteBox.bind( '<KeyPress>', self._onAutocompleteChar )
        self.autocompleteBox.bind( '<Double-Button-1>', self._doAcceptAutocompleteSelection )
        self.autocompleteBox.bind( '<FocusOut>', self.removeAutocompleteBox )
    # end of CSVEditWindowAddon._makeAutocompleteBox


    def _onAutocompleteChar( self, event ):
        """
        Used by autocomplete routines in onTextChange.

        Handles key presses entered into the pop-up word selection (list) box.
        """
        if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._onAutocompleteChar( {!r}, {!r} )".format( event.char, event.keysym ) )
            assert self.autocompleteBox is not None

        #if event.keysym == 'ESC':
        #if event.char==' ' or event.char in self.autocompleteWordChars:
            #self.textBox.insert( tk.INSERT, event.char ) # Causes onTextChange which reassesses
        if event.keysym == 'BackSpace':
            row, column = self.textBox.index(tk.INSERT).split('.')
            column = str( int(column) - 1 )
            self.textBox.delete( row + '.' + column, tk.INSERT ) # parameters are fromPoint, toPoint
        elif event.keysym == 'Delete':
            row, column = self.textBox.index(tk.INSERT).split('.')
            column = str( int(column) + 1 ) # Only works as far as the end of the line (won't delete a \n)
            # Change the call below to a single parameter if you want it to work across lines
            self.textBox.delete( tk.INSERT, row + '.' + column ) # parameters are fromPoint, toPoint
        elif event.keysym == 'Return':
            acceptAutocompleteSelection( self, includeTrailingSpace=False )
        #elif event.keysym in ( 'Up', 'Down', 'Shift_R', 'Shift_L',
                              #'Control_L', 'Control_R', 'Alt_L',
                              #'Alt_R', 'parenleft', 'parenright'):
            #pass
        elif event.keysym == 'Escape':
            self.removeAutocompleteBox()
        #elif event.keysym in ( 'Delete', ): pass # Just ignore these keypresses
        elif event.char:
            #if event.char in '.,': acceptAutocompleteSelection( self, includeTrailingSpace=False )
            self.textBox.insert( tk.INSERT, event.char ) # Causes onTextChange which reassesses
                                    #+ (' ' if event.char in ',' else '') )
    # end of CSVEditWindowAddon._onAutocompleteChar


    def _doAcceptAutocompleteSelection( self, event=None ):
        """
        Used by autocomplete routines in onTextChange.

        Gets the chosen word and inserts the end of it into the text.
        """
        if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._doAcceptAutocompleteSelection({} )".format( event ) )
            assert self.autocompleteBox is not None

        acceptAutocompleteSelection( self, includeTrailingSpace=False )
    # end of CSVEditWindowAddon._doAcceptAutocompleteSelection


    def removeAutocompleteBox( self, event=None ):
        """
        Remove the pop-up Listbox (in a Frame in a Toplevel) when it's no longer required.

        Used by autocomplete routines in onTextChange.
        """
        if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.removeAutocompleteBox( {} )".format( event ) )
            assert self.autocompleteBox is not None

        self.textBox.focus()
        self.autocompleteBox.master.master.destroy() # master is Frame, master.master is Toplevel
        self.autocompleteBox = None
    # end of CSVEditWindowAddon.removeAutocompleteBox


    def onTextChange( self, result, *args ):
        """
        Called (set-up as a call-back function) whenever the text box cursor changes
            either with a mouse click or arrow keys.

        Checks to see if they have moved to a new chapter/verse,
            and if so, informs the parent app.
        """
        if self.onTextNoChangeID:
            self.after_cancel( self.onTextNoChangeID ) # Cancel any delayed checks which are scheduled
            self.onTextNoChangeID = None
        if self.loading: return # So we don't get called a million times for nothing
        return # temp XXXX ...........................
                # PRevents extra double spaces being inserted!!! WHY WHY
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
            vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon.onTextChange( {result!r}, {args} )…" )

        #if 0: # Get line and column info
            #lineColumn = self.textBox.index( tk.INSERT )
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "lc", repr(lineColumn) )
            #line, column = lineColumn.split( '.', 1 )
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "l,c", repr(line), repr(column) )

        #if 0: # get formatting tag info
            #tagNames = self.textBox.tag_names( tk.INSERT )
            #tagNames2 = self.textBox.tag_names( lineColumn )
            #tagNames3 = self.textBox.tag_names( tk.INSERT + ' linestart' )
            #tagNames4 = self.textBox.tag_names( lineColumn + ' linestart' )
            #tagNames5 = self.textBox.tag_names( tk.INSERT + ' linestart+1c' )
            #tagNames6 = self.textBox.tag_names( lineColumn + ' linestart+1c' )
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "tN", tagNames )
            #if tagNames2!=tagNames or tagNames3!=tagNames or tagNames4!=tagNames or tagNames5!=tagNames or tagNames6!=tagNames:
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "tN2", tagNames2 )
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "tN3", tagNames3 )
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "tN4", tagNames4 )
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "tN5", tagNames5 )
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "tN6", tagNames6 )
                #assert False, "We want to stop here"

        #if 0: # show various mark strategies
            #mark1 = self.textBox.mark_previous( tk.INSERT )
            #mark2 = self.textBox.mark_previous( lineColumn )
            #mark3 = self.textBox.mark_previous( tk.INSERT + ' linestart' )
            #mark4 = self.textBox.mark_previous( lineColumn + ' linestart' )
            #mark5 = self.textBox.mark_previous( tk.INSERT + ' linestart+1c' )
            #mark6 = self.textBox.mark_previous( lineColumn + ' linestart+1c' )
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "mark1", mark1 )
            #if mark2!=mark1:
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "mark2", mark1 )
            #if mark3!=mark1 or mark4!=mark1 or mark5!=mark1 or mark6!=mark1:
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "mark3", mark3 )
                #if mark4!=mark3:
                    #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "mark4", mark4 )
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "mark5", mark5 )
                #if mark6!=mark5:
                    #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "mark6", mark6 )


        if self.textBox.edit_modified():
            #if 1:
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'args[0]', repr(args[0]) )
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'args[1]', repr(args[1]) )
                #try: vPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'args[2]', repr(args[2]) ) # Can be multiple characters (after autocomplete)
                #except IndexError: vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "No args[2]" ) # when deleting

            # Handle substituted space characters
            saveIndex = self.textBox.index( tk.INSERT ) # Remember where the cursor was
            if args[0]=='insert' and args[1]=='insert':
                before1After1 = self.textBox.get( tk.INSERT+'-2c', tk.INSERT+'+1c' ) # Get the characters before and after
                if len(before1After1) == 3: before1, newChar, after1 = before1After1
                else: before1 = newChar = after1 = '' # this can happen sometimes
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, '3', repr(before1), repr(newChar), repr(after1) )
                # FALSE AFTER AUTOCOMPLETE assert newChar == args[2] # Char before cursor should be char just typed
                if self.markMultipleSpacesFlag and newChar == ' ': # Check if we've typed multiple spaces
                    # NOTE: We DON'T make this into a TRAILING_SPACE_SUBSTITUTE -- too disruptive during regular typing
                    #elf.textBox.get( tk.INSERT+'-{}c'.format( maxCount ), tk.INSERT )
                    if before1 in ALL_POSSIBLE_SPACE_CHARS:
                        self.textBox.delete( tk.INSERT+'-2c', tk.INSERT ) # Delete previous space/substitute plus new space
                        self.textBox.insert( tk.INSERT, DOUBLE_SPACE_SUBSTITUTE ) # Replace with substitute
                    else: # check after the cursor also
                        nextChar = self.textBox.get( tk.INSERT, tk.INSERT+'+1c' ) # Get the following character
                        if nextChar in ALL_POSSIBLE_SPACE_CHARS:
                            self.textBox.delete( tk.INSERT+'-1c', tk.INSERT+'+1c' ) # Delete chars around cursor
                            self.textBox.insert( tk.INSERT, DOUBLE_SPACE_SUBSTITUTE ) # Replace with substitute
                            self.textBox.mark_set( tk.INSERT, saveIndex ) # Put the cursor back
                elif newChar not in ' \n\r': # Check if we followed a trailing space substitute
                    if before1 == TRAILING_SPACE_SUBSTITUTE:
                        self.textBox.delete( tk.INSERT+'-2c', tk.INSERT ) # Delete trailing space substitute plus new char
                        self.textBox.insert( tk.INSERT, ' '+newChar ) # Replace with proper space and new char
                    before3After2 = self.textBox.get( tk.INSERT+'-3c', tk.INSERT+'+2c' ) # Get the pairs of characters before and after
                    if before1 == MULTIPLE_SPACE_SUBSTITUTE and before3After2[0] not in ALL_POSSIBLE_SPACE_CHARS:
                        self.textBox.delete( tk.INSERT+'-2c', tk.INSERT ) # Delete previous space substitute plus new char
                        self.textBox.insert( tk.INSERT, ' '+newChar ) # Replace with normal space plus new char
                    try:
                        if before3After2[3] == MULTIPLE_SPACE_SUBSTITUTE and before3After2[4] not in ALL_POSSIBLE_SPACE_CHARS:
                            self.textBox.delete( tk.INSERT, tk.INSERT+'+1c' ) # Delete following space substitute
                            self.textBox.insert( tk.INSERT, ' ' ) # Replace with normal space
                            self.textBox.mark_set( tk.INSERT, saveIndex ) # Put the cursor back
                    except IndexError: pass # Could be working at end of file
                #previousText = self.getSubstitutedChararactersBeforeCursor()
            elif args[0] == 'delete':
                #if args[1] == 'insert': # we used the delete key
                    #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Deleted" )
                #elif args[1] == 'insert-1c': # we used the backspace key
                    #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Backspaced" )
                #else: vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "What's this!", repr(args[1]) )
                chars4 = self.textBox.get( tk.INSERT+'-2c', tk.INSERT+'+2c' ) # Get the characters (now forced together) around the cursor
                if len(chars4) == 4: before2, before1, after1, after2 = chars4
                else: before2 = before1 = after1 = after2 = '' # not sure about this
                if before1 == ' ' and after1 == '\n': # Put trailing substitute
                    if self.markTrailingSpacesFlag:
                        self.textBox.delete( tk.INSERT+'-1c', tk.INSERT ) # Delete the space
                        self.textBox.insert( tk.INSERT, TRAILING_SPACE_SUBSTITUTE ) # Replace with trailing substitute
                elif before1 in ALL_POSSIBLE_SPACE_CHARS and after1 in ALL_POSSIBLE_SPACE_CHARS: # Put multiple substitute
                    if self.markMultipleSpacesFlag:
                        self.textBox.delete( tk.INSERT+'-1c', tk.INSERT+'+1c' ) # Delete chars around cursor
                        self.textBox.insert( tk.INSERT, DOUBLE_SPACE_SUBSTITUTE ) # Replace with substitute
                        self.textBox.mark_set( tk.INSERT, saveIndex ) # Put the cursor back
                if before1 == MULTIPLE_SPACE_SUBSTITUTE and after1 not in ALL_POSSIBLE_SPACE_CHARS and before2 not in ALL_POSSIBLE_SPACE_CHARS:
                    self.textBox.delete( tk.INSERT+'-1c', tk.INSERT ) # Delete the space substitute
                    self.textBox.insert( tk.INSERT, ' ' ) # Replace with normal space
                if after1 == MULTIPLE_SPACE_SUBSTITUTE and before1 not in ALL_POSSIBLE_SPACE_CHARS and after2 not in ALL_POSSIBLE_SPACE_CHARS:
                    self.textBox.delete( tk.INSERT, tk.INSERT+'+1c' ) # Delete the space substitute
                    self.textBox.insert( tk.INSERT, ' ' ) # Replace with normal space
                    self.textBox.mark_set( tk.INSERT, saveIndex ) # Put the cursor back

            # Handle auto-correct
            if self.autocorrectEntries and args[0]=='insert' and args[1]=='insert':
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Handle autocorrect" )
                previousText = getCharactersBeforeCursor( self, self.maxAutocorrectLength )
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "previousText", repr(previousText) )
                for inChars,outChars in self.autocorrectEntries:
                    if previousText.endswith( inChars ):
                        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Going to replace {!r} with {!r}".format( inChars, outChars ) )
                        # Delete the typed character(s) and replace with the new one(s)
                        self.textBox.delete( tk.INSERT+'-{}c'.format( len(inChars) ), tk.INSERT )
                        self.textBox.insert( tk.INSERT, outChars )
                        break
            # end of auto-correct section


            # Handle auto-complete
            if self.autocompleteMode is not None and self.autocompleteWords and args[0] in ('insert','delete',):
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Handle autocomplete1" )
                lastAutocompleteWordText = self.existingAutocompleteWordText
                self.existingAutocompleteWordText = getWordCharactersBeforeCursor( self, self.autocompleteMaxLength )
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "existingAutocompleteWordText: {!r}".format( self.existingAutocompleteWordText ) )
                if self.existingAutocompleteWordText != lastAutocompleteWordText:
                    # We've had an actual change in the entered text
                    possibleWords = None

                    if len(self.existingAutocompleteWordText) >= self.autocompleteMinLength:
                        # See if we have any words that start with the already typed letters
                        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Handle autocomplete1A with {!r}".format( self.existingAutocompleteWordText ) )
                        firstLetter, remainder = self.existingAutocompleteWordText[0], self.existingAutocompleteWordText[1:]
                        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "firstletter={!r} remainder={!r}".format( firstLetter, remainder ) )
                        try: possibleWords = [firstLetter+thisBit for thisBit in self.autocompleteWords[firstLetter] \
                                                            if thisBit.startswith(remainder) and thisBit != remainder]
                        except KeyError: pass
                        self.autocompleteOverlap = self.existingAutocompleteWordText
                        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'possibleWordsA', possibleWords )

                    # Maybe we haven't typed enough yet to pop-up the standard box so we look ahead using the previous word
                    if not possibleWords:
                        previousStuff = getCharactersAndWordBeforeCursor( self, self.autocompleteMaxLength )
                        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Handle autocomplete1B with {!r}".format( previousStuff ) )
                        firstLetter, remainder = previousStuff[0], previousStuff[1:]
                        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "firstletter={!r} remainder={!r}".format( firstLetter, remainder ) )
                        self.autocompleteOverlap = previousStuff
                        #try: possibleWords = [thisBit[remainderLength:] for thisBit in self.autocompleteWords[firstLetter] \
                        try: possibleWords = [firstLetter+thisBit for thisBit in self.autocompleteWords[firstLetter] \
                                                            if thisBit.startswith(remainder) and thisBit != remainder]
                        except KeyError: pass
                        self.autocompleteOverlap = previousStuff
                        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'possibleWordsB', possibleWords )

                    if possibleWords: # we have some word(s) to pop-up for possible selection
                        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Handle autocomplete2" )
                        if self.autocompleteBox is None:
                            self._makeAutocompleteBox()
                        else: # the Listbox is already made -- just empty it
                            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'empty listbox' )
                            self.autocompleteBox.delete( 0, tk.END ) # clear the listbox completely
                        # Now fill the Listbox
                        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'fill listbox' )
                        for word in possibleWords:
                            if BibleOrgSysGlobals.debugFlag: assert possibleWords.count( word ) == 1
                            self.autocompleteBox.insert( tk.END, word )
                        # Do a bit more set-up
                        #self.autocompleteBox.pack( side=tk.LEFT, fill=tk.BOTH )
                        self.autocompleteBox.select_set( '0' )
                        self.autocompleteBox.focus()
                    elif self.autocompleteBox is not None:
                        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'destroy1 autocomplete listbox -- no possible words' )
                        self.removeAutocompleteBox()
                    if self.addAllNewWords \
                    and args[0]=='insert' and args[1]=='insert' \
                    and args[2] in BibleOrgSysGlobals.TRAILING_WORD_END_CHARS:
                        # Just finished typing a word (by typing a space or something)
                        word = getWordBeforeSpace( self )
                        if word: # in the Bible modes, we also add new words as they're typed
                            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon: Adding/Updating autocomplete word", repr(word) )
                            addNewAutocompleteWord( self, word )
                            # NOTE: edited/deleted words aren't removed until the program restarts
            elif self.autocompleteBox is not None:
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'destroy3 autocomplete listbox -- autocomplete is not enabled/appropriate' )
                self.removeAutocompleteBox()
            # end of auto-complete section

        #self.lastTextChangeTime = time()
        try: self.onTextNoChangeID = self.after( NO_TYPE_TIME, self._onTextNoChange ) # Reschedule no change function so we keep checking
        except KeyboardInterrupt:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon: Got keyboard interrupt in onTextChange (A) -- saving my file" )
            self.doSave() # Sometimes the above seems to lock up
            if self.onTextNoChangeID:
                self.after_cancel( self.onTextNoChangeID ) # Cancel any delayed no change checks which are scheduled
                self.onTextNoChangeID = None
    # end of CSVEditWindowAddon.onTextChange


    def _onTextNoChange( self ):
        """
        Called whenever the text box HASN'T CHANGED for NO_TYPE_TIME msecs.

        Checks for some types of formatting errors.
        """
        #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._onTextNoChange" )
        try: pass
        except KeyboardInterrupt:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon: Got keyboard interrupt in _onTextNoChange (B) -- saving my file" )
            self.doSave() # Sometimes the above seems to lock up
            #self.after_cancel( self.onTextNoChangeID ) # Cancel any delayed no change checks which are scheduled
            #self.onTextNoChangeID = None
    # end of CSVEditWindowAddon._onTextNoChange


    def doShowInfo( self, event=None ):
        """
        Pop-up dialog giving text statistics and cursor location;
        caveat (2.1): Tk insert position column counts a tab as one
        character: translate to next multiple of 8 to match visual?
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.doShowInfo( {} )".format( event ) )

        # text  = self._getEntireText()
        # numChars = len( text )
        # numLines = len( text.split( '\n' ) )
        # numWords = len( text.split() )
        # index = self.textBox.index( tk.INSERT )
        # atLine, atColumn = index.split('.')

        grandtotal = 0
        for firstLetter in self.autocompleteWords:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "fL", firstLetter )
            grandtotal += len( self.autocompleteWords[firstLetter] )

        infoString = 'Current location:\n' \
            + '  Row: {}\n'.format( self.currentRowNumber ) \
            + '\nFile text statistics:\n' \
            + '  Rows: {:,}\n  Columns: {:,}\n  Headers: {}\n'.format( self.numDataRows, self.numColumns, self.csvHeaders ) \
            + '\nFile info:\n' \
            + '  Name: {}\n'.format( self.filename ) \
            + '  Folder: {}\n'.format( self.folderpath ) \
            + '\nChecking status:\n' \
            + '  References & IDs: {}\n'.format( 'unknown' ) \
            + '  Order: {}\n'.format( 'unknown' ) \
            + '  Quotes: {}\n'.format( 'unknown' ) \
            + '  Links: {}\n'.format( 'unknown' ) \
            + '  Markdown: {}\n'.format( 'unknown' ) \
            + '\nSettings:\n' \
            + '  Autocorrect entries: {:,}\n  Autocomplete mode: {}\n  Autocomplete entries: {:,}\n  Autosave time: {} secs\n  Save changes automatically: {}' \
                    .format( len(self.autocorrectEntries), self.autocompleteMode, grandtotal, 
                    round(self.autosaveTime/1000), self.saveChangesAutomatically )

        showInfo( self, _("Window Information"), infoString )
    # end of CSVEditWindowAddon.doShowInfo


    def doUndo( self, event=None ):
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 5:
            vPrint( 'Never', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.doUndo( {} )".format( event ) )

        try: self.textBox.edit_undo()
        except tk.TclError: showInfo( self, APP_NAME, _("Nothing to undo") )
        self.textBox.update() # force refresh
    # end of CSVEditWindowAddon.doUndo


    def doRedo( self, event=None ):
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 5:
            vPrint( 'Never', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.doRedo( {} )".format( event ) )

        try: self.textBox.edit_redo()
        except tk.TclError: showInfo( self, APP_NAME, _("Nothing to redo") )
        self.textBox.update() # force refresh
    # end of CSVEditWindowAddon.doRedo


    def doDelete( self, event=None ):                         # delete selected text, no save
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 5:
            vPrint( 'Never', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.doDelete( {} )".format( event ) )

        if not self.textBox.tag_ranges( tk.SEL ):
            showError( self, APP_NAME, _("No text selected") )
        else:
            self.textBox.delete( tk.SEL_FIRST, tk.SEL_LAST )
    # end of CSVEditWindowAddon.doDelete


    def doCut( self, event=None ) -> None:
        """
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.doCut( {} )".format( event ) )

        if not self.textBox.tag_ranges( tk.SEL ):
            showError( self, APP_NAME, _("No text selected") )
        else:
            self.doCopy() # In ChildBox class
            self.doDelete()
    # end of CSVEditWindowAddon.doCut


    def doPaste( self, event=None ) -> None:
        """
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.doPaste( {} )".format( event ) )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5:
            dPrint( 'Never', DEBUGGING_THIS_MODULE, "  doPaste: {!r} {!r}".format( event.char, event.keysym ) )

        try:
            text = self.selection_get( selection='CLIPBOARD')
        except tk.TclError:
            showError( self, APP_NAME, _("Nothing to paste") )
            return
        self.textBox.insert( tk.INSERT, text)          # add at current insert cursor
        self.textBox.tag_remove( tk.SEL, tkSTART, tk.END )
        self.textBox.tag_add( tk.SEL, tk.INSERT+'-{}c'.format( len(text) ), tk.INSERT )
        self.textBox.see( tk.INSERT )                   # select it, so it can be cut
    # end of CSVEditWindowAddon.doPaste


    ############################################################################
    # Search menu commands
    ############################################################################

    #def xxxdoGotoWindowLine( self, forceline=None):
        #line = forceline or askinteger( APP_NAME, _("Enter line number") )
        #self.textBox.update()
        #self.textBox.focus()
        #if line is not None:
            #maxindex = self.textBox.index( tk.END+'-1c' )
            #maxline  = int( maxindex.split('.')[0] )
            #if line > 0 and line <= maxline:
                #self.textBox.mark_set( tk.INSERT, '{}.0'.format(line) ) # goto line
                #self.textBox.tag_remove( tk.SEL, tkSTART, tk.END )          # delete selects
                #self.textBox.tag_add( tk.SEL, tk.INSERT, 'insert + 1l' )  # select line
                #self.textBox.see( tk.INSERT )                          # scroll to line
            #else:
                #showError( self, APP_NAME, _("No such line number") )
    ## end of CSVEditWindowAddon.doGotoWindowLine


    #def xxxdoBoxFind( self, lastkey=None):
        #key = lastkey or askstring( APP_NAME, _("Enter search string") )
        #self.textBox.update()
        #self.textBox.focus()
        #self.lastfind = key
        #if key:
            #nocase = self.optionsDict['caseinsens']
            #where = self.textBox.search( key, tk.INSERT, tk.END, nocase=nocase )
            #if not where:                                          # don't wrap
                #showError( self, APP_NAME, _("String not found") )
            #else:
                #pastkey = where + '+%dc' % len(key)           # index past key
                #self.textBox.tag_remove( tk.SEL, tkSTART, tk.END )         # remove any sel
                #self.textBox.tag_add( tk.SEL, where, pastkey )        # select key
                #self.textBox.mark_set( tk.INSERT, pastkey )           # for next find
                #self.textBox.see( where )                          # scroll display
    ## end of CSVEditWindowAddon.doBoxFind


    #def xxxdoBoxRefind( self ):
        #self.doBoxFind( self.lastfind)
    ## end of CSVEditWindowAddon.doBoxRefind


    def _doBoxFindReplace( self ):
        """
        Non-modal find/change dialog
        2.1: pass per-dialog inputs to callbacks, may be > 1 change dialog open
        """
        newPopupWindow = tk.Toplevel( self )
        newPopupWindow.title( '{} - change'.format( APP_NAME ) )
        Label( newPopupWindow, text='Find text?', relief=tk.RIDGE, width=15).grid( row=0, column=0 )
        Label( newPopupWindow, text='Change to?', relief=tk.RIDGE, width=15).grid( row=1, column=0 )
        entry1 = BEntry( newPopupWindow )
        entry2 = BEntry( newPopupWindow )
        entry1.grid( row=0, column=1, sticky=tk.EW )
        entry2.grid( row=1, column=1, sticky=tk.EW )

        def doBoxFind():                         # use my entry in enclosing scope
            self.doBoxFind( entry1.get() )         # runs normal find dialog callback

        def onApply():
            self._onDoChange( entry1.get(), entry2.get() )

        Button( newPopupWindow, text='Find',  command=doBoxFind ).grid(row=0, column=2, sticky=tk.EW )
        Button( newPopupWindow, text='Apply', command=onApply).grid(row=1, column=2, sticky=tk.EW )
        newPopupWindow.columnconfigure( 1, weight=1 )      # expandable entries
    # end of CSVEditWindowAddon._doBoxFindReplace


    def _onDoChange( self, findtext, changeto):
        """
        on Apply in change dialog: change and refind
        """
        if self.textBox.tag_ranges( tk.SEL ):                      # must find first
            self.textBox.delete( tk.SEL_FIRST, tk.SEL_LAST)
            self.textBox.insert( tk.INSERT, changeto)             # deletes if empty
            self.textBox.see( tk.INSERT )
            self.doBoxFind( findtext )                          # goto next appear
            self.textBox.update() # force refresh
    # end of CSVEditWindowAddon._onDoChange


    ############################################################################
    # Utilities, useful outside this class
    ############################################################################

    # def setFolderpath( self, newFolderpath ):
    #     """
    #     Store the folder path for where our files will be.

    #     We're still waiting for the filename.
    #     """
    #     if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
    #         vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.setFolderpath( {} )".format( repr(newFolderpath) ) )
    #         assert self.filename is None
    #         assert self.filepath is None

    #     self.folderpath = newFolderpath
    # # end of CSVEditWindowAddon.setFolderpath

    # def setFilename( self, filename, createFile=False ):
    #     """
    #     Store the filepath to our file.

    #     A complement to the above function.

    #     Also gets the file size and last edit time so we can detect if it's changed later.

    #     Returns True/False success flag.
    #     """
    #     if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
    #         vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.setFilename( {} )".format( repr(filename) ) )
    #         assert self.folderpath

    #     self.filename = filename
    #     self.filepath = os.path.join( self.folderpath, self.filename )
    #     if createFile: # Create a blank file
    #         with open( self.filepath, mode='wt', encoding='utf-8' ) as theBlankFile: pass # write nothing
    #     return self._checkFilepath()
    # # end of CSVEditWindowAddon.setFilename

    # def setPathAndFile( self, folderpath, filename ):
    #     """
    #     Store the filepath to our file.

    #     A more specific alternative to the above two functions. (The other alternative function is below.)

    #     Also gets the file size and last edit time so we can detect if it's changed later.

    #     Returns True/False success flag.
    #     """
    #     if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
    #         vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.setPathAndFile( {}, {} )".format( repr(folderpath), repr(filename) ) )

    #     self.folderpath, self.filename = folderpath, filename
    #     self.filepath = os.path.join( self.folderpath, self.filename )
    #     return self._checkFilepath()
    # # end of CSVEditWindowAddon.setPathAndFile

    # def setFilepath( self, newFilePath ):
    #     """
    #     Store the filepath to our file. (An alternative to the above function.)

    #     Also gets the file size and last edit time so we can detect if it's changed later.

    #     Returns True/False success flag.
    #     """
    #     if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
    #         vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.setFilepath( {!r} )".format( newFilePath ) )

    #     self.filepath = newFilePath
    #     self.folderpath, self.filename = os.path.split( newFilePath )
    #     return self._checkFilepath()
    # # end of CSVEditWindowAddon.setFilepath

    def _checkFilepath( self ):
        """
        Checks to make sure that the file can be found and opened.

        Also gets the file size and last edit time so we can detect if it's changed later.

        Returns True/False success flag.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._checkFilepath()" )

        if not os.path.isfile( self.filepath ):
            showError( self, APP_NAME, _("No such filepath: {!r}").format( self.filepath ) )
            return False
        if not os.access( self.filepath, os.R_OK ):
            showError( self, APP_NAME, _("No permission to read {!r} in {!r}").format( self.filename, self.folderpath ) )
            return False
        if not os.access( self.filepath, os.W_OK ):
            showError( self, APP_NAME, _("No permission to write {!r} in {!r}").format( self.filename, self.folderpath ) )
            return False

        self._rememberFileTimeAndSize()

        self.refreshTitle()
        return True
    # end of CSVEditWindowAddon._checkFilepath


    def _rememberFileTimeAndSize( self ) -> None:
        """
        Just record the file modification time and size in bytes
            so that we can check later if it's changed on-disk.
        """
        self.lastFiletime = os.stat( self.filepath ).st_mtime
        self.lastFilesize = os.stat( self.filepath ).st_size
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 5:
            vPrint( 'Never', DEBUGGING_THIS_MODULE, " _rememberFileTimeAndSize: {} {}".format( self.lastFiletime, self.lastFilesize ) )
    # end of CSVEditWindowAddon._rememberFileTimeAndSize


    def setAllText( self, newText ):
        """
        Sets the textBox (assumed to be enabled) to the given text
            then positions the insert cursor at the BEGINNING of the text.

        caller: call self.update() first if just packed, else the
        initial position may be at line 2, not line 1 (2.1; Tk bug?)
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"TextEditWindowAddon.setAllText( ({len(newText)}) {newText!r} )" )

        self.textBox.configure( state=tk.NORMAL ) # In case it was disabled
        self.textBox.delete( tkSTART, tk.END ) # Delete everything that's existing
        self.textBox.insert( tk.END, newText )
        self.textBox.highlightAllPatterns( self.patternsToHighlight )

        self.textBox.mark_set( tk.INSERT, tkSTART ) # move insert point to top
        self.textBox.see( tk.INSERT ) # scroll to top, insert is set

        self.textBox.edit_reset() # clear undo/redo stks
        self.textBox.edit_modified( tk.FALSE ) # clear modified flag
    # end of TextEditWindowAddon.setAllText


    # def loadText( self ):
    #     """
    #     Opens the file, reads all the data, and sets it into the text box.

    #     Can also be used to RELOAD the text (e.g., if it has changed on the disk).

    #     Returns True/False success flag.
    #     """
    #     if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
    #         vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon.loadText()" )

    #     self.loading = True
    #     text = open( self.filepath, 'rt', encoding='utf-8' ).read()
    #     if text is None:
    #         showError( self, APP_NAME, 'Could not decode and open file ' + self.filepath )
    #         return False
    #     else:
    #         self.setAllText( text )
    #         self.loading = False
    #         return True
    # # end of CSVEditWindowAddon.loadText


    def _getEntireText( self ) -> str:
        """
        This function can be overloaded in super classes
            (where the edit window might not display the entire text).
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._getEntireText()" )

        self._doReassembleFile()
        return self.newText
    # end of CSVEditWindowAddon._getEntireText


    def _checkForDiskChanges( self, autoloadText:bool=False ) -> None:
        """
        Check if the file has changed on disk.

        If it has, and the user hasn't yet made any changes, offer to reload.
        """
        #if BibleOrgSysGlobals.debugFlag and DEBUGGING_THIS_MODULE:
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._checkForDiskChanges()" )

        if self.filepath and os.path.isfile( self.filepath ) \
        and ( ( self.lastFiletime and os.stat( self.filepath ).st_mtime != self.lastFiletime ) \
          or ( self.lastFilesize and os.stat( self.filepath ).st_size != self.lastFilesize ) ):
            if self.modified():
                showError( self, APP_NAME, _("File {} has also changed on disk").format( repr(self.filename) ) )
            else: # We haven't modified the file since loading it
                yndResult = False
                if autoloadText: yndResult = True
                else: # ask the user
                    ynd = YesNoDialog( self, _("File {} has changed on disk. Reload?").format( repr(self.filename) ), title=_('Reload?') )
                    #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "yndResult", repr(ynd.result) )
                    if ynd.result == True: yndResult = True # Yes was chosen
                if yndResult:
                    self.loadText() # reload
            self._rememberFileTimeAndSize()
        self.after( CHECK_DISK_CHANGES_TIME, self._checkForDiskChanges ) # Redo it so we keep checking
    # end if CSVEditWindowAddon._checkForDiskChanges


    def _doReassembleFile( self ) -> None:
        """
        Undoes this:
            fileLines = self.original_text.split( '\n' )
            if fileLines and fileLines[-1] == '':
                print( "Deleting final blank line" )
                fileLines = fileLines[:-1]
                self.hadTrailingNL = True
        """
        # fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._doReassembleFile()" )
        if 'fullCsvTable' not in self.__dict__ or not self.fullCsvTable:
            return

        self._retrieveCurrentRowData( updateTable=True ) # in case current row was edited

        # fileLines = [self.columnSeparator.join( rowData ) for rowData in self.fullCsvTable]
        # fileLines = []
        # for rowData in self.fullCsvTable:
        #     fileLine = [f'"{columnData}"' if self.columnSeparator in columnData else columnData for columnData in rowData]    
        #     fileLines.append(fileLine)
        fileLines = [self.columnSeparator.join(
                        [f'{self.columnEscapeChar}{columnData.replace(self.columnEscapeChar,self.columnEscapeChar*2)}{self.columnEscapeChar}'
                            if self.columnSeparator in columnData or self.columnEscapeChar in columnData
                                else columnData
                        for columnData in rowData])
                    for rowData in self.fullCsvTable]
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  Reassembled {len(fileLines):,} table lines (incl. header) cf. {self.numOriginalLines:,} lines read" )
        self.newText = '\n'.join( fileLines )
        if self.hadBOM: self.newText = f'\ufeff{self.newText}'
        if self.hadTrailingNL: self.newText = f'{self.newText}\n'
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 5:
            vPrint( 'Never', DEBUGGING_THIS_MODULE, f"  New text is {len(self.newText):,} characters cf. {len(self.original_text):,} characters read" )
    # end of CSVEditWindowAddon._doReassembleFile


    def modified( self ) -> bool:
        """
        Overrides the ChildWindows one, which only works from the one TextBox
        """
        self._doReassembleFile()
        if 'newText' not in self.__dict__: return False
        # print( f"CSVEditWindowAddon.modified()  nT={len(self.newText):,}  oT={len(self.original_text):,} bytes" )
        # if len(self.newText) != len(self.original_text):
        #     for j, (a,b) in enumerate( zip( self.newText, self.original_text ) ):
        #         if a!=b:
        #             print( f"  CSVEditWindowAddon.modified() differs at {j}: '{a}' '{b}' ")
        #             print( f"     {self.newText[j-25:j+25]}")
        #             print( f"     {self.original_text[j-25:j+25]}")
        #             break
        # print( f"CSVEditWindowAddon.modified()\nnT={self.newText}\noT={self.original_text}" )
        return self.newText != self.original_text
    # end of CSVEditWindowAddon.modified


    def doSaveAs( self, event=None ) -> None:
        """
        Called if the user requests a saveAs from the GUI.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon.doSaveAs( {event} ) with {self.modified()}" )

        if self.modified():
            saveAsFilepath = asksaveasfilename( parent=self )
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "saveAsFilepath", repr(saveAsFilepath) )
            if saveAsFilepath:
                if self.setFilepath( saveAsFilepath ):
                    self.doSave()
    # end of CSVEditWindowAddon.doSaveAs

    def doSave( self, event=None ) -> None:
        """
        Called if the user requests a save from the GUI.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon.doSave( {event} ) with {self.modified()}" )
        # print("doSave() is DISABLED"); return

        if self.modified() and len(self.newText) > 17_000_000:
            if self.folderpath and self.filename:
                filepath = os.path.join( self.folderpath, self.filename )
                BibleOrgSysGlobals.backupAnyExistingFile( filepath, numBackups=4 )
                # allText = self._getEntireText() # from the displayed edit window
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                    vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"Writing {len(self.newText):,} characters to {filepath}" )
                with open( filepath, mode='wt', encoding='utf-8' ) as theFile:
                    theFile.write( self.newText )
                self._rememberFileTimeAndSize()
                # self.textBox.edit_modified( tk.FALSE ) # clear Tkinter modified flag
                #self.bookTextModified = False
                self.refreshTitle()
            else: self.doSaveAs()
    # end of CSVEditWindowAddon.doSave


    def _doAutosave( self ):
        """
        Called on a timer to save a copy of the file in a separate location
            if it's been modified.

        Also saves a daily copy of the file into a sub-folder.

        Schedules another call.

        Doesn't use a hidden folder for the autosave files so the user can find them:
            If a save has been done, an AutoSave folder is created in the save folder,
            if not, the AutoSave folder is created in the home folder.
                (Yes, this can result in old AutoSave files in the home folder.)
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "CSVEditWindowAddon._doAutosave()" )
        # print("_doAutosave() is DISABLED"); return

        if self.modified() and len(self.newText) > 17_000_000:
            partialAutosaveFolderpath = self.folderpath if self.folderpath else BiblelatorGlobals.theApp.homeFolderpath
            # NOTE: Don't use a hidden folder coz user might not be able to find it
            autosaveFolderpath = os.path.join( partialAutosaveFolderpath, 'AutoSave/' ) \
                                    if APP_NAME in partialAutosaveFolderpath \
                                    else os.path.join( partialAutosaveFolderpath, DATA_SUBFOLDER_NAME, 'AutoSave/' )
            if not os.path.exists( autosaveFolderpath ): os.makedirs( autosaveFolderpath )
            lastDayFolderpath = os.path.join( autosaveFolderpath, 'LastDay/' )
            if not os.path.exists( lastDayFolderpath ): os.mkdir( lastDayFolderpath )

            autosaveFilename = self.filename if self.filename else 'Autosave.txt'
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, 'autosaveFolderpath', repr(autosaveFolderpath), 'autosaveFilename', repr(autosaveFilename) )
            autosaveFilepath = os.path.join( autosaveFolderpath, autosaveFilename )
            lastDayFilepath = os.path.join( lastDayFolderpath, autosaveFilename )

            # Check if we need a daily save
            if os.path.isfile( autosaveFilepath ) \
            and ( not os.path.isfile( lastDayFilepath ) \
            or datetime.fromtimestamp( os.stat( lastDayFilepath ).st_mtime ).date() != datetime.today().date() ):
            #or not self.filepath \
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                    vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "_doAutosave: saving daily file", lastDayFilepath )
                shutil.copyfile( autosaveFilepath, lastDayFilepath ) # We save a copy of the PREVIOUS autosaved file

            # Now save this updated file
            # allText = self._getEntireText() # from the displayed edit window and/or elsewhere
            with open( autosaveFilepath, mode='wt', encoding='utf-8' ) as theFile:
                theFile.write( self.newText )
            self.after( self.autosaveTime, self._doAutosave )
        else:
            self.autosaveScheduled = False # Will be set again by refreshTitle
    # end of CSVEditWindowAddon._doAutosave


    def _doViewSettings( self ):
        """
        Open a pop-up text window with the current settings displayed.
        """
        if BibleOrgSysGlobals.debugFlag:
            vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "_doViewSettings()" )
            BiblelatorGlobals.theApp.setDebugText( "doViewSettings…" )
        tEW = CSVEditWindow( BiblelatorGlobals.theApp )
        #if windowGeometry: tEW.geometry( windowGeometry )
        if not tEW.setFilepath( self.settings.settingsFilepath ) \
        or not tEW.loadText():
            tEW.doClose()
            showError( self, APP_NAME, _("Sorry, unable to open settings file") )
            if BibleOrgSysGlobals.debugFlag: BiblelatorGlobals.theApp.setDebugText( "Failed _doViewSettings" )
        else:
            BiblelatorGlobals.theApp.childWindows.append( tEW )
            if BibleOrgSysGlobals.debugFlag: BiblelatorGlobals.theApp.setDebugText( "Finished _doViewSettings" )
        BiblelatorGlobals.theApp.setReadyStatus()
    # end of CSVEditWindowAddon._doViewSettings


    def _doViewLog( self ):
        """
        Open a pop-up text window with the current log displayed.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, "_doViewLog()" )
        if DEBUGGING_THIS_MODULE: BiblelatorGlobals.theApp.setDebugText( "doViewLog…" )

        filename = f"{makeSafeProgramName(APP_NAME)}_log.txt"
        tEW = CSVEditWindow( BiblelatorGlobals.theApp )
        #if windowGeometry: tEW.geometry( windowGeometry )
        if not tEW.setPathAndFile( BiblelatorGlobals.theApp.loggingFolderpath, filename ) \
        or not tEW.loadText():
            tEW.doClose()
            showError( self, APP_NAME, _("Sorry, unable to open log file") )
            if BibleOrgSysGlobals.debugFlag: BiblelatorGlobals.theApp.setDebugText( "Failed _doViewLog" )
        else:
            BiblelatorGlobals.theApp.childWindows.append( tEW )
            #if BibleOrgSysGlobals.debugFlag: self.setDebugText( "Finished _doViewLog" ) # Don't do this -- adds to the log immediately
        BiblelatorGlobals.theApp.setReadyStatus()
    # end of CSVEditWindowAddon._doViewLog


    def _doHelp( self, event=None ):
        """
        Display a help box.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon._doHelp( {event} )" )
        from Biblelator.Dialogs.Help import HelpBox

        helpInfo = PROGRAM_NAME_VERSION
        helpInfo += '\n' + _("Help for {}").format( self.windowType )
        helpInfo += '\n  ' + _("Keyboard shortcuts:")
        for name,shortcut in self.myKeyboardBindingsList:
            helpInfo += "\n    {}\t{}".format( name, shortcut )
        hb = HelpBox( self, self.genericWindowType, helpInfo )
        return tkBREAK # so we don't do the main window help also
    # end of CSVEditWindowAddon._doHelp


    def _doAbout( self, event=None ):
        """
        Display an about box.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon._doAbout( {event} )" )
        from Biblelator.Dialogs.About import AboutBox

        aboutInfo = PROGRAM_NAME_VERSION
        aboutInfo += "\nInformation about {}".format( self.windowType )
        ab = AboutBox( self, self.genericWindowType, aboutInfo )
        return tkBREAK # so we don't do the main window about also
    # end of CSVEditWindowAddon._doAbout


    def doClose( self, event=None ):
        """
        Called if the window is about to be destroyed.

        Determines if we want/need to save any changes.
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindowAddon.doClose( {event} )" )

        if self.modified():
            saveWork = False
            if self.saveChangesAutomatically and self.folderpath and self.filename:
                #self.doSave( 'Auto from win close' )
                #self.doClose()
                saveWork = True
            else:
                #if self.folderpath and self.filename:
                    #self.doSave()
                    #self.doClose()
                #else: # we need to ask where to save it
                place = ' in {}'.format( self.filename) if self.folderpath and self.filename else ''
                ocd = OkCancelDialog( self, _('Do you want to save your work{}?').format( place ), title=_('Save work?') )
                #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "ocdResult", repr(ocd.result) )
                if ocd.result == True: # Yes was chosen
                    saveWork = True
                else:
                    # place = 'to {}'.format( self.filename) if self.folderpath and self.filename else ''
                    ynd = YesNoDialog( self, _('Are you sure you want to lose your changes?'), title=_('Lose changes?') )
                    #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "yndResult", repr(ynd.result) )
                    if ynd.result == True: # Yes was chosen
                        # self.textBox.edit_modified( tk.FALSE ) # clear Tkinter modified flag
                        self.bookTextModified = False
                    #else: saveWork = True
            if saveWork:
                self.doSave()
                if self.folderpath and self.filename: # assume we saved it
                    ChildWindow.doClose( self )
                    return

        if 1 or not self.modified():
            #dPrint( 'Quiet', DEBUGGING_THIS_MODULE, "HEREEEEEEEEE" )
            ChildWindow.doClose( self )
    # end of CSVEditWindowAddon.doClose
# end of CSVEditWindowAddon class



class CSVEditWindow( CSVEditWindowAddon, ChildWindow ):
    """
    """
    def __init__( self, parentWindow, folderpath:str ):
        """
        """
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
            fnPrint( DEBUGGING_THIS_MODULE, f"CSVEditWindow.__init__( pW={parentWindow}, fp={folderpath} )" )
        self.folderpath = folderpath
        BiblelatorGlobals.theApp.logUsage( PROGRAM_NAME, DEBUGGING_THIS_MODULE, f"CSVEditWindow __init__ {folderpath}" )

        # NOTE: Bible is included in the names so we get BCV alerts
        windowType, genericWindowType = 'CSVBibleEditWindow', 'CSVBibleEditor'
        self.moduleID = 'CSV'
        self.BCVUpdateType = DEFAULT # For BCV updates
        self._groupCode = 'A' # Fixed
        self.BBB = 'UNK' # Unknown book
        self.currentVerseKey = SimpleVerseKey( self.BBB, '1', '1' )
        ChildWindow.__init__( self, parentWindow, genericWindowType )
        # BibleWindowAddon.__init__( self, genericWindowType )
        CSVEditWindowAddon.__init__( self, windowType, folderpath )
        self.updateShownBCV( BiblelatorGlobals.theApp.getVerseKey( self._groupCode),
                                    originator='CSVEditWindow.__init__')

        #self.filepath = os.path.join( folderpath, filename ) if folderpath and filename else None
        #self.moduleID = None
        ##self.windowType = 'CSVBibleEditWindow'
        #self.protocol( 'WM_DELETE_WINDOW', self.doClose ) # Catch when window is closed

        #self.loading = True
        #self.onTextNoChangeID = None
        #self.editStatus = 'Editable'

        ## Make our own custom textBox which allows a callback function
        ##   Delete these lines and the callback line if you don't need either autocorrect or autocomplete
        #self.textBox.destroy() # from the ChildWindow default
        #self.myKeyboardBindingsList = []
        #if BibleOrgSysGlobals.debugFlag: self.myKeyboardShortcutsList = []

        #self.customFont = tk.font.Font( family="sans-serif", size=12 )
        #self.customFontBold = tk.font.Font( family="sans-serif", size=12, weight='bold' )
        #self.textBox = CustomText( self, yscrollcommand=self.vScrollbar.set, wrap='word', font=self.customFont )

        #self.defaultBackgroundColour = 'gold2'
        #self.textBox.configure( background=self.defaultBackgroundColour )
        #self.textBox.configure( selectbackground='blue' )
        #self.textBox.configure( highlightbackground='orange' )
        #self.textBox.configure( inactiveselectbackground='green' )
        #self.textBox.configure( wrap='word', undo=True, autoseparators=True )
        #self.textBox.pack( side=tk.TOP, fill=tk.BOTH, expand=tk.YES )
        #self.vScrollbar.configure( command=self.textBox.yview ) # link the scrollbar to the text box
        #self.textBox.setTextChangeCallback( self.onTextChange )
        #self._createEditorKeyboardBindings()
        self._createMenuBar()
        #self.createContextMenu() # Enable right-click menu

        #self.lastFiletime = self.lastFilesize = None
        #self.clearText()

        #self.markMultipleSpacesFlag = True
        #self.markTrailingSpacesFlag = True

        #self.autocorrectEntries = []
        ## Temporarily include some default autocorrect values
        #setDefaultAutocorrectEntries( self )
        ##setAutocorrectEntries( self, ourAutocorrectEntries )

        #self.autocompleteBox, self.autocompleteWords, self.existingAutocompleteWordText = None, {}, ''
        #self.autocompleteWordChars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_'
        ## Note: I guess we could have used non-word chars instead (to stop the backwards word search)
        #self.autocompleteMinLength = 3 # Show the normal window after this many characters have been typed
        #self.autocompleteMaxLength = 15 # Remove window after this many characters have been typed
        #self.autocompleteMode = None # None or Dictionary1 or Dictionary2 (or Bible or BibleBook)
        #self.addAllNewWords = False

        #self.invalidCombinations = [] # characters or character combinations that shouldn't occur
        ## Temporarily include some default invalid values
        #self.invalidCombinations = [',,',' ,',] # characters or character combinations that shouldn't occur

        #self.patternsToHighlight = []
        ## Temporarily include some default values -- simplistic demonstration examples
        #self.patternsToHighlight.append( (False,'import','red',{'background':'red'}) )
        #self.patternsToHighlight.append( (False,'self','green',{'foreground':'green'}) )
        #self.patternsToHighlight.append( (True,'\\d','blue',{'foreground':'blue'}) )
        #self.patternsToHighlight.append( (True,'#.*?\\n','grey',{'foreground':'grey'}) )
        #boldDict = {'font':self.customFontBold } #, 'background':'green'}
        #for pythonKeyword in ( 'from','import', 'class','def', 'if','and','or','else','elif',
                              #'for','while', 'return', 'try','accept','finally', 'assert', ):
            #self.patternsToHighlight.append( (True,'\\y'+pythonKeyword+'\\y','bold',boldDict) )

        #self.saveChangesAutomatically = False # different from AutoSave (which is in different files)
        #self.autosaveTime = 2*60*1000 # msecs (zero is no autosaves)
        #self.autosaveScheduled = False

        #self.after( CHECK_DISK_CHANGES_TIME, self._checkForDiskChanges )
        ##self.after( REFRESH_TITLE_TIME, self.refreshTitle )
        #self.loading = self.hadTextWarning = False
        ##self.lastTextChangeTime = time()

        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 5:
            vPrint( 'Never', DEBUGGING_THIS_MODULE, "CSVEditWindow.__init__ finished." )
    # end of CSVEditWindow.__init__
# end of CSVEditWindow class



def briefDemo() -> None:
    """
    Demo program to handle command line parameters and then run what they want.
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Running demo…" )

    tkRootWindow = tk.Tk()
    tkRootWindow.title( PROGRAM_NAME_VERSION )
    tkRootWindow.textBox = tk.Text( tkRootWindow )

    tEW = CSVEditWindow( tkRootWindow )

    # Program a shutdown
    tkRootWindow.after( 2_000, tkRootWindow.destroy ) # Destroy the widget after 2 seconds

    # Start the program running
    tkRootWindow.mainloop()
# end of CSVEditWindow.briefDemo

def fullDemo() -> None:
    """
    Full demo to check class is working
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, "Running demo…" )

    tkRootWindow = tk.Tk()
    tkRootWindow.title( PROGRAM_NAME_VERSION )
    tkRootWindow.textBox = tk.Text( tkRootWindow )

    tEW = CSVEditWindow( tkRootWindow )

    # Program a shutdown
    tkRootWindow.after( 30_000, tkRootWindow.destroy ) # Destroy the widget after 30 seconds

    # Start the program running
    tkRootWindow.mainloop()
# end of CSVEditWindow.fullDemo

if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support() # Multiprocessing support for frozen Windows executables

    # Configure basic set-up
    parser = BibleOrgSysGlobals.setup( SHORT_PROGRAM_NAME, PROGRAM_VERSION, LAST_MODIFIED_DATE )
    BibleOrgSysGlobals.addStandardOptionsAndProcess( parser )

    fullDemo()

    BibleOrgSysGlobals.closedown( PROGRAM_NAME, PROGRAM_VERSION )
# end of CSVEditWindow.py
