"""tkui gallery: every widget, every theme.

    python3 demo.py [--theme nord] [--size 12]

Pick a theme from the header dropdown; A−/A+ change the text size live.
"""
import argparse
import json
import random
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk

sys.path.insert(0, str(Path(__file__).resolve().parent))

import tkui  # noqa: E402

COURTS = ('Supreme Court', 'Court of Appeal', 'District Court', 'Circuit Court', 'Tax Court')
TOPICS = ('Contract', 'Negligence', 'Privacy', 'Property', 'Tax', 'Employment', 'Copyright', 'Evidence')

ARTICLES = {
    'statutes': ('Library › Statutes › Title XLVI', 'Justifiable use of force',
                 [('776.012', 'Use or threatened use of force in defense of person.',
                   'A person is justified in using or threatening to use force, except deadly force, against '
                   'another when and to the extent that the person reasonably believes that such conduct is '
                   'necessary to defend himself or herself or another against the other\'s imminent use of '
                   'unlawful force.'),
                  ('776.013', 'Home protection; use or threatened use of deadly force.',
                   'A person is presumed to have held a reasonable fear of imminent peril of death or great bodily '
                   'harm to himself or herself or another when using or threatening to use defensive force that '
                   'is intended or likely to cause death or great bodily harm to another if the person against '
                   'whom the defensive force was used was in the process of unlawfully and forcefully entering a '
                   'dwelling, residence, or occupied vehicle.')]),
    'cases': ('Library › Cases › Appellate', 'Smith v. Jones (2024)',
              [('Holding', 'The duty of care extends to foreseeable third parties.',
                'The court held that a property owner who knew of a recurring hazard owed a duty to visitors who '
                'were foreseeably exposed to it, even when the visitors had not been expressly invited.'),
               ('Reasoning', 'Foreseeability, not invitation, defines the class.',
                'Earlier decisions treated invitation as decisive. The court reasoned that the modern rule asks '
                'whether harm to the plaintiff was a foreseeable consequence of the defendant\'s conduct.')]),
    'notes': ('Library › Notes', 'Research notes',
              [('Today', 'Compare the two standards side by side.',
                'Draft a short comparison table of the reasonable-belief standard and the presumption in home '
                'protection cases. Check whether later amendments changed the burden of proof.')]),
    'favourites': ('Collections › Favourites', 'Pinned passages',
                   [('Pinned', 'Three passages saved for the brief.',
                     'Favourites collect sections from any source so they can be exported together. Use the '
                     'sidebar to switch between collections; the reading pane keeps its scroll position.')]),
    'recent': ('Collections › Recent', 'Recently opened',
               [('This week', 'Five documents opened.',
                 'Recent items are listed newest first. Clearing the list does not delete the documents.')]),
}

SWATCH_KEYS = ('header', 'bg', 'surface', 'raised', 'border', 'fg', 'muted', 'accent', 'accent_fill', 'select',
               'link', 'chip', 'user_bubble', 'answer_bubble', 'success', 'warning', 'danger')


