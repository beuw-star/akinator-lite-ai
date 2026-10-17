#!/usr/bin/env python3
"""
Akinator Lite: The Superhero Genie -- tkinter desktop front end.

The game itself lives in `akinator_core.py` (knowledge base, backward-chaining
question loop, working-memory answer cache and the Experiment #10 resolution
proof) and the colours in `theme.py`; this file only draws them:

  * warm off-white panels on a warm gray background
  * muted sage / dusty coral answer buttons
  * monospace conversation log that mirrors the web front end exactly

Run:   python3 akinator_gui.py
Keys:  y = yes,  n = no,  r = restart
"""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont

from akinator_core import (
    INSTRUCTION,
    TITLE,
    GameState,
    build_transcript,
    replay,
)
from theme import PALETTE, SHADES

# Font stacks, most preferred first (the first available family wins).
SANS_STACK = ("Segoe UI", "Inter", "DejaVu Sans", "Helvetica")
MONO_STACK = ("Consolas", "SFMono-Regular", "SF Mono", "Menlo",
              "DejaVu Sans Mono", "Liberation Mono", "Courier New")

# Layout metrics (pixels unless noted).
WINDOW_WIDTH = 760
WINDOW_HEIGHT = 640
MIN_WINDOW = (320, 500)
EDGE = 18            # minimum gap between the window edge and the content
CONTENT_MAX = 720    # sensible maximum width for the main content
SHELL_PAD_X = 14     # horizontal padding inside the content shell
PANEL_PAD = 12       # padding inside the question panel
BUTTON_PAD = 6       # gap between the YES / NO buttons
LOG_PAD = 10         # internal padding of the history panel
LOG_LINES = 15       # visible height of the history panel (text lines)
SCROLLBAR_W = 12     # width of the history scrollbar
BUTTON_WIDTH = 10    # answer button width in average-character units
MIN_CONTENT = 220    # smallest content width we will try to fit


class Fonts:
    """Resolves the two font styles used by the interface."""

    def __init__(self) -> None:
        # Tk reports family names in lower case on some platforms, so match
        # case-insensitively before falling back to the Tk defaults.
        families = {name.lower() for name in tkfont.families()}
        sans = next((f for f in SANS_STACK if f.lower() in families), "TkDefaultFont")
        mono = next((f for f in MONO_STACK if f.lower() in families), "TkFixedFont")

        self.title = tkfont.Font(family=sans, size=13, weight="bold")
        self.ui = tkfont.Font(family=sans, size=10)
        self.button = tkfont.Font(family=sans, size=12, weight="bold")
        self.small = tkfont.Font(family=sans, size=10)
        self.question = tkfont.Font(family=sans, size=13)
        self.mono = tkfont.Font(family=mono, size=10)


