# IN THIS TOWN: Environment Reference

Built by `pipeline/itt_world.py` (`Town` class). Rebuilding the town from code guarantees
every episode uses the same street layout, house colours and numbering.
Rendered references: `town_map.png` (top-down plan), `env_*.png` (location stills).

## Coordinate layout (Blender units ≈ studs)
- **Larkspur Lane** runs along the **X axis**. Road y∈[−8, 8] (yellow dashed centre line),
  curbs at |y|=8.3, sidewalks |y|∈[8.6, 12.2], lawns to |y|=26, house fronts at |y|=26.
- **North row** (faces the road, −Y): No.5 x=−64 · No.6 x=−43 · No.7 x=−21 ·
  **No.7½ x=−2** · No.8 x=17 · No.9 x=38 · No.10 x=59.
- **South row** (faces +Y): No.4 x=−58 · No.2 x=−24 · No.12 x=14 · No.14 x=46.
- **Street lamps** (north curb, y=8.9): x = −92, −70, −48, −30, 6.5, 28, 50, 72.
- **Mailboxes** at the lawn edge (|y|=13.4), x = house + 3.6 (7½: x=0.6).
- **Clock tower** at (104, 80): Town Hall wings either side; clock faces on the west and south sides, centre z=60.
- **Welcome sign** at (−88, −15.5), facing the road.
- **Mail truck** at (84, −4.5), nose toward +X.
- Backdrop: ring of low-poly trees (r 170–230) and green hills (r 330).

## House palette (locked)
| No. | Wall | Roof | Door |
|---|---|---|---|
| 5 | coral `#f28e7f` | `#6e3b3b` | `#3b6e8f` |
| 6 | mint `#9ed9c4` | `#3d5a6e` | `#c4473a` |
| 7 | butter `#f7d774` | `#7a4b32` | `#2f5d8a` |
| **7½** | **faded blue-grey `#506a7a`** | **black `#2b2f3a`, steep** | **plum-black `#3a2e3f`** |
| 8 | lavender `#c7b2e6` | `#45406b` | `#f2c14e` |
| 9 | pink `#ffb3c7` | `#7a3550` | `#3c8a5f` |
| 10 | sky `#a8d4f0` | `#2f4a6b` | `#d9583b` |

**No. 7½ design language:** 8.6 wide (others 15–16), 17.5 tall (others 11–12), steep 9.5 roof,
round attic window, no chimney, no bushes, dead olive lawn `#8f9a5a`, darker foundation,
serif brass-on-black plaque, cage porch lamp. Its glass and porch lamp emit **pale cyan
`#9ff5ff` / `#bff8ff`**, the series' "edited reality" colour.

## Lighting states
| State | Setup |
|---|---|
| **Day (morning)** | Multiple-scattering sky, sun elevation 24°, warm key sun 4.2 W/m², Standard view, exposure −1.05. |
| **Night (3:03 AM)** | Deep blue world `(0.03,0.045,0.10)`, cool moon sun 0.9, moon disk, street-lamp spots 5200 W (warm), lit clock faces, all house windows dark. |
| **Anomaly** | 7½ glass emission cyan 2.2 at night; porch lamp 900 W cyan point light. |

## Grade (edit)
- Day: +6% contrast, +12% saturation, slight warm highlights / cool shadows.
- "Tense" (S17–S25, after the porch light comes on): −14% saturation, colder mids.
- Night: −15% saturation, blue shadows. All shots: light vignette + fine temporal grain.
