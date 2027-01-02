# Campo de coherencia · Coherence field · `coherence.py`

> **Fuente / Source:** Nathaniel A. Martin, «The Coherence Field: Harmony as the Geometry of Arithmetic», preprint v1 en Zenodo, 24 oct 2026, DOI [10.5281/zenodo.23626366](https://doi.org/10.5281/zenodo.23626366), CC BY 4.0.
>
> **Es un preprint, no está revisado por pares. / It is a preprint, not peer-reviewed.**
>
> `coherence.py` es nuestra propia implementación, escrita a partir de las definiciones del artículo; no contiene código de los scripts del autor. La aplicación a acordes temperados (12-TET) y a curvas de tensión es **nuestra extensión**: el propio artículo deja las razones temperadas y los acordes para una nota posterior (§9).
> `coherence.py` is our own implementation written from the paper's definitions; it contains none of the author's scripts. Applying it to tempered (12-TET) chords and tension curves is **our extension**: the paper itself leaves tempered ratios and chords to a later note (§9).

---

## Español

### Qué calcula

- **Dos tonos (§3, §7).** Para una razón ρ = f₂/f₁, el campo suma 1/(|qρ − p| + ε) sobre todos los pares coprimos p/q con q ≤ K y p ≤ 2K, multiplicado por √ρ (el único peso que hace cada término simétrico al intercambiar los tonos). Con ε = pδ el pico de p/q mide 1/(√(pq)·δ): la altura de Tenney.
- **n tonos (§8).** Suma de 1/(|k·(1, ρ₁, …)| + ‖k′‖δ) sobre vectores enteros primitivos k; cada resonancia es un hiperplano. Para acordes de tres notas usamos exactamente la ventana y el ancho de la Figura 6 del artículo (|k₀| ≤ 20, |k₁|, |k₂| ≤ 5, δ = 0,004).
- **Acordes 12-TET** (clases de altura o notas MIDI de una disposición): `field_n` (el campo de n tonos), `triads` (media del campo de tres tonos sobre cada subconjunto de 3 notas) y `pairwise`.
- **Curva de tensión por compás** de un `.orbit`, con el acorde de cada compás leído por `orbit/orbit.py`. `chord` = la tríada del compás; `motion` = la unión con el compás anterior (las notas comunes la mantienen alta); `tension` = 0 para una tríada mayor sostenida, 1 para el cluster cromático C–C♯–D.

```bash
python3 coherence.py --test                                    # 26 pruebas
python3 coherence.py tension tracks/sixteen-dots/sixteen-dots.orbit --png curva.png --svg curva.svg
python3 coherence.py chord C E G        # o notas MIDI: 48 52 55 60
```

### Lo que reproduce del artículo

Con los doce intervalos justos de la octava y dos conjuntos publicados de valoraciones de oyentes (Bowling, Purves y Gill 2018; Schwartz, Howe y Purves 2003, vía el paquete inconData de Harrison y Pearce 2020, CC0), las tres leyes de fuerza del campo (1/q, 1/max(p,q), 1/√(pq)) dan correlaciones de rango de **0,927 a 0,979**: el 0,93–0,98 del artículo. Además comprobamos numéricamente que la altura del pico × δ converge a cada ley (error < 0,06 %), el Teorema 1, las celdas entre mediantes del Teorema 2, la identidad espejo con √ρ y las diez rectas del campo de tres tonos que se cruzan en 4:5:6.

**Lo que no es del artículo:** en 12-TET las terceras quedan a ~14 cents de 5/4 y 6/5, así que hay que ensanchar los picos. Para díadas elegimos K = 6 y δ = 10 cents tras un barrido pequeño contra esas mismas doce valoraciones (ρs 0,80 y 0,88), así que es una calibración, no una prueba independiente. En 12-TET el campo ordena las tríadas sus4 > mayor > disminuida > menor > aumentada > cluster: la disminuida sube porque suena cerca de 5:6:7.

### Qué muestra la curva en cada pista

Las curvas solo ven los símbolos de acorde (tríadas); no ven melodía, disposición ni ritmo. La diferencia mayor/menor domina: el campo oye la tríada mayor como 4:5:6 y la menor como 10:12:15.

- **Sixteen Dots** (`docs/coherence/sixteen-dots-tension.png`). Tensión media: intro 0,33 · verso 0,38 · pre 0,40 · **coro 0,45** · drop 0,45. El pivote a la relativa menor (C–Em–Am–F → Am–F–Dm–Em, las mismas 7 notas) sube la tensión armónica sin añadir ninguna nota: tres de cuatro acordes son menores y el paso Dm→Em no comparte ninguna nota. El coro es armónicamente más tenso justo cuando el resorte de energía quita el bombo: armonía y ritmo se reparten la tensión. El pre sube por dos pasos sin notas comunes (F→G→Am).
- **Alloy** (`orbit/alloy.orbit`). El bucle Gm–B♭–F–Dm alterna 0,53 / 0,25 / 0,21 / 0,53 y su patrón de notas comunes 2-1-2-1 se ve en `motion`. Verso, build y drop quedan en 0,376–0,377 de media: la armonía es plana y la liberación del drop viene de la energía, no de la armonía. El punto más tenso del verso es F→Em (0,54), un paso sin notas comunes con un Em fuera de F mayor.
- **El Danubio azul** (`tracks/danubio-azul/danubio.orbit`). Casi todo mayor: los acordes sostenidos valen 0. La tensión sube en cada cambio de tonalidad al entrar un vals (A→B♭ en Puertas de Hierro, 0,29, sin notas comunes; D→F en Bratislava; F→D en Viena). **Viena** es la sección más tensa (0,23 de media) por sus compases en Em (ii), y Manantial se asienta (0,03).

### Licencias

Código: GPL-3.0 (la licencia del repo). Este documento y las curvas en `docs/coherence/`: CC BY 4.0, con atribución a **Nathaniel A. Martin** por el campo de coherencia (DOI 10.5281/zenodo.23626366) y a «Yæl Méndez · scoræ · #opensourceware · Lutheran Institute» por la implementación y las curvas. Datos de oyentes: inconData (Harrison y Pearce 2020), CC0.

---

## English

### What it computes

- **Two tones (§3, §7).** For a ratio ρ = f₂/f₁ the field sums 1/(|qρ − p| + ε) over every coprime p/q with q ≤ K and p ≤ 2K, weighted by √ρ (the one weight that makes each term symmetric under swapping the tones). With ε = pδ the peak at p/q is 1/(√(pq)·δ), Tenney's height.
- **n tones (§8).** The sum of 1/(|k·(1, ρ₁, …)| + ‖k′‖δ) over primitive integer vectors k; each resonance is a hyperplane. For three-note chords we use exactly the window and width of the paper's Figure 6 (|k₀| ≤ 20, |k₁|, |k₂| ≤ 5, δ = 0.004).
- **12-TET chords** (pitch classes, or the MIDI notes of a voicing): `field_n` (the n-tone field), `triads` (the mean three-tone field over every 3-note subset) and `pairwise`.
- **A per-bar tension curve** for an `.orbit` file, with each bar's chord read through `orbit/orbit.py`. `chord` = the bar's triad; `motion` = its union with the previous bar (shared tones keep it high); `tension` = 0 for a held major triad, 1 for the chromatic cluster C–C♯–D.

### What it reproduces from the paper

On the twelve just intervals in an octave and two published listener sets (Bowling, Purves & Gill 2018; Schwartz, Howe & Purves 2003, via Harrison & Pearce's 2020 inconData package, CC0), the field's three strength laws (1/q, 1/max(p,q), 1/√(pq)) give rank correlations of **0.927 to 0.979**, the paper's 0.93–0.98. The tests also check numerically that peak height × δ converges to each law (error < 0.06%), Theorem 1, Theorem 2's mediant cells, the √ρ mirror identity, and the ten lines of the three-tone field that cross at 4:5:6.

**What is not from the paper:** in 12-TET the thirds sit about 14 cents from 5/4 and 6/5, so the spikes must be wider. For dyads we picked K = 6 and δ = 10 cents after a small scan against those same twelve ratings (ρs 0.80 and 0.88), so that is a calibration, not independent evidence. In 12-TET the field ranks triads sus4 > major > diminished > minor > augmented > cluster; the diminished triad ranks high because it sits near 5:6:7.

### What the curve shows for each loop

The curves see only chord symbols (triads), not melody, voicing or rhythm. The major/minor gap dominates: the field hears a major triad as 4:5:6 and a minor one as 10:12:15.

- **Sixteen Dots.** Mean tension: intro 0.33 · verse 0.38 · pre 0.40 · **chorus 0.45** · drop 0.45. The relative-key pivot (C–Em–Am–F → Am–F–Dm–Em, the same 7 notes) raises harmonic tension without a single new note: three of four chords are minor, and the Dm→Em step shares no tone. The chorus is harmonically tenser exactly where the energy spring pulls the kick out, so harmony and rhythm trade the tension between them. The pre rises through two steps with no shared tones (F→G→Am).
- **Alloy.** The Gm–B♭–F–Dm loop alternates 0.53 / 0.25 / 0.21 / 0.53, and its 2-1-2-1 shared-tone pattern shows in `motion`. Verse, build and drop all average 0.376–0.377: the harmony is flat, and the drop's release comes from energy, not harmony. The verse's tensest point is F→Em (0.54), a step with no shared tones to an Em outside F major.
- **The Blue Danube.** Almost all major, so held chords score 0. Tension rises at each waltz's key change (A→B♭ entering Iron Gates, 0.29, no shared tones; D→F at Bratislava; F→D at Vienna). **Vienna** is the tensest section (mean 0.23) because of its Em (ii) bars, and Manantial settles (0.03).

### Licences

Code: GPL-3.0 (the repo's licence). This document and the curves in `docs/coherence/`: CC BY 4.0, crediting **Nathaniel A. Martin** for the coherence field (DOI 10.5281/zenodo.23626366) and «Yæl Méndez · scoræ · #opensourceware · Lutheran Institute» for the implementation and curves. Listener data: inconData (Harrison & Pearce 2020), CC0.

*Evidence ≠ Authority: la curva informa, quien compone decide. / The curve informs; the composer decides.*
