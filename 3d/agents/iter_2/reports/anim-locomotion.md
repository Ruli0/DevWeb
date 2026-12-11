# anim-locomotion - iteration 2

## Change (studio/anim_locomotion.py)
- Signs and amplitudes of hips/spine/chest unchanged (hips y -6 deg sin p, spine/chest +7 deg sin p).
- Foot planting by MEASUREMENT: after the analytic IK pass, 3 correction passes evaluate the depsgraph vertices of
  Foot_*/Foot_Sole_* and correct the target ankle height so min z = 0 in stance and >= 0 in swing.
- Stance: thigh z = +/-1.0 deg (L +, R -) apart and foot yaw (rot y) +/-8 deg external (L -, R +; signs verified by measurement:
  the opposite signs shrank the gap to 0.088 m, these give 0.167 m min).
- Bounce amplitude 0.005 (1 cm peak to peak, was 2 cm). Loop: keys on f1..f49, f49 = f1.

## Measured (script: scratchpad loco_meas.py, 49 frames, evaluated vertices)
- min z of shoe+sole vertices over all frames: -0.0001 m (stance planted at 0.0 +/- 0.1 mm; was -11 mm toe-off, -6 mm heel).
- lateral gap between sole centres: min 0.167 m (f13/f37), max 0.204 m (was 0.088 after a wrong first try, 0.13 before).
- head world yaw: max 0.06 deg over f1..f48 (< 1 deg); f49 yaw = f1 (0.02).
- hips z 0.900..0.920, no hyperextended knee (IK clamps at 0.995 L).
- hips y -6 deg, spine y +7 deg, chest y +7 deg at p = pi/2 (checked in anim_secondary test prints).

## Seen
- three_quarter f1 (iter 83): both feet on the ground with a shadow under them, legs apart (no scissors), toes turned out slightly,
  knees bent. Shoes are still small, the sole shows coral tips (shapes_body).
- Frames 12/24/36 were NOT rendered: CPU render of the face camera (DOF) took > 10 min under shared load, I killed it.
  Poses at those frames are verified only numerically (z, gap above).

## Still wrong / not verified
- No visual check of f12/f24/f36 and no sheet; no foot-slide measurement in pixels (stance speed is constant over DUTY 0.58, so slide
  is only the hips x sway 12 mm).
- Frame 1 body looks stiff from the front/three-quarter; arm swing is anim_secondary.
## Demandes
- Stage: face render time is very long on CPU (DOF + attached camera); consider fewer samples for --stills.
