"""Theme files, contrast rules, fonts and live style switching."""
import gc
import json
from tkinter import font, ttk

import pytest

import tkui
from tkui.theme import COLOR_KEYS, SERIF_FAMILIES, audit, contrast, load_theme, load_themes

THEMES = sorted(load_themes())


def test_version_is_semver():
    assert [part.isdigit() for part in tkui.__version__.split('.')] == [True, True, True]


def test_bundled_themes():
    assert {'house-dark', 'house-light', 'nord', 'dusk', 'solarized-dark', 'solarized-light',
            'high-contrast'} <= set(THEMES)


@pytest.mark.parametrize('theme_id', THEMES)
def test_theme_passes_readability_audit(theme_id):
    assert audit(load_themes()[theme_id]) == []


def test_house_palette_matches_law_library_look():
    dark = load_themes()['house-dark'].colors
    assert (dark['bg'], dark['fg'], dark['accent_fill']) == ('#1b1e25', '#c8ccd5', '#5b5ef0')
    assert 7 <= contrast(dark['fg'], dark['bg']) <= 11.5


def test_contrast_reference_values():
    assert round(contrast('#000000', '#ffffff'), 1) == 21.0
    assert contrast('#777777', '#777777') == 1


def test_audit_flags_harsh_and_unreadable(tmp_path):
    colors = dict(load_themes()['house-dark'].colors, fg='#ffffff', bg='#000000', muted='#222222')
    path = tmp_path / 'bad.json'
    path.write_text(json.dumps({'name': 'Bad', 'dark': True, 'colors': colors}))
    problems = audit(load_theme(path))
    assert any('soft range' in p for p in problems)
    assert any(p.startswith('muted on bg') for p in problems)


def test_audit_flags_low_contrast_ui_components(tmp_path):
    # WCAG 2.2 SC 1.4.11: a scrollbar thumb barely different from its track,
    # or a filled button barely different from the page, must be flagged.
    colors = dict(load_themes()['house-dark'].colors, thumb='#20242c', accent_fill='#1d1f26')
    path = tmp_path / 'low_contrast.json'
    path.write_text(json.dumps({'name': 'Low contrast', 'dark': True, 'colors': colors}))
    problems = audit(load_theme(path))
    assert any(p.startswith('thumb on trough') and 'non-text' in p for p in problems)
    assert any(p.startswith('accent_fill on bg') and 'non-text' in p for p in problems)


def test_invalid_theme_files_are_rejected(tmp_path):
    colors = dict(load_themes()['house-dark'].colors)
    del colors['danger']
    (tmp_path / 'missing.json').write_text(json.dumps({'colors': colors}))
    with pytest.raises(ValueError, match='danger'):
        load_theme(tmp_path / 'missing.json')
    (tmp_path / 'hex.json').write_text(json.dumps({'colors': dict(colors, danger='red')}))
    with pytest.raises(ValueError, match='#rrggbb'):
        load_theme(tmp_path / 'hex.json')


def test_extra_theme_directory_adds_themes(tmp_path):
    colors = dict(load_themes()['house-light'].colors, accent_fill='#0f766e', accent_hover='#0d6961',
                  accent_press='#0b5a53')
    (tmp_path / 'teal.json').write_text(json.dumps({'name': 'Teal', 'dark': False, 'colors': colors}))
    themes = load_themes(tmp_path)
    assert themes['teal'].name == 'Teal' and set(themes['teal'].colors) == set(COLOR_KEYS)


def style_contrast(root, name, states):
    style = ttk.Style(root)
    return contrast(_hex(root, style.lookup(name, 'foreground', states)),
                    _hex(root, style.lookup(name, 'background', states)))


def _hex(root, color):
    return '#' + ''.join(f'{v // 257:02x}' for v in root.winfo_rgb(str(color)))


