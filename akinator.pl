% =========================================================================
% AKINATOR LITE: EXPERT SYSTEM (EXP #9) + RESOLUTION PROVER (EXP #10)
%
% HOW TO RUN:
%   1. Start SWI-Prolog in this folder:      swipl
%   2. Load the knowledge base:              ?- [akinator].
%   3. Play:                                 ?- start.
%
% Answer every question with   yes.   or   no.   (remember the final period).
%
% ARCHITECTURE (4 modules)
%   1. Dynamic Working Memory ..... :- dynamic yes/1, no/1  -->  verify/1, ask/1
%   2. Knowledge Base (Exp #9) .... traits/2 facts + is_marvel/is_dc classification
%   3. Interactive Inference ...... character/2 backward-chaining loop (verify_all/1)
%   4. Resolution Proof (Exp #10) . prove_by_resolution/2, resolve_steps/3
%
% The knowledge base can be inspected without playing the game:
%   ?- traits(batman, T).            T = [from_dc, wears_a_cape, is_a_billionaire, operates_at_night_in_gotham].
%   ?- is_marvel_character(X).       X = iron_man ; X = spider_man ; ...
% =========================================================================

:- dynamic yes/1, no/1.

% --- MAIN ENTRY POINT ----------------------------------------------------
% Clears working memory, runs the backward-chaining expert system, then
% hands the winning character over to the resolution refutation engine.

start :-
    retractall(yes(_)),
    retractall(no(_)),
    nl,
    writeln('======================================================='),
    writeln('   🧞‍♂️ AKINATOR LITE: THE AI SUPERHERO EXPERT SYSTEM    '),
    writeln('======================================================='),
    writeln('Think of a famous Superhero! Answer with "yes." or "no."'),
    nl,
    (   character(Hero, Traits)
    ->  nl,
        writeln('-------------------------------------------------------'),
        format('🎯 EXPERT SYSTEM CONCLUSION (Exp #9): You are thinking of ~w!~n', [Hero]),
        writeln('-------------------------------------------------------'),
        nl,
        prove_by_resolution(Hero, Traits)
    ;   nl,
        writeln('🤔 I could not guess your character! They are not in my Knowledge Base yet.')
    ),
    retractall(yes(_)),
    retractall(no(_)).

% --- EXPERIMENT #9: KNOWLEDGE BASE (RULES & TRAITS) ----------------------
% Static facts: the complete character -> trait table. Each list is the
% logical AND (conjunction) of traits that identify the character.
% Order matters: it makes the genie behave like a decision tree that walks
% Marvel characters first, then DC, then the anti-hero.

traits(iron_man, [from_marvel, wears_high_tech_armor, is_a_billionaire, can_fly]).
traits(spider_man, [from_marvel, is_a_teenager_or_student, has_spider_powers, shoots_webs]).
traits(thor, [from_marvel, is_a_god, wields_a_hammer, controls_lightning]).
traits(hulk, [from_marvel, turns_green, has_super_strength, gets_stronger_when_angry]).
traits(captain_america, [from_marvel, carries_a_vibranium_shield, is_a_super_soldier]).
traits(batman, [from_dc, wears_a_cape, is_a_billionaire, operates_at_night_in_gotham]).
traits(superman, [from_dc, wears_a_cape, can_fly, is_an_alien_from_krypton]).
traits(the_flash, [from_dc, wears_a_red_suit, has_super_speed]).
traits(aquaman, [from_dc, is_royalty, breathes_underwater, talks_to_sea_life]).
traits(deadpool, [from_marvel, wears_a_red_suit, uses_swords, breaks_the_fourth_wall]).

% Inference rule (backward chaining): a character hypothesis is confirmed
% only when EVERY trait in its description can be verified by the user.
character(Hero, Traits) :-
    traits(Hero, Traits),
    verify_all(Traits).

verify_all([]).
verify_all([Trait|Rest]) :-
    verify(Trait),
    verify_all(Rest).

% --- EXPERIMENT #9: CLASSIFICATION RULES ---------------------------------
% Derived rules built on top of the trait table. These are pure logical
% queries and never prompt the user (try: ?- is_dc_character(X).).

is_marvel_character(Hero) :-
    traits(Hero, Traits),
    memberchk(from_marvel, Traits).

is_dc_character(Hero) :-
    traits(Hero, Traits),
    memberchk(from_dc, Traits).

% --- WORKING MEMORY & INTERACTIVE QUESTION ENGINE -----------------------
% verify/1 is the heart of the loop: a trait is either already known
% (yes/no cached in the dynamic database) or it must be asked.

verify(Trait) :-
    (   yes(Trait) -> true
    ;   no(Trait)  -> fail
    ;   ask(Trait)
    ).

ask(Trait) :-
    format('🧞‍♂️ Question: Does the character have this trait -> [ ~w ]? (yes./no.): ', [Trait]),
    read(Response),
    (   (Response == yes ; Response == y)
    ->  assertz(yes(Trait))
    ;   assertz(no(Trait)),
        fail
    ).

% --- EXPERIMENT #10: LOGICAL INFERENCE USING RESOLUTION -----------------
% Demonstrates Proof by Refutation (Contradiction) on CNF clauses.
%
% The Prolog rule
%       hero :- t1, t2, ..., tn
% becomes the CNF clause
%       ~t1 v ~t2 v ... v ~tn v hero
% We add the negated goal ~hero, resolve it away, then resolve every
% remaining negative literal with its matching verified fact until the
% empty clause [] is derived.

prove_by_resolution(Hero, Traits) :-
    writeln('======================================================='),
    writeln('   📐 EXPERIMENT #10: RESOLUTION PROOF BY REFUTATION   '),
    writeln('======================================================='),

    % 1. Show the Prolog Horn clause converted to CNF (disjunction of literals)
    maplist(negate_literal, Traits, NegatedTraits),
    append(NegatedTraits, [hero(Hero)], RuleClause),
    write('1. Knowledge Base Rule in CNF : '), write_clause(RuleClause), nl,
    write('2. Verified User Facts        : '), write_clause(Traits), nl,
    format('3. Negated Goal (Hypothesis)  : [ ~~hero(~w) ]~n~n', [Hero]),

    writeln('--- Step-by-Step Resolution Inference ---'),

    % First resolution step: resolve RuleClause with the negated goal ~hero(Hero)
    write('Step 0: Resolve '), write_clause(RuleClause),
    format(' with [ ~~hero(~w) ]~n', [Hero]),
    write('     => Resolvent Clause: '), write_clause(NegatedTraits), nl, nl,

    % Resolve each remaining negative literal with the positive user facts
    resolve_steps(NegatedTraits, Traits, 1).

negate_literal(Trait, Negated) :-
    format(atom(Negated), '~~~w', [Trait]).

% Display helper: print a clause as [~a, ~b, hero(x)] with ", " separators.
write_clause(Clause) :-
    write('['),
    write_clause_items(Clause),
    write(']').

write_clause_items([]).
write_clause_items([Item]) :-
    !,
    format('~w', [Item]).
write_clause_items([Item|Rest]) :-
    format('~w', [Item]),
    write(', '),
    write_clause_items(Rest).

resolve_steps([], [], _) :-
    writeln('✅ EMPTY CLAUSE [] DERIVED! Contradiction reached.'),
    writeln('Therefore, the hypothesis is proven TRUE by Resolution!'),
    writeln('=======================================================').

resolve_steps([NegH|NegT], [PosH|PosT], StepNum) :-
    format('Step ~w: Resolve current clause ', [StepNum]),
    write_clause([NegH|NegT]),
    format(' with Verified Fact [ ~w ]~n', [PosH]),
    write('     => Resolvent Clause: '), write_clause(NegT), nl, nl,
    NextStep is StepNum + 1,
    resolve_steps(NegT, PosT, NextStep).
