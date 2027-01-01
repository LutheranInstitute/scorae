# Orbit Score 0.1 · review notes

Review of [Yael's 0.1 draft](orbit-score-0.1.md), written while building the Python parser and renderer in `orbit/orbit.py` (1 January 2027). These are findings and suggestions, not changes to the spec: Evidence ≠ Authority, the author decides.

Each gap below was checked by running the §7 reference parser in Node.

## 1. The reference parser accepts `offset 1.2.3` and stores NaN

§7 matches numbers with `[\d.]+`, so `offset 1.2.3` passes the regex and `Number('1.2.3')` gives `NaN`. Nothing checks the value afterwards (the only check covers `tempo`), so every step time becomes `NaN` and nothing plays. §6 says a parser "never guesses", so this input should be rejected.

*Suggestion:* use `(\d+(?:\.\d+)?)` for `tempo` and `offset`, which is what `orbit/orbit.py` does (test "bad offset "1.2.3" rejected"), or reject any value where `!Number.isFinite(v)`.

## 2. Redefining a groove is undefined

```
groove a = ⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
F a
groove a = ⠁⠁⠁⠁⠁⠁⠁⠁⠁⠁⠁⠁⠁⠁⠁⠁
F a
```

The reference parser accepts this: the first bar gets the first pattern and the second bar gets the second, because a bar copies the cells when it is read. The spec says a groove "must be defined before use" but doesn't say whether a name can be defined twice. Two parsers could reasonably disagree (reject it, last definition wins for the whole file, or the reference's read-in-order behaviour).

*Suggestion:* choose one. "A groove name may be defined once; a second definition is an error" fits §6 best.

## 3. The pitch class of Cb, E# and B# is undefined

The chord grammar allows `Cb`, `E#` and `B#`, and §4 says `R = 48 + pc`, but it doesn't say whether `pc` wraps. If it doesn't wrap, `Cb` gives pc −1 (R = 47, in the octave below) and `B#` gives pc 12 (R = 60, in the octave above). If it does, `Cb` is B (pc 11) and `B#` is C (pc 0), in the same octave band as every other chord. `orbit/orbit.py` wraps mod 12 (test "Cb wraps to B (pc 11)"), but the spec should say which.

*Suggestion:* "pc is taken mod 12, so Cb = B (11), E# = F (5), B# = C (0)."

## 4. Does agent `set()` on a bar that uses a shared named groove change one bar or every bar?

§8 gives `orbit.set(bar, step, voice)`, and the §8 example sets a dot on every fourth bar. When several bars use the same named groove (`F verse`, `Em verse`, …), it's unclear whether `orbit.set(3, 8, 'bell')` changes bar 3 alone (the groove splits into a literal bar, or a new groove) or the `verse` groove, and so every bar that uses it. In the reference parser the name is lost after parsing (each bar holds a copy of the cells), which points to "one bar", but then `commit()` has no rule for writing the text back: keep the name, or write 16 literal cells into that bar line.

*Suggestion:* say that `set`/`clear` act on one bar, and that on commit a bar whose cells no longer match its groove is written back with literal cells (or as a new groove named, say, `verse_3`). If editing the pattern itself is wanted, add a separate `orbit.groove(name, step, voice)` call.

## Minor: a bad chord reports "unknown line"

`H ⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀` is rejected by the reference parser as `line 3: unknown line`, because the chord regex doesn't match and it falls through to the last branch. §6 lists "a bad chord" as its own error, so a clearer message helps people and agents fix it. `orbit/orbit.py` reports `bad chord 'H'`.

---
Yæl Méndez · #opensourceware · Lutheran Institute · review text CC BY 4.0
