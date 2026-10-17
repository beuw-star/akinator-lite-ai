#!/usr/bin/env python3
"""
Akinator Lite: The Superhero Genie -- Flask web front end.

Same game as the desktop build: `akinator_core` holds the knowledge base
(Exp #9), the backward-chaining question loop with its answer cache and the
Exp #10 resolution proof.  This file only turns that state into HTML.

The game state lives in the signed session cookie (a dozen or so answers),
so the app stays stateless and can run with several workers.

Run locally:  python3 app.py            ->  http://127.0.0.1:5000
On Render:    gunicorn app:app --bind 0.0.0.0:$PORT
"""

from __future__ import annotations

import os

from flask import Flask, redirect, render_template, request, session, url_for

import akinator_core as core
import theme

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "akinator-lite-development-key")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    # Render serves HTTPS; locally we stay on http so the cookie still works.
    SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")),
)


def stored_pairs() -> list[tuple[str, bool]]:
    rows = session.get("answers") or []
    return [
        (row[0], bool(row[1]))
        for row in rows
        if isinstance(row, list) and len(row) == 2 and isinstance(row[0], str)
    ]


def load_state() -> core.GameState:
    return core.replay(stored_pairs())


def store(pairs: list[tuple[str, bool]]) -> None:
    session["answers"] = [[trait, answer] for trait, answer in pairs]


@app.get("/")
def index():
    state = load_state()
    return render_template(
        "index.html",
        title=core.TITLE,
        instruction=core.INSTRUCTION,
        theme_color=theme.PALETTE["window_bg"],
        state=state,
        transcript=core.build_transcript(state),
    )


@app.post("/answer")
def answer():
    state = load_state()
    value = request.form.get("value")
    # The hidden trait field makes double submissions harmless.
    if state.open_question and request.form.get("trait") == state.trait:
        if value in ("yes", "no"):
            pairs = list(zip(state.asked, state.answers))
            pairs.append((state.trait, value == "yes"))
            store(pairs)
    return redirect(url_for("index"))


@app.post("/restart")
def restart():
    session.clear()
    return redirect(url_for("index"))


@app.get("/healthz")
def healthz():
    """Tiny endpoint for Render's health checks."""
    return {"status": "ok", "heroes": len(core.CHARACTERS)}


@app.get("/theme.css")
def theme_css():
    """The shared palette, published as CSS custom properties."""
    return (
        render_template("theme.css", css=theme.css_variables()),
        200,
        {"Content-Type": "text/css; charset=utf-8"},
    )


if __name__ == "__main__":
    # Local development only; Render runs the app through gunicorn.
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", 5000)),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
