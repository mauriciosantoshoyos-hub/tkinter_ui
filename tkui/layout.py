"""Window structure: header band, page headers, cards, toolbar, sidebar, status bar,
theme dropdown and text-size buttons."""
import tkinter as tk
from tkinter import ttk

from .theme import get_manager


def scrollable(parent, max_height=None, bg_key=None, inner_style=None, mousewheel=True):
    """A vertically scrollable area for content that might not fit: pack/grid
    widgets into the returned ``inner`` frame exactly as if it were a plain
    ``ttk.Frame``, and put the returned ``outer`` frame wherever the content
    frame would otherwise have gone (``outer.pack(fill='both', expand=True)``).

    A scrollbar appears only once content actually exceeds the visible height
    (or ``max_height`` in pixels, settable up front or later with
    ``outer.set_max_height(px)``); it stays hidden for content that already
    fits, so short content looks identical to a plain frame. The mouse wheel
    (and Linux Button-4/5) scrolls while the pointer is over the area.

    ``bg_key`` recolours the backing canvas from the theme on every apply
    (e.g. ``'surface'`` to match a card, ``'bg'`` for the window background);
    without it the canvas gets the library's default classic-widget colour.
    ``inner_style`` sets the ttk style of the content frame (default 'TFrame'),
    so it can match whatever surface it is replacing.
    """
    state = {'max_height': max_height}
    outer = ttk.Frame(parent)
    canvas = tk.Canvas(outer, highlightthickness=0, borderwidth=0, takefocus=False)
    vbar = ttk.Scrollbar(outer, orient='vertical', command=canvas.yview)
    canvas.configure(yscrollcommand=vbar.set)
    canvas.pack(side='left', fill='both', expand=True)
    inner = ttk.Frame(canvas, style=inner_style) if inner_style else ttk.Frame(canvas)
    window = canvas.create_window((0, 0), window=inner, anchor='nw')

    if bg_key:
        def recolor(colors):
            canvas.configure(bg=colors[bg_key])
        canvas._tkui_repaint = recolor
        try:
            recolor(get_manager(canvas).colors)
        except RuntimeError:
            pass

    def sync(event=None):
        if not canvas.winfo_exists():
            return
        canvas.configure(scrollregion=canvas.bbox('all') or (0, 0, 0, 0))
        width = canvas.winfo_width()
        if width > 1:
            canvas.itemconfigure(window, width=width)
        content_height = inner.winfo_reqheight()
        if state['max_height'] is not None:
            canvas.configure(height=min(state['max_height'], max(content_height, 1)))
        available = canvas.winfo_height()
        needs_scroll = available > 1 and content_height > available
        if needs_scroll and not vbar.winfo_manager():
            vbar.pack(side='right', fill='y')
        elif not needs_scroll and vbar.winfo_manager():
            vbar.pack_forget()

    def set_max_height(value):
        state['max_height'] = value
        sync()

    inner.bind('<Configure>', sync, add='+')
    canvas.bind('<Configure>', sync, add='+')
    outer.after_idle(sync)

    if mousewheel:
        def on_wheel(event):
            if event.num == 4:
                canvas.yview_scroll(-3, 'units')
            elif event.num == 5:
                canvas.yview_scroll(3, 'units')
            elif getattr(event, 'delta', 0):
                canvas.yview_scroll(-1 if event.delta > 0 else 1, 'units')
            return 'break'

        def grab(event=None):
            for sequence in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
                canvas.bind_all(sequence, on_wheel)

        def release(event=None):
            for sequence in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
                try:
                    canvas.unbind_all(sequence)
                except tk.TclError:
                    pass

        canvas.bind('<Enter>', grab, add='+')
        canvas.bind('<Leave>', release, add='+')
        canvas.bind('<Destroy>', release, add='+')

    outer.canvas, outer.inner, outer.sync, outer.set_max_height = canvas, inner, sync, set_max_height
    return outer, inner


def header_bar(root, title, subtitle='', logo='§'):
    """App header band: accent logo badge, serif title, muted subtitle, separator.
    Pack ``Header.TButton``s, ``ThemeSelector`` or ``FontSizeButtons`` into the
    returned frame with side='right'."""
    bar = ttk.Frame(root, style='Header.TFrame', padding=(20, 14))
    bar.pack(fill='x')
    badge = ttk.Frame(bar, style='Header.TFrame')
    badge.pack(side='left', fill='y')
    ttk.Label(badge, text=logo, style='Logo.TLabel').pack(expand=True)
    brand = ttk.Frame(bar, style='Header.TFrame')
    brand.pack(side='left', padx=(12, 0))
    ttk.Label(brand, text=title, style='Header.TLabel').pack(anchor='w')
    if subtitle:
        ttk.Label(brand, text=subtitle, style='HeaderMuted.TLabel').pack(anchor='w')
    ttk.Separator(root).pack(fill='x')
    return bar


