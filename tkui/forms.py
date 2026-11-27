"""Forms with hints and inline validation errors, and a search box with
placeholder, clear button and optional live (debounced) search."""
import tkinter as tk
from tkinter import ttk


def required(message='Required'):
    """Validator: non-empty after stripping."""
    return lambda value: None if str(value).strip() else message


class Form(ttk.Frame):
    """Two-column form on the page background: label | field, hint and error below.

        form = Form(parent)
        form.entry('name', 'Name', hint='As on your ID', validate=required())
        form.combo('plan', 'Plan', ['Free', 'Pro'])
        form.check('news', 'Send me updates')
        if form.validate(): save(form.values())
    """

    def __init__(self, parent, label_width=14, **options):
        super().__init__(parent, **options)
        self.columnconfigure(1, weight=1)
        self.fields = {}
        self._row = 0
        self.label_width = label_width

    def _place(self, key, label, widget, variable, hint, validate):
        row = self._row
        ttk.Label(self, text=label, width=self.label_width).grid(row=row, column=0, sticky='nw', pady=(8, 0),
                                                                 padx=(0, 12))
        widget.grid(row=row, column=1, sticky='ew')
        if hint:
            ttk.Label(self, text=hint, style='Muted.TLabel').grid(row=row + 1, column=1, sticky='w', pady=(3, 0))
        error = ttk.Label(self, style='Danger.TLabel')
        error.grid(row=row + 2, column=1, sticky='w', pady=(3, 0))
        error.grid_remove()
        ttk.Frame(self, height=12).grid(row=row + 3, column=0)
        self._row += 4
        self.fields[key] = {'widget': widget, 'var': variable, 'error': error, 'validate': validate}
        return widget

    def entry(self, key, label, hint='', default='', validate=None, show=None):
        var = tk.StringVar(value=default)
        widget = ttk.Entry(self, textvariable=var, **({'show': show} if show else {}))
        widget.bind('<KeyRelease>', lambda e: self.set_error(key, None) if self.fields[key]['error'].winfo_manager()
                    else None, add='+')
        return self._place(key, label, widget, var, hint, validate)

    def combo(self, key, label, values, hint='', default=None, validate=None):
        var = tk.StringVar(value=default if default is not None else (values[0] if values else ''))
        widget = ttk.Combobox(self, textvariable=var, values=list(values), state='readonly')
        widget.bind('<<ComboboxSelected>>', lambda e: (widget.selection_clear(), self.set_error(key, None)),
                    add='+')
        return self._place(key, label, widget, var, hint, validate)

    def check(self, key, label, default=False, hint=''):
        var = tk.BooleanVar(value=default)
        widget = ttk.Checkbutton(self, text=label, variable=var)
        return self._place(key, '', widget, var, hint, None)

    def radios(self, key, label, options, default=None, hint=''):
        var = tk.StringVar(value=default if default is not None else options[0])
        group = ttk.Frame(self)
        for option in options:
            ttk.Radiobutton(group, text=option, value=option, variable=var).pack(side='left', padx=(0, 14))
        return self._place(key, label, group, var, hint, None)

    def values(self):
        return {key: field['var'].get() for key, field in self.fields.items()}

    def set_error(self, key, message):
        field = self.fields[key]
        widget = field['widget']
        if message:
            field['error'].configure(text=message)
            field['error'].grid()
        else:
            field['error'].grid_remove()
        if isinstance(widget, ttk.Entry) and not isinstance(widget, ttk.Combobox):
            widget.configure(style='Invalid.TEntry' if message else 'TEntry')

    def clear_errors(self):
        for key in self.fields:
            self.set_error(key, None)

    def validate(self):
        """Run validators, show messages, focus the first invalid field."""
        first = None
        for key, field in self.fields.items():
            message = field['validate'](field['var'].get()) if field['validate'] else None
            self.set_error(key, message)
            if message and first is None:
                first = field['widget']
        if first is not None:
            first.focus_set()
        return first is None


class SearchBox(ttk.Frame):
    """Entry with muted placeholder, × clear button, Enter-to-search and optional
    live search (debounced ``delay`` ms). ``on_search(text)`` gets the real text."""

    def __init__(self, parent, on_search=None, placeholder='Search…', live=False, delay=250, width=28,
                 button_style='Toolbar.TButton'):
        super().__init__(parent, style='CardInner.TFrame' if button_style == 'Toolbar.TButton' else 'TFrame')
        self.on_search = on_search
        self.placeholder = placeholder
        self.live = live
        self.delay = delay
        self._job = None
        self._showing_placeholder = self._toggling = False
        self.var = tk.StringVar()
        self.entry = ttk.Entry(self, textvariable=self.var, width=width)
        self.entry.pack(side='left', fill='x', expand=True)
        self.clear_button = ttk.Button(self, text='×', style=button_style, command=self.clear, width=0)
        self.entry.bind('<FocusIn>', lambda e: self._hide_placeholder())
        self.entry.bind('<FocusOut>', lambda e: self._show_placeholder())
        self.entry.bind('<Return>', lambda e: self.search())
        self.entry.bind('<Escape>', lambda e: self.clear())
        self.var.trace_add('write', lambda *a: self._changed())
        self._show_placeholder()

    def get(self):
        return '' if self._showing_placeholder else self.var.get()

    def set(self, text):
        self._hide_placeholder()
        self.var.set(text)
        if self.focus_get() is not self.entry:
            self._show_placeholder()

    def clear(self):
        self.set('')
        self.search()

    def search(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        if self.on_search:
            self.on_search(self.get())

    def _show_placeholder(self):
        if not self.var.get() and not self._showing_placeholder:
            self._showing_placeholder = self._toggling = True
            self.var.set(self.placeholder)
            self._toggling = False
            self.entry.configure(style='Placeholder.TEntry')

    def _hide_placeholder(self):
        if self._showing_placeholder:
            self._showing_placeholder, self._toggling = False, True
            self.var.set('')
            self._toggling = False
            self.entry.configure(style='TEntry')

    def _changed(self):
        if self._toggling:
            return
        has_text = bool(self.get())
        if has_text and not self.clear_button.winfo_manager():
            self.clear_button.pack(side='left', padx=(4, 0))
        elif not has_text and self.clear_button.winfo_manager():
            self.clear_button.pack_forget()
        if self.live:
            if self._job:
                self.after_cancel(self._job)
            self._job = self.after(self.delay, self.search)
