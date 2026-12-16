"""Theme engine: JSON palettes, named fonts, ttk styles and live recolouring.

    manager = ThemeManager(root, theme='house-dark', size=11)
    ...build widgets...
    manager.apply()                 # or manager.apply('nord'), manager.set_size(+1)

Every ``apply`` restyles ttk, repaints classic Tk widgets (Text, Listbox, Canvas,
Toplevel) recursively, calls ``widget._tkui_repaint(colors)`` hooks and then every
``subscribe``d callback. Standard library only.
"""
import json
import re
import sys
import tkinter as tk
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import font, ttk

THEME_DIR = Path(__file__).resolve().parent / 'themes'


def ensure_dpi_awareness():
    """Opt in to per-monitor DPI awareness. Call once, before any ``tk.Tk()``
    (and before any other native window a toolkit might open).

    Tk itself already asks the OS for the display's scale and sizes fonts and
    widgets accordingly, but on Windows a process that hasn't declared itself
    DPI-aware gets bitmap-stretched by the OS instead, which blurs everything.
    X11/Wayland and macOS don't have this failure mode, so this is a no-op
    there. Never raises; returns whether awareness was actually set.
    """
    if sys.platform != 'win32':
        return False
    try:
        import ctypes
    except ImportError:
        return False
    for call in (
        lambda: ctypes.windll.shcore.SetProcessDpiAwarenessContext(-4),  # PER_MONITOR_AWARE_V2
        lambda: ctypes.windll.shcore.SetProcessDpiAwareness(2),  # PROCESS_PER_MONITOR_DPI_AWARE
        lambda: ctypes.windll.user32.SetProcessDPIAware(),  # fallback, system-DPI-aware only
    ):
        try:
            call()
            return True
        except (AttributeError, OSError):
            continue
    return False

# Layers, back to front: header/status band < window bg < cards (surface) < raised
# controls. Text colours keep >= 4.5:1 on every layer they are used on (tested).
COLOR_KEYS = (
    'header', 'bg', 'surface', 'raised', 'border',
    'fg', 'muted',
    'accent', 'accent_fill', 'accent_hover', 'accent_press', 'on_accent',
    'select', 'trough', 'thumb', 'link', 'chip',
    'user_bubble', 'answer_bubble',
    'success', 'warning', 'danger',
)

# First installed family wins. Themes may override with "fonts": {"serif": [...], "sans": [...]}.
SERIF_FAMILIES = ('Source Serif 4', 'Source Serif Pro', 'Noto Serif', 'Libertinus Serif', 'Charter',
                  'Bitstream Charter', 'DejaVu Serif', 'Liberation Serif', 'Georgia', 'Times New Roman',
                  'Times')
SANS_FAMILIES = ('Inter', 'Noto Sans', 'Cantarell', 'DejaVu Sans', 'Liberation Sans', 'Helvetica', 'Arial')

# Named fonts: serif for headings and reading text, sans for controls.
FONT_NAMES = ('UISerif', 'UISubheading', 'UIHeading', 'UITitle', 'UISmall', 'UISmallBold', 'UIBold', 'UITiny')

MIN_SIZE, MAX_SIZE = 8, 22
_HEX = re.compile(r'^#[0-9a-fA-F]{6}$')


# ---- Palettes -------------------------------------------------------------------

@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    dark: bool
    colors: dict
    high_contrast: bool = False
    fonts: dict = field(default_factory=dict)


