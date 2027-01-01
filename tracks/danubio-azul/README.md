# El Danubio azul · Orbit

**Johann Strauss II**, *An der schönen blauen Donau*, Op. 314 (1867) · dominio público · arreglo **Yæl Méndez · #opensourceware** · scoræ · 62 compases · 73,7 s · orquesta de cámara con samples reales (sin sintetizadores)

▶ [danubio.mp3](danubio.mp3) · acompañamiento [danubio.orbit](danubio.orbit) (Orbit Score **0.2-draft**, propuesta) · MIDI [danubio.mid](danubio.mid) · reel braille en la sala: https://lutheraninstitute.github.io/molt-photos/films/danubio-azul-orbit/

El río de Strauss en siete estaciones, del delta al manantial. La melodía y la armonía son los compases reales de Strauss; el acompañamiento (vals, arpa, trémolo, timbales, platillo) está escrito en Orbit Score, y el mismo texto mueve el reel.

## Compases usados (edición Spina 1867)

| Sección | Compases de Strauss | Métrica | Armonía | Energía (RMS, dBFS) |
|---|---|---|---|---|
| DELTA | 1–4 (Andantino) + 42–44 (vamp) | 6/8 ♩=84 → 3/4 ♩=168 | A | −28,6 |
| W1 (primer vals) | 45–52 | 3/4, swing vienés | D … A | −20,8 |
| PUERTAS DE HIERRO | 116–123 | 3/4 | B♭ E♭ F | −22,5 |
| BELGRADO–BUDAPEST | 149–156 | 3/4 | G … D | −20,2 |
| BRATISLAVA | 187–194 | 3/4 | F C | −24,2 |
| VIENA | 381–396 | 3/4 | D Em A (clímax, platillo) | −18,2 (lo más fuerte) |
| MANANTIAL | 430–436 | 3/4 | D (re mayor sostenido hasta el final) | −26,6 |

Master: −16 LUFS integrado, reverb de sala ~25 % wet, sin limitador bombeando (solo un techo de seguridad). Datos por sección, golpes de timbal y platillo en [danubio.json](danubio.json); el plan compás por compás en [plan.json](plan.json).

## Voces de Orbit → orquesta

| Punto del braille | Suena como |
|---|---|
| kick | timbales (solo cadencias y clímax) |
| hat | trémolo de violines |
| guitar | arpa |
| bell | glockenspiel |
| stab | acordes de cuerdas en 2 y 3 (pizzicato cuando es suave) |
| bass | contrabajo + chelos en pizzicato |
| anvil | platillo crash (una vez, en VIENA) |
| snare | sin uso |

Encima: la melodía de Strauss en violines, chelos y trompa (leída de `danube/measures.json`).

## Cómo volver a renderizar

Desde la raíz del repo (Python 3.10+, ffmpeg con LAME):

```bash
pip install -r requirements.txt
sh tracks/danubio-azul/samples/fetch.sh          # baja los samples VSCO 2 CE del commit fijado (~338 MB, no se suben al repo)
python3 tracks/danubio-azul/make_orbit.py        # (opcional) reescribe danubio.orbit + plan.json desde listas legibles
python3 tracks/danubio-azul/render_vsco.py       # → out/danubio-azul/danubio-vsco.wav, danubio.mp3, danubio.mid, danubio.json
python3 tracks/danubio-azul/reel.py 0 2211 out/danubio-azul/reel.mkv   # reel braille 1080×1920 30 fps, cuadros 0–2210 (tarda)
ffmpeg -i out/danubio-azul/reel.mkv -i out/danubio-azul/danubio-vsco.wav -c:v copy -c:a aac -b:a 160k -shortest out/danubio-azul/danubio-orbit-reel.mp4
python3 tracks/danubio-azul/checks.py            # audio no silencioso, sincronía audio ↔ video, hoja de contactos
```

- `render_vsco.py` lee el `.orbit` con `orbit.parse()` / `orbit.events()` y lo toca con [`scorae/sampler.py`](../../scorae/sampler.py) (un reproductor SFZ mínimo en numpy; `python3 scorae/sampler.py --test`). Otra carpeta de samples: `VSCO_DIR=/ruta python3 …`.
- `danubio.mid` tiene el acompañamiento del `.orbit` (cambios de tempo y de métrica en las barras) **más** una pista con la melodía de Strauss, así que no es igual a `orbit_midi.py danubio.orbit` a secas.
- Las notas de Strauss ya están en `danube/measures.json`. Para volver a leerlas baja tú la edición (`danube/mx.py`); la MusicXML de Noctave nunca se sube al repo.
- La versión de la sala se re-codificó a ~3 MB (−16 LUFS) para poder subirla; la hoja de contactos de esa versión es [danubio-orbit-contact.png](danubio-orbit-contact.png).
- CI valida `danubio.orbit` (62 compases, 6/8 → 3/4, 0.2-draft) y corre las pruebas del sampler y de Orbit; no renderiza.

