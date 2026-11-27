"""Real-Tk tests: actual events, clicks, theme switches and worker delivery."""
import threading
import time
from tkinter import font, ttk

import pytest

import tkui


def click(widget, x=None, y=None):
    widget.update()
    x = widget.winfo_width() // 2 if x is None else x
    y = widget.winfo_height() // 2 if y is None else y
    widget.event_generate('<Enter>', x=x, y=y)
    widget.event_generate('<ButtonPress-1>', x=x, y=y)
    widget.event_generate('<ButtonRelease-1>', x=x, y=y)
    widget.update()


# ---- theme switching ------------------------------------------------------------

def test_theme_selector_switches_everything_live(root, manager, run):
    bar = tkui.header_bar(root, 'App', 'Sub')
    selector = tkui.ThemeSelector(bar)
    selector.pack(side='right')
    icons = tkui.IconSet(root)
    chat = tkui.ChatTranscript(root)
    chat.frame.pack(fill='both', expand=True)
    seen = []
    manager.subscribe(lambda c: seen.append(manager.theme_id))
    manager.apply()
    bubble = chat.user('Hello there')
    run(root, timeout=.1)
    assert list(selector['values']) == [name for _, name in manager.names()]
    assert selector.get() == 'House Dark'
    for index, (theme_id, name) in enumerate(manager.names()):
        selector.current(index)
        selector.event_generate('<<ComboboxSelected>>')
        run(root, timeout=.05)
        c = manager.colors
        assert manager.theme_id == theme_id and selector.get() == name
        assert chat.text.cget('bg') == c['surface']
        assert bubble.cget('bg') == c['user_bubble'] and bubble.bubble_label.cget('fg') == c['fg']
        image = icons.image('search', 'accent')
        assert str(image.tk.call(image.name, 'cget', '-foreground')) == c['accent']
        assert str(root.cget('background')) == c['bg']
        popdown = str(selector.tk.call('ttk::combobox::PopdownWindow', selector)) + '.f.l'
        assert str(selector.tk.call(popdown, 'cget', '-background')) == c['surface']
    assert seen[-1] == manager.names()[-1][0]


def test_font_size_buttons(root, manager):
    bar = tkui.header_bar(root, 'App')
    buttons = tkui.FontSizeButtons(bar)
    buttons.pack(side='right')
    manager.apply()
    states = []
    buttons.on_change = states.append
    buttons.larger.invoke()
    assert manager.size == 12 and font.nametofont('UISerif').cget('size') == 13
    buttons.smaller.invoke()
    buttons.smaller.invoke()
    assert manager.size == 10 and states[-1] == {'theme': 'house-dark', 'size': 10}
    assert ttk.Style(root).lookup('Header.TButton', 'width') in ('0', 0)


def test_new_toplevel_and_text_get_current_colors(root, manager):
    manager.apply('nord')
    frame, text = tkui.card_text(root)
    assert text.cget('bg') == manager.colors['surface']
    dialog = tkui.Dialog(root, 'Title', 'Message')
    assert dialog.cget('background') == manager.colors['bg']
    dialog.close(None)


# ---- layout -------------------------------------------------------------------------

def test_status_bar_shows_progress_only_while_busy(root, manager):
    status = tkui.StatusBar(root)
    manager.apply()
    status.busy(True, 'Working')
    assert status.progress.winfo_manager() == 'pack' and status.var.get() == 'Working'
    status.busy(False)
    assert status.progress.winfo_manager() == ''


def test_toolbar_spacer_pushes_items_right(root, manager, run):
    toolbar = tkui.Toolbar(root)
    toolbar.pack(fill='x')
    first = toolbar.button('Add', primary=True)
    toolbar.separator()
    toolbar.spacer()
    search = toolbar.add(tkui.SearchBox(toolbar))
    manager.apply()
    run(root, timeout=.1)
    assert str(first.cget('style')) == 'Accent.TButton'
    assert search.winfo_x() + search.winfo_width() > root.winfo_width() - 40


