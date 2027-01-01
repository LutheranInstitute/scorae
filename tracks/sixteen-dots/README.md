# Sixteen Dots

**Yæl Méndez · #opensourceware** · tema original de scoræ · 128 BPM · 36 compases · 70 s · instrumental (sin voces)

▶ [sixteen-dots.mp3](sixteen-dots.mp3) · partitura [sixteen-dots.orbit](sixteen-dots.orbit) · MIDI [sixteen-dots.mid](sixteen-dots.mid) · reel braille en la sala: https://lutheraninstitute.github.io/molt-photos/films/sixteen-dots/

Dieciséis puntos: una celda braille de Orbit Score tiene 8 puntos y un compás tiene 16 celdas. Todo el ritmo y la armonía de este tema es ese texto.

## La matemática

| | |
|---|---|
| Tonalidad | verso en **C mayor**, coro y drop en **A menor** (la relativa: las mismas 7 notas, otro centro) |
| Bucle del coro y el drop | **Am – F – Dm – Em** |
| Pasos de raíz (mínimos, con signo, en semitonos) | A→F **−4**, F→D **−3**, D→E **+2**, E→A **+5** · suma **0**: el camino se cierra solo |
| Notas comunes entre acordes vecinos | Am∩F = {A, C} **2** · F∩Dm = {F, A} **2** · Dm∩Em = {} **0** · Em∩Am = {E} **1** → patrón **2-2-0-1** |
| Tempo y rejilla | 128 BPM, compás = 1,875 s, semicorchea = 0,117 s · secciones de 4 y 8 compases (2ⁿ) |
| Gancho | melodía original de 8 compases (motivo A sobre Am→F, respuesta A′ sobre Dm→Em); sin material ajeno |

Verso: C – Em – Am – F. Pre: Dm – Em – F – G (G = dominante de C, empuja hacia la relativa).

## La forma (36 compases)

| Compases | Sección | Energía |
|---|---|---|
| 1–4 | INTRO | guitarra en corcheas + campana, sin bombo |
| 5–12 | VERSO | bajo y hat; el bombo **entra a mitad** (compás 9) |
| 13–16 | PRE | bombo a negras, snare que se llena hasta un redoble, riser |
| 17–24 | CORO | el bombo **sale** (el resorte se carga), gancho, redoble de snare en el compás 24 |
| 25–32 | DROP | el resorte se suelta: bombo, reese, stabs, yunque (anvil), gancho en dos octavas |
| 33–36 | OUTRO | el gancho una vez más, suave, y fundido |

Energía medida (RMS por sección, dBFS): intro −25,5 · verso −14,8 · pre −13,9 · coro −15,8 · drop −13,3 · outro −16,0 → el drop es lo más fuerte y el coro queda por debajo del verso (el resorte se sostiene). Master del MP3: −14 LUFS, pico de muestra −4,7 dBFS. RMS, bandas y tiempos de bombo en [sixteen-dots.json](sixteen-dots.json).

## Cómo volver a renderizar

Desde la raíz del repo (Python 3.10+, ffmpeg con LAME):

```bash
pip install -r requirements.txt
python3 tracks/sixteen-dots/make_orbit.py                  # (opcional) reescribe sixteen-dots.orbit desde listas de pasos legibles
python3 orbit/orbit_midi.py tracks/sixteen-dots/sixteen-dots.orbit out/sixteen-dots.mid
python3 tracks/sixteen-dots/render_sixteen_dots.py         # → out/sixteen-dots/sixteen-dots.{wav,mp3,json}
python3 tracks/sixteen-dots/reel.py                        # → out/sixteen-dots/sixteen-dots-reel.mp4 (1080×1920, 30 fps; tarda)
python3 tracks/sixteen-dots/checks.py                      # audio no silencioso, bombo ↔ pulso ±1 cuadro, hoja de contactos
```

`render_sixteen_dots.py` lee el `.orbit` con `orbit.parse()` / `orbit.events()` y lo toca en el rack de `scorae/rack.py` (batería, guitarra, campana, stab, bajo, yunque), y encima pone pads supersaw, sub, reese, el gancho y los efectos. `reel.py` dibuja cada cuadro como función pura del reloj del audio: el mismo `.orbit` y el mismo `sixteen-dots.json` que produjo el tema. CI solo valida el `.orbit` con `orbit/orbit_midi.py` (sin render completo).

---

## English

**Sixteen Dots** is an original scoræ track by Yæl Méndez · #opensourceware: 128 BPM, 36 bars, 70 s, instrumental. Sixteen dots because one Orbit Score braille cell has 8 dots and a bar has 16 cells; the whole groove and harmony is that text.

- **Keys:** verse in C major, chorus and drop in A minor (the relative minor: same 7 notes, new centre).
- **Loop:** Am – F – Dm – Em. Minimal signed root steps −4 −3 +2 +5 = **0**, so the loop closes on itself.
- **Shared tones:** 2-2-0-1 (Am∩F = A C, F∩Dm = F A, Dm∩Em = none, Em∩Am = E).
- **Form:** intro 4 · verse 8 (kick enters halfway) · pre 4 · chorus 8 (kick out, the spring loads) · drop 8 (released) · outro 4, on a 2ⁿ grid.
- **Hook:** an original 8-bar melody. No vocals, no samples, nothing borrowed.
- **Re-render:** see the commands above (`render_sixteen_dots.py` → `out/sixteen-dots/`, then `reel.py` and `checks.py`). CI parses the `.orbit` with `orbit/orbit_midi.py`; it does not render.

**Licences:** audio (MP3, MIDI, .orbit score) CC BY 4.0 · code GPL-3.0 (imports Pedalboard) · fonts in `fonts/` SIL OFL 1.1 (JetBrains Mono, EB Garamond), licence texts alongside.

«Yæl Méndez · #opensourceware · Lutheran Institute»
