# materials-stage (iter 2)
Changes (stage.py only; materials_outfit.py unchanged, fallback cloth kept, no `lip`):
- FloorGlow removed; floor = shadow catcher + continuous world gradient. Seen: no slab, no edges, soft contact shadows under shoes.
- face camera: 85 mm, attached to bone head (Copy Location x,z + offset), Face_focus on head too (all axes), DOF f/4.5, distance 0.85 m (~1010 px/m), z centre 1.675.
  Seen on frames 1, 12, 25, 37 (iterations before the last tweak) and 25 after: head fully in frame at every frame, no drift. Measured f25: hair top y~38, chin y~335, eyes y~172, mouth fully visible.
- full / three_quarter: camera pulled 10 % closer. Seen full f12: head top y~20, feet y~340 => ~320 px (>=300). three_quarter similar.
- Lights untouched (Key warm, Rim cool).
Remaining wrong: chin margin only ~25 px on f1/f37 before pull-back (re-checked only f25); no FloorSpot halo, so shoes/floor contrast relies on the dark shadow-catcher only (floor is invisible, background gradient); the ground profile test was judged by eye, not by pixel columns; face content (long face, flat lips) belongs to other agents.
Demandes: none.