def test_sidebar_click_hover_and_keys(root, manager, run):
    picked = []
    sidebar = tkui.SidebarList(root, [('-', 'Group'), ('a', 'Alpha', 3), ('b', 'Beta'), ('c', 'Gamma')],
                               on_select=picked.append)
    sidebar.pack(fill='y', side='left')
    manager.apply()
    run(root, timeout=.1)
    row, stripe, label = sidebar.rows['b']
    click(label)
    assert picked == ['b'] and sidebar.selection == 'b'
    assert str(label.cget('style')) == 'SidebarItemActive.TLabel'
    assert str(stripe.cget('style')) == 'SidebarStripeActive.TFrame'
    sidebar.event_generate('<Down>')
    sidebar.event_generate('<Down>')
    sidebar.event_generate('<Up>')
    assert picked == ['b', 'c', 'c', 'b']
    assert str(sidebar.rows['c'][2].cget('style')) == 'SidebarItem.TLabel'
    hover = sidebar.rows['a'][2]
    hover.event_generate('<Enter>')
    assert str(hover.cget('style')) == 'SidebarItemHover.TLabel'
    hover.event_generate('<Leave>')
    assert str(hover.cget('style')) == 'SidebarItem.TLabel'


def test_page_header_and_card(root, manager):
    page = ttk.Frame(root)
    page.pack(fill='both', expand=True)
    actions = tkui.page_header(page, 'Title', 'Hint')
    ttk.Button(actions, text='Go').pack()
    inner = tkui.card(page, 'Card', 'Hint')
    inner.card.pack(fill='x')
    assert str(inner.card.cget('style')) == 'Card.TFrame' and str(inner.cget('style')) == 'CardInner.TFrame'


# ---- data -------------------------------------------------------------------------------

def test_table_heading_click_sorts_numbers_and_reverses(root, manager, run):
    frame, table = tkui.card_table(root, [('name', 'Name', 120), ('amount', 'Amount', 120)])
    frame.pack(fill='both', expand=True)
    for name, amount in (('b', '1,000'), ('a', '200'), ('c', '30')):
        table.insert('', 'end', values=(name, amount))
    manager.apply()
    run(root, timeout=.1)
    assert str(table.heading('name', 'anchor')) == 'w'
    click(table, x=180, y=8)  # second column heading
    assert [table.set(i, 'amount') for i in table.get_children()] == ['30', '200', '1,000']
    click(table, x=180, y=8)
    assert [table.set(i, 'amount') for i in table.get_children()] == ['1,000', '200', '30']
    tkui.fit_table(table)
    assert int(table.column('name', 'width')) >= 70
    assert [table.item(i, 'tags') for i in table.get_children()] == [('even',), ('odd',), ('even',)]
    odd = table.tag_configure('odd')['background']
    even = table.tag_configure('even')['background']
    assert even == manager.colors['surface'] and odd != even
    last = table['columns'][-1]
    assert str(table.column(last, 'stretch')) in ('1', 'true', 'True')


def test_set_rich_keeps_state(root, manager):
    _, text = tkui.card_text(root)
    tkui.set_rich(text, [('Title\n', ('title',)), ('body', ('serif',))])
    assert text.cget('state') == 'disabled' and text.get('1.0', 'end-1c') == 'Title\nbody'
    assert 'title' in text.tag_names('1.0')
    _, editable = tkui.card_text(root, editable=True)
    tkui.set_text(editable, 'x')
    assert editable.cget('state') == 'normal'


# ---- chat ----------------------------------------------------------------------------------

