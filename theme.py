#!/usr/bin/env python3
"""
One warm retro palette, shared by both front ends.

`akinator_gui.py` reads the hex values directly; `app.py` publishes them as CSS
custom properties (:root) so the web page uses exactly the same colours.
"""

# Warm retro desktop palette: predominantly warm gray and off-white, with
# muted green and dusty coral reserved for the two answer buttons.
PALETTE = {
    "window_bg": "#E8E3D9",    # main application background
    "panel_bg": "#F7F5F0",     # primary panel background
    "panel_alt": "#EFECE5",    # secondary panel background (header)
    "text": "#292C2A",         # main text
    "text_dim": "#686A63",     # secondary text
    "accent": "#4E765B",       # primary accent (focus ring, answer marker)
    "yes_bg": "#779B7A",       # YES button background
    "yes_fg": "#202A21",       # YES button text
    "no_bg": "#D58A83",        # NO button background
    "no_fg": "#382624",        # NO button text
    "border": "#C9C5BA",       # borders and separators
    "log_bg": "#F0EEE7",       # conversation history background
    "log_fg": "#41443F",       # conversation history text
    "hover_bg": "#E2DFD5",     # subtle hover background
}

# Interaction shades: slightly darker versions of the same hues, used only
# for hover and pressed states so the palette stays restrained.
SHADES = {
    "yes_hover": "#6B9070",
    "yes_active": "#5F8668",
    "yes_disabled": "#9CB29E",
    "yes_disabled_fg": "#3E4C3F",
    "no_hover": "#C97C75",
    "no_active": "#BC6E67",
    "no_disabled": "#DBA29C",
    "no_disabled_fg": "#553532",
    "secondary_active": "#D8D4C9",
}


def css_variables() -> dict[str, str]:
    """The palette under the shorter names the stylesheet uses."""
    return {
        "--bg": PALETTE["window_bg"],
        "--panel": PALETTE["panel_bg"],
        "--panel-alt": PALETTE["panel_alt"],
        "--text": PALETTE["text"],
        "--text-dim": PALETTE["text_dim"],
        "--accent": PALETTE["accent"],
        "--yes-bg": PALETTE["yes_bg"],
        "--yes-fg": PALETTE["yes_fg"],
        "--yes-hover": SHADES["yes_hover"],
        "--yes-active": SHADES["yes_active"],
        "--yes-off": SHADES["yes_disabled"],
        "--yes-off-fg": SHADES["yes_disabled_fg"],
        "--no-bg": PALETTE["no_bg"],
        "--no-fg": PALETTE["no_fg"],
        "--no-hover": SHADES["no_hover"],
        "--no-active": SHADES["no_active"],
        "--no-off": SHADES["no_disabled"],
        "--no-off-fg": SHADES["no_disabled_fg"],
        "--border": PALETTE["border"],
        "--log-bg": PALETTE["log_bg"],
        "--log-fg": PALETTE["log_fg"],
        "--hover": PALETTE["hover_bg"],
        "--secondary-active": SHADES["secondary_active"],
    }
