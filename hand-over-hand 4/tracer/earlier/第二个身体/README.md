# 第二个身体 — Starry Night vs two late Monet canvases at MoMA (2026-12-02)

Read-only inputs from `../星夜/work/starry_r8.png` and `../动作/motion.py`.

## Source images (each in its own folder, nothing else in it)
| file | source | licence | pixels | real size | px per cm |
|---|---|---|---|---|---|
| `src_monet_agapanthus/Claude_Monet_-_Agapanthus.jpg` | https://commons.wikimedia.org/wiki/File:Claude_Monet_-_Agapanthus.jpg (credit on the file page: "Moma Digitial Image Collection") | Public domain | 4500 x 5019, 3.2 MB JPEG | 198.2 x 178.4 cm (MoMA 527.1992) | 25.2 |
| `src_monet_triptych/Claude_Monet_-_Reflections_of_Clouds_on_the_Water-Lily_Pond.jpg` | https://commons.wikimedia.org/wiki/File:Claude_Monet_-_Reflections_of_Clouds_on_the_Water-Lily_Pond.jpg (credit: "Digital image, The Museum of Modern Art, New York") | Public domain | 4500 x 2122, 1.8 MB JPEG | ONE panel, 200 x 424.8 cm, of the triptych 666.1959.a-c (which panel: not stated) | 10.6 |
| Starry Night | `../星夜/work/starry_r8.png` (the 44,567 x 35,291 Wikimedia / Google Arts & Culture scan reduced 8x) | Public domain | 5571 x 4412 | 73.7 x 92.1 cm | 60.5, resampled to 25.2 and 10.6 |

What is resolvable: at 25.2 px/cm one pixel is 0.40 mm, marks narrower than about 1.5 mm are lost; at 10.6 px/cm one pixel is 0.94 mm, marks narrower than about 3-4 mm are lost. The Monet files are strongly compressed JPEGs.

## Scripts (run with `python3 -I <script> ...` from this folder)
- `pipe.py name image width_cm height_cm px_per_cm cap_cm2 [cap2 ..]` — port of the 12/1 chain (`seg.py 1` -> `seg3.py 3.5 2.1 0.55 1.6 0.4` -> `geo.py` -> `analyze.py` -> `body.py`) with every pixel constant scaled by px_per_cm/60.49. Check: at 60.49 px/cm it gives 7,803 marks, median 1.90 cm, 137.0 m (12/1 run: 7,736, 1.9 cm, 136.0 m).
- `flow.py name image width_cm height_cm px_per_cm [margin_cm]` — outline-free measure: mark width w* (across the paint direction, where colour change reaches half its plateau) and run length (along the direction field until the colour has changed as much as one w* sideways). 40,000 random seeds.
- `synth.py` — two test canvases with known marks (A: 3 cm x 4.5 mm, 9,000 marks; B: 20 cm x 10 mm, 900 marks; random directions; each canvas covered 3-5 times over).
- `extra.py` — long marks per m2, hand travel under a nearest-next order rule, brush time via `motion.stroke_duration`, body positions (greedy cover).
- `sheet.py` — the sheet; also writes `results.json`.
- `work/` — logs, label maps, per-run stats (`*_stats.json`, `*_flow.json`, `extra.json`).

## Key numbers
See `results.json` and the Chinese note `00 — 两幅画两个身体：梵高和莫奈 (2026-12-02).md`.