def test_chat_bubbles_streaming_and_citation_clicks(root, manager, run):
    cited = []
    chat = tkui.ChatTranscript(root, on_cite=cited.append)
    chat.frame.pack(fill='both', expand=True)
    manager.apply()
    run(root, timeout=.1)
    chat.user('A long question ' * 20)
    chat.begin_answer()
    chat.update_answer('Partial [1]')
    chat.update_answer('Final answer cites [1] and [2].')
    chat.finish_answer([(1, 'First'), (2, 'Second')])
    run(root, timeout=.2)
    content = chat.text.get('1.0', 'end')
    assert 'Partial' not in content and content.count('Final answer') == 1
    bubble = chat.bubbles()[0]
    assert bubble.bubble_label.cget('wraplength') < chat.text.winfo_width()
    chip = chat.text.tag_ranges('chip')[2]  # second chip start
    x, y, w, h = chat.text.bbox(f'{chip}+1c')
    chat.text.event_generate('<Enter>', x=x + 1, y=y + 1)
    chat.text.event_generate('<Motion>', x=x + 1, y=y + h // 2)
    chat.text.event_generate('<ButtonPress-1>', x=x + 1, y=y + h // 2)
    chat.text.event_generate('<ButtonRelease-1>', x=x + 1, y=y + h // 2)
    run(root, timeout=.1)
    assert cited == [2]
    assert chat.text.tag_cget('chip', 'background') == manager.colors['chip']
    root.geometry('600x500')
    run(root, timeout=.3)
    assert bubble.bubble_label.cget('wraplength') < chat.text.winfo_width()
    chat.clear()
    assert chat.bubbles() == [] and chat.text.get('1.0', 'end-1c') == ''
    assert not bubble.winfo_exists()


def test_answer_level_citation_callback_and_allowed_numbers(root, manager, run):
    transcript_cites, first, second = [], [], []
    chat = tkui.ChatTranscript(root, on_cite=transcript_cites.append)
    chat.frame.pack(fill='both', expand=True)
    manager.apply()
    chat.answer('One [1] and unknown [7].', on_cite=first.append, citations=[1], sources=[(1, 'A')])
    chat.begin_answer('Second', on_cite=second.append)
    chat.update_answer('Retrieving…', tags=('muted',))
    assert 'muted' in chat.text.tag_names(chat.text.search('Retrieving', '1.0'))
    chat.update_answer('Two [1].')
    chat.answer('Three [1].')
    run(root, timeout=.2)
    text = chat.text.get('1.0', 'end')
    assert 'unknown [7]' in text and 'Retrieving' not in text
    for tag, expected in (('cite-1-1', first), ('cite-2-1', second), ('cite-3-1', transcript_cites)):
        start = chat.text.tag_ranges(tag)[0]
        chat.text.see(start)
        run(root, timeout=.05)
        x, y, _, h = chat.text.bbox(f'{start}+1c')
        chat.text.event_generate('<Motion>', x=x + 1, y=y + h // 2)  # sets the 'current' mark
        chat.text.event_generate('<ButtonPress-1>', x=x + 1, y=y + h // 2)
        chat.text.event_generate('<ButtonRelease-1>', x=x + 1, y=y + h // 2)
        run(root, timeout=.05)
        assert expected == [1], tag
    assert len(chat.text.tag_ranges('chip')) == 6  # three chips, none for [7]


# ---- forms ------------------------------------------------------------------------------

def test_form_validation_errors_and_values(root, manager, run):
    form = tkui.Form(root)
    form.pack(fill='both', expand=True)
    form.entry('name', 'Name', validate=tkui.required('Name needed'))
    form.combo('plan', 'Plan', ['Free', 'Pro'])
    form.check('news', 'News', default=True)
    form.radios('size', 'Size', ['S', 'M'], default='M')
    manager.apply()
    assert form.validate() is False
    error = form.fields['name']['error']
    assert error.winfo_manager() == 'grid' and error.cget('text') == 'Name needed'
    assert str(form.fields['name']['widget'].cget('style')) == 'Invalid.TEntry'
    entry = form.fields['name']['widget']
    entry.focus_force()
    run(root, timeout=.05)
    entry.insert(0, 'Ada')
    entry.event_generate('<KeyRelease>', keysym='a')
    assert error.winfo_manager() == '' and str(entry.cget('style')) == 'TEntry'
    assert form.validate() is True
    assert form.values() == {'name': 'Ada', 'plan': 'Free', 'news': True, 'size': 'M'}


def test_search_box_placeholder_clear_and_live(root, manager, run):
    searches = []
    box = tkui.SearchBox(root, on_search=searches.append, placeholder='Find', live=True, delay=30)
    box.pack()
    other = ttk.Entry(root)
    other.pack()
    manager.apply()
    run(root, timeout=.05)
    assert box.get() == '' and box.var.get() == 'Find' and str(box.entry.cget('style')) == 'Placeholder.TEntry'
    box.entry.focus_force()
    run(root, timeout=.05)
    assert box.var.get() == '' and searches == []
    for letter in 'abc':
        box.entry.insert('end', letter)
    run(root, lambda: searches, timeout=1)
    run(root, timeout=.1)
    assert searches == ['abc'] and box.clear_button.winfo_manager() == 'pack'
    box.entry.event_generate('<Return>')
    assert searches[-1] == 'abc'
    box.clear_button.invoke()
    assert searches[-1] == '' and box.clear_button.winfo_manager() == ''
    other.focus_force()
    run(root, timeout=.05)
    assert box.var.get() == 'Find' and box.get() == ''


# ---- feedback ----------------------------------------------------------------------------

def test_toasts_stack_dismiss_and_expire(root, manager, run):
    manager.apply()
    run(root, timeout=.05)
    first = tkui.toast(root, 'One', 'first', 'success', duration=0)
    second = tkui.toast(root, 'Two', 'second', 'error', duration=0)
    run(root, timeout=.1)
    assert first.winfo_y() < second.winfo_y()
    second.title_label.event_generate('<Button-1>')  # the press destroys it
    run(root, timeout=.05)
    assert not second.winfo_exists() and root._tkui_toasts == [first]
    quick = tkui.toast(root, 'Quick', kind='warning', duration=50)
    run(root, lambda: not quick.winfo_exists(), timeout=1)
    assert not quick.winfo_exists()
    with pytest.raises(ValueError):
        tkui.toast(root, 'Bad', kind='nope')


def test_dialog_keys_and_buttons(root, manager, run):
    manager.apply()
    dialog = tkui.Dialog(root, 'Delete?', 'Really?', buttons=(('Cancel', False), ('Delete', True))).present()
    run(root, timeout=.05)
    assert str(dialog.buttons[True].cget('style')) == 'Accent.TButton'
    dialog.event_generate('<Return>')
    assert dialog.result is True and not dialog.winfo_exists()
    dialog = tkui.Dialog(root, 'Delete?', 'Really?').present()
    run(root, timeout=.05)
    dialog.event_generate('<Escape>')
    assert dialog.result is False


def test_ask_blocks_until_a_real_button_press(root, manager):
    manager.apply()

    def press():
        dialog = [w for w in root.winfo_children() if isinstance(w, tkui.Dialog)][0]
        dialog.buttons[True].invoke()
    root.after(150, press)
    assert tkui.ask(root, 'Confirm', 'Proceed?') is True


# ---- worker ------------------------------------------------------------------------------

def test_worker_delivers_on_tk_thread(root, manager, run):
    busy = []
    worker = tkui.Worker(root, on_busy=busy.append)
    results, progress = [], []
    main = threading.current_thread()

    def work():
        for n in range(3):
            worker.post(progress.append, n)
        time.sleep(.05)
        return 42

    worker.submit(work, lambda result, error: results.append((result, error, threading.current_thread() is main)))
    worker.submit(lambda: 1 / 0, lambda result, error: results.append((result, type(error), True)))
    assert worker.busy
    run(root, lambda: len(results) == 2, timeout=3)

    async def coro():
        return 'async'
    worker.submit(coro, lambda result, error: results.append((result, error, True)))
    run(root, lambda: len(results) == 3, timeout=3)
    assert results == [(42, None, True), (None, ZeroDivisionError, True), ('async', None, True)]
    assert progress == [0, 1, 2] and busy == [True, False, True, False] and not worker.busy
    worker.close()
    with pytest.raises(RuntimeError):
        worker.submit(lambda: None)


# ---- demo --------------------------------------------------------------------------------

def test_demo_gallery_every_tab_every_theme(root, run):
    import demo
    app = demo.Gallery(root)
    run(root, timeout=.2)
    assert [app.notebook.tab(t, 'text') for t in app.notebook.tabs()] == list(app.tabs)
    assert all(str(app.notebook.tab(t, 'compound')) == 'left' for t in app.notebook.tabs())
    for index, (theme_id, _) in enumerate(app.manager.names()):
        app.theme_selector.current(index)
        app.theme_selector.event_generate('<<ComboboxSelected>>')
        for frame in app.tabs.values():
            app.notebook.select(frame)
            run(root, timeout=.02)
        assert app.manager.theme_id == theme_id and theme_id in app.status.var.get().lower().replace(' ', '-')

    app.notebook.select(app.tabs['Chat'])
    app.composer.insert('1.0', 'What is streaming?')
    app.ask_button.invoke()
    assert str(app.ask_button.cget('state')) == 'disabled'
    run(root, lambda: not app.worker.busy, timeout=10)
    run(root, timeout=.1)
    assert 'Citation chips stay clickable' in app.chat.text.get('1.0', 'end')
    assert str(app.ask_button.cget('state')) == 'normal'

    app.notebook.select(app.tabs['Forms'])
    app.submit_form()
    assert app.form.fields['name']['error'].winfo_manager() == 'grid'
    for key, value in (('name', 'Ada'), ('email', 'ada@example.org'), ('password', 'secret-pass')):
        app.form.fields[key]['var'].set(value)
    app.submit_form()
    assert '"name": "Ada"' in app.form_output.get('1.0', 'end') and 'secret-pass' not in app.form_output.get('1.0', 'end')

    app.notebook.select(app.tabs['Tables'])
    app.search.set('Tax')
    app.filter_rows('Tax')
    assert app.table.get_children() and all('Tax' in ' '.join(app.table.item(i, 'values'))
                                             for i in app.table.get_children())
    app.close()
