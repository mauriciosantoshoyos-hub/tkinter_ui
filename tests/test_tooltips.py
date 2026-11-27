"""Delayed, theme-aware hover help; a single switch controls every tooltip."""
from tkinter import ttk

import pytest

import tkui


def test_hover_help_shows_and_global_disable_hides_it(root, manager, run):
    button = ttk.Button(root, text='Collect')
    button.pack()
    manager.apply()
    root.update()
    help_manager = getattr(tkui, 'TooltipManager', None)
    assert help_manager is not None, 'tkui needs reusable hover help with a global toggle'
    tips = help_manager(root, delay=5)
    tip = tips.attach(button, 'Download missing chapters; keep completed downloads.')
    button.event_generate('<Enter>')
    assert run(root, lambda: tip.window is not None)
    assert tip.label.cget('text').startswith('Download missing')
    tips.set_enabled(False)
    assert tip.window is None
    button.event_generate('<Enter>')
    run(root, timeout=.03)
    assert tip.window is None
    tips.set_enabled(True)
    button.event_generate('<Enter>')
    assert run(root, lambda: tip.window is not None)
    button.event_generate('<Leave>')
    assert tip.window is None


def test_disable_cancels_pending_popup_and_destroy_cleans_up(root, manager, run):
    button = ttk.Button(root, text='Save')
    button.pack()
    manager.apply()
    help_manager = getattr(tkui, 'TooltipManager', None)
    assert help_manager is not None
    tips = help_manager(root, delay=20)
    tip = tips.attach(button, 'Save settings.')
    root.update()
    button.event_generate('<Enter>')
    tips.set_enabled(False)
    run(root, timeout=.04)
    assert tip.window is None
    tips.set_enabled(True)
    button.event_generate('<Enter>')
    button.destroy()
    run(root, timeout=.04)
    assert tip.window is None
    assert button not in tips.tips
    tips.close()


@pytest.mark.parametrize('theme_id', sorted(tkui.load_themes()))
def test_popup_is_readable_and_does_not_take_focus(root, manager, run, theme_id):
    button = ttk.Button(root, text='Help')
    button.pack()
    manager.apply(theme_id)
    help_manager = getattr(tkui, 'TooltipManager', None)
    assert help_manager is not None
    tips = help_manager(root, delay=0)
    tip = tips.attach(button, 'Explain this action without taking keyboard focus.')
    root.update()
    focus = root.focus_get()
    button.event_generate('<Enter>')
    assert run(root, lambda: tip.window is not None)
    assert root.focus_get() == focus
    style = ttk.Style(root)
    assert tkui.contrast(style.lookup('Card.TLabel', 'foreground'),
                         style.lookup('Card.TLabel', 'background')) >= 4.5
    button.event_generate('<ButtonPress-1>', x=2, y=2)
    assert tip.window is None
