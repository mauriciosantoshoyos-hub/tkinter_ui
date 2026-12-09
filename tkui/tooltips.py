"""Delayed, non-focus-stealing tooltips with one application-wide enable switch."""
import tkinter as tk
from tkinter import ttk

from .theme import paint_new


class TooltipManager:
    """Attach descriptive help to widgets, including disabled buttons and dialogs.

    ``tips.attach(button, 'What this action does.')`` returns a tooltip.
    ``tips.set_enabled(False)`` hides visible help and cancels pending popups.
    Call from the Tk thread, like other widgets. No persistence is imposed.
    """

    def __init__(self, root, enabled=True, delay=500):
        if delay < 0:
            raise ValueError('Tooltip delay must not be negative')
        self.root, self.enabled, self.delay = root, bool(enabled), delay
        self.tips = {}
        self.closed = False
        self._bindings = {
            '<KeyPress>': root.bind('<KeyPress>', self.hide_all, add='+'),
            '<<ThemeChanged>>': root.bind('<<ThemeChanged>>', self.hide_all, add='+'),
            '<Destroy>': root.bind('<Destroy>', self._destroyed, add='+'),
        }

    def attach(self, widget, text):
        if self.closed:
            raise RuntimeError('Tooltip manager is closed')
        if not text or not text.strip():
            raise ValueError('Tooltip text must describe the action')
        if widget in self.tips:
            self.tips[widget].text = text
            self.tips[widget].hide()
        else:
            self.tips[widget] = _Tooltip(self, widget, text)
        return self.tips[widget]

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        if not self.enabled:
            self.hide_all()

    def hide_all(self, event=None):
        for tip in list(self.tips.values()):
            tip.hide()

    def _destroyed(self, event):
        if event.widget is self.root:
            self.close()

    def close(self):
        if self.closed:
            return
        self.closed = True
        for tip in list(self.tips.values()):
            tip.dispose()
        for sequence, binding in self._bindings.items():
            try:
                self.root.unbind(sequence, binding)
            except tk.TclError:
                pass
        self._bindings.clear()


class _Tooltip:
    def __init__(self, manager, widget, text):
        self.manager, self.widget, self.text = manager, widget, text
        self.window = self.label = self._job = None
        # Shown on mouse hover AND keyboard focus (WAI-ARIA APG Tooltip pattern:
        # "a tooltip ... displays ... when the element receives keyboard focus
        # or the mouse hovers over it") so keyboard-only users get the same help.
        self._bindings = {'<Enter>': widget.bind('<Enter>', self._schedule, add='+'),
                          '<FocusIn>': widget.bind('<FocusIn>', self._schedule, add='+'),
                          '<Destroy>': widget.bind('<Destroy>', self._destroyed, add='+')}
        for sequence in ('<Leave>', '<ButtonPress>', '<KeyPress>', '<FocusOut>', '<Unmap>'):
            self._bindings[sequence] = widget.bind(sequence, self.hide, add='+')

    def _schedule(self, event=None):
        self.manager.hide_all()
        if self.manager.enabled and not self.manager.closed:
            self._job = self.manager.root.after(self.manager.delay, self.show)

    def show(self):
        self._job = None
        if (self.manager.closed or not self.manager.enabled or not self.widget.winfo_exists()
                or not self.widget.winfo_ismapped()):
            return
        self.window = window = tk.Toplevel(self.manager.root)
        window.withdraw()
        window.overrideredirect(True)
        try:
            window.attributes('-topmost', True)
        except tk.TclError:  # Some minimal window managers have no topmost support.
            pass
        panel = ttk.Frame(window, style='Card.TFrame', padding=1)
        panel.pack(fill='both', expand=True)
        self.label = ttk.Label(panel, text=self.text, style='Card.TLabel', padding=(12, 8),
                               wraplength=min(360, max(100, window.winfo_screenwidth() - 40)),
                               justify='left', takefocus=False)
        self.label.pack()
        paint_new(window)
        window.update_idletasks()
        width, height = window.winfo_reqwidth(), window.winfo_reqheight()
        x = max(0, min(self.widget.winfo_rootx() + 12, window.winfo_screenwidth() - width - 8))
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        if y + height > window.winfo_screenheight() - 8:
            y = max(0, self.widget.winfo_rooty() - height - 6)
        window.geometry(f'+{x}+{y}')
        window.deiconify()
        # Deliberately no focus_set, grab_set or event loop of its own.

    def hide(self, event=None):
        if self._job is not None:
            try:
                self.manager.root.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        if self.window is not None:
            try:
                self.window.destroy()
            except tk.TclError:
                pass
            self.window = self.label = None

    def _destroyed(self, event):
        if event.widget is self.widget:
            self.dispose()

    def dispose(self):
        self.hide()
        self.manager.tips.pop(self.widget, None)
        for sequence, binding in self._bindings.items():
            try:
                self.widget.unbind(sequence, binding)
            except tk.TclError:
                pass
        self._bindings.clear()
