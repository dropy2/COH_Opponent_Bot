"Parts that are used by more than one of the option windows."

import tkinter
from tkinter import E, INSERT, N, W


def create_variable_buttons(frame, parent, variables, columns):
    """Creates a button for each variable, that inserts its name.

    variables is a list of names and colours, and columns is the number of
    buttons on a row."""
    def insert_text_at_cursor(event):
        "Inserts the text of the button in the field that has the cursor."
        field = frame.focus_get()
        if isinstance(field, (tkinter.Entry, tkinter.Text)):
            field.insert(INSERT, event.widget.cget('text'))

    for index, (name, colour) in enumerate(variables):
        border = tkinter.LabelFrame(
            parent,
            padx=0,
            pady=0,
            background=colour)
        border.grid(
            row=index // columns,
            column=index % columns,
            sticky=N + W + E)
        button = tkinter.Button(
            border,
            text=name,
            width=14,
            background=colour)
        button.bind('<Button-1>', insert_text_at_cursor)
        button.grid()
