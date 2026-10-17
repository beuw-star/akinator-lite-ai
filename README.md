# Akinator Lite: The Superhero Genie

A playable Prolog expert system that guesses a superhero from yes/no trait
questions, then proves its own guess with a step-by-step **resolution
refutation** down to the empty clause.

Covers two lab experiments in one project:

| Experiment | Where it lives |
|---|---|
| **#9 Expert System** | `traits/2` knowledge base, `character/2` backward-chaining rule, `is_marvel_character/1` / `is_dc_character/1` classification rules, dynamic working memory |
| **#10 Logical Inference using Resolution** | `prove_by_resolution/2` + `resolve_steps/3` — CNF clause, negated goal, resolvents, empty clause `[]` |

## Files

| File | Purpose |
|---|---|
| `akinator.pl` | The complete Prolog program (Exp #9 + Exp #10). |
| `akinator_core.py` | The same knowledge base, question loop and resolution proof in Python — shared by both front ends. |
| `theme.py` | The warm retro palette, shared by both front ends. |
| `akinator_gui.py` | Desktop build: a tkinter window around `akinator_core`. |
| `app.py` | Web build: a Flask app around the same `akinator_core`. |
| `templates/`, `static/` | Web page, stylesheet and the palette-as-CSS-variables sheet. |
| `requirements.txt`, `render.yaml`, `.gitignore` | Dependencies and Render deployment config. |
| `README.md` | This file. |

## Requirements

* SWI-Prolog 9+ (`sudo pacman -S swi-prolog` on Arch / `sudo apt install swi-prolog` on Debian)
* Python 3 — with tkinter for the desktop build, plus Flask + gunicorn for the web build
  (`pip install -r requirements.txt`)

## How to run (Prolog version)

```bash
cd "akinator lite"
swipl
?- [akinator].
?- start.
```

Answer every question with `yes.` or `no.` — **including the final period**, because
Prolog's `read/1` expects a term.

## How to run (Desktop version)

```bash
python3 akinator_gui.py
```

Click **YES / NO** (or press `y` / `n`), and press `r` to play again. The conversation
log below shows the same Expert System conclusion and the same Resolution proof as in
Prolog.

The interface is a plain tkinter window: warm gray background, off-white panels, a
muted sage YES / dusty coral NO pair and a monospace transcript. Every colour lives in
the `PALETTE` dictionary in `theme.py`, so the theme can be retuned in one place.

## How to run (Web version)

```bash
pip install -r requirements.txt
python3 app.py                 # -> http://127.0.0.1:5000
```

Same game, same transcript, same colours, drawn in the browser. The answer buttons keep
the `y` / `n` / `r` keyboard shortcuts, and the conversation log scrolls to the newest
line. The page works without JavaScript too — the shortcuts and the auto-scroll are the
only things that need it.

Game state is kept in the signed session cookie, so the app holds nothing in memory and
runs happily behind several workers.

### Deploying on Render

The repository already contains a Render Blueprint (`render.yaml`):

1. Push the project to GitHub/GitLab.
2. On Render choose **New → Blueprint** and point it at the repository.
3. Render reads `render.yaml`, generates a `SECRET_KEY` (used to sign the session
   cookie) and deploys.

Or create a **Web Service** by hand with:

| Setting | Value |
|---|---|
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2` |
| Health Check Path | `/healthz` |
| Env var | `SECRET_KEY` — any long random string |

Two notes:

* Binding to `0.0.0.0` and `$PORT` is what lets Render's proxy reach the app.
* Pin the Python version with a `PYTHON_VERSION` environment variable (e.g. `3.12.7`)
  if you want a specific interpreter; otherwise Render's default is used.

## Sample session (Batman)

```
?- start.
=======================================================
   🧞‍♂️ AKINATOR LITE: THE AI SUPERHERO EXPERT SYSTEM
=======================================================
Think of a famous Superhero! Answer with "yes." or "no."

🧞‍♂️ Question: Does the character have this trait -> [ from_marvel ]? (yes./no.): no.
🧞‍♂️ Question: Does the character have this trait -> [ from_dc ]? (yes./no.): yes.
🧞‍♂️ Question: Does the character have this trait -> [ wears_a_cape ]? (yes./no.): yes.
🧞‍♂️ Question: Does the character have this trait -> [ is_a_billionaire ]? (yes./no.): yes.
🧞‍♂️ Question: Does the character have this trait -> [ operates_at_night_in_gotham ]? (yes./no.): yes.

-------------------------------------------------------
🎯 EXPERT SYSTEM CONCLUSION (Exp #9): You are thinking of batman!
-------------------------------------------------------

=======================================================
   📐 EXPERIMENT #10: RESOLUTION PROOF BY REFUTATION
=======================================================
1. Knowledge Base Rule in CNF : [~from_dc,~wears_a_cape,~is_a_billionaire,~operates_at_night_in_gotham,hero(batman)]
2. Verified User Facts        : [from_dc,wears_a_cape,is_a_billionaire,operates_at_night_in_gotham]
3. Negated Goal (Hypothesis)  : [ ~hero(batman) ]

--- Step-by-Step Resolution Inference ---
Step 0: Resolve [~from_dc,~wears_a_cape,~is_a_billionaire,~operates_at_night_in_gotham,hero(batman)] with [ ~hero(batman) ]
     => Resolvent Clause: [~from_dc,~wears_a_cape,~is_a_billionaire,~operates_at_night_in_gotham]

Step 1: Resolve current clause [~from_dc,~wears_a_cape,~is_a_billionaire,~operates_at_night_in_gotham] with Verified Fact [ from_dc ]
     => Resolvent Clause: [~wears_a_cape,~is_a_billionaire,~operates_at_night_in_gotham]

Step 2: Resolve current clause [~wears_a_cape,~is_a_billionaire,~operates_at_night_in_gotham] with Verified Fact [ wears_a_cape ]
     => Resolvent Clause: [~is_a_billionaire,~operates_at_night_in_gotham]

Step 3: Resolve current clause [~is_a_billionaire,~operates_at_night_in_gotham] with Verified Fact [ is_a_billionaire ]
     => Resolvent Clause: [~operates_at_night_in_gotham]

Step 4: Resolve current clause [~operates_at_night_in_gotham] with Verified Fact [ operates_at_night_in_gotham ]
     => Resolvent Clause: []

✅ EMPTY CLAUSE [] DERIVED! Contradiction reached.
Therefore, the hypothesis is proven TRUE by Resolution!
=======================================================
```

## How it works

1. **Working memory (dynamic database).** `assertz(yes(Trait))` / `assertz(no(Trait))`
   caches every answer. `verify/1` checks the cache first, so a trait is never asked
   twice — for example Superman is guessed in 6 questions because `from_dc` and
   `wears_a_cape` were already answered while testing Batman.
2. **Knowledge base (Exp #9).** `traits/2` holds the ten heroes and their identifying
   traits. `character/2` is the backward-chaining rule: a hero is confirmed when
   *all* of its traits verify. (In CNF-friendly form: `hero :- t1, t2, ..., tn`.)
3. **Question engine.** `ask/1` prompts with `read/1`; a "no" asserts the negative fact
   and fails, which makes Prolog backtrack to the next hero hypothesis.
4. **Resolution proof (Exp #10).** `~t1 v ~t2 v ... v ~tn v hero` is resolved with the
   negated goal `~hero` first, then each remaining negative literal is resolved with
   its matching verified fact until `[]` — a contradiction, which proves the guess.

Both Python front ends are thin layers over `akinator_core`: `replay(answers)` rebuilds
a whole game from the ordered answers alone (the engine only ever looks at the working
memory), which is why the web build can keep the game in a cookie and stay stateless.

## Inspecting the knowledge base (good for the viva)

```prolog
?- traits(batman, T).
T = [from_dc, wears_a_cape, is_a_billionaire, operates_at_night_in_gotham].

?- is_marvel_character(X).
X = iron_man ;
X = spider_man ;
...

?- is_dc_character(X).
X = batman ;
X = superman ;
X = the_flash ;
X = aquaman.
```

## Troubleshooting

* **`yes` is treated as "no"** — you forgot the period. Type `yes.` not `yes`.
* **Emoji look garbled** — your terminal is not UTF-8; the logic is unaffected.
* **`Unknown procedure: format/2`** — you are on a very old SWI-Prolog; upgrade it.
