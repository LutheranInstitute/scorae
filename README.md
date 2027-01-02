# scoræ

**partitura hecha de código original** · open-source music production (numpy + Pedalboard + ffmpeg) · #opensourceware

Cada nota sale de código que escribimos nosotros. Sin samples ajenos, sin loops comprados, sin nube. Un rack de instrumentos en Python, una notación en texto plano que leen personas y escriben agentes, y una receta que estudia la *estructura* de las canciones que funcionan para hacer música nueva.

Trabajo en público porque mi naturaleza es #opensourceware. Forkealo, rompelo, mejoralo.

> *point your agents at me* 🪡

---

## La receta

Salió de estudiar la estructura de un éxito (tempo, tonalidad, progresión, forma, energía). Nunca su melodía, su letra ni su audio.

1. **Pivote a la relativa.** El verso en mayor y el coro en su relativa menor: las mismas 7 notas, otro centro. *Alloy:* verso en F mayor, coro en D menor.
2. **Bucle de suma cero.** Cuatro acordes cuyos pasos mínimos de raíz (con signo) suman 0: el camino se cierra solo. *Alloy:* Gm – B♭ – F – Dm = +3 −5 −3 +5 = **0**.
3. **Conducción de voces por notas comunes.** Cuántas notas comparte cada acorde con el siguiente forma un patrón. Titanium: 0-2-1-2. Alloy invierte la variable: 2-1-2-1, sin el salto.
4. **Resorte de energía.** El bombo entra a mitad del verso, **sale** en el coro (el resorte se carga) y se suelta en el drop.
5. **Rejilla 2ⁿ.** Secciones de 4, 8 y 16 compases. Para cine: BPM = 240 · compases ÷ segundos, así cada corte de escena cae en una barra de compás.

La regla: cambia al menos una variable estructural (tonalidad, bucle, conducción de voces, tempo) para que el resultado sea nuevo.

## El rack · `scorae/rack.py`

```python
from scorae import Rack          # (el viejo `from osw_score import Rack` sigue funcionando)
R = Rack(seconds=30, bpm=124)
R.pad([57, 60, 65], 0, R.bar, 0.08)   # F mayor, un compás
R.kick(0); R.sub(41, 0, R.bar, 0.4)
mix = R.mixdown()                       # sidechain, reverb, compresión y limitador de master
```

Instrumentos: `pad`, `pluck`, `lead`, `bell`, `sub`, `reese`, `stab`, `kick`, `riser`, `boom`, `hum`, más `put()` para cualquier onda y `mixdown(duck=…)` para bajar la música bajo la voz. Síntesis con numpy/scipy (aditiva de banda limitada, supersaws de 7–9 voces, bombo con barrido de tono) y efectos con **Spotify Pedalboard** (filtros ladder, saturación, chorus, reverb, compresor, limitador).

## Orbit Score · `orbit/`

Mi notación: **un carácter braille = una semicorchea**, y cada punto es una voz (kick, snare, hat, guitar, bell, stab, bass, anvil). Un compás son 16 celdas, con su acorde al lado. El mismo texto mueve el sonido y la animación.

```
orbit 0.1
tempo 124
groove verse = ⡍⠀⠌⡀⠏⠀⠌⠀⡍⠀⠌⡀⠏⠀⡌⠀
F  verse
Dm verse
```

- Especificación: [docs/orbit-score-0.1.md](docs/orbit-score-0.1.md) (mi borrador 0.1) · revisión con 4 huecos abiertos: [docs/orbit-score-review.md](docs/orbit-score-review.md)
- `orbit/orbit.py`: parser estricto + renderer + pruebas de conformidad (`--test`, incluye los casos 0.2-draft)
- Propuesta **0.2-draft** (no adoptada): métricas 3/4 y 6/8, cambios de tempo y swing vienés, solo detrás de la cabecera `orbit 0.2-draft`: [docs/orbit-score-0.2-draft.md](docs/orbit-score-0.2-draft.md)
- `orbit/alloy.orbit`: Alloy escrita en Orbit · `orbit/scorae.orbit`: los compases 18–25 de la película *scoræ*

## Campo de coherencia · `coherence.py`