STYLES = ['TButton', 'Accent.TButton', 'Header.TButton', 'Toolbar.TButton', 'TCheckbutton', 'TRadiobutton',
          'Card.TCheckbutton', 'Card.TRadiobutton', 'Treeview.Heading', 'TNotebook.Tab', 'TLabel', 'Muted.TLabel',
          'Heading.TLabel', 'Title.TLabel', 'Header.TLabel', 'HeaderMuted.TLabel', 'Status.TLabel', 'Logo.TLabel',
          'Card.TLabel', 'CardMuted.TLabel', 'CardHeading.TLabel', 'Success.TLabel', 'Warning.TLabel',
          'Danger.TLabel', 'CardSuccess.TLabel', 'CardWarning.TLabel', 'CardDanger.TLabel', 'Toast.TLabel',
          'ToastBody.TLabel', 'ToastClose.TLabel', 'SidebarItem.TLabel', 'SidebarItemHover.TLabel',
          'SidebarItemActive.TLabel', 'SidebarBadge.TLabel', 'SidebarSection.TLabel']
STATES = [(), ('active',), ('pressed',), ('selected', 'active'), ('disabled',), ('disabled', 'active', 'pressed')]


@pytest.mark.parametrize('theme_id', THEMES)
def test_control_text_is_readable_in_every_state(root, manager, theme_id):
    manager.apply(theme_id)
    minimum = 7 if manager.theme.high_contrast else 4.5
    # Disabled controls are exempt from AAA in high-contrast themes but still need 4.5.
    failures = [(name, states, round(style_contrast(root, name, states), 2))
                for name in STYLES for states in STATES
                if style_contrast(root, name, states) < (4.5 if 'disabled' in states else minimum)]
    assert failures == []


@pytest.mark.parametrize('theme_id', THEMES)
def test_selected_tab_matches_page_and_rows_are_readable(root, manager, theme_id):
    c = manager.apply(theme_id)
    style = ttk.Style(root)
    assert _hex(root, style.lookup('TNotebook.Tab', 'background', ('selected',))) == c['bg']
    assert contrast(_hex(root, style.lookup('Treeview', 'foreground', ('selected',))),
                    _hex(root, style.lookup('Treeview', 'background', ('selected',)))) >= 4.5
    assert contrast(c['muted'], c['raised']) >= 4.5  # placeholder text in entries


def _padding(root, name, states=()):
    value = ttk.Style(root).lookup(name, 'padding', states)
    return tuple(int(part) for part in str(value).replace(',', ' ').split())


def test_selected_tab_does_not_grow(root, manager):
    manager.apply()
    base = _padding(root, 'TNotebook.Tab')
    selected = _padding(root, 'TNotebook.Tab', ('selected',))
    assert selected == base
    assert base[0] >= 14 and base[1] >= 7


def test_secondary_button_is_ghost_on_surface(root, manager):
    c = manager.apply()
    style = ttk.Style(root)
    assert _hex(root, style.lookup('TButton', 'background')) == c['surface']
    assert _hex(root, style.lookup('TButton', 'background', ('active',))) == c['raised']
    assert int(style.lookup('TProgressbar', 'thickness')) <= 4
    assert style.lookup('TButton', 'width') in ('0', 0)
    assert style.lookup('Accent.TButton', 'width') in ('0', 0)


@pytest.mark.parametrize('size', [9, 11, 16])
def test_named_fonts_survive_and_follow_size(root, size):
    tkui.ThemeManager(root, size=size).apply()
    gc.collect()
    assert font.nametofont('UISerif').cget('size') == size + 1
    assert font.nametofont('UIHeading').cget('weight') == 'bold'
    available = {f.casefold() for f in font.families(root)}
    if available & {f.casefold() for f in SERIF_FAMILIES}:
        assert font.nametofont('UISerif').actual('family').casefold() in {f.casefold() for f in SERIF_FAMILIES}


def test_size_is_clamped_and_unknown_theme_rejected(root, manager):
    manager.apply(size=99)
    assert manager.size == tkui.theme.MAX_SIZE
    manager.set_size(-100)
    assert manager.size == tkui.theme.MIN_SIZE
    with pytest.raises(KeyError):
        manager.apply('no-such-theme')
    with pytest.raises(KeyError):
        tkui.ThemeManager(root, theme='no-such-theme')


def test_names_list_dark_themes_first(manager):
    names = manager.names()
    darks = [load_themes()[tid].dark for tid, _ in names]
    assert darks == sorted(darks, reverse=True)
    assert ('house-dark', 'House Dark') in names


def test_widgets_require_a_manager(root):
    with pytest.raises(RuntimeError, match='ThemeManager'):
        tkui.ThemeSelector(root)
