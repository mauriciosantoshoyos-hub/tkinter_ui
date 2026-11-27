"""Chat transcript: right-aligned question bubbles, full-width answer cards with
clickable citation chips, streaming updates and a sources list."""
import re
import tkinter as tk

from .data import card_text
from .theme import get_manager

CITATION = re.compile(r'\[(\d+)\]')


class ChatTranscript:
    """Read-only Text in a card holding a conversation.

        chat = ChatTranscript(parent, on_cite=lambda n: ...)
        chat.frame.pack(fill='both', expand=True)
        chat.user('Question?')
        chat.begin_answer('Assistant'); chat.update_answer(partial) ...; chat.finish_answer(sources)

    ``[n]`` in answer text becomes a citation chip calling ``on_cite(n)``.
    """

    def __init__(self, parent, height=16, on_cite=None, width_fraction=.62, user_label='You'):
        self.frame, self.text = card_text(parent, height=height)
        self.on_cite = on_cite
        self.width_fraction = width_fraction
        self.user_label = user_label
        self._answers = 0
        self._answer_cite, self._citations = on_cite, None
        self.text.bind('<Configure>', lambda e: self.resize(), add='+')

    # -- helpers ---------------------------------------------------------------
    def _edit(self):
        self.text.configure(state='normal')

    def _done(self):
        self.text.configure(state='disabled')
        self.text.see('end')

    def _wrap(self):
        return max(220, int(self.text.winfo_width() * self.width_fraction))

    def bubbles(self):
        """Embedded user bubble frames, oldest first."""
        return [self.text.nametowidget(name) for name in self.text.window_names()
                if getattr(self.text.nametowidget(name), 'bubble_role', None) == 'user']

    # -- content ---------------------------------------------------------------
    def user(self, content):
        """Right-aligned tinted question bubble (an embedded Frame+Label: Text tags
        cannot give a right-offset block inner padding)."""
        colors = get_manager(self.text).colors
        self._edit()
        self.text.insert('end', self.user_label + '\n', ('role', 'role-user'))
        bubble = tk.Frame(self.text, bd=0, highlightthickness=0, bg=colors['user_bubble'])
        bubble.bubble_role = 'user'
        label = bubble.bubble_label = tk.Label(bubble, text=content, justify='left', anchor='w', padx=16, pady=12,
                                               font='TkTextFont', bg=colors['user_bubble'], fg=colors['fg'],
                                               wraplength=self._wrap())
        label.pack()

        def recolor(c):
            bubble.configure(bg=c['user_bubble'])
            label.configure(bg=c['user_bubble'], fg=c['fg'])
        bubble._tkui_repaint = recolor
        line = self.text.index('end-1c').split('.')[0]
        self.text.window_create('end', window=bubble)
        self.text.insert('end', '\n')
        self.text.tag_add('user-line', f'{line}.0', f'{line}.end+1c')
        self._done()
        return bubble

    def begin_answer(self, label='Assistant', on_cite=None, citations=None):
        """Start an answer card; stream into it with update_answer.

        ``on_cite(n)`` overrides the transcript-wide callback for this answer's chips and
        sources (e.g. to map n to this answer's own source list). ``citations`` limits
        which numbers become chips; other ``[n]`` stay plain text. None = every number."""
        self._answers += 1
        self._answer_cite = on_cite or self.on_cite
        self._citations = None if citations is None else {int(n) for n in citations}
        self._edit()
        self.text.insert('end', label + '\n', ('role',), '\n', ('bubble-answer', 'bubble-pad'))
        self._mark = f'answer-{self._answers}'
        self.text.mark_set(self._mark, 'end-1c')
        self.text.mark_gravity(self._mark, 'left')
        self.text.insert('end', '\n', ('bubble-answer',), '\n', ('bubble-answer', 'bubble-pad'))
        self._done()

    def update_answer(self, body, tags=()):
        """Replace the current answer's body (call per streamed token batch). Extra
        ``tags`` style the plain text, e.g. ('muted',) for a 'Retrieving…' placeholder."""
        self._edit()
        self.text.delete(self._mark, 'end-1c')
        for index, part in enumerate(CITATION.split(body.strip('\n'))):
            if index % 2 and (self._citations is None or int(part) in self._citations):
                self._chip(int(part))
            elif index % 2:
                self.text.insert('end', f'[{part}]', ('bubble-answer', *tags))
            elif part:
                self.text.insert('end', part, ('bubble-answer', *tags))
        self.text.insert('end', '\n', ('bubble-answer',), '\n', ('bubble-answer', 'bubble-pad'))
        self._done()

    def finish_answer(self, sources=()):
        """Append a 'Sources' list: [(n, title)], each line clickable like its chip."""
        if not sources:
            return
        self._edit()
        self.text.insert('end', 'Sources\n', ('sources-heading',))
        for number, title in sources:
            self.text.insert('end', f'[{number}] {title}\n', ('source', self._cite_tag(number)))
        self._done()

    def answer(self, body, label='Assistant', sources=(), on_cite=None, citations=None):
        self.begin_answer(label, on_cite=on_cite, citations=citations)
        self.update_answer(body)
        self.finish_answer(sources)

    def _cite_tag(self, number):
        tag = f'cite-{self._answers}-{number}'
        callback = self._answer_cite
        self.text.tag_bind(tag, '<Button-1>', lambda e: callback and callback(number))
        self.text.tag_bind(tag, '<Enter>', lambda e: (self.text.tag_configure(tag, underline=True),
                                                      self.text.configure(cursor='hand2')))
        self.text.tag_bind(tag, '<Leave>', lambda e: (self.text.tag_configure(tag, underline=False),
                                                      self.text.configure(cursor='')))
        return tag

    def _chip(self, number):
        self.text.insert('end', f'\u2009{number}\u2009', ('bubble-answer', 'link', 'chip', self._cite_tag(number)))

    def note(self, text, tags=('muted',)):
        """A plain line between messages (e.g. 'Model changed')."""
        self._edit()
        self.text.insert('end', text + '\n', tags)
        self._done()

    def resize(self):
        width = self._wrap()
        for bubble in self.bubbles():
            bubble.bubble_label.configure(wraplength=width)

    def clear(self):
        """Destroy embedded bubbles before deleting the text."""
        for name in self.text.window_names():
            self.text.nametowidget(name).destroy()
        self._edit()
        self.text.delete('1.0', 'end')
        self.text.configure(state='disabled')
        self._answers = 0