class AkinatorGUI:
    # Palette aliases (kept as class attributes for easy tweaking).
    BG = PALETTE["window_bg"]
    PANEL = PALETTE["panel_bg"]
    PANEL_ALT = PALETTE["panel_alt"]
    FG = PALETTE["text"]
    FG_DIM = PALETTE["text_dim"]
    ACCENT = PALETTE["accent"]
    YES_BG = PALETTE["yes_bg"]
    YES_FG = PALETTE["yes_fg"]
    NO_BG = PALETTE["no_bg"]
    NO_FG = PALETTE["no_fg"]
    BORDER = PALETTE["border"]
    LOG_BG = PALETTE["log_bg"]
    LOG_FG = PALETTE["log_fg"]

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title(TITLE)
        root.configure(bg=self.BG)
        root.minsize(*MIN_WINDOW)
        root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")

        self.fonts = Fonts()
        self.current_trait: str | None = None
        self.pairs: list[list] = []                 # the answers given so far
        self._log_tags: dict[str, str] = {}         # transcript kind -> tag
        self.q_wrap = CONTENT_MAX - 2 * SHELL_PAD_X - 2 * PANEL_PAD - 2
        self.body_wrap = 0
        self.log_chars = 80
        self.button_width = BUTTON_WIDTH
        self._button_char: float | None = None

        self._build_shell()
        self._build_header()
        self._build_body()

        root.bind("<y>", lambda _e: self.reply(True))
        root.bind("<n>", lambda _e: self.reply(False))
        root.bind("<Key-r>", lambda _e: self.new_game())
        root.bind("<Return>", lambda _e: self.reply(True))
        root.bind("<Configure>", self._on_resize)

        self._fit(WINDOW_WIDTH)
        self.new_game()
        root.focus_set()

    # -- widget construction ----------------------------------------------
    def _build_shell(self) -> None:
        """Centre the content in the window and cap its width."""
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)   # left slack of the centring
        self.root.grid_columnconfigure(1, weight=0)   # content column
        self.root.grid_columnconfigure(2, weight=1)   # right slack of the centring

        shell = tk.Frame(self.root, bg=self.BG)
        shell.grid(row=0, column=1, sticky="nsew")
        shell.grid_rowconfigure(1, weight=1)
        shell.grid_columnconfigure(0, weight=1)
        self.shell = shell

    def _build_header(self) -> None:
        """Compact title strip: app name on a muted warm-gray band."""
        shell = self.shell
        header = tk.Frame(shell, bg=self.PANEL_ALT, highlightthickness=1,
                          highlightbackground=self.BORDER)
        header.grid(row=0, column=0, sticky="ew")

        self.title_label = tk.Label(
            header, text=TITLE, bg=self.PANEL_ALT, fg=self.FG,
            font=self.fonts.title, anchor="w", justify="left",
        )
        self.title_label.pack(side="left", padx=(SHELL_PAD_X, 12), pady=8)

    def _build_body(self) -> None:
        self.body = tk.Frame(self.shell, bg=self.BG)
        self.body.grid(row=1, column=0, sticky="nsew",
                       padx=SHELL_PAD_X, pady=(12, 12))

        self.instruction = tk.Label(
            self.body, text=INSTRUCTION,
            bg=self.BG, fg=self.FG_DIM, font=self.fonts.ui, anchor="w",
            justify="left",
        )
        self.instruction.pack(fill="x", pady=(0, 8))

        # Question panel: warm off-white surface, thin border, roomy padding.
        panel = tk.Frame(self.body, bg=self.PANEL, highlightthickness=1,
                         highlightbackground=self.BORDER)
        panel.pack(fill="x")
        tk.Label(
            panel, text="Question", bg=self.PANEL, fg=self.FG_DIM,
            font=self.fonts.small, anchor="w",
        ).pack(fill="x", padx=PANEL_PAD, pady=(PANEL_PAD - 3, 0))
        self.question = tk.Label(
            panel, text="", bg=self.PANEL, fg=self.FG, font=self.fonts.question,
            justify="left", anchor="w", wraplength=self.q_wrap, height=1,
            padx=PANEL_PAD, pady=3,
        )
        self.question.pack(fill="x", pady=(0, PANEL_PAD - 4))

        # Answer buttons: same size, same alignment, distinct hues.
        row = tk.Frame(self.body, bg=self.BG)
        row.pack(pady=(12, 8))
        self.yes_btn = self._plain_button(
            row, "YES   (y)", lambda: self.reply(True), bg=self.YES_BG,
            fg=self.YES_FG, hover=SHADES["yes_hover"], active=SHADES["yes_active"],
            font=self.fonts.button, padx=18, pady=6, width=BUTTON_WIDTH,
        )
        self.no_btn = self._plain_button(
            row, "NO   (n)", lambda: self.reply(False), bg=self.NO_BG,
            fg=self.NO_FG, hover=SHADES["no_hover"], active=SHADES["no_active"],
            font=self.fonts.button, padx=18, pady=6, width=BUTTON_WIDTH,
        )
        self.yes_btn.grid(row=0, column=0, padx=BUTTON_PAD)
        self.no_btn.grid(row=0, column=1, padx=BUTTON_PAD)

        # Enabled / disabled colour sets, used when a game ends or restarts.
        self._answer_states = (
            (self.yes_btn, self.YES_BG, self.YES_FG, SHADES["yes_hover"],
             SHADES["yes_disabled"], SHADES["yes_disabled_fg"]),
            (self.no_btn, self.NO_BG, self.NO_FG, SHADES["no_hover"],
             SHADES["no_disabled"], SHADES["no_disabled_fg"]),
        )

        # Play again: quiet secondary button, smaller than YES / NO.
        self.restart_btn = self._plain_button(
            self.body, "Play again   (r)", self.new_game,
            bg=self.PANEL, fg=self.FG, hover=PALETTE["hover_bg"],
            active=SHADES["secondary_active"], font=self.fonts.small,
            padx=14, pady=3,
        )
        self.restart_btn.pack(pady=(0, 12))

        self._build_log()

    def _build_log(self) -> None:
        """Monospace conversation log, framed like a classic game transcript."""
        pane = tk.Frame(self.body, bg=self.LOG_BG, highlightthickness=1,
                        highlightbackground=self.BORDER)
        pane.pack(fill="both", expand=True)

        scroll = tk.Scrollbar(
            pane, orient="vertical", width=SCROLLBAR_W, relief="flat", bd=0,
            elementborderwidth=0, highlightthickness=0,
            troughcolor=self.PANEL_ALT, bg=self.BORDER,
            activebackground=self.ACCENT,
        )
        self.log = tk.Text(
            pane, height=LOG_LINES, width=self.log_chars, bg=self.LOG_BG,
            fg=self.LOG_FG, font=self.fonts.mono, relief="flat", wrap="word",
            highlightthickness=0, bd=0, padx=LOG_PAD, pady=LOG_PAD,
            insertbackground=self.LOG_FG, spacing1=1, spacing3=1,
        )
        scroll.configure(command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        self.log.configure(state="disabled")

        # Only the few styles that differ from the plain log text.
        self.log.tag_configure("genie", foreground=self.FG_DIM)
        self.log.tag_configure("rule", foreground=self.FG_DIM)
        self.log.tag_configure("answer", foreground=self.ACCENT)
        # Transcript line kinds (akinator_core.build_transcript) -> log tags.
        self._log_tags = {"answer": "answer", "intro": "genie", "rule": "rule"}

    def _plain_button(self, parent, text, command, *, bg, fg, hover, active,
                      font, padx, pady, width=None):
        """Flat button with a 1px border, restrained hover and a focus ring.

        Tk paints `activebackground` whenever the pointer is over the button,
        so that option carries the hover colour; pressing swaps it for the
        slightly darker shade.
        """
        btn = tk.Button(
            parent, text=text, command=command, bg=bg, fg=fg, font=font,
            activebackground=hover, activeforeground=fg,
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground=self.BORDER, highlightcolor=self.ACCENT,
            padx=padx, pady=pady, takefocus=1, cursor="hand2",
        )
        if width is not None:
            btn.configure(width=width)

        def press(_event=None):
            if str(btn["state"]) == "normal":
                btn.configure(activebackground=active)

        def release(_event=None):
            btn.configure(activebackground=hover)

        btn.bind("<ButtonPress-1>", press)
        btn.bind("<ButtonRelease-1>", release)
        # The 1px highlight ring doubles as the keyboard-focus indicator.
        btn.bind("<FocusIn>", lambda _e: btn.configure(highlightbackground=self.ACCENT))
        btn.bind("<FocusOut>", lambda _e: btn.configure(highlightbackground=self.BORDER))
        return btn

    # -- responsive sizing -------------------------------------------------
    def _on_resize(self, event: tk.Event) -> None:
        if event.widget is self.root:
            self._fit(event.width)

    def _fit(self, window_width: int) -> None:
        """Keep the content centred, width-capped and free of overflow."""
        avail = window_width - 2 * EDGE
        interior = min(CONTENT_MAX - 2 * SHELL_PAD_X, max(MIN_CONTENT, avail))

        char_w = max(1, self.fonts.mono.measure("0"))
        chrome = 2 * LOG_PAD + SCROLLBAR_W + 4          # padding + bar + borders
        chars = max(28, int((interior - chrome) / char_w))
        if chars != self.log_chars:
            self.log_chars = chars
            self.log.configure(width=chars)

        wrap = max(160, interior - 2 * PANEL_PAD - 2)
        if abs(wrap - self.q_wrap) > 4:
            self.q_wrap = wrap
            self.question.configure(wraplength=wrap)
            self.question.configure(height=self._question_height())

        self._fit_buttons(interior)

        if abs(interior - self.body_wrap) > 4:
            self.body_wrap = interior
            self.instruction.configure(wraplength=interior)
            self.title_label.configure(
                wraplength=max(180, interior - 2 * SHELL_PAD_X - 4)
            )

    def _fit_buttons(self, interior: int) -> None:
        """Let the answer buttons give up a little width on narrow windows."""
        per_button = (interior - 2 * BUTTON_PAD) / 2
        width = int((per_button - (2 * 18 + 2)) / self._button_unit())
        width = max(6, min(BUTTON_WIDTH, width))
        if width != self.button_width:
            self.button_width = width
            for btn in (self.yes_btn, self.no_btn):
                btn.configure(width=width)

    def _button_unit(self) -> float:
        """Tk measures button widths in average-character units; find ours once."""
        if self._button_char is None:
            btn = self.yes_btn
            btn.configure(width=BUTTON_WIDTH)
            self.root.update_idletasks()
            narrow = btn.winfo_reqwidth()
            btn.configure(width=BUTTON_WIDTH + 4)
            self.root.update_idletasks()
            self._button_char = max(4.0, (btn.winfo_reqwidth() - narrow) / 4)
            btn.configure(width=BUTTON_WIDTH)
            self.root.update_idletasks()
        return self._button_char

    # -- rendering ---------------------------------------------------------
    def _write(self, text: str, tag: str | None = None) -> None:
        if tag is None:
            self.log.insert("end", text)
        else:
            self.log.insert("end", text, tag)

    def _draw_transcript(self, state: GameState) -> None:
        """Redraw the whole log from the game state.

        The rows come from `akinator_core.build_transcript`, so the desktop
        log and the web log are always the same conversation.
        """
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        for line in build_transcript(state):
            self._write(line.text, self._log_tags.get(line.kind))
            if line.inline:
                # Keep the answer beside its question when there is room,
                # otherwise drop it onto its own line for narrow windows.
                room = self.log_chars - 1
                fits = len(line.text) + 3 + len(line.inline) <= room
                sep = "   " if fits else "\n   "
                self._write(sep + line.inline, self._log_tags["answer"])
            self._write("\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_question(self, text: str) -> None:
        """Show the current question without moving the rest of the page."""
        self.question.configure(text=text)
        self.question.configure(height=self._question_height())

    def _question_height(self) -> int:
        """Grow the question area only as far as the wrapped text needs."""
        words = str(self.question["text"]).split()
        lines, current = 1, ""
        for word in words:
            trial = f"{current} {word}".strip()
            if current and self.fonts.question.measure(trial) > self.q_wrap:
                lines += 1
                current = word
            else:
                current = trial
        return max(1, lines)

    # -- game flow (the rules live in akinator_core) -----------------------
    def new_game(self) -> None:
        self.pairs = []
        self._render()

    def reply(self, is_true: bool) -> None:
        if str(self.yes_btn["state"]) == "disabled":
            return
        self.pairs.append([self.current_trait, bool(is_true)])
        self._render()

    def _render(self) -> None:
        """Draw the state that follows from the answers given so far."""
        state = replay(self.pairs)
        self.current_trait = state.trait if state.open_question else None
        self._set_question(state.headline)
        self._draw_transcript(state)
        self._enable_answers(state.open_question)

    def _enable_answers(self, enabled: bool) -> None:
        """Answer buttons stay readable when a game ends (no hover then)."""
        for btn, bg, fg, hover, off_bg, off_fg in self._answer_states:
            if enabled:
                btn.configure(state="normal", bg=bg, fg=fg,
                              disabledforeground=fg, activebackground=hover)
            else:
                # Tk paints disabled text with -disabledforeground, so it has
                # to be set explicitly to keep the muted colours readable.
                btn.configure(state="disabled", bg=off_bg, fg=off_fg,
                              disabledforeground=off_fg, activebackground=off_bg)


def main() -> None:
    root = tk.Tk()
    AkinatorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