def page_header(frame, title, hint=''):
    """Serif page title + muted hint; returns the right-hand action frame."""
    bar = ttk.Frame(frame)
    bar.pack(fill='x', pady=(0, 14))
    text = ttk.Frame(bar)
    text.pack(side='left', fill='x', expand=True)
    ttk.Label(text, text=title, style='Heading.TLabel').pack(anchor='w')
    if hint:
        ttk.Label(text, text=hint, style='Muted.TLabel').pack(anchor='w', pady=(2, 0))
    actions = ttk.Frame(bar)
    actions.pack(side='right', anchor='s')
    return actions


def page(notebook):
    """Standard padded tab page."""
    return ttk.Frame(notebook, padding=(20, 16))


def card(parent, title=None, hint=None, padding=(18, 16)):
    """Bordered surface panel. Use Card.* label/check styles inside it.
    Returns the inner content frame (pack the card with ``frame.card``)."""
    outer = ttk.Frame(parent, style='Card.TFrame', padding=padding)
    if title:
        ttk.Label(outer, text=title, style='CardHeading.TLabel').pack(anchor='w')
    if hint:
        ttk.Label(outer, text=hint, style='CardMuted.TLabel').pack(anchor='w', pady=(2, 0))
    inner = ttk.Frame(outer, style='CardInner.TFrame')
    inner.pack(fill='both', expand=True, pady=(10 if title or hint else 0, 0))
    inner.card = outer
    return inner


def balance_pane(pane, fraction, minimum=210):
    """Keep a ttk.PanedWindow's first sash at ``fraction`` of the width on resize."""
    def resize(event):
        if event.width > 400 and len(pane.panes()) > 1:
            pane.sashpos(0, max(minimum, int(event.width * fraction)))
    pane.bind('<Configure>', resize, add='+')


class StatusBar(ttk.Frame):
    """Bottom status band. Create it right after the header (it packs itself at the
    bottom) so it stays visible at small window sizes."""

    def __init__(self, root, text='Ready'):
        super().__init__(root, style='Status.TFrame', padding=(20, 7))
        self.pack(side='bottom', fill='x')
        ttk.Separator(root).pack(side='bottom', fill='x')
        self.var = tk.StringVar(value=text)
        ttk.Label(self, textvariable=self.var, style='Status.TLabel').pack(side='left')
        self.progress = ttk.Progressbar(self, mode='indeterminate', length=120)
        self.extra = ttk.Frame(self, style='Status.TFrame')
        self.extra.pack(side='right')

    def set(self, text):
        self.var.set(text)

    def busy(self, flag=True, text=None):
        """Show the moving bar only while work runs (a stopped bar leaves a stub)."""
        if text is not None:
            self.set(text)
        if flag:
            if not self.progress.winfo_ismapped():
                self.progress.pack(side='right', padx=(12, 0))
                self.progress.start(12)
        else:
            self.progress.stop()
            self.progress.pack_forget()


class Toolbar(ttk.Frame):
    """A card-coloured action row: buttons, separators, a spacer, any widget."""

    def __init__(self, parent, padding=(8, 6)):
        super().__init__(parent, style='Toolbar.TFrame', padding=padding)
        self._column = 0
        self.rowconfigure(0, weight=1)

    def add(self, widget, padx=2):
        widget.grid(row=0, column=self._column, padx=padx, sticky='ns' if isinstance(widget, ttk.Separator) else '')
        self._column += 1
        return widget

    def button(self, text, command=None, primary=False, icon=None, icons=None, **options):
        style = 'Accent.TButton' if primary else 'Toolbar.TButton'
        if icon is not None and icons is not None:
            options.update(image=icons.image(icon, 'on_accent' if primary else 'fg'), compound='left')
        return self.add(ttk.Button(self, text=text, command=command, style=style, **options))

    def separator(self):
        return self.add(ttk.Separator(self, orient='vertical'), padx=6)

    def spacer(self):
        """Everything added after this sits at the right edge."""
        spacer = ttk.Frame(self, style='CardInner.TFrame')
        self.add(spacer, padx=0)
        self.columnconfigure(self._column - 1, weight=1)
        return spacer


