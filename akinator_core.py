#!/usr/bin/env python3
"""
Akinator Lite: The Superhero Genie -- shared expert-system core.

One game, two front ends:

  * akinator_gui.py ... tkinter desktop window
  * app.py ............ Flask web app (deployed on Render)

Both call this module for the knowledge base (Exp #9), the backward-chaining
question loop with its working-memory answer cache, and the Experiment #10
resolution proof.  The transcript text is built here too, so the desktop log
and the web log can never drift apart.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

TITLE = "Akinator Lite: The Superhero Genie"
INSTRUCTION = 'Think of a famous Superhero! Answer with "yes." or "no."'

# --- KNOWLEDGE BASE (Exp #9) --------------------------------------------
# Identical to traits/2 in akinator.pl, in the same order.
CHARACTERS: list[tuple[str, list[str]]] = [
    ("iron_man", ["from_marvel", "wears_high_tech_armor", "is_a_billionaire", "can_fly"]),
    ("spider_man", ["from_marvel", "is_a_teenager_or_student", "has_spider_powers", "shoots_webs"]),
    ("thor", ["from_marvel", "is_a_god", "wields_a_hammer", "controls_lightning"]),
    ("hulk", ["from_marvel", "turns_green", "has_super_strength", "gets_stronger_when_angry"]),
    ("captain_america", ["from_marvel", "carries_a_vibranium_shield", "is_a_super_soldier"]),
    ("batman", ["from_dc", "wears_a_cape", "is_a_billionaire", "operates_at_night_in_gotham"]),
    ("superman", ["from_dc", "wears_a_cape", "can_fly", "is_an_alien_from_krypton"]),
    ("the_flash", ["from_dc", "wears_a_red_suit", "has_super_speed"]),
    ("aquaman", ["from_dc", "is_royalty", "breathes_underwater", "talks_to_sea_life"]),
    ("deadpool", ["from_marvel", "wears_a_red_suit", "uses_swords", "breaks_the_fourth_wall"]),
]


class ExpertSystem:
    """Working memory + backward-chaining inference engine (Exp #9)."""

    def __init__(self) -> None:
        self.memory: dict[str, bool] = {}   # the dynamic yes/1, no/1 store
        self.hero: str | None = None
        self.traits: list[str] = []

    def answer(self, trait: str, is_true: bool) -> None:
        self.memory[trait] = is_true   # assertz(yes(Trait)) / assertz(no(Trait))

    def next_question(self) -> tuple[str, str | None]:
        """Return (status, trait): 'ask', 'won' or 'lost'.

        Walks the hypotheses in knowledge-base order, exactly like Prolog
        backtracking through character/2 clauses: the first hypothesis whose
        traits are all known-true wins; a known-false trait eliminates it.
        """
        for hero, traits in CHARACTERS:
            for trait in traits:
                if trait not in self.memory:
                    return "ask", trait
                if not self.memory[trait]:
                    break
            else:
                self.hero, self.traits = hero, list(traits)
                return "won", None
        return "lost", None


def classification(hero: str) -> str:
    """Derived classification rule, like is_marvel_character/is_dc_character."""
    traits = dict(CHARACTERS)[hero]
    if "from_marvel" in traits:
        return "MARVEL"
    if "from_dc" in traits:
        return "DC"
    return "UNKNOWN"


def resolution_trace(hero: str, traits: list[str]) -> list[str]:
    """Experiment #10: proof by refutation down to the empty clause."""
    neg = [f"~{t}" for t in traits]
    rule = ", ".join(neg + [f"hero({hero})"])
    lines = [
        "=" * 55,
        "   EXPERIMENT #10: RESOLUTION PROOF BY REFUTATION   ",
        "=" * 55,
        f"1. Knowledge Base Rule in CNF : [{rule}]",
        f"2. Verified User Facts        : [{', '.join(traits)}]",
        f"3. Negated Goal (Hypothesis)  : [ ~hero({hero}) ]",
        "",
        "--- Step-by-Step Resolution Inference ---",
        f"Step 0: Resolve [{rule}] with [ ~hero({hero}) ]",
        f"     => Resolvent Clause: [{', '.join(neg)}]",
        "",
    ]
    current = list(neg)
    for step, fact in enumerate(traits, start=1):
        lines.append(
            f"Step {step}: Resolve current clause [{', '.join(current)}] "
            f"with Verified Fact [ {fact} ]"
        )
        current = current[1:]
        lines.append(f"     => Resolvent Clause: [{', '.join(current)}]")
        lines.append("")
    lines += [
        "EMPTY CLAUSE [] DERIVED! Contradiction reached.",
        "Therefore, the hypothesis is proven TRUE by Resolution!",
        "=" * 55,
    ]
    return lines


# --- TRANSCRIPT TEXT ----------------------------------------------------
# The exact wording of every line both front ends display.  Non-breaking
# spaces keep "[ trait ] ?" on one piece when a line has to wrap.
RULE = "-" * 55
INTRO_LINES = (
    "Genie: I will ask about traits; every answer is cached,",
    "       so no question is ever repeated.",
)
LOST_LINE = "Not in my Knowledge Base yet (all hypotheses eliminated)."


def question_line(trait: str) -> str:
    return f"Q: Does the character have [\u00a0{trait}\u00a0]\u00a0?"


def answer_label(is_true: bool) -> str:
    return f"A: {'Yes' if is_true else 'No'}"


def prompt_text(trait: str) -> str:
    return f"Does the character have this trait \u2192 [\u00a0{trait}\u00a0]\u00a0?"


def guessed_text(hero: str) -> str:
    return f"You are thinking of {hero.replace('_', ' ').upper()}!"


# --- GAME STATE ---------------------------------------------------------
@dataclass(frozen=True)
class Line:
    """One transcript row; `inline` is appended to the same row (answers)."""

    text: str
    kind: str = "plain"          # plain | intro | rule | question | note | proof
    inline: str | None = None


@dataclass(frozen=True)
class GameState:
    """Everything a front end needs to draw one turn of the game."""

    asked: list[str] = field(default_factory=list)
    answers: list[bool] = field(default_factory=list)
    status: str = "ask"          # ask | won | lost
    trait: str | None = None
    hero: str | None = None
    hero_traits: list[str] = field(default_factory=list)

    @property
    def open_question(self) -> bool:
        return self.status == "ask"

    @property
    def headline(self) -> str:
        """The big text in the question panel."""
        if self.status == "ask":
            return prompt_text(self.trait or "")
        if self.status == "won":
            return guessed_text(self.hero or "")
        return "I could not guess your character!"


def replay(pairs: Iterable[tuple[str, bool]]) -> GameState:
    """Rebuild a game from the answers given so far (a pure function).

    The engine is deterministic, so the whole game follows from the ordered
    list of answers; a stored pair that does not match the trait the engine
    asks next is treated as stale and ignored.
    """
    engine = ExpertSystem()
    status, trait = engine.next_question()
    asked: list[str] = []
    answers: list[bool] = []
    for stored_trait, value in pairs:
        if status != "ask" or stored_trait != trait:
            break
        engine.answer(trait, bool(value))
        asked.append(trait)
        answers.append(bool(value))
        status, trait = engine.next_question()
    return GameState(asked, answers, status, trait, engine.hero, list(engine.traits))


def build_transcript(state: GameState) -> list[Line]:
    """The full conversation log: intro, questions/answers, then the proof."""
    lines = [Line(text, "intro") for text in INTRO_LINES]
    lines.append(Line(""))
    for trait, value in zip(state.asked, state.answers):
        lines.append(Line(question_line(trait), "question", answer_label(value)))
    if state.status == "ask":
        lines.append(Line(question_line(state.trait or ""), "question"))
    elif state.status == "won":
        hero, traits = state.hero or "", state.hero_traits
        lines += [
            Line(""),
            Line(RULE, "rule"),
            Line(f"EXPERT SYSTEM CONCLUSION (Exp #9): "
                 f"You are thinking of {hero}!", "note"),
            Line(f"Classification: {classification(hero)} character", "note"),
            Line(RULE, "rule"),
            Line(""),
        ]
        lines += [Line(text, "proof") for text in resolution_trace(hero, traits)]
    else:
        lines += [Line(""), Line(LOST_LINE, "note")]
    return lines
