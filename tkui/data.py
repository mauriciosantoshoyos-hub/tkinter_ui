"""Tables and reading panes inside bordered cards."""
import tkinter as tk
from tkinter import font, ttk

from .theme import ensure_fonts, paint_new


def card_table(parent, columns=(), tree=False, tree_heading='', height=12, sortable=True,
               selectmode='browse'):
    """Treeview in a bordered card with slim scroll bars.

    columns = [(key, label, width)]; headings are left-aligned (centred headings on
    wide columns drift off-screen). Clicking a heading sorts when ``sortable``.
    Returns (frame, treeview)."""
    frame = ttk.Frame(parent, style='Card.TFrame', padding=1)
    widget = ttk.Treeview(frame, columns=[key for key, _, _ in columns],
                          show='tree headings' if tree else 'headings', height=height, selectmode=selectmode)
    vertical = ttk.Scrollbar(frame, orient='vertical', command=widget.yview)
    horizontal = ttk.Scrollbar(frame, orient='horizontal', command=widget.xview)
    widget.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    widget.grid(row=0, column=0, sticky='nsew')
    vertical.grid(row=0, column=1, sticky='ns')
    horizontal.grid(row=1, column=0, sticky='ew')
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    if tree:
        widget.heading('#0', text=tree_heading, anchor='w')
        widget.column('#0', width=280, minwidth=160, stretch=False)
    for key, label, width in columns:
        widget.heading(key, text=label, anchor='w',
                       command=(lambda k=key: sort_table(widget, k)) if sortable else '')
        widget.column(key, width=width, minwidth=min(width, 60), stretch=False)
    return frame, widget


def _sort_key(value):
    text = str(value).replace(',', '').strip()
    try:
        return (0, float(text.lstrip('$€£')), '')
    except ValueError:
        return (1, 0, text.casefold())


def sort_table(widget, key):
    """Sort top-level rows by a column; numbers numerically, a second click reverses."""
    rows = [(widget.set(item, key), item) for item in widget.get_children('')]
    reverse = getattr(widget, '_tkui_sort', None) == (key, False)
    rows.sort(key=lambda row: _sort_key(row[0]), reverse=reverse)
    for index, (_, item) in enumerate(rows):
        widget.move(item, '', index)
    widget._tkui_sort = key, reverse


def fit_table(widget, maximum=1000):
    """Size columns to their data, not the viewport: horizontal scroll reveals long values."""
    measure = font.nametofont('TkDefaultFont').measure
    for key in widget['columns']:
        values = [widget.heading(key, 'text'), *[widget.set(item, key) for item in widget.get_children()]]
        width = min(maximum, max(70, max((measure(str(value)) for value in values), default=0) + 24))
        widget.column(key, width=width, minwidth=min(width, 120), stretch=False)


def card_text(parent, height=12, editable=False, serif=False, wrap='word'):
    """Text pane in a bordered card; ``serif=True`` for reading text.
    Read-only panes are filled with ``set_text``/``set_rich``. Returns (frame, text)."""
    frame = ttk.Frame(parent, style='Card.TFrame', padding=1)
    ensure_fonts(parent)
    widget = tk.Text(frame, wrap=wrap, height=height, padx=18, pady=14, relief='flat', spacing2=2,
                     font='UISerif' if serif else 'TkTextFont', undo=editable,
                     state='normal' if editable else 'disabled', highlightthickness=0, borderwidth=0)
    bar = ttk.Scrollbar(frame, orient='vertical', command=widget.yview)
    widget.configure(yscrollcommand=bar.set)
    widget.pack(side='left', fill='both', expand=True)
    bar.pack(side='right', fill='y')
    widget.bind('<Control-a>', lambda e: (widget.tag_add('sel', '1.0', 'end'), 'break')[-1])
    paint_new(widget)
    return frame, widget


def set_text(widget, value):
    set_rich(widget, [(value, ())])


def set_rich(widget, parts):
    """Replace a Text's content with [(text, tags), ...]; restores its previous state.

    Tags: title, heading, serif, muted, label, bold, link, chip, success, warning, danger."""
    state = widget.cget('state')
    widget.configure(state='normal')
    widget.delete('1.0', 'end')
    for value, tags in parts:
        widget.insert('end', value, tags)
    widget.configure(state=state)
