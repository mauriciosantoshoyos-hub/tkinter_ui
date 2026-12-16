"""tkui: reusable themed Tkinter widgets (stdlib only).

Copy this ``tkui`` folder into a project and::

    import tkinter as tk
    import tkui

    root = tk.Tk()
    manager = tkui.ThemeManager(root, theme='house-dark', size=11)
    bar = tkui.header_bar(root, 'My app', 'Subtitle')
    tkui.ThemeSelector(bar).pack(side='right')
    ...
    manager.apply()
    root.mainloop()

Themes are JSON files in ``tkui/themes`` (add more with ``ThemeManager(theme_dirs=[...])``).
"""
# Bump on every change to the master copy (/opt/data/tkinter_ui) so copies in
# projects can be compared with it: MAJOR = breaking API change.
__version__ = '1.8.0'

from .chat import ChatTranscript  # noqa: E402
from .data import card_table, card_text, fit_table, set_rich, set_text, sort_table
from .feedback import Dialog, Toast, ask, inform, toast
from .forms import Form, SearchBox, required
from .icons import ICONS, IconSet, icon_data
from .layout import (FontSizeButtons, SidebarList, StatusBar, ThemeSelector, Toolbar, balance_pane, card,
                     header_bar, page, page_header, scrollable)
from .theme import (COLOR_KEYS, THEME_DIR, Theme, ThemeManager, audit, contrast, ensure_dpi_awareness,
                    get_manager, load_theme, load_themes, style_text)
from .worker import Worker
from .tooltips import TooltipManager

__all__ = [
    'ChatTranscript', 'card_table', 'card_text', 'fit_table', 'set_rich', 'set_text', 'sort_table',
    'Dialog', 'Toast', 'ask', 'inform', 'toast', 'Form', 'SearchBox', 'required', 'ICONS', 'IconSet',
    'icon_data', 'FontSizeButtons', 'SidebarList', 'StatusBar', 'ThemeSelector', 'Toolbar', 'balance_pane',
    'card', 'header_bar', 'page', 'page_header', 'scrollable', 'COLOR_KEYS', 'THEME_DIR', 'Theme',
    'ThemeManager', 'audit', 'contrast', 'ensure_dpi_awareness', 'get_manager', 'load_theme', 'load_themes',
    'style_text', 'Worker', 'TooltipManager',
]
