# Street furniture regeneration QA — 2026-12-15

Run 49556978929, artifact 16886033014, extraction commit fe4fc0c3adfd57013f13db042e786e3c7a536bb9. Compared actual PNGs with artifact 16880913083. Visually inspected six regenerated sprites on gray background.

| Sprite | Removed opaque pixels | RGB unchanged | Added alpha pixels |
|---|---:|---|---:|
| bench_wood | 34 | yes | 0 |
| bench_green | 50 | yes | 0 |
| bench_stone | 26 | yes | 0 |
| bus_shelter | 1 | yes | 0 |

Targeted detached fragments appear removed; main silhouettes remain visible. Bicycle pair still visibly clipped at right edge; rack has small foot-edge fragments. Do not approve these as complete. Registry: 742 entries, 742 unique IDs, 13 atlas reports, zero missing asset paths. Counts do not establish completeness or source fidelity. No final approval; no original atlas or game rendering changes. Next: inspect original bicycle/rack boundary before adjusting crops.