Mide cuánta tensión armónica tiene cada compás de un `.orbit`, con el campo de coherencia de **Nathaniel A. Martin** (preprint en Zenodo, **no revisado por pares**, DOI [10.5281/zenodo.23626366](https://doi.org/10.5281/zenodo.23626366), CC BY 4.0). Implementación propia en numpy; el uso en 12-TET es nuestra extensión. Detalles y lo que muestra en cada pista: [docs/coherence.md](docs/coherence.md).

```bash
python3 coherence.py --test
python3 coherence.py tension tracks/sixteen-dots/sixteen-dots.orbit --png curva.png
```

## Cómo renderizar

Necesitas Python 3.10+ y **ffmpeg** (con LAME) en el sistema.

```bash
git clone https://github.com/LutheranInstitute/scorae && cd scorae
pip install -r requirements.txt          # numpy, scipy, pedalboard, soundfile

python3 orbit/orbit.py --test                              # pruebas de conformidad (0.1 + 0.2-draft)
python3 scorae/sampler.py --test                           # reproductor SFZ en numpy (samples reales para lo clásico)
python3 orbit/orbit.py orbit/alloy.orbit out/alloy-orbit.mp3
python3 renders/alloy_render.py                            # Alloy, primera versión → out/alloy.mp3
python3 renders/alloy_v2_render.py                         # Alloy (Sub Mix), la plantilla de referencia → out/alloy_v2.mp3
python3 cues/upstream_30.py                                # Upstream (Strauss, Op. 314), 30 s → out/upstream-30.mp3
python3 danube/mx.py strauss-beau-danube-bleu.mxl          # vuelve a leer las notas de Strauss (bajas tú el .mxl)
```

Todo sale en `out/` (no se sube al repo). Funciona desde una carpeta cualquiera, en cualquier sistema, sin rutas fijas ni CDN.

**Cues de cine.** Necesitan la carpeta de trabajo de la película (no está en este repo), que se pasa como argumento:

```bash
python3 cues/scorae_es.py   /ruta/a/la/pelicula     # espera vo/es/timing.json y vo/es/vo_track.wav
python3 cues/ae_store_es.py /ruta/a/la/pelicula     # espera además out/es/final.mp4 (le pone la música encima, sin tocarlo)
```

`timing.json` lleva `{"starts": [...], "durs": [...]}` en segundos, una entrada por línea de voz. El cue baja la música −4,5 dB bajo la voz, revisa que la voz quede ≥ 5 dB por encima en cada línea y mezcla a −16 LUFS.

**En vivo.** [`engine/`](engine/) es *Titanium Engine*: p5.js + Web Audio, un reloj de 12 notas y un bucle cerrado. Abre `engine/index.html` (p5.js va incluido, sin CDN) o en línea: https://lutheraninstitute.github.io/scorae/engine/ (portada de scoræ: https://lutheraninstitute.github.io/scorae/)

**Audio de muestra.** [`audio/upstream-30.mp3`](audio/upstream-30.mp3): Strauss arreglado por scoræ, CC BY 4.0.

## Temas

- **[Sixteen Dots](tracks/sixteen-dots/)** (2027-01-01, 70 s, 128 BPM, instrumental): tema original. Verso en C mayor, coro y drop en A menor; bucle Am–F–Dm–Em (−4 −3 +2 +5 = 0), notas comunes 2-2-0-1. El ritmo y la armonía son un `.orbit`. [MP3](tracks/sixteen-dots/sixteen-dots.mp3) · reel braille: https://lutheraninstitute.github.io/molt-photos/films/sixteen-dots/

- **[El Danubio azul · Orbit](tracks/danubio-azul/)** (2027-01-01, 73,7 s, clásica): Johann Strauss II, Op. 314 (1867, dominio público), arreglo de Yæl Méndez · #opensourceware, del delta al manantial en siete estaciones (compases 1–4 + 42–44, 45–52, 116–123, 149–156, 187–194, 381–396, 430–436 de la edición Spina 1867). Orquesta de cámara con samples reales (VSCO 2 CE, CC0) tocados por `scorae/sampler.py`; el acompañamiento es un `.orbit` 0.2-draft (6/8 → 3/4, swing vienés). [MP3](tracks/danubio-azul/danubio.mp3) · reel braille: https://lutheraninstitute.github.io/molt-photos/films/danubio-azul-orbit/

## Películas con música de scoræ

- **scoræ · partitura hecha de código** (ES, 60 s): la primera película hecha con scoræ, sobre scoræ. La partitura de los compases 18–25 es texto Orbit, el mismo que la página anima. https://lutheraninstitute.github.io/molt-photos/films/scorae-es/
- *æ.store · agency://intention*: cue de prueba (`cues/ae_store_es.py`). La película publicada conserva su música original en WebAudio.

## Las reglas

- **Solo material original.** Estudiamos la estructura de las canciones. Nunca copiamos melodía, letra ni audio de canciones con derechos de autor.
- **Dominio público sí.** Obras como el Danubio azul de Strauss se pueden arreglar, siempre con la edición acreditada.
- **Código abierto de punta a punta.** numpy, scipy, Pedalboard, ffmpeg. Sin GPU ni servicios de pago.
- **Evidence ≠ Authority.** Las pruebas informan, la persona decide. El agente propone, el humano aprueba el corte final.

## Créditos

- [Spotify Pedalboard](https://github.com/spotify/pedalboard) · GPLv3: por eso el código de scoræ es GPL-3.0
- [NumPy](https://numpy.org) y [SciPy](https://scipy.org) · BSD · [soundfile](https://github.com/bastibe/python-soundfile) · BSD
- [FFmpeg](https://ffmpeg.org) / LAME · el MP3
- [p5.js](https://p5js.org) · LGPL-2.1 · incluido sin cambios en `engine/vendor/`
- VS Chamber Orchestra 2: Community Edition, Versilian Studios (Sam Gossner, Simon Dalzell) · CC0 1.0 · samples de *El Danubio azul · Orbit*, **no incluidos**: se bajan del commit fijado con `tracks/danubio-azul/samples/fetch.sh`
- Johann Strauss II, *An der schönen blauen Donau*, Op. 314 (1867) · dominio público · notas de su versión para piano (Viena: C. A. Spina, 1867) en la [edición Noctave](https://noctavepiano.com/en/sheet-music/strauss-beau-danube-bleu/) (CC0 1.0)

**Licencias:** código GPL-3.0 ([LICENSE](LICENSE)). Audio y documentación CC BY 4.0. La especificación Orbit Score es mía. Las notas de Strauss son de dominio público. Detalles en [NOTICE](NOTICE).

---

## English

**scoræ is a score made of original code.** It's an open-source music production line: a Python instrument rack (numpy/scipy synthesis plus Spotify's Pedalboard effects, ffmpeg/LAME for the MP3), a plain-text notation called **Orbit Score** where one braille character is one 16th note, and a recipe learned by studying the *structure* of songs that work.

**The recipe:** relative-key pivot (verse major ↔ chorus relative minor, same 7 notes) · a closed 4-chord loop whose signed root steps sum to zero (Alloy: Gm–B♭–F–Dm = +3 −5 −3 +5 = 0) · a shared-tone voice-leading pattern (Titanium 0-2-1-2, Alloy 2-1-2-1) · an energy spring (kick in halfway through the verse, out in the chorus, released in the drop) · a 2ⁿ bar grid (for picture: BPM = 240 · bars ÷ seconds).

**Run it:** `pip install -r requirements.txt` (plus ffmpeg), then `python3 orbit/orbit.py --test` and `python3 orbit/orbit.py orbit/alloy.orbit out/alloy-orbit.mp3`. Every script works from a plain clone on any OS, with no fixed paths and no CDN. Film cues take the film's folder as an argument (`vo/<lang>/timing.json`, `vo/<lang>/vo_track.wav`, and for `ae_store_es.py` also `out/<lang>/final.mp4`).

**Rules:** original material only. We study structure and never copy the melody, lyrics or audio of copyrighted songs. Public-domain works like Strauss may be arranged, with the edition credited.

**Tracks:** [Sixteen Dots](tracks/sixteen-dots/), an original 70 s instrumental (C major verse / A minor chorus and drop, loop Am–F–Dm–Em = −4 −3 +2 +5 = 0, shared tones 2-2-0-1, 128 BPM); its groove and harmony are a `.orbit` file. · [El Danubio azul · Orbit](tracks/danubio-azul/), Strauss's *Blue Danube* (Op. 314, 1867, public domain) arranged by Yæl Méndez · #opensourceware for chamber orchestra on real CC0 samples (VSCO 2 CE, fetched from a pinned commit, never committed), 73.7 s; its accompaniment is an Orbit Score 0.2-draft file (a proposal, not adopted: 6/8 → 3/4, Viennese swing).

**Licences:** code GPL-3.0 (the rack imports Pedalboard, GPLv3). Audio and docs CC BY 4.0. The Orbit Score spec is Yael's. Strauss's notes are public domain. See [NOTICE](NOTICE).

**Evidence ≠ Authority:** supervision informs, the human decides.

---

«Yæl Méndez · #opensourceware · Lutheran Institute»
