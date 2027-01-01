# Samples · VS Chamber Orchestra 2: Community Edition

**VS Chamber Orchestra 2: Community Edition**, Versilian Studios (Sam Gossner, Simon Dalzell), **CC0 1.0**.

- Source: https://github.com/sgossner/VSCO-2-CE, branch `SFZ`, pinned commit `6dd651d55dde97fd4028699be9d4481f26917891`.
- This track uses 10 SFZ maps (ViolinEnsSusVib, ViolinEnsTrem, ViolinEnsPizz, CelloEnsSusVib, CelloEnsPizz, ContrabassPizz, Harp, Glockenspiel, FHornSus, Timpani; byte-identical to upstream) and 296 WAVs (~338 MB). The crash cymbal (`Percussion/cymbal-crash1_{mf,ff}_rr{1,2}.wav`) is mapped in code, without an SFZ.
- Full list with byte sizes: [`files.txt`](files.txt). Fetch them with [`fetch.sh`](fetch.sh), file by file from raw.githubusercontent.com at that commit (not the full 3 GB repo).
- **No sample is committed to this repo.** `.gitignore` excludes `*.wav` and the fetched folders; record the commit and `files.txt`, and re-fetch.
- CC0 needs no attribution; we credit Versilian Studios anyway.
