"""16x16 ASCII-art icons as X bitmaps that recolour with the theme.

    icons = IconSet(root)                       # after ThemeManager(root)
    icons.add_tab(notebook, page, 'Search', 'search')
    ttk.Button(bar, text='Save', image=icons.image('download'), compound='left')

No image files or icon-font glyph coverage needed. Add your own art:
``IconSet(root, {'star': [16 rows of '#'/' ']})``.
"""
import tkinter as tk

from .theme import get_manager

ICONS = {
    'book': ['', '', ' ######  ###### ', ' #    ####    # ', ' # ### ## ### # ', ' #    ##      # ',
             ' # ### ## ### # ', ' #    ##      # ', ' # ### ## ### # ', ' #    ##      # ',
             ' #    ##      # ', ' ######  ###### ', '       ##       '],
    'search': ['', '    #####       ', '  ##     ##     ', ' #         #    ', ' #         #    ',
               '#           #   ', '#           #   ', '#           #   ', ' #         #    ',
               ' #         #    ', '  ##     ###    ', '    ##### ###   ', '           ###  ',
               '            ### ', '             ## '],
    'chat': ['', ' ############## ', '#              #', '#              #', '#  ##  ##  ##  #',
             '#  ##  ##  ##  #', '#              #', '#              #', ' #####  ####### ', '     # #        ',
             '     ##         ', '     #          '],
    'chip': ['', '    # # # #     ', '    # # # #     ', '  ##########    ', '  #        #    ',
             '### ###### ###  ', '  # #    # #    ', '### #    # ###  ', '  # #    # #    ',
             '### ###### ###  ', '  #        #    ', '  ##########    ', '    # # # #     ', '    # # # #     '],
    'pin': ['', '     ######     ', '    ##    ##    ', '   ##      ##   ', '   #   ##   #   ',
            '   #  ####  #   ', '   #   ##   #   ', '   ##      ##   ', '    ##    ##    ',
            '     ##  ##     ', '      ####      ', '       ##       ', '', '  ############  '],
    'download': ['       ##       ', '       ##       ', '       ##       ', '       ##       ',
                 '   #   ##   #   ', '    #  ##  #    ', '     # ## #     ', '      ####      ',
                 '       ##       ', '', ' ##          ## ', ' ##          ## ', ' ############## ',
                 ' ############## '],
    'table': ['', ' ############## ', ' ############## ', ' #   #    #   # ', ' #   #    #   # ',
              ' ############## ', ' #   #    #   # ', ' #   #    #   # ', ' ############## ',
              ' #   #    #   # ', ' #   #    #   # ', ' ############## '],
    'form': ['', '  #########     ', '  #       ##    ', '  #       # #   ', '  #       ####  ',
             '  #  ######  #  ', '  #          #  ', '  #  ######  #  ', '  #          #  ',
             '  #  ####    #  ', '  #          #  ', '  ############  '],
    'bell': ['       ##       ', '     ######     ', '    ##    ##    ', '    #      #    ', '   ##      ##   ',
             '   #        #   ', '   #        #   ', '   #        #   ', '  ##        ##  ', '  #          #  ',
             ' ############## ', '', '      ####      ', '       ##       '],
    'palette': ['', '     ######     ', '   ##      ##   ', '  #  ##  ##  #  ', ' #   ##  ##   # ',
                ' #            # ', ' # ##      ## # ', ' # ##      ## # ', ' #       ##   # ',
                '  #     #  #  # ', '  #     #  # #  ', '   ##   ##  #   ', '     ####       '],
    'gear': ['', '      ####      ', '   #  #  #  #   ', '  ###      ###  ', '   #   ##   #   ',
             ' ##   #  #   ## ', ' #   #    #   # ', ' #   #    #   # ', ' ##   #  #   ## ',
             '   #   ##   #   ', '  ###      ###  ', '   #  #  #  #   ', '      ####      '],
    'sidebar': ['', ' ############## ', ' #    #       # ', ' # ## #       # ', ' #    #       # ',
                ' # ## #       # ', ' #    #       # ', ' # ## #       # ', ' #    #       # ',
                ' #    #       # ', ' #    #       # ', ' ############## '],
}


def icon_data(rows, scale=1):
    """Convert 16x16 ASCII art ('#' = ink) to ``scale``x XBM data.

    Nearest-neighbour pixel replication: crisp integer upscaling for HiDPI
    displays instead of leaving a fixed 16px bitmap for Tk to blur-stretch."""
    rows = (list(rows) + [''] * 16)[:16]
    size = 16 * scale
    data = []
    for row in rows:
        bits = row.ljust(16)[:16]
        scaled_row = ''.join(ch * scale for ch in bits)
        for _ in range(scale):
            for start in range(0, size, 8):
                chunk = scaled_row[start:start + 8]
                data.append(sum(1 << n for n, ch in enumerate(chunk) if ch == '#'))
    # Tk's XBM reader needs whitespace after the opening brace.
    return (f'#define icon_width {size}\n#define icon_height {size}\nstatic unsigned char icon_bits[] = {{\n'
            + ', '.join(f'0x{b:02x}' for b in data) + '};')


def _display_scale(widget):
    """Best-effort integer upscale factor for the widget's display, derived
    from Tk's own ``scaling`` (pixels per point; ~1.333 at the 96dpi baseline)."""
    try:
        scaling = float(widget.tk.call('tk', 'scaling'))
    except tk.TclError:
        return 1
    return max(1, round(scaling / 1.333))


class IconSet:
    """Per-icon bitmaps in four roles: 'muted', 'accent' (selected tab), 'fg'
    (plain buttons) and 'on_accent' (Accent buttons)."""

    ROLES = ('muted', 'accent', 'fg', 'on_accent')

    def __init__(self, widget, art=None):
        root = widget.nametowidget('.')
        self.manager = get_manager(root)
        self.art = {**ICONS, **(art or {})}
        scale = _display_scale(root)
        self.images = {name: {role: tk.BitmapImage(master=root, data=icon_data(rows, scale)) for role in self.ROLES}
                       for name, rows in self.art.items()}
        self.manager.subscribe(self.recolor)
        self.recolor(self.manager.colors)

    def recolor(self, colors):
        for roles in self.images.values():
            for role, image in roles.items():
                image.configure(foreground=colors[role])

    def image(self, name, role='fg'):
        return self.images[name][role]

    def tab_image(self, name):
        """Image spec for notebook tabs: muted normally, accent when selected."""
        return (self.images[name]['muted'], 'selected', self.images[name]['accent'])

    def add_tab(self, notebook, frame, text, icon, **options):
        notebook.add(frame, text=text, image=self.tab_image(icon), compound='left', **options)
