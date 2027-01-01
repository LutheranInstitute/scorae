# Orbit Score 0.1 — Specification

⚜️ · Draft · 1 January 2027

## 1. Purpose

Orbit Score is a plain-text rhythm and harmony notation in which one braille character is one 16th note. People read it, agents write it, and the same text drives sound and animation. It is not braille music, the existing notation for blind musicians.

The words **must** and **may** below mark what is required and what is optional.

## 2. The cell

A cell **must** be a character from U+2800 to U+28FF. Its code is `0x2800 + bits`, where each bit is one voice.

| Bit | Braille dot | Voice |
| --- | --- | --- |
| `0x01` | 1 | kick |
| `0x02` | 2 | snare |
| `0x04` | 3 | hat |
| `0x08` | 4 | guitar |
| `0x10` | 5 | bell |
| `0x20` | 6 | stab |
| `0x40` | 7 | bass |
| `0x80` | 8 | anvil |

A rest is U+2800 (`⠀`). An ordinary space is not a rest.

## 3. Time

- A bar is 16 cells in 4/4. A beat is 4 cells.
- One step lasts `60 / tempo / 4` seconds.
- Step `s` of bar `b` (both counted from 0) starts at `offset + (16b + s) × step` seconds.
- There is no swing and there are no tuplets in 0.1.

## 4. Pitch

Cells say when a voice plays. The bar’s chord says what it plays.

A chord is a root `A`–`G`, an optional `b` or `#`, and an optional `m` for minor. With pitch class `pc` (C = 0), the tones in MIDI numbers are `T = [R, R+7, R+12, R+12+third, R+19]`, where `R = 48 + pc` and `third` is 3 for minor, 4 for major.

| Voice | Notes played at step `s` |
| --- | --- |
| guitar | `T[i]`, where `i` is item `floor(s/2)` of `[0,1,2,3,4,3,2,1]` |
| bass | `36 + pc` |
| bell | `T[3] + 12` at step 0, otherwise `T[4] + 12` |
| stab | `T[2]`, `T[3]`, `T[4]` together |
| kick, snare, hat, anvil | unpitched |

Sound design (synthesis, samples, panning, ducking) belongs to the player and is not part of the score.

## 5. File format

A score is a UTF-8 file ending in `.orbit`. Lines starting with `//` are comments. Braille and chord letters never need escaping.

```
orbit 0.1
tempo 124
offset 0.28
groove verse = ⡍⠀⠌⡀⠏⠀⠌⠀⡍⠀⠌⡀⠏⠀⡌⠀
groove drop  = ⡕⠀⠤⡀⠇⠀⠤⠀⡅⠀⠴⡀⠇⠀⡤⠀

F  verse
Em verse
Dm verse
Bb drop
```

- The first line **must** be `orbit 0.1`.
- `tempo` is required, from 40 to 240. `offset` is optional, in seconds, default 0.
- `groove name = cells` defines a pattern of exactly 16 cells. It **must** be defined before use.
- A bar line is `chord groove`, where the groove is a name or 16 literal cells.

## 6. Errors

A parser **must** reject the whole file and report the line number for an unknown directive, a bad chord, an unknown groove, a wrong cell count or a character outside the braille block. It never guesses.

## 7. Reference parser

```js
function parse(text) {
  const score = { tempo: 0, offset: 0, bars: [] };
  const grooves = new Map();
  const cells = /^[\u2800-\u28FF]{16}$/;
  const lines = text.split(/\r?\n/);
  if (lines[0].trim() !== 'orbit 0.1') throw Error('line 1: header');
  lines.forEach((raw, n) => {
    const line = raw.trim();
    if (!n || !line || line.startsWith('//')) return;
    const fail = why => { throw Error(`line ${n + 1}: ${why}`); };
    let m;
    if ((m = line.match(/^(tempo|offset) +([\d.]+)$/))) {
      score[m[1]] = Number(m[2]);
    } else if ((m = line.match(/^groove +(\w+) *= *(\S+)$/))) {
      if (!cells.test(m[2])) fail('need 16 cells');
      grooves.set(m[1], m[2]);
    } else if ((m = line.match(/^([A-G][b#]?m?) +(\S+)$/))) {
      const g = grooves.get(m[2]) ?? m[2];
      if (!cells.test(g)) fail('unknown groove');
      score.bars.push({ chord: m[1], cells: g });
    } else fail('unknown line');
  });
  if (!(score.tempo >= 40 && score.tempo <= 240)) throw Error('tempo');
  return score;
}
```

## 8. Agent code mode

An agent edits a score by writing one short program instead of calling a tool for every note.

| Call | Effect |
| --- | --- |
| `orbit.read()` | returns the parsed score |
| `orbit.set(bar, step, voice)` | turns a dot on |
| `orbit.clear(bar, step, voice)` | turns a dot off |
| `orbit.chord(bar, name)` | changes a chord |
| `orbit.commit()` | validates, then applies at the next bar line |

Example, adding a bell on beat 3 of every fourth bar:

```js
const { bars } = orbit.read();
for (let b = 3; b < bars.length; b += 4) orbit.set(b, 8, 'bell');
orbit.commit();
```

The host runs agent code in a sandbox with no network or file access, limits its run time, and plays nothing until `commit` succeeds. The person can undo any commit.

## 9. Animation

The animation reads the same clock and cells as the sound.

| Element | Behaviour |
| --- | --- |
| Centre `æ` | stays still |
| Green inner ring | flickers on hat steps |
| Gold middle ring | the 16 cells of the current bar, lit at the playing step |
| Cyan outer ring | one sweep per bar |

With reduced motion turned on, a player shows the current bar as a line of text with a moving highlight.

## 10. Conformance tests

| Input | Expected |
| --- | --- |
| `⠀` | no voices |
| `⡍` | kick, hat, guitar, bass |
| `⠏` | kick, snare, hat, guitar |
| `⣿` | all eight voices |
| 15-cell groove | rejected |
| space inside a groove | rejected |

## 11. Open for 0.2

- Velocity and accents, which one 8-dot cell cannot hold once all voices are assigned.
- Melody and vocals, which need explicit pitch.
- Other meters, swing and tempo changes.
