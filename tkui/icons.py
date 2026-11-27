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


def icon_data(rows):
    """Convert ASCII art ('#' = ink) to 16x16 XBM data."""
    rows = (list(rows) + [''] * 16)[:16]
    data = []
    for row in rows:
        bits = row.ljust(16)[:16]
        for start in (0, 8):
            data.append(sum(1 << n for n, ch in enumerate(bits[start:start + 8]) if ch == '#'))
    # Tk's XBM reader needs whitespace after the opening brace.
    return ('#define icon_width 16\n#define icon_height 16\nstatic unsigned char icon_bits[] = {\n'
            + ', '.join(f'0x{b:02x}' for b in data) + '};')


class IconSet:
    """Per-icon bitmaps in four roles: 'muted', 'accent' (selected tab), 'fg'
    (plain buttons) and 'on_accent' (Accent buttons)."""

    ROLES = ('muted', 'accent', 'fg', 'on_accent')

    def __init__(self, widget, art=None):
        root = widget.nametowidget('.')
        self.manager = get_manager(root)
        self.art = {**ICONS, **(art or {})}
        self.images = {name: {role: tk.BitmapImage(master=root, data=icon_data(rows)) for role in self.ROLES}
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
