# tkui — themed Tkinter widgets

[![Buy Me a Coffee](https://img.shields.io/badge/Buy_Me_a_Coffee-support-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/mauriciosarr)

A drop-in widget library for Tk desktop apps in the house look: dark-first, indigo
accent, serif reading text, cards, icon tabs and chat bubbles (extracted from Law
Library). Standard library only; Python 3.9+ with Tk 8.6+.

```
tkui/            <- copy this folder into your project
  themes/*.json  <- colour themes (add your own)
demo.py          <- gallery of every widget and theme
tests/           <- real-Tk tests (contrast rules, widgets, demo)
```

## Use it

Copy `tkui/` next to your package (or into it) and:

```python
import tkinter as tk
from tkinter import ttk
import tkui

tkui.ensure_dpi_awareness()      # before the first native window (no-op off Windows)
root = tk.Tk()
manager = tkui.ThemeManager(root, theme='house-dark', size=11)

bar = tkui.header_bar(root, 'My app', 'What it does')
tkui.FontSizeButtons(bar).pack(side='right', padx=(10, 0))
tkui.ThemeSelector(bar).pack(side='right')       # theme dropdown, switches live
status = tkui.StatusBar(root)                    # create before the content
icons = tkui.IconSet(root)

notebook = ttk.Notebook(root)
notebook.pack(fill='both', expand=True, padx=16, pady=(8, 0))
page = tkui.page(notebook)
icons.add_tab(notebook, page, 'Search', 'search')
actions = tkui.page_header(page, 'Search', 'Find anything.')
ttk.Button(actions, text='Search', style='Accent.TButton').pack()

manager.apply()      # style everything; call again (or use the dropdown) to switch
root.mainloop()
```

Persist `manager.state()` (`{'theme': id, 'size': n}`) and pass it back to
`ThemeManager(root, **state)`. `ThemeSelector(on_change=...)` and
`FontSizeButtons(on_change=...)` give you the new state to save.

Call `tkui.ensure_dpi_awareness()` once, before the first `tk.Tk()` (and before any
other native window your app opens). It's a no-op off Windows — Tk reads the display
scale itself on X11/Wayland/macOS — but on Windows an unaware process gets OS
bitmap-stretched instead of rendering at the real resolution. `IconSet` reads Tk's
`scaling` at construction time and renders its bitmaps at a matching integer multiple,
so icons stay crisp; it does not re-scale if the window later moves to a monitor with
a different scale factor (Tk itself doesn't notify for that either).

Run the gallery: `python3 demo.py [--theme nord] [--size 12]`.

`tkui.__version__` identifies a copy. This folder is the master copy: make fixes here,
bump the version (major = breaking change), then re-copy `tkui/` into each project.

## Widgets

| Area | API |
|---|---|
| Theme | `ThemeManager(root, theme, size, theme_dirs=())` · `.apply(theme=None, size=None)` · `.set_size(±1)` · `.reset_size()` · `.subscribe(fn(colors))` · `.repaint(widget)` · `.names()` · `.colors` |
| Header | `header_bar(root, title, subtitle, logo='§')` · `ThemeSelector(parent)` · `FontSizeButtons(parent, reset=True)` |
| Pages | `page(notebook)` · `page_header(frame, title, hint)` → actions frame · `card(parent, title, hint)` → inner frame (`.card` is the border) · `balance_pane(pane, fraction)` · `scrollable(parent, max_height=, bg_key=, inner_style=)` → (outer, inner) a vertically scrollable area whose scrollbar only appears once content overflows |
| Icons | `IconSet(root, art=None)` · `.add_tab(nb, frame, text, icon)` · `.image(name, role='fg'\|'muted'\|'accent'\|'on_accent')` · 16×16 ASCII art in `ICONS`, rendered at an integer multiple of Tk's reported display scale |
| Data | `card_table(parent, [(key, label, width)], tree=False, sortable=True)` → (frame, tree) · even/odd row stripes · last column stretches · `sort_table` · `fit_table` · `card_text(parent, serif=False, editable=False)` → (frame, text) · `set_text` · `set_rich(text, [(str, tags)])` |
| Chat | `ChatTranscript(parent, on_cite=fn(n))` · `.user(text)` · `.begin_answer()` / `.update_answer(body)` / `.finish_answer([(n, title)])` · `.answer(body, sources=...)` · `.clear()` |
| Forms | `Form(parent)` · `.entry/.combo/.check/.radios(key, label, …, validate=fn)` · `.validate()` · `.values()` · `.set_error(key, msg)` · `required(msg)` · `SearchBox(parent, on_search, placeholder, live=False)` |
| Toolbar / nav | `Toolbar(parent)` · `.button(text, cmd, primary=False, icon=, icons=)` · `.separator()` · `.spacer()` · `.add(widget)` · `SidebarList(parent, [(key, label, badge?), ('-', 'Section')], on_select)` |
| Feedback | `toast(widget, title, message, kind='info'\|'success'\|'warning'\|'error', duration=3500)` (auto-dismiss pauses while hovered) · `Dialog(parent, title, message, buttons=[(text, value)], default, cancel)` (`.body`, `.present()`, `.show()`) · `ask(...)` → bool · `inform(...)` · `StatusBar(root)` `.set(text)` `.busy(flag, text)` |
| Threads | `Worker(root, on_busy=status.busy)` · `.submit(work, done(result, error))` · `.post(fn, *args)` from threads · `.close()` |
| Hover help | `TooltipManager(root, enabled=True, delay=500)` · `.attach(widget, description)` · `.set_enabled(bool)` · `.close()` |

ttk styles you can use directly: `Accent.TButton` (one per area; solid fill), `TButton` (ghost),
`Header.TButton`, `Toolbar.TButton`, `Card.TFrame`, `Heading/Title/Muted.TLabel`,
`Card/CardMuted/CardHeading.TLabel`, `Success/Warning/Danger.TLabel` (and `Card…`
variants), `Card.TCheckbutton`, `Card.TRadiobutton`, `Header.TCombobox`.
Text tags: `title heading serif muted label bold link chip success warning danger`.

## Hover help

Create one `TooltipManager(root)` per application and attach descriptive text to
buttons (including dialog buttons). A header `Header.TCheckbutton` labelled
`Info` can call `tips.set_enabled(info.get())`; the application decides whether
to persist that setting. Tooltips appear after a short hover, do not take focus,
and disappear on leave, click, key press or theme change. Disabling help also
cancels pending popups. Destroyed widgets are automatically detached.

## Themes

Bundled: House Dark, House Light, Nord, Dusk (mid-tone twilight, amber accent), Solarized Dark,
Solarized Light, High Contrast.
A theme is a JSON file; its file name is the id:

```json
{
  "name": "My Theme",
  "description": "Optional.",
  "dark": true,
  "high_contrast": false,
  "fonts": {"serif": ["Charter", "Georgia"], "sans": ["Inter"]},
  "colors": {
    "header": "#…", "bg": "#…", "surface": "#…", "raised": "#…", "border": "#…",
    "fg": "#…", "muted": "#…",
    "accent": "#…", "accent_fill": "#…", "accent_hover": "#…", "accent_press": "#…", "on_accent": "#…",
    "select": "#…", "trough": "#…", "thumb": "#…", "link": "#…", "chip": "#…",
    "user_bubble": "#…", "answer_bubble": "#…",
    "success": "#…", "warning": "#…", "danger": "#…"
  }
}
```

Layers go back to front: `header` (header and status bands) < `bg` (window) < `surface` (cards,
tables, text) < `raised` (buttons, fields, toasts). `accent` is accent *text*;
`accent_fill` is the Accent button fill with `on_accent` text on it. `fonts` is optional.

Put your own themes in a folder and load them with `ThemeManager(root, theme_dirs=['my_themes'])`.
Check them with `tkui.audit(tkui.load_theme(path))`, which returns a list of problems:
- every text colour needs at least 4.5:1 on each layer it is drawn on (7:1 for high-contrast themes);
- dark body text must stay between 7 and 11.5:1, so the soft look is never harsh;
- the four layers must be distinct.

## Rules that keep the look

- One `Accent.TButton` per area. Labels inside cards use `Card*` styles.
- Pack small preview panes `side='bottom'` before an expanding table.
- Show `StatusBar.busy(True)` only while work runs.
- Build Toplevels with `Dialog`, or call `manager.repaint(toplevel)` after building your own.
- Never touch Tk inside `Worker.submit` work functions. Capture the inputs first and send updates with `worker.post`.
- Classic Tk widgets (Text, Listbox, Canvas, Menu) are repainted on every apply. Give a custom widget a
  `_tkui_repaint(colors)` method, or use `manager.subscribe`.

## Clipping and scrolling

Nothing in the library clips silently: `card_table`/`card_text` (and `ChatTranscript`,
built on `card_text`) have their own scrollbars, `Dialog.body` and `SidebarList` sit in a
`scrollable()` area (scrollbar hidden until content actually overflows), and `FontSizeButtons`
can push text well past a layout's original design size. `Form`, `Toolbar` and a plain
`page()` do **not** scroll themselves — they're meant to be sized by their container. If you
put a `Form` with many fields, a long `Toolbar`, or any other growable content on a notebook
page or inside a fixed-height area, wrap it: `outer, inner = tkui.scrollable(parent); your_form
= tkui.Form(inner)`. Test enlarged font sizes and small windows; a hidden control is as broken
as a missing one.

## Accessibility

Desktop Tk has no ARIA, but several widgets borrow the industry-standard conventions from
[WCAG 2.2](https://www.w3.org/WAI/standards-guidelines/wcag/) and the
[WAI-ARIA Authoring Practices](https://www.w3.org/WAI/ARIA/apg/) since they describe the
behavior users (and Section 508-covered agencies, whose [ICT Testing Baseline](https://www.section508.gov/test/ict-testing-baseline-portfolio/)
still tests against WCAG 2.0 A/AA but cites the clearer WCAG 2.2 "Understanding" text) already
expect from a dialog, a tooltip, or a button:

- **Dialog (Modal) pattern.** `Dialog.show()` traps Tab/Shift+Tab inside the dialog (via a
  local `grab_set`, wrapping at the first/last focusable descendant), opens with focus on the
  dialog's default button, and restores focus to whatever invoked it once closed — never
  dumping a keyboard user back at the window root. `Dialog.present()` (the non-blocking
  variant) sets and restores focus the same way, without the grab, so it keeps working inside
  a caller's own event loop.
- **Tooltip pattern.** Tooltips now appear on keyboard focus (`<FocusIn>`), not only on mouse
  hover, so keyboard-only users get the same help text sighted mouse users do; they still
  close on blur, click, Escape/any keypress, or the pointer leaving.
- **Target Size (SC 2.5.8, WCAG 2.2 AA).** Interactive controls keep a hit area of at least
  24×24 px; the `Toast` close "×" was padded up from 18×15 to meet this.
- **Timing Adjustable (SC 2.2.1)** and **Content on Hover or Focus (SC 1.4.13).** `Toast`
  pauses its auto-dismiss timer while hovered and resumes the full duration on leave, so timed
  content doesn't disappear mid-read.
- **Contrast.** `audit(theme)` (also run per-theme in the test suite) checks every text colour
  against every layer it's drawn on for >= 4.5:1 (SC 1.4.3; >= 7:1 for `high_contrast` themes),
  and every non-text component — the scrollbar thumb against its track, a filled button against
  the page — for >= 3:1 (SC 1.4.11). All 7 bundled themes pass both; two (`nord`,
  `solarized-dark`) had their accent-button colours and every theme's scrollbar thumb adjusted
  to meet 1.4.11 when this was added. Hairline card/panel borders are deliberately exempt: since
  `header`/`bg`/`surface`/`raised` must already be four distinct colours, a panel's boundary is
  conveyed by that colour change, not by the border being the only cue.

## Tests

```
DISPLAY=:0 python3 -m pytest        # needs pytest and a display; skips if Tk cannot open one
```

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