def load_theme(path):
    """Read and validate one theme JSON file; the file stem is the theme id."""
    path = Path(path)
    data = json.loads(path.read_text(encoding='utf-8'))
    colors = data.get('colors', {})
    missing = [key for key in COLOR_KEYS if key not in colors]
    if missing:
        raise ValueError(f'{path.name}: missing colours {", ".join(missing)}')
    bad = [key for key, value in colors.items() if not _HEX.match(str(value))]
    if bad:
        raise ValueError(f'{path.name}: colours must be #rrggbb: {", ".join(bad)}')
    fonts_spec = data.get('fonts', {})
    if not isinstance(fonts_spec, dict) or not all(isinstance(v, list) for v in fonts_spec.values()):
        raise ValueError(f'{path.name}: "fonts" must map "serif"/"sans" to lists of family names')
    return Theme(id=path.stem, name=data.get('name', path.stem), dark=bool(data.get('dark', True)),
                 colors={key: colors[key].lower() for key in COLOR_KEYS},
                 high_contrast=bool(data.get('high_contrast', False)), fonts=fonts_spec)


def load_themes(*directories):
    """Themes from the bundled folder plus extra folders (later folders override ids)."""
    themes = {}
    for directory in (THEME_DIR, *directories):
        for path in sorted(Path(directory).glob('*.json')):
            theme = load_theme(path)
            themes[theme.id] = theme
    return themes


def contrast(first, second):
    """WCAG contrast ratio of two #rrggbb colours (no Tk needed)."""
    def luminance(color):
        channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels]
        return sum(v * w for v, w in zip(linear, (.2126, .7152, .0722)))
    values = sorted((luminance(first), luminance(second)))
    return (values[1] + .05) / (values[0] + .05)


# (text colour, layers it is drawn on). Every pair needs >= 4.5:1 (>= 7 for
# high-contrast themes).
TEXT_PAIRS = {
    'fg': ('header', 'bg', 'surface', 'raised', 'select', 'user_bubble', 'answer_bubble'),
    'muted': ('header', 'bg', 'surface', 'raised', 'answer_bubble'),
    'accent': ('bg', 'surface', 'chip'),
    'link': ('surface', 'answer_bubble'),
    'on_accent': ('accent_fill', 'accent_hover', 'accent_press'),
    'success': ('bg', 'surface', 'raised'),
    'warning': ('bg', 'surface', 'raised'),
    'danger': ('bg', 'surface', 'raised'),
}
# Non-text UI components (WCAG 2.2 SC 1.4.11 Non-text Contrast): every pair
# needs >= 3:1 against its background so the component's own boundary/fill is
# perceivable, independent of any text drawn on it. Hairline card/panel
# borders are deliberately NOT included here: header/bg/surface/raised are
# already required (below) to be four distinct colours, so a panel's
# boundary is conveyed by that background-colour change rather than by the
# border being the sole cue; the border is reinforcement, not required
# information.
NONTEXT_PAIRS = {
    'thumb': ('trough',),
    'accent_fill': ('bg', 'surface'),
}
# The house look: dark body text stays soft (~9-10:1); near-white on near-black
# (~15:1) was rejected as harsh. High-contrast themes are exempt.
SOFT_DARK_RANGE = (7, 11.5)
SOFT_LAYERS = ('header', 'bg', 'surface', 'raised', 'user_bubble', 'answer_bubble')


def audit(theme):
    """List of readability problems for a Theme (empty list = passes)."""
    c, problems = theme.colors, []
    minimum = 7 if theme.high_contrast else 4.5
    for text, layers in TEXT_PAIRS.items():
        for layer in layers:
            ratio = contrast(c[text], c[layer])
            if ratio < minimum:
                problems.append(f'{text} on {layer}: {ratio:.2f} < {minimum}')
    for component, layers in NONTEXT_PAIRS.items():
        for layer in layers:
            ratio = contrast(c[component], c[layer])
            if ratio < 3:
                problems.append(f'{component} on {layer}: {ratio:.2f} < 3 (non-text, SC 1.4.11)')
    if theme.dark and not theme.high_contrast:
        low, high = SOFT_DARK_RANGE
        for layer in SOFT_LAYERS:
            ratio = contrast(c['fg'], c[layer])
            if not low <= ratio <= high:
                problems.append(f'fg on {layer}: {ratio:.2f} outside soft range {low}-{high}')
    if len({c[k] for k in ('header', 'bg', 'surface', 'raised')}) != 4:
        problems.append('header/bg/surface/raised layers must be distinct')
    return problems


