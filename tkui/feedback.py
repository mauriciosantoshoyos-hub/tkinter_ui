"""Feedback: stacked toast notifications and themed modal dialogs."""
import tkinter as tk
from tkinter import ttk

from .layout import scrollable
from .theme import paint_new

KINDS = {'info': 'Info', 'success': 'Success', 'warning': 'Warning', 'error': 'Error'}


class Toast(ttk.Frame):
    """Small card in the window's bottom-right corner with a coloured kind stripe.
    Stacks upward; click × (or anywhere) to dismiss; auto-dismisses after ``duration`` ms
    (hovering the toast pauses the timer, per WCAG 2.2.1, and resumes it on leave)."""

    def __init__(self, widget, title, message='', kind='info', duration=3500, bottom=56, width=320):
        if kind not in KINDS:
            raise ValueError(f'kind must be one of {", ".join(KINDS)}')
        top = widget.winfo_toplevel()
        super().__init__(top, style='Toast.TFrame', padding=1)
        self.top, self.kind, self.bottom = top, kind, bottom
        self.duration = duration
        ttk.Frame(self, style=f'Toast{KINDS[kind]}.TFrame', width=4).pack(side='left', fill='y')
        body = ttk.Frame(self, style='ToastInner.TFrame', padding=(12, 10, 8, 10))
        body.pack(side='left', fill='both', expand=True)
        head = ttk.Frame(body, style='ToastInner.TFrame')
        head.pack(fill='x')
        self.title_label = ttk.Label(head, text=title, style='Toast.TLabel')
        self.title_label.pack(side='left')
        # padding pads the hit area to >=24x24 CSS px (WCAG 2.2 SC 2.5.8 Target
        # Size Minimum); the "×" glyph itself stays visually small.
        close = ttk.Label(head, text='×', style='ToastClose.TLabel', cursor='hand2', padding=(11, 5, 5, 5))
        close.pack(side='right')
        if message:
            ttk.Label(body, text=message, style='ToastBody.TLabel', wraplength=width - 40,
                      justify='left').pack(anchor='w', pady=(3, 0))
        for item in (self, body, head, self.title_label, close, *body.winfo_children()):
            item.bind('<Button-1>', lambda e: self.dismiss())
            if duration:
                item.bind('<Enter>', self._pause, add='+')
                item.bind('<Leave>', self._maybe_resume, add='+')
        stack = top.__dict__.setdefault('_tkui_toasts', [])
        stack.append(self)
        self._job = self.after(duration, self.dismiss) if duration else None
        self._leave_check = None
        _restack(top)

    def dismiss(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        if self._leave_check:
            self.after_cancel(self._leave_check)
            self._leave_check = None
        stack = getattr(self.top, '_tkui_toasts', [])
        if self in stack:
            stack.remove(self)
            self.destroy()
            _restack(self.top)

    def _pause(self, event=None):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        if self._leave_check:
            self.after_cancel(self._leave_check)
            self._leave_check = None

    def _maybe_resume(self, event=None):
        # Moving between this toast's own children fires Leave/Enter too; only
        # resume once the pointer has actually left the whole toast.
        self._leave_check = self.after(30, self._resume_if_outside)

    def _resume_if_outside(self):
        self._leave_check = None
        if not self.winfo_exists() or self._pointer_inside():
            return
        if not self._job:
            self._job = self.after(self.duration, self.dismiss)

    def _pointer_inside(self):
        try:
            widget = self.winfo_containing(*self.winfo_pointerxy())
        except tk.TclError:
            return False
        while widget is not None:
            if widget is self:
                return True
            widget = widget.master
        return False


def _restack(top):
    offset = None
    for item in reversed(getattr(top, '_tkui_toasts', [])):
        item.update_idletasks()
        offset = item.bottom if offset is None else offset
        item.place(relx=1, rely=1, anchor='se', x=-16, y=-offset)
        item.lift()
        offset += item.winfo_reqheight() + 8


def toast(widget, title, message='', kind='info', duration=3500, **options):
    """Show a notification. kind: info | success | warning | error."""
    return Toast(widget, title, message, kind, duration, **options)


class Dialog(tk.Toplevel):
    """Themed modal: serif title, message, optional ``body`` frame for custom content,
    right-aligned buttons with the default as the Accent button.

        dialog = Dialog(root, 'Rename', 'New name:')
        ttk.Entry(dialog.body).pack(fill='x')
        if dialog.show(): ...

    buttons = [(text, value)]; Enter returns ``default``, Escape/close return ``cancel``.
    """

    def __init__(self, parent, title, message='', buttons=(('Cancel', False), ('OK', True)), default=True,
                 cancel=False, width=440):
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.parent, self.result, self.cancel_value, self.default_value = parent, cancel, cancel, default
        outer = ttk.Frame(self, padding=(22, 18, 22, 16))
        outer.pack(fill='both', expand=True)
        ttk.Label(outer, text=title, style='Heading.TLabel').pack(anchor='w')
        if message:
            self.message = ttk.Label(outer, text=message, wraplength=width - 44, justify='left')
            self.message.pack(anchor='w', pady=(6, 0))
        # Scrolls instead of clipping/off-screening when a caller packs more into
        # ``body`` than fits (long content, many fields, large font size).
        self._body_container, self.body = scrollable(outer, bg_key='bg')
        self._body_container.pack(fill='both', expand=True, pady=(12, 0))
        row = ttk.Frame(outer)
        row.pack(fill='x', pady=(14, 0))
        self.buttons = {}
        for text, value in reversed(list(buttons)):
            button = ttk.Button(row, text=text, command=lambda v=value: self.close(v),
                                style='Accent.TButton' if value == default else 'TButton')
            button.pack(side='right', padx=(8, 0))
            self.buttons[value] = button
        self.bind('<Return>', lambda e: self.close(self.default_value))
        self.bind('<Escape>', lambda e: self.close(self.cancel_value))
        self.protocol('WM_DELETE_WINDOW', lambda: self.close(self.cancel_value))
        self.minsize(width, 1)
        paint_new(self)

    def close(self, value):
        self.result = value
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()
        # WAI-ARIA APG Dialog (Modal) pattern: return focus to whatever had it
        # before the dialog opened, so a keyboard user resumes where they left
        # off instead of losing their place to the window root.
        invoker = getattr(self, '_invoker', None)
        if invoker is not None:
            try:
                if invoker.winfo_exists():
                    invoker.focus_set()
            except tk.TclError:
                pass

    def present(self):
        """Centre over the parent window and show (non-blocking)."""
        paint_new(self)
        self.update_idletasks()
        top = self.parent.winfo_toplevel()
        self._invoker = top.focus_get()
        # Best-effort cap: leaves room for the title/message/buttons without
        # measuring their exact height; a body that already fits is unaffected.
        self._body_container.set_max_height(max(160, int(top.winfo_screenheight() * 0.55)))
        self.update_idletasks()
        x = top.winfo_rootx() + max(0, (top.winfo_width() - self.winfo_reqwidth()) // 2)
        y = top.winfo_rooty() + max(0, (top.winfo_height() - self.winfo_reqheight()) // 3)
        self.geometry(f'+{x}+{y}')
        self.deiconify()
        button = self.buttons.get(self.default_value)
        (button or self).focus_set()
        return self

    def show(self):
        """Modal: blocks until closed; returns the chosen value."""
        self.present()
        self.wait_visibility()
        # Local grab: keeps Tab/Shift+Tab (and clicks) confined to the dialog,
        # per the APG Dialog (Modal) pattern, while show() blocks.
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.wait_window()
        return self.result


def ask(parent, title, message, ok='OK', cancel='Cancel'):
    """Modal yes/no; returns True when confirmed."""
    return Dialog(parent, title, message, buttons=((cancel, False), (ok, True))).show()


def inform(parent, title, message, ok='OK'):
    Dialog(parent, title, message, buttons=((ok, True),)).show()
