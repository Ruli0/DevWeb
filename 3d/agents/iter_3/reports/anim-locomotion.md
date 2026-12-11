# anim-locomotion - iteration 3

## Changes (studio/anim_locomotion.py only)
- Lateral foot-drift correction: 3 measured passes (sole x per frame) adjust thigh z so the planted foot no longer wanders in x
  (sole centre x range was 3.6 cm over the cycle; stance dx was up to 3.9 mm/frame).
- Toe-off: ankle is moved back so the toe pivot stays fixed on the ground (was sliding up to 9.4 mm/frame); swing start blended so no jump.
- Contract coefficients untouched (hips -6, spine +7, chest +7 deg), STRIDE/DUTY unchanged.

## 3 measures (evaluated vertices, script scratchpad m3/m5.py, 48 frames, treadmill speed V0 = 0.0132 m/frame subtracted)
| measure | limit | result |
|---|---|---|
| slide of planted-foot vertex (flat sole, z<1 mm) | <= 0.004 m/frame | L 0.0013, R 0.0037 (before: 0.0047 / 0.0107) OK |
| ground penetration (min z shoe+sole, all frames) | <= 0.005 m | -0.0001 mm OK |
| loop jump f48->f1 (all leg/torso bones) | <= 1 deg | 0.0 deg OK (but see below) |
Note: raw world speed of a planted foot is 0.013 m/frame by design (in-place walk = treadmill); the 0.004 limit only makes sense relative to it.

## Seen (iter_70, three_quarter, frames 1 / 12 / 30; one --stills command per pose, ~30 s each, copies in out/studio/iter_70/f1,f12,f30)
- No crossed leg, no inverted knee; legs apart, both soles on the floor with contact shadow in f1 and f30; f12 rear foot toe-down, front foot flat.
- Shoes still small/short (shapes_body not mine); TOE_L = 0.16 assumed, the toe-off slide (R 0.0037) is near the limit.

## Still wrong
- Cycle is 47 frames (ctx.frames = 1..48, n = 47): f48 == f1 exactly, so a clip played 1..48 holds one duplicated frame (visible mini-hitch). Fix belongs to pipeline/ctx (frames=(1,49) or render 1..47) - request to architect. anim_secondary has the same period, so changing it only on my side would desync arms/legs.
- Heel-strike phase slide not separately tuned; torso still stiff from the front (arms = anim_secondary).