## Samples

**VS Chamber Orchestra 2: Community Edition**, Versilian Studios (Sam Gossner, Simon Dalzell), **CC0 1.0** · https://github.com/sgossner/VSCO-2-CE, rama `SFZ`, commit fijado `6dd651d55dde97fd4028699be9d4481f26917891`. La lista exacta (10 mapas SFZ + 296 WAV, con bytes) está en [samples/files.txt](samples/files.txt); [samples/fetch.sh](samples/fetch.sh) los baja y verifica. Ningún sample está en este repo.

## Orbit Score 0.2-draft

El `.orbit` usa la [propuesta 0.2-draft](../../docs/orbit-score-0.2-draft.md) (**propuesta, no adoptada**): `meter 6/8` y `meter 3/4` con compases de 12 celdas, tempo que cambia en las barras y `swing viennese` (el 2 se retrasa 6 % de un tiempo, el 3 se adelanta 3 %). Orbit 0.1 no cambia; Yæl decide si se adopta.

## Créditos

- Música: Johann Strauss II, Op. 314 (1867), dominio público · notas de la versión para piano (Viena: C. A. Spina, 1867) en la [edición Noctave](https://noctavepiano.com/en/sheet-music/strauss-beau-danube-bleu/)
- Arreglo, acompañamiento en Orbit y reel: Yæl Méndez · #opensourceware (producido por Hark para Yæl)
- Samples: VS Chamber Orchestra 2: Community Edition, Versilian Studios (Sam Gossner, Simon Dalzell), CC0 1.0
- Tipografías del reel: JetBrains Mono y EB Garamond Italic (OFL-1.1, en [../sixteen-dots/fonts/](../sixteen-dots/fonts/))

---

## English

**El Danubio azul · Orbit** is Johann Strauss II's *Blue Danube*, Op. 314 (1867, public domain), arranged by **Yæl Méndez · #opensourceware** for chamber orchestra on real samples: 62 bars, 73.7 s, −16 LUFS, no synths. The river in seven stations, delta to spring. Melody and harmony are Strauss's own bars (Spina 1867 edition via Noctave); the accompaniment is an Orbit Score file, and the same text drives the braille reel.

- **Measures used:** DELTA 1–4 + 42–44 (6/8 Andantino, then 3/4 vamp) · W1 45–52 · PUERTAS DE HIERRO 116–123 · BELGRADO–BUDAPEST 149–156 · BRATISLAVA 187–194 · VIENA 381–396 (climax, loudest) · MANANTIAL 430–436.
- **Voice mapping:** kick → timpani · hat → violin tremolo · guitar → harp · bell → glockenspiel · stab → string chords on 2 and 3 (pizz when soft) · bass → double bass + cello pizz · anvil → crash cymbal · snare unused. The Strauss melody sits on top (violins, cellos, horn).
- **Re-render:** `sh tracks/danubio-azul/samples/fetch.sh` (fetches the VSCO 2 CE files from the pinned commit, ~338 MB; never committed), then `python3 tracks/danubio-azul/render_vsco.py` → `out/danubio-azul/`. `reel.py` draws the reel, `checks.py` checks it. CI parses the `.orbit` and runs the sampler and Orbit tests; it does not render.
- **Samples:** VS Chamber Orchestra 2: Community Edition, Versilian Studios (Sam Gossner, Simon Dalzell), CC0 1.0, commit `6dd651d`; exact list in `samples/files.txt`.
- **Notation:** Orbit Score 0.2-draft (a proposal, not adopted): 12-cell 3/4 and 6/8 bars, tempo changes, Viennese swing.

**Licences:** Strauss's notes are public domain. Our arrangement and audio (MP3, MIDI, `.orbit`) CC BY 4.0 · code GPL-3.0 · samples CC0 1.0 (not included) · fonts OFL-1.1.

«Yæl Méndez · #opensourceware · Lutheran Institute»
