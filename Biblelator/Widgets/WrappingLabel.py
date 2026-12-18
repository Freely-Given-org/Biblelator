# Adapted from https://stackoverflow.com/questions/62485520/how-to-wrap-the-text-in-a-tkinter-label-dynamically
# 

from tkinter.ttk import Label

class WrappingLabel( Label ):
    """
    A type of TTK styled Label that automatically adjusts the wrap to the size
    """
    def __init__( self, master=None, **kwargs ):
        Label.__init__( self, master, **kwargs )
        self.bind( '<Configure>', lambda e: self.config( wraplength=self.winfo_width() ) )
