# Orbit Score 0.2-draft — meter 3/4 and Viennese swing

> **Propuesta, no adoptada** · *proposal, not adopted*. Orbit Score 0.1 sigue siendo la notación vigente; Yæl decide si esto se adopta.

⚜️ · **Proposal for Yæl, not adopted** · 1 January 2027 · written for «El Danubio azul · Orbit»

Orbit Score 0.1 stays as it is. Everything here applies only to files whose first line is `orbit 0.2-draft`. A 0.1 parser must keep rejecting these directives and any bar that is not 16 cells.

## 1. Header

```
orbit 0.2-draft
```

All of 0.1 (cells, voices, chords, `tempo`, `offset`, `groove`, bar lines, errors) holds unless changed below.

## 2. `meter` and `tempo` (stateful)

```
meter 6/8
tempo 84
```

- `meter` values: `4/4` (16 cells, the default, identical to 0.1), `3/4` (**12 cells** = 3 beats × 4 sixteenths) and `6/8` (**12 cells** = 6 eighths × 2 sixteenths, felt as 2 groups of 3 eighths: cells 0–5 and 6–11).
- `meter`, `tempo` and `swing` apply to every bar line **after** them, so a piece can go from a 6/8 Andantino to a 3/4 waltz. `tempo` must be set before the first bar; `offset` must come before the first bar.
- Grooves and literal bars must have exactly the meter's cell count where they are defined and where they are used; anything else is an error with a line number.

## 3. Time (step rule unchanged)

- One step (a 16th) lasts `60 / tempo / 4` seconds, with the tempo in force for that bar (the tempo counts quarter notes in every meter).
- Bar `b` starts at `offset + Σ (cells × step)` of the bars before it; step `s` starts at `start(b) + s × step + shift(s)`.
- With one meter and one tempo this is exactly 0.1's `offset + (N·b + s) × step`.
- `shift(s)` is 0 unless a swing is active (section 5).

## 4. Pitch in 12-cell bars (3/4 and 6/8)

Same as 0.1, except the guitar index: `T[i]` with `i` = item `floor(s/2)` of **`[0,1,2,3,2,1]`** (one chord tone per eighth). Bass, bell and stab rules are unchanged.

## 5. `swing`

```
swing viennese
swing straight
```

- Applies to every bar line **after** it, until the next `swing` line. Default: `straight`.
- `viennese` applies only to 3/4 bars: a 6/8 or 4/4 bar written while it is active is an error.
- With `beat = 4 × step` and the beat of a step `k = floor(s/4)` (0, 1, 2):
  - `straight`: `shift = 0`.
  - `viennese`: `shift = 0` on beat 1, `+0.06 × beat` on beat 2 (every cell of beat 2 is **delayed** by 6 % of a beat), `−0.03 × beat` on beat 3 (every cell of beat 3 is **pulled early** by 3 % of a beat).
- Resulting beat lengths: 1.06 · 0.91 · 1.03 beats; the bar length is unchanged, so bars never drift.
- Order is preserved: the gap from the last cell of beat 2 to the first of beat 3 is `1 − 0.36 = 0.64` steps.

Note: the Upstream cue used the opposite feel (beat 2 early, 0.90). This draft follows the rule as specified; which one Yæl prefers is open.

## 6. Example

```
orbit 0.2-draft
meter 6/8
tempo 84
groove dawn  = ⡄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄
A  dawn
meter 3/4
tempo 168
swing viennese
groove waltz = ⡀⠀⠀⠀⠠⠀⠀⠀⠠⠀⠀⠀
D  waltz
A  waltz
```

A 6/8 bar of 16th hats with bass on 1, then waltz bars: bass on 1, stab on 2 and 3. How voices sound is the player's choice (the Danube player maps kick→timpani, hat→string tremolo, guitar→harp, bell→glockenspiel, stab→string chords, bass→pizzicato bass, anvil→crash cymbal).

## 7. Reference

`orbit/orbit.py` and `orbit/orbit_midi.py` accept 0.2-draft behind the header (MIDI gets tempo and time-signature changes at the bar lines). Both `--test` suites include the 0.2-draft cases (12-cell 3/4 and 6/8 bars, meter/tempo changes, viennese timing, rejections) and tests that a 12-cell bar and a `meter` line in a 0.1 file are rejected.

## Open questions

1. Other meters (5/4, 9/8)? 2. Swing amounts as numbers (`swing 0.06 -0.03`)? 3. Should 6/8 tempo count dotted quarters instead of quarters?