class SidebarList(ttk.Frame):
    """Navigation list with section titles, count badges, hover and an accent stripe.

    items: [(key, label), (key, label, badge), ('-', 'Section title')]. Meant for
    tens of entries (navigation); use card_table for data lists. Scrolls (with a
    scrollbar that only appears once needed) rather than clipping entries that
    don't fit the sidebar's height.
    """

    def __init__(self, parent, items=(), on_select=None, width=220):
        super().__init__(parent, style='Sidebar.TFrame', padding=(1, 6), width=width, takefocus=True)
        self.on_select = on_select
        self.rows = {}
        self.order = []
        self.selection = None
        self._hover = None
        self._container, self._list = scrollable(self, bg_key='surface', inner_style='Sidebar.TFrame')
        self._container.pack(fill='both', expand=True)
        self.bind('<Up>', lambda e: self.move(-1))
        self.bind('<Down>', lambda e: self.move(1))
        self.set_items(items)

    def set_items(self, items):
        for child in self._list.winfo_children():
            child.destroy()
        self.rows, self.order, self.selection = {}, [], None
        for item in items:
            key, label, *rest = item
            if key == '-':
                ttk.Label(self._list, text=label.upper(), style='SidebarSection.TLabel').pack(fill='x')
                continue
            row = ttk.Frame(self._list, style='SidebarItem.TFrame')
            row.pack(fill='x')
            stripe = ttk.Frame(row, style='SidebarStripe.TFrame', width=3)
            stripe.pack(side='left', fill='y')
            text = ttk.Label(row, text=label, style='SidebarItem.TLabel')
            text.pack(side='left', fill='x', expand=True, padx=(6, 0))
            badge = None
            if rest and rest[0] not in (None, ''):
                badge = ttk.Label(row, text=str(rest[0]), style='SidebarBadge.TLabel')
                badge.pack(side='right', padx=(4, 6))
            for widget in (row, stripe, text, badge):
                if widget is not None:
                    widget.bind('<Button-1>', lambda e, k=key: self.select(k, notify=True))
                    widget.bind('<Enter>', lambda e, k=key: self._set_hover(k))
                    widget.bind('<Leave>', lambda e, k=key: self._set_hover(None))
            self.rows[key] = (row, stripe, text)
            self.order.append(key)
        self._container.sync()

    def _paint(self, key):
        row, stripe, text = self.rows[key]
        state = 'Active' if key == self.selection else 'Hover' if key == self._hover else ''
        row.configure(style=f'SidebarItem{state}.TFrame')
        stripe.configure(style=f'SidebarStripe{state}.TFrame')
        text.configure(style=f'SidebarItem{state}.TLabel')

    def _set_hover(self, key):
        previous, self._hover = self._hover, key
        for name in {previous, key} - {None}:
            if name in self.rows:
                self._paint(name)

    def select(self, key, notify=False):
        previous, self.selection = self.selection, key
        for name in {previous, key} - {None}:
            self._paint(name)
        self.focus_set()
        if notify and self.on_select:
            self.on_select(key)

    def move(self, step):
        if not self.order:
            return 'break'
        index = self.order.index(self.selection) + step if self.selection in self.order else 0
        self.select(self.order[max(0, min(len(self.order) - 1, index))], notify=True)
        return 'break'


class ThemeSelector(ttk.Combobox):
    """Read-only dropdown of every loaded theme; picking one restyles the app live."""

    def __init__(self, parent, style='Header.TCombobox', width=16, on_change=None):
        self.manager = get_manager(parent)
        self.ids = [tid for tid, _ in self.manager.names()]
        names = [name for _, name in self.manager.names()]
        super().__init__(parent, values=names, state='readonly', style=style, width=width)
        self.on_change = on_change
        self.sync()
        self.bind('<<ComboboxSelected>>', self._picked)
        self.manager.subscribe(lambda colors: self.sync())

    def sync(self):
        if self.winfo_exists():
            self.set(self.manager.theme.name)

    def _picked(self, _event=None):
        self.selection_clear()
        self.manager.apply(self.ids[self.current()])
        if self.on_change:
            self.on_change(self.manager.state())


class FontSizeButtons(ttk.Frame):
    """A− / A+ / Reset header buttons bound to the manager's text size.

    ``reset`` restores the size the app constructed ``ThemeManager`` with
    (``manager.default_size``); pass ``reset=False`` to omit that button."""

    def __init__(self, parent, on_change=None, style='Header.TButton', reset=True):
        super().__init__(parent, style='Header.TFrame' if style == 'Header.TButton' else 'TFrame')
        self.manager = get_manager(parent)
        self.on_change = on_change
        self.smaller = ttk.Button(self, text='A−', style=style, command=lambda: self.change(-1))
        self.larger = ttk.Button(self, text='A+', style=style, command=lambda: self.change(1))
        self.smaller.pack(side='left', padx=2)
        self.larger.pack(side='left', padx=2)
        self.reset_button = None
        if reset:
            self.reset_button = ttk.Button(self, text='Reset', style=style, command=self.reset)
            self.reset_button.pack(side='left', padx=2)

    def change(self, delta):
        self.manager.set_size(delta)
        if self.on_change:
            self.on_change(self.manager.state())

    def reset(self):
        self.manager.reset_size()
        if self.on_change:
            self.on_change(self.manager.state())