# ---- Fonts --------------------------------------------------------------------------

def _family(root, preferences):
    available = {name.casefold(): name for name in font.families(root)}
    return next((available[name.casefold()] for name in preferences if name.casefold() in available), None)


def apply_fonts(root, size, serif_families=SERIF_FAMILIES, sans_families=SANS_FAMILIES):
    serif = _family(root, serif_families) or _family(root, SERIF_FAMILIES) or 'Times'
    sans = _family(root, sans_families) or _family(root, SANS_FAMILIES)
    for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont', 'TkHeadingFont'):
        font.nametofont(name).configure(size=size, **({'family': sans} if sans else {}))
    base = font.nametofont('TkDefaultFont').actual('family')
    specs = {'UISerif': (serif, size + 1, 'normal'), 'UISubheading': (serif, size + 3, 'bold'),
             'UIHeading': (serif, size + 5, 'bold'), 'UITitle': (serif, size + 6, 'bold'),
             'UISmall': (base, size - 1, 'normal'), 'UISmallBold': (base, size - 1, 'bold'),
             'UIBold': (base, size, 'bold'), 'UITiny': (base, max(4, size // 3), 'normal')}
    for name, (family, points, weight) in specs.items():
        # Via Tcl: a Python font.Font(name=...) deletes the Tk font when collected.
        action = 'configure' if name in font.names(root) else 'create'
        root.tk.call('font', action, name, '-family', family, '-size', points, '-weight', weight)


def ensure_fonts(widget):
    """Create the named fonts if a widget is built before the first apply."""
    if 'UISerif' not in font.names(widget):
        apply_fonts(widget.nametowidget('.'), font.nametofont('TkDefaultFont').cget('size'))


# ---- ttk styles -------------------------------------------------------------------------

def apply_styles(root, c, size):
    style = ttk.Style(root)
    style.theme_use('clam')
    root.configure(background=c['bg'])
    style.configure('.', background=c['bg'], foreground=c['fg'], fieldbackground=c['raised'],
                    bordercolor=c['border'], lightcolor=c['bg'], darkcolor=c['bg'], troughcolor=c['trough'],
                    focuscolor=c['accent'], selectbackground=c['select'], selectforeground=c['fg'],
                    insertcolor=c['fg'], font='TkDefaultFont')
    style.map('.', background=[('disabled', c['bg']), ('active', c['surface'])],
              foreground=[('disabled', c['muted'])])

    # Surfaces.
    card = dict(bordercolor=c['border'], lightcolor=c['border'], darkcolor=c['border'], relief='solid',
                borderwidth=1)
    style.configure('TFrame', background=c['bg'])
    style.configure('Card.TFrame', background=c['surface'], **card)
    style.configure('Toolbar.TFrame', background=c['surface'], **card)
    style.configure('Sidebar.TFrame', background=c['surface'], **card)
    style.configure('Toast.TFrame', background=c['raised'], **card)
    style.configure('Header.TFrame', background=c['header'])
    style.configure('Status.TFrame', background=c['header'])
    style.configure('CardInner.TFrame', background=c['surface'])
    style.configure('ToastInner.TFrame', background=c['raised'])
    for kind, key in (('Info', 'accent_fill'), ('Success', 'success'), ('Warning', 'warning'),
                      ('Error', 'danger')):
        style.configure(f'Toast{kind}.TFrame', background=c[key])
    style.configure('SidebarItem.TFrame', background=c['surface'])
    style.configure('SidebarItemHover.TFrame', background=c['raised'])
    style.configure('SidebarItemActive.TFrame', background=c['select'])
    style.configure('SidebarStripe.TFrame', background=c['surface'])
    style.configure('SidebarStripeHover.TFrame', background=c['raised'])
    style.configure('SidebarStripeActive.TFrame', background=c['accent_fill'])

    # Labels: (background, foreground, font). Labels never look active/disabled.
    labels = {
        'TLabel': (c['bg'], c['fg'], None), 'Muted.TLabel': (c['bg'], c['muted'], None),
        'Heading.TLabel': (c['bg'], c['fg'], 'UISubheading'),
        'Title.TLabel': (c['bg'], c['fg'], 'UIHeading'),
        'Header.TLabel': (c['header'], c['fg'], 'UITitle'),
        'HeaderMuted.TLabel': (c['header'], c['muted'], 'UISmall'),
        'Status.TLabel': (c['header'], c['muted'], 'UISmall'),
        'Card.TLabel': (c['surface'], c['fg'], None), 'CardMuted.TLabel': (c['surface'], c['muted'], None),
        'CardHeading.TLabel': (c['surface'], c['fg'], 'UISubheading'),
        'Success.TLabel': (c['bg'], c['success'], 'UISmall'), 'Warning.TLabel': (c['bg'], c['warning'], 'UISmall'),
        'Danger.TLabel': (c['bg'], c['danger'], 'UISmall'),
        'CardSuccess.TLabel': (c['surface'], c['success'], 'UISmall'),
        'CardWarning.TLabel': (c['surface'], c['warning'], 'UISmall'),
        'CardDanger.TLabel': (c['surface'], c['danger'], 'UISmall'),
        'Toast.TLabel': (c['raised'], c['fg'], 'UIBold'), 'ToastBody.TLabel': (c['raised'], c['fg'], None),
        'ToastClose.TLabel': (c['raised'], c['muted'], 'UIBold'),
        'SidebarItem.TLabel': (c['surface'], c['fg'], None),
        'SidebarItemHover.TLabel': (c['raised'], c['fg'], None),
        'SidebarItemActive.TLabel': (c['select'], c['fg'], 'UIBold'),
        'SidebarBadge.TLabel': (c['chip'], c['accent'], 'UISmallBold'),
        'SidebarSection.TLabel': (c['surface'], c['muted'], 'UISmallBold'),
        'Logo.TLabel': (c['accent_fill'], c['on_accent'], 'UIHeading'),
    }
    for name, (bg, fg, face) in labels.items():
        style.configure(name, background=bg, foreground=fg, **({'font': face} if face else {}))
        if name != 'TLabel':
            style.map(name, background=[], foreground=[])
    style.configure('Logo.TLabel', padding=(9, 5), anchor='center')
    style.configure('SidebarBadge.TLabel', padding=(7, 1))
    style.configure('SidebarItem.TLabel', padding=(10, 8))
    style.configure('SidebarItemHover.TLabel', padding=(10, 8))
    style.configure('SidebarItemActive.TLabel', padding=(10, 8))
    style.configure('SidebarSection.TLabel', padding=(14, 12, 10, 6))
    style.configure('TSeparator', background=c['border'])
    style.configure('TLabelframe', background=c['bg'], bordercolor=c['border'], lightcolor=c['bg'],
                    darkcolor=c['bg'])
    style.configure('TLabelframe.Label', background=c['bg'], foreground=c['muted'], font='UISmallBold')

    # Buttons: Clam state maps beat the global palette, so map text AND fill
    # (incl. light/darkcolor) explicitly, disabled first. Secondary buttons are
    # ghost (surface fill) so the Accent button is the only solid block of colour.
    fill = [('disabled', c['bg']), ('pressed', c['select']), ('active', c['raised'])]
    text = [('disabled', c['muted']), ('pressed', c['fg']), ('active', c['fg'])]
    style.configure('TButton', padding=(14, 7), background=c['surface'], foreground=c['fg'],
                    bordercolor=c['border'], lightcolor=c['surface'], darkcolor=c['surface'], focuscolor=c['surface'],
                    width=0)
    style.map('TButton', background=fill, foreground=text, lightcolor=fill, darkcolor=fill,
              bordercolor=[('disabled', c['border']), ('focus', c['accent']), ('active', c['accent'])])
    accent = [('disabled', c['bg']), ('pressed', c['accent_press']), ('active', c['accent_hover'])]
    style.configure('Accent.TButton', padding=(14, 7), background=c['accent_fill'], foreground=c['on_accent'],
                    bordercolor=c['accent_fill'], lightcolor=c['accent_fill'], darkcolor=c['accent_fill'],
                    focuscolor=c['accent_fill'], font='UIBold', width=0)
    style.map('Accent.TButton', background=accent, lightcolor=accent, darkcolor=accent,
              foreground=[('disabled', c['muted']), ('pressed', c['on_accent']), ('active', c['on_accent'])],
              bordercolor=[('disabled', c['border']), ('pressed', c['accent_press']),
                           ('active', c['accent_hover']), ('focus', c['accent'])])
    header = [('disabled', c['header']), ('pressed', c['select']), ('active', c['raised'])]
    style.configure('Header.TButton', background=c['header'], foreground=c['fg'], bordercolor=c['border'],
                    lightcolor=c['header'], darkcolor=c['header'], focuscolor=c['header'], padding=(12, 5),
                    width=0)
    style.map('Header.TButton', background=header, lightcolor=header, darkcolor=header,
              foreground=[('disabled', c['muted']), ('pressed', c['fg']), ('active', c['fg'])],
              bordercolor=[('active', c['accent']), ('focus', c['accent'])])
    tool = [('disabled', c['surface']), ('pressed', c['select']), ('active', c['raised'])]
    style.configure('Toolbar.TButton', background=c['surface'], foreground=c['fg'], bordercolor=c['surface'],
                    lightcolor=c['surface'], darkcolor=c['surface'], focuscolor=c['surface'], padding=(10, 5),
                    width=0)
    style.map('Toolbar.TButton', background=tool, lightcolor=tool, darkcolor=tool,
              foreground=[('disabled', c['muted']), ('pressed', c['fg']), ('active', c['fg'])],
              bordercolor=[('focus', c['accent']), ('active', c['border'])])

    # Inputs: raised field, accent border on focus.
    focus_border = [('focus', c['accent']), ('disabled', c['border'])]
    style.configure('TEntry', padding=(8, 6), fieldbackground=c['raised'], foreground=c['fg'],
                    bordercolor=c['border'], lightcolor=c['raised'], darkcolor=c['raised'], insertcolor=c['fg'])
    style.map('TEntry', bordercolor=focus_border, lightcolor=[('focus', c['accent'])],
              fieldbackground=[('disabled', c['bg'])], foreground=[('disabled', c['muted'])])
    style.configure('Placeholder.TEntry', foreground=c['muted'])
    style.map('Placeholder.TEntry', foreground=[('disabled', c['muted'])])
    style.configure('Invalid.TEntry', bordercolor=c['danger'], lightcolor=c['raised'])
    style.map('Invalid.TEntry', bordercolor=[('focus', c['danger'])], lightcolor=[('focus', c['danger'])])
    for name, layer in (('TCombobox', c['raised']), ('Header.TCombobox', c['header'])):
        style.configure(name, padding=(8, 5), fieldbackground=layer, foreground=c['fg'],
                        background=layer, bordercolor=c['border'], lightcolor=layer,
                        darkcolor=layer, arrowcolor=c['muted'], arrowsize=12)
        style.map(name, fieldbackground=[('readonly', layer), ('disabled', layer)],
                  foreground=[('disabled', c['muted']), ('readonly', c['fg'])],
                  background=[('active', c['select']), ('pressed', c['select'])],
                  bordercolor=focus_border, lightcolor=[('focus', c['accent'])], arrowcolor=[('active', c['fg'])],
                  selectbackground=[('readonly', layer)], selectforeground=[('readonly', c['fg'])])
    for prefix, layer in (('', c['bg']), ('Card.', c['surface']), ('Header.', c['header'])):
        for name in ('TCheckbutton', 'TRadiobutton'):
            style.configure(prefix + name, background=layer, foreground=c['fg'], indicatorbackground=c['raised'],
                            indicatorforeground=c['on_accent'], upperbordercolor=c['border'],
                            lowerbordercolor=c['border'], indicatormargin=(0, 0, 8, 0), focuscolor=layer)
            style.map(prefix + name, indicatorbackground=[('disabled', layer), ('selected', c['accent_fill']),
                                                          ('active', c['select'])],
                      background=[('disabled', layer), ('active', layer)],
                      foreground=[('disabled', c['muted']), ('active', c['fg'])])

    # Notebook: flat tabs; selected tab matches the page bg, has a border and an
    # accent top edge. Set BOTH base and selected padding to the same values so
    # Clam cannot shrink the selected tab (and so the tab does not jump).
    tab_pad = (16, 8)
    style.configure('TNotebook', background=c['bg'], bordercolor=c['border'], lightcolor=c['bg'],
                    darkcolor=c['bg'], tabmargins=(4, 8, 4, 0))
    style.configure('TNotebook.Tab', padding=tab_pad, background=c['bg'], foreground=c['muted'],
                    bordercolor=c['bg'], lightcolor=c['bg'], darkcolor=c['bg'], focuscolor=c['bg'])
    style.map('TNotebook.Tab', padding=[('selected', tab_pad)],
              background=[('selected', c['bg']), ('active', c['raised'])],
              foreground=[('selected', c['fg']), ('active', c['fg'])],
              lightcolor=[('selected', c['accent'])],
              bordercolor=[('selected', c['border']), ('active', c['raised'])],
              focuscolor=[('selected', c['bg'])])

    # Tables: card-coloured, roomy rows, small bold muted headings.
    style.configure('Treeview', background=c['surface'], fieldbackground=c['surface'], foreground=c['fg'],
                    bordercolor=c['surface'], lightcolor=c['surface'], darkcolor=c['surface'],
                    rowheight=size * 2 + 14, borderwidth=0)
    style.map('Treeview', background=[('selected', c['select'])], foreground=[('selected', c['fg'])])
    style.configure('Treeview.Heading', background=c['surface'], foreground=c['muted'], padding=(10, 8),
                    font='UISmallBold', bordercolor=c['border'], lightcolor=c['surface'],
                    darkcolor=c['border'], relief='flat')
    heading = [('disabled', c['surface']), ('pressed', c['select']), ('active', c['raised'])]
    style.map('Treeview.Heading', background=heading, foreground=text,
              lightcolor=heading, darkcolor=[('active', c['border'])])

    # Slim scroll bars without arrow buttons.
    for orient, sticky in (('Vertical', 'ns'), ('Horizontal', 'ew')):
        name = orient + '.TScrollbar'
        style.layout(name, [(orient + '.Scrollbar.trough', {'sticky': sticky, 'children': [
            (orient + '.Scrollbar.thumb', {'expand': '1', 'sticky': 'nswe'})]})])
        style.configure(name, background=c['thumb'], troughcolor=c['trough'], bordercolor=c['trough'],
                        lightcolor=c['thumb'], darkcolor=c['thumb'], arrowsize=10, gripcount=0)
        thumb = [('disabled', c['trough']), ('pressed', c['accent']), ('active', c['muted'])]
        style.map(name, background=thumb, lightcolor=thumb, darkcolor=thumb)
    style.configure('TProgressbar', background=c['accent_fill'], troughcolor=c['raised'],
                    bordercolor=c['raised'], lightcolor=c['accent_fill'], darkcolor=c['accent_fill'], thickness=4)
    style.configure('TScale', background=c['accent_fill'], troughcolor=c['raised'], bordercolor=c['raised'],
                    lightcolor=c['accent_fill'], darkcolor=c['accent_fill'])
    style.map('TScale', background=[('active', c['accent_hover'])])
    style.configure('TPanedwindow', background=c['bg'])
    style.configure('Sash', sashthickness=12, gripcount=0, background=c['bg'], lightcolor=c['bg'],
                    darkcolor=c['bg'], bordercolor=c['bg'])
    for option, value in (('*TCombobox*Listbox.background', c['surface']),
                          ('*TCombobox*Listbox.foreground', c['fg']),
                          ('*TCombobox*Listbox.selectBackground', c['select']),
                          ('*TCombobox*Listbox.selectForeground', c['fg']),
                          ('*Menu.background', c['surface']), ('*Menu.foreground', c['fg']),
                          ('*Menu.activeBackground', c['select']), ('*Menu.activeForeground', c['fg'])):
        root.option_add(option, value)


def style_text(widget, c):
    """Rich-text tags for reading panes and chat transcripts."""
    pad = 16
    tags = {
        'title': {'foreground': c['fg'], 'font': 'UIHeading', 'spacing1': 2, 'spacing3': 8},
        'heading': {'foreground': c['accent'], 'font': 'UISubheading', 'spacing1': 8, 'spacing3': 2},
        'muted': {'foreground': c['muted'], 'font': 'UISmall'},
        'label': {'foreground': c['muted'], 'font': 'UISmallBold'},
        'serif': {'font': 'UISerif', 'spacing1': 6, 'spacing2': 3},
        'bold': {'font': 'UIBold'},
        'success': {'foreground': c['success']}, 'warning': {'foreground': c['warning']},
        'danger': {'foreground': c['danger']},
        'bubble-answer': {'background': c['answer_bubble'], 'lmargin1': pad, 'lmargin2': pad, 'rmargin': pad,
                          'lmargincolor': c['answer_bubble'], 'rmargincolor': c['answer_bubble'],
                          'font': 'UISerif', 'spacing2': 3},
        'bubble-pad': {'font': 'UITiny', 'spacing1': 4, 'spacing3': 4},
        'role': {'foreground': c['muted'], 'font': 'UISmallBold', 'spacing1': 14, 'spacing3': 6},
        'role-user': {'justify': 'right'},
        'user-line': {'justify': 'right', 'spacing3': 4},
        'sources-heading': {'foreground': c['muted'], 'font': 'UISmallBold', 'spacing1': 10, 'spacing3': 4},
        'link': {'foreground': c['link'], 'underline': False},
        'source': {'foreground': c['link'], 'font': 'TkDefaultFont', 'spacing1': 2},
        'chip': {'background': c['chip'], 'foreground': c['accent'], 'font': 'UISmallBold'},
    }
    for name, options in tags.items():
        widget.tag_configure(name, **options)
    for name in ('link', 'source', 'chip'):  # later tags win: keep inline styling above bubble fills
        widget.tag_raise(name)


def repaint(widget, c):
    """Recolour classic Tk widgets below ``widget``; ttk widgets follow their styles."""
    if isinstance(widget, (tk.Toplevel, tk.Tk)):
        widget.configure(background=c['bg'])
    if isinstance(widget, tk.Text):
        widget.configure(bg=c['surface'], fg=c['fg'], insertbackground=c['fg'], selectbackground=c['select'],
                         selectforeground=c['fg'], inactiveselectbackground=c['select'],
                         highlightthickness=0, borderwidth=0)
        style_text(widget, c)
    elif isinstance(widget, tk.Listbox):
        widget.configure(bg=c['surface'], fg=c['fg'], selectbackground=c['select'], selectforeground=c['fg'],
                         highlightthickness=1, highlightbackground=c['border'], highlightcolor=c['accent'],
                         relief='flat', borderwidth=0, activestyle='none')
    elif isinstance(widget, tk.Canvas) and not hasattr(widget, '_tkui_repaint'):
        widget.configure(bg=c['surface'], highlightthickness=0)
    elif isinstance(widget, tk.Menu):
        widget.configure(bg=c['surface'], fg=c['fg'], activebackground=c['select'], activeforeground=c['fg'],
                         disabledforeground=c['muted'], selectcolor=c['accent'], relief='flat', borderwidth=1)
    elif isinstance(widget, ttk.Combobox):
        # option_add only reaches popdowns created later; recolour this one now.
        listbox = str(widget.tk.call('ttk::combobox::PopdownWindow', widget)) + '.f.l'
        widget.tk.call(listbox, 'configure', '-background', c['surface'], '-foreground', c['fg'],
                       '-selectbackground', c['select'], '-selectforeground', c['fg'])
    hook = getattr(widget, '_tkui_repaint', None)
    if hook:
        hook(c)
    for child in widget.winfo_children():
        repaint(child, c)


# ---- Manager ---------------------------------------------------------------------

class ThemeManager:
    """Owns the active theme and text size for one Tk root.

    Widgets find it with ``get_manager(widget)``. ``subscribe(callback)`` runs
    ``callback(colors)`` after every apply (icons, custom canvases, app state).
    """

    def __init__(self, root, theme='house-dark', size=11, theme_dirs=()):
        self.root = root
        self.themes = load_themes(*theme_dirs)
        if theme not in self.themes:
            raise KeyError(f'Unknown theme {theme!r}; available: {", ".join(self.themes)}')
        self.theme_id = theme
        self.size = max(MIN_SIZE, min(MAX_SIZE, int(size)))
        self.default_size = self.size
        self._callbacks = []
        root._tkui_manager = self
        self._fonts()

    @property
    def theme(self):
        return self.themes[self.theme_id]

    @property
    def colors(self):
        return self.theme.colors

    def names(self):
        """[(id, display name)] in display-name order, dark themes first."""
        return [(t.id, t.name) for t in sorted(self.themes.values(), key=lambda t: (not t.dark, t.name))]

    def subscribe(self, callback):
        self._callbacks.append(callback)
        return callback

    def unsubscribe(self, callback):
        if callback in self._callbacks:
            self._callbacks.remove(callback)

    def _fonts(self):
        spec = self.theme.fonts
        apply_fonts(self.root, self.size, spec.get('serif', SERIF_FAMILIES), spec.get('sans', SANS_FAMILIES))

    def apply(self, theme=None, size=None):
        """Switch theme and/or size, restyle everything, notify subscribers."""
        if theme is not None:
            if theme not in self.themes:
                raise KeyError(f'Unknown theme {theme!r}')
            self.theme_id = theme
        if size is not None:
            self.size = max(MIN_SIZE, min(MAX_SIZE, int(size)))
        self._fonts()
        apply_styles(self.root, self.colors, self.size)
        repaint(self.root, self.colors)
        for callback in list(self._callbacks):
            callback(self.colors)
        self.root.event_generate('<<ThemeChanged>>', when='tail')
        return self.colors

    def set_size(self, delta):
        return self.apply(size=self.size + delta)

    def reset_size(self):
        """Return text size to what the app passed to the constructor."""
        return self.apply(size=self.default_size)

    def repaint(self, widget):
        """Repaint a freshly built Toplevel/subtree without a full restyle."""
        repaint(widget, self.colors)

    def state(self):
        """Serializable preferences: {'theme': id, 'size': n}."""
        return {'theme': self.theme_id, 'size': self.size}


def get_manager(widget):
    manager = getattr(widget.nametowidget('.'), '_tkui_manager', None)
    if manager is None:
        raise RuntimeError('Create tkui.ThemeManager(root) before building tkui widgets')
    return manager


def paint_new(widget):
    """Colour a widget built after the last apply (no-op before a manager exists)."""
    manager = getattr(widget.nametowidget('.'), '_tkui_manager', None)
    if manager is not None:
        manager.repaint(widget)
    return widget