class Gallery:
    def __init__(self, root, theme='house-dark', size=11):
        self.root = root
        root.title('tkui gallery')
        root.geometry('1180x800')
        root.minsize(940, 640)
        self.manager = tkui.ThemeManager(root, theme=theme, size=size)
        self.tooltips = tkui.TooltipManager(root)
        self.info = tk.BooleanVar(value=True)
        bar = tkui.header_bar(root, 'tkui gallery', 'Reusable themed widgets for Tkinter apps')
        self.info_check = ttk.Checkbutton(bar, text='Info', variable=self.info, style='Header.TCheckbutton',
                                          command=lambda: self.tooltips.set_enabled(self.info.get()))
        self.info_check.pack(side='right', padx=(12, 0))
        self.tooltips.attach(self.info_check, 'Enable or disable hover help throughout this window.')
        self.font_buttons = tkui.FontSizeButtons(bar)
        self.font_buttons.pack(side='right', padx=(10, 0))
        self.tooltips.attach(self.font_buttons.smaller, 'Reduce the text size throughout the gallery.')
        self.tooltips.attach(self.font_buttons.larger, 'Increase the text size throughout the gallery.')
        self.theme_selector = tkui.ThemeSelector(bar)
        self.theme_selector.pack(side='right')
        self.tooltips.attach(self.theme_selector, 'Choose a color theme; the entire gallery updates immediately.')
        ttk.Label(bar, text='Theme', style='HeaderMuted.TLabel').pack(side='right', padx=(0, 8))
        self.status = tkui.StatusBar(root)
        self.worker = tkui.Worker(root, on_busy=self.status.busy)
        self.icons = tkui.IconSet(root)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=16, pady=(8, 0))
        self.tabs = {}
        for name, icon, build in (('Overview', 'palette', self.build_overview), ('Forms', 'form', self.build_forms),
                                  ('Tables', 'table', self.build_tables), ('Reader', 'book', self.build_reader),
                                  ('Chat', 'chat', self.build_chat), ('Feedback', 'bell', self.build_feedback)):
            frame = tkui.page(self.notebook)
            self.icons.add_tab(self.notebook, frame, name, icon)
            build(frame)
            self.tabs[name] = frame
        self.manager.subscribe(lambda colors: self.show_state())
        self.manager.apply()
        root.protocol('WM_DELETE_WINDOW', self.close)

    def show_state(self):
        self.status.set(f'Theme: {self.manager.theme.name}  ·  text size {self.manager.size}')

    def close(self):
        self.worker.close(wait=False)
        self.root.destroy()

    # ---- Overview ----------------------------------------------------------------
    def build_overview(self, frame):
        tkui.page_header(frame, 'Overview', 'Buttons, choices, text styles and the active palette.')
        grid = ttk.Frame(frame)
        grid.pack(fill='both', expand=True)
        grid.columnconfigure((0, 1), weight=1, uniform='col')
        grid.rowconfigure(1, weight=1)

        buttons = tkui.card(grid, 'Buttons', 'One Accent button per area for the main action.')
        buttons.card.grid(row=0, column=0, sticky='nsew', padx=(0, 8), pady=(0, 16))
        row = ttk.Frame(buttons, style='CardInner.TFrame')
        row.pack(anchor='w')
        ttk.Button(row, text='Primary action', style='Accent.TButton',
                   command=lambda: tkui.toast(self.root, 'Primary action', 'Accent buttons mark the main step.',
                                              'success')).pack(side='left')
        ttk.Button(row, text='Secondary').pack(side='left', padx=8)
        ttk.Button(row, text='Disabled', state='disabled').pack(side='left')
        ttk.Button(row, text='Icon', image=self.icons.image('gear'), compound='left').pack(side='left', padx=8)
        self.progress_value = tk.IntVar(value=40)
        line = ttk.Frame(buttons, style='CardInner.TFrame')
        line.pack(fill='x', pady=(14, 0))
        ttk.Label(line, text='Progress', style='CardMuted.TLabel').pack(side='left')
        ttk.Scale(line, from_=0, to=100, variable=self.progress_value).pack(side='left', fill='x', expand=True,
                                                                             padx=10)
        ttk.Progressbar(buttons, variable=self.progress_value, maximum=100).pack(fill='x', pady=(8, 0))

        choices = tkui.card(grid, 'Choices', 'Checks, radios, dropdowns and entries.')
        choices.card.grid(row=0, column=1, sticky='nsew', padx=(8, 0), pady=(0, 16))
        checks = ttk.Frame(choices, style='CardInner.TFrame')
        checks.pack(anchor='w')
        ttk.Checkbutton(checks, text='Include repealed', style='Card.TCheckbutton',
                        variable=tk.BooleanVar(value=True)).pack(side='left')
        ttk.Checkbutton(checks, text='Disabled', style='Card.TCheckbutton', state='disabled').pack(side='left',
                                                                                                   padx=14)
        self.mode = tk.StringVar(value='Hybrid')
        radios = ttk.Frame(choices, style='CardInner.TFrame')
        radios.pack(anchor='w', pady=(8, 0))
        for value in ('Hybrid', 'Keyword', 'Semantic'):
            ttk.Radiobutton(radios, text=value, value=value, variable=self.mode,
                            style='Card.TRadiobutton').pack(side='left', padx=(0, 14))
        fields = ttk.Frame(choices, style='CardInner.TFrame')
        fields.pack(fill='x', pady=(10, 0))
        combo = ttk.Combobox(fields, values=list(COURTS), state='readonly', width=18)
        combo.set(COURTS[0])
        combo.bind('<<ComboboxSelected>>', lambda e: combo.selection_clear())
        combo.pack(side='left')
        entry = ttk.Entry(fields)
        entry.insert(0, 'Editable entry')
        entry.pack(side='left', fill='x', expand=True, padx=(10, 0))

        type_card = tkui.card(grid, 'Typography', 'Serif headings and reading text, sans controls.')
        type_card.card.grid(row=1, column=0, sticky='nsew', padx=(0, 8))
        for text, style in (('Card heading (serif)', 'CardHeading.TLabel'), ('Body text on a card', 'Card.TLabel'),
                            ('Muted hint or metadata', 'CardMuted.TLabel'), ('Saved successfully', 'CardSuccess.TLabel'),
                            ('Index is out of date', 'CardWarning.TLabel'), ('Could not connect', 'CardDanger.TLabel')):
            ttk.Label(type_card, text=text, style=style).pack(anchor='w', pady=2)

        palette = tkui.card(grid, 'Palette', 'Colour keys every theme JSON defines.')
        palette.card.grid(row=1, column=1, sticky='nsew', padx=(8, 0))
        self.swatches = tk.Canvas(palette, height=200, highlightthickness=0)
        self.swatches.pack(fill='both', expand=True)
        self.swatches._tkui_repaint = self.draw_swatches
        self.swatches.bind('<Configure>', lambda e: self.draw_swatches(self.manager.colors))

    def draw_swatches(self, colors):
        canvas = self.swatches
        canvas.configure(bg=colors['surface'])
        canvas.delete('all')
        width = max(canvas.winfo_width(), 300)
        columns = 3 if width > 420 else 2
        cell = width // columns
        for index, key in enumerate(SWATCH_KEYS):
            x, y = (index % columns) * cell, (index // columns) * 30
            canvas.create_rectangle(x + 2, y + 4, x + 24, y + 24, fill=colors[key], outline=colors['border'])
            canvas.create_text(x + 32, y + 14, text=key, anchor='w', fill=colors['fg'], font='UISmall')

    # ---- Forms --------------------------------------------------------------------
    def build_forms(self, frame):
        actions = tkui.page_header(frame, 'Forms', 'Labels, hints, inline validation and a submit flow.')
        body = ttk.Frame(frame)
        body.pack(fill='both', expand=True)
        body.columnconfigure(0, weight=3, uniform='f')
        body.columnconfigure(1, weight=2, uniform='f')
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky='nsew', padx=(0, 16))
        self.form = form = tkui.Form(left)
        form.pack(fill='x')
        form.entry('name', 'Full name', hint='As it should appear on documents.', validate=tkui.required())
        form.entry('email', 'Email', validate=lambda v: None if '@' in v and '.' in v.split('@')[-1]
                   else 'Enter an email address like name@example.org')
        form.entry('password', 'Password', show='•', hint='At least 8 characters.',
                   validate=lambda v: None if len(v) >= 8 else 'Too short (8 characters minimum)')
        form.combo('jurisdiction', 'Jurisdiction', ['Florida', 'New York', 'Texas', 'California'])
        form.radios('plan', 'Plan', ['Free', 'Pro', 'Team'], default='Pro')
        form.check('updates', 'Email me when new statutes are collected', default=True)
        row = ttk.Frame(left)
        row.pack(fill='x', pady=(4, 0))
        ttk.Button(row, text='Save profile', style='Accent.TButton', command=self.submit_form).pack(side='left')
        ttk.Button(actions, text='Reset', command=self.reset_form).pack(side='right')
        output = tkui.card(body, 'Submitted values', 'Shown after a successful save.')
        output.card.grid(row=0, column=1, sticky='nsew')
        self.form_output_frame, self.form_output = tkui.card_text(output, height=8)
        self.form_output_frame.pack(fill='both', expand=True)
        tkui.set_rich(self.form_output, [('Nothing saved yet.', ('muted',))])

    def submit_form(self):
        if not self.form.validate():
            tkui.toast(self.root, 'Check the form', 'Some fields need attention.', 'error')
            return
        values = dict(self.form.values(), password='••••••••')
        tkui.set_rich(self.form_output, [('Saved\n', ('heading',)), (json.dumps(values, indent=2), ())])
        tkui.toast(self.root, 'Profile saved', f'Welcome, {values["name"]}.', 'success')

    def reset_form(self):
        for field in self.form.fields.values():
            variable = field['var']
            variable.set(False if isinstance(variable, tk.BooleanVar) else '')
        self.form.fields['jurisdiction']['var'].set('Florida')
        self.form.fields['plan']['var'].set('Pro')
        self.form.clear_errors()
        tkui.set_rich(self.form_output, [('Nothing saved yet.', ('muted',))])

    # ---- Tables ----------------------------------------------------------------------
    def build_tables(self, frame):
        tkui.page_header(frame, 'Tables', 'Toolbar, live search, sortable columns and a preview pane.')
        toolbar = tkui.Toolbar(frame)
        toolbar.pack(fill='x', pady=(0, 10))
        toolbar.button('Add row', self.add_row, primary=True, icon='download', icons=self.icons)
        self.delete_button = toolbar.button('Delete', self.delete_rows, state='disabled')
        toolbar.separator()
        toolbar.button('Fit columns', lambda: tkui.fit_table(self.table))
        toolbar.spacer()
        self.search = tkui.SearchBox(toolbar, on_search=self.filter_rows, placeholder='Filter cases…', live=True)
        toolbar.add(self.search)
        preview_frame, self.preview = tkui.card_text(frame, height=5, serif=True)
        preview_frame.pack(side='bottom', fill='x', pady=(10, 0))  # before the table, or it starves
        table_frame, self.table = tkui.card_table(frame, [('ref', 'Ref', 80), ('title', 'Title', 300),
                                                          ('court', 'Court', 160), ('year', 'Year', 70),
                                                          ('amount', 'Amount', 110)], selectmode='extended')
        table_frame.pack(fill='both', expand=True)
        rng = random.Random(7)
        self.rows = []
        for n in range(1, 41):
            topic = rng.choice(TOPICS)
            self.rows.append((f'C-{n:03}', f'{topic} dispute No. {rng.randint(10, 99)}', rng.choice(COURTS),
                              str(rng.randint(1998, 2026)), f'{rng.randint(1, 900) * 1000:,}'))
        self.filter_rows('')
        self.table.bind('<<TreeviewSelect>>', lambda e: self.preview_row())
        tkui.set_rich(self.preview, [('Select a row to preview it.', ('muted',))])

    def filter_rows(self, text):
        needle = text.casefold().strip()
        self.table.delete(*self.table.get_children())
        for row in self.rows:
            if not needle or any(needle in value.casefold() for value in row):
                self.table.insert('', 'end', iid=row[0], values=row)
        self.status.set(f'{len(self.table.get_children())} of {len(self.rows)} cases')

    def preview_row(self):
        selection = self.table.selection()
        self.delete_button.configure(state='normal' if selection else 'disabled')
        if not selection:
            return
        ref, title, court, year, amount = self.table.item(selection[0], 'values')
        tkui.set_rich(self.preview, [(f'{court} · {year} · {ref}\n', ('muted',)), (title + '\n', ('title',)),
                                     (f'Amount in dispute: {amount}. ', ('serif',)),
                                     ('Open full record', ('link',))])

    def add_row(self):
        n = len(self.rows) + 1
        row = (f'C-{n:03}', 'New matter', COURTS[0], '2026', '0')
        self.rows.append(row)
        self.search.set('')
        self.filter_rows('')
        self.table.selection_set(row[0])
        self.table.see(row[0])
        tkui.toast(self.root, 'Row added', row[0], 'info')

    def delete_rows(self):
        selection = set(self.table.selection())
        if selection and tkui.ask(self.root, 'Delete rows?', f'Delete {len(selection)} selected row(s)? '
                                  'This only affects the demo data.', ok='Delete'):
            self.rows = [row for row in self.rows if row[0] not in selection]
            self.filter_rows(self.search.get())
            tkui.toast(self.root, 'Deleted', f'{len(selection)} row(s) removed.', 'warning')

    # ---- Reader -----------------------------------------------------------------------
    def build_reader(self, frame):
        tkui.page_header(frame, 'Reader', 'Sidebar navigation with badges beside a serif reading pane.')
        pane = ttk.PanedWindow(frame, orient='horizontal')
        pane.pack(fill='both', expand=True)
        self.sidebar = tkui.SidebarList(pane, [('-', 'Library'), ('statutes', 'Statutes', 12),
                                               ('cases', 'Cases', 48), ('notes', 'Notes'),
                                               ('-', 'Collections'), ('favourites', 'Favourites', 3),
                                               ('recent', 'Recent')], on_select=self.open_article)
        reading_frame, self.reader = tkui.card_text(pane, serif=True)
        pane.add(self.sidebar, weight=0)
        pane.add(reading_frame, weight=1)
        tkui.balance_pane(pane, .22)
        self.sidebar.select('statutes')
        self.open_article('statutes')

    def open_article(self, key):
        crumb, title, sections = ARTICLES[key]
        parts = [(crumb + '\n', ('muted',)), (title + '\n', ('title',))]
        for heading, lead, body in sections:
            parts += [(heading + '  ', ('heading',)), (lead + '\n', ('label',)), (body + '\n', ('serif',))]
        parts.append(('\nSource: generated sample text for the demo.', ('muted',)))
        tkui.set_rich(self.reader, parts)
        self.status.set(f'Opened {title}')

    # ---- Chat -------------------------------------------------------------------------
    def build_chat(self, frame):
        actions = tkui.page_header(frame, 'Chat', 'Question bubbles, streamed answers and citation chips.')
        ttk.Button(actions, text='New chat', style='Accent.TButton', command=self.new_chat).pack(side='right')
        composer = ttk.Frame(frame)
        composer.pack(side='bottom', fill='x', pady=(10, 0))
        box_frame, self.composer = tkui.card_text(composer, height=3, editable=True)
        box_frame.pack(side='left', fill='x', expand=True)
        self.ask_button = ttk.Button(composer, text='Ask', style='Accent.TButton', command=self.ask)
        self.ask_button.pack(side='left', padx=(10, 0), anchor='s', ipady=8)
        self.composer.bind('<Return>', lambda e: (self.ask(), 'break')[-1])
        self.composer.bind('<Shift-Return>', lambda e: None)
        self.chat = tkui.ChatTranscript(frame, on_cite=lambda n: tkui.toast(
            self.root, f'Citation [{n}]', 'Open the cited source here.', 'info'))
        self.chat.frame.pack(fill='both', expand=True)
        self.new_chat()

    def new_chat(self):
        self.chat.clear()
        self.chat.user('When is force justified in self-defense?')
        self.chat.answer('Force other than deadly force is justified when a person reasonably believes it is '
                         'necessary to defend against imminent unlawful force [1]. A presumption of reasonable '
                         'fear applies to unlawful entry into a dwelling [2].',
                         sources=[(1, '§ 776.012 Use of force in defense of person'),
                                  (2, '§ 776.013 Home protection')])

    def ask(self):
        question = self.composer.get('1.0', 'end').strip()
        if not question or self.worker.busy:
            return
        self.composer.delete('1.0', 'end')
        self.chat.user(question)
        self.chat.begin_answer('Assistant')
        self.ask_button.configure(state='disabled')
        reply = (f'You asked about “{question[:60]}”. This demo streams a canned answer token by token so the '
                 'bubble grows in place [1]. Citation chips stay clickable while streaming [2].')
        words = reply.split(' ')

        def stream():  # worker thread: no Tk calls, only post()
            for count in range(1, len(words) + 1):
                time.sleep(.03)
                self.worker.post(self.chat.update_answer, ' '.join(words[:count]))
            return [(1, 'Streaming answers'), (2, 'Citation chips')]

        def done(sources, error):
            self.ask_button.configure(state='normal')
            if error:
                tkui.toast(self.root, 'Answer failed', str(error), 'error')
            else:
                self.chat.finish_answer(sources)
                self.show_state()
        self.status.busy(True, 'Answering…')
        self.worker.submit(stream, done)

    # ---- Feedback ---------------------------------------------------------------------
    def build_feedback(self, frame):
        tkui.page_header(frame, 'Feedback', 'Toasts, dialogs, background work and the status bar.')
        grid = ttk.Frame(frame)
        grid.pack(fill='both', expand=True)
        grid.columnconfigure((0, 1), weight=1, uniform='col')

        toasts = tkui.card(grid, 'Toasts', 'Stack in the bottom-right corner; click to dismiss.')
        toasts.card.grid(row=0, column=0, sticky='nsew', padx=(0, 8), pady=(0, 16))
        row = ttk.Frame(toasts, style='CardInner.TFrame')
        row.pack(anchor='w')
        for kind, title, message in (('info', 'Heads up', 'Indexing starts in a moment.'),
                                     ('success', 'Saved', 'Your changes were written.'),
                                     ('warning', 'Almost full', 'Storage is 90% used.'),
                                     ('error', 'Failed', 'The server did not respond.')):
            ttk.Button(row, text=kind.title(), command=lambda k=kind, t=title, m=message:
                       tkui.toast(self.root, t, m, k)).pack(side='left', padx=(0, 8))

        dialogs = tkui.card(grid, 'Dialogs', 'Themed modals; Enter confirms, Escape cancels.')
        dialogs.card.grid(row=0, column=1, sticky='nsew', padx=(8, 0), pady=(0, 16))
        row = ttk.Frame(dialogs, style='CardInner.TFrame')
        row.pack(anchor='w')
        ttk.Button(row, text='Confirm…', command=self.confirm).pack(side='left')
        ttk.Button(row, text='Rename…', command=self.rename).pack(side='left', padx=8)
        ttk.Button(row, text='Inform…', command=lambda: tkui.inform(
            self.root, 'About tkui', 'Reusable themed widgets for Tkinter. Standard library only.')).pack(side='left')

        work = tkui.card(grid, 'Background work', 'Worker threads report back on the Tk thread.')
        work.card.grid(row=1, column=0, sticky='nsew', padx=(0, 8))
        self.job_button = ttk.Button(work, text='Run 2-second job', style='Accent.TButton', command=self.run_job)
        self.job_button.pack(anchor='w')
        self.job_progress = ttk.Progressbar(work, maximum=20)
        self.job_progress.pack(fill='x', pady=(12, 0))
        self.job_label = ttk.Label(work, text='Idle', style='CardMuted.TLabel')
        self.job_label.pack(anchor='w', pady=(6, 0))

        status = tkui.card(grid, 'Status bar', 'Short messages at the bottom of the window.')
        status.card.grid(row=1, column=1, sticky='nsew', padx=(8, 0))
        self.status_entry = ttk.Entry(status)
        self.status_entry.insert(0, 'Hello from the status bar')
        self.status_entry.pack(fill='x')
        ttk.Button(status, text='Set status', command=lambda: self.status.set(self.status_entry.get())).pack(
            anchor='w', pady=(10, 0))

    def confirm(self):
        result = tkui.ask(self.root, 'Discard draft?', 'The draft has unsaved changes. Discard them?', ok='Discard')
        tkui.toast(self.root, 'Discarded' if result else 'Kept', 'You chose ' + ('Discard.' if result else 'Cancel.'),
                   'warning' if result else 'info')

    def rename(self):
        dialog = tkui.Dialog(self.root, 'Rename collection', 'Choose a new name.', buttons=(('Cancel', None),
                                                                                         ('Rename', 'ok')),
                             default='ok', cancel=None)
        name = tk.StringVar(value='Favourites')
        entry = ttk.Entry(dialog.body, textvariable=name)
        entry.pack(fill='x')
        dialog.after_idle(lambda: (entry.focus_set(), entry.select_range(0, 'end')))
        if dialog.show() == 'ok':
            tkui.toast(self.root, 'Renamed', f'Collection is now “{name.get()}”.', 'success')

    def run_job(self):
        self.job_button.configure(state='disabled')
        self.job_progress.configure(value=0)

        def job():  # worker thread
            for step in range(1, 21):
                time.sleep(.1)
                self.worker.post(self.job_step, step)
            return 'Processed 20 items'

        def done(result, error):
            self.job_button.configure(state='normal')
            self.job_label.configure(text=result or str(error))
            tkui.toast(self.root, 'Job finished', result, 'success')
            self.show_state()
        self.status.busy(True, 'Running job…')
        self.worker.submit(job, done)

    def job_step(self, step):
        self.job_progress.configure(value=step)
        self.job_label.configure(text=f'Step {step} of 20')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--theme', default='house-dark')
    parser.add_argument('--size', type=int, default=11)
    args = parser.parse_args(argv)
    root = tk.Tk()
    Gallery(root, theme=args.theme, size=args.size)
    root.mainloop()


if __name__ == '__main__':
    main()
