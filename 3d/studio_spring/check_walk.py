"""Verifie la marche (sans rendu par defaut) et imprime les metriques ; `--render DIR --frames a,b,c,d` rend des vignettes.

Usage : .venv/bin/python studio_spring/check_walk.py [--start -1.85,2.6] [--end 0,0] [--f0 1] [--f1 97]
        flock /tmp/render.lock .venv/bin/python studio_spring/check_walk.py --render out/spring/iter_7 --frames 11,35,59,95 --spp 6
Metriques : vitesse monde des semelles en appui (mm/frame, cible < 5), z min des bottes (mm, cible >= -5),
etirement d'aretes (ratio max/p99.9 vs repos) des maillages deformes, erreur de position finale.
"""
import argparse, os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import bpy
from studio_spring import import_spring, pose, anim_walk

CHECK = ['GEO_spring_boots.l', 'GEO_spring_boots.r', 'GEO_spring_pants', 'GEO-spring_pullover', 'GEO_spring_arms',
         'GEO-spring_jacket', 'GEO-spring_head', 'GEO_spring_scarf']


def _verts(o):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = o.evaluated_get(dg)
    me = eo.to_mesh()
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', a)
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get('vertices', e)
    a = a.reshape(-1, 3)
    M = np.array(eo.matrix_world)
    a = a @ M[:3, :3].T + M[:3, 3]
    eo.to_mesh_clear()
    return a, e.reshape(-1, 2)


def parse(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="-1.85,2.6")
    ap.add_argument("--end", default="0,0")
    ap.add_argument("--f0", type=int, default=2)
    ap.add_argument("--f1", type=int, default=98)
    ap.add_argument("--render", default=None)
    ap.add_argument("--frames", default="16,40,64,96")
    ap.add_argument("--spp", type=int, default=6)
    ap.add_argument("--res", default="640x360")
    return ap.parse_args(argv)


def metrics(ns, P):
    f0, f1 = P['frames'][0], P['frames'][-1]
    objs = {n: bpy.data.objects[n] for n in CHECK}
    sc = bpy.context.scene
    for o in ns.geo_objs:
        if o.name not in objs:
            o.hide_viewport = True
    # repos (apres frame f0 : Mila debout) pour semelle + aretes
    sc.frame_set(f0)
    rest = {n: _verts(o) for n, o in objs.items()}
    rng = np.random.default_rng(1)
    sel = {}
    for n, (v, e) in rest.items():
        sel[n] = e[rng.choice(len(e), min(6000, len(e)), replace=False)]
    L0 = {n: np.linalg.norm(rest[n][0][sel[n][:, 0]] - rest[n][0][sel[n][:, 1]], axis=1) + 1e-9 for n in rest}
    sole = {s: np.where(rest['GEO_spring_boots.' + s.lower()][0][:, 2] < 0.012)[0] for s in 'LR'}
    dims0 = {s: np.ptp(rest['GEO_spring_boots.' + s.lower()][0], axis=0) for s in 'LR'}
    prev = {}
    pl, off = P['plan'], {'L': (0.085, 0.052), 'R': (-0.085, 0.032)}
    def planted(s, f):
        f = f - (f - f0) % 2          # etat tenu (interpolation constante) = derniere cle
        return anim_walk._foot_state(pl, s, float(f), off)[5]
    maxv = {'L': 0.0, 'R': 0.0}
    zmin, stretch, dimdev = 1e9, {}, 0.0
    nst = 0
    bad = []
    for fr in range(f0, f1 + 1):
        sc.frame_set(fr)
        cur = {}
        for n, o in objs.items():
            v, _ = _verts(o)
            ratio = np.linalg.norm(v[sel[n][:, 0]] - v[sel[n][:, 1]], axis=1) / L0[n]
            st = stretch.setdefault(n, [0.0, 0.0])
            st[0] = max(st[0], float(ratio.max()))
            st[1] = max(st[1], float(np.percentile(ratio, 0.1 if False else 99.9)))
            if n.startswith('GEO_spring_boots'):
                zmin = min(zmin, float(v[:, 2].min()))
                s = n[-1].upper()
                dimdev = max(dimdev, float(np.abs(np.ptp(v, axis=0) - dims0[s]).max()) if False else 0.0)
                cur[s] = (v[sole[s]].mean(axis=0), float(v[:, 2].min()))
        for s in 'LR':
            if s in prev and planted(s, fr) and planted(s, fr - 1) and (fr - 1) >= f0:
                dv = np.linalg.norm(cur[s][0] - prev[s][0]) * 1000.0
                maxv[s] = max(maxv[s], dv)
                if dv > 5: bad.append((fr, s, round(dv, 1), round(cur[s][0][2] * 1000, 1), round(cur[s][1] * 1000, 1)))
                nst += 1
        prev = cur
    rep = {"stance_over_5mm": bad[:12], "stance_samples": nst, "max_stance_speed_mm_per_frame": {k: round(v, 2) for k, v in maxv.items()},
           "min_boot_z_mm": round(zmin * 1000, 2),
           "edge_stretch_max_and_p99.9": {k: [round(a, 2), round(b, 2)] for k, (a, b) in stretch.items()}}
    return rep


def main():
    a = parse(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    st = tuple(float(x) for x in a.start.split(","))
    en = tuple(float(x) for x in a.end.split(","))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    t0 = time.time()
    ns = import_spring.append_spring(sc)
    if a.render:
        return render(a, ns, st, en)
    P = anim_walk.build_walk(ns, st, en, a.f0, a.f1)
    pl = {k: v for k, v in P.items() if k not in ('plan', 'frames', 't_land')}
    print("[WALK] plan", json.dumps(pl), "build_s", round(time.time() - t0, 1), flush=True)
    rep = metrics(ns, P)
    sc.frame_set(P['frames'][-1])
    mb = pose.bone_world(ns.rig, 'master')
    rep["master_end_xy"] = [round(mb.translation.x, 3), round(mb.translation.y, 3)]
    rep["rig_object_loc"] = list(ns.rig.location)
    print("[WALK] metrics", json.dumps(rep, indent=1), flush=True)
    ok = max(rep["max_stance_speed_mm_per_frame"].values()) < 5.0 and rep["min_boot_z_mm"] >= -5.0
    print("[WALK] OK" if ok else "[WALK] FAIL", round(time.time() - t0, 1), "s")


def render(a, ns, st, en):
    from studio_spring import cafe_materials, cafe_layout, cafe_assets, cafe_lighting, face_speak
    from studio_spring.build_spring import world_bounds
    sc = bpy.context.scene
    cafe_materials.replace_spring_fabrics(ns)
    pose.apply(ns.rig, "idle_stand")
    face_speak.rest(ns.rig)
    cafe = cafe_layout.build_cafe(sc, cafe_assets)
    cafe_materials.apply_cafe_materials(cafe)
    P = anim_walk.build_walk(ns, st, en, a.f0, a.f1)
    sc.frame_set(a.f0)
    bpy.context.view_layer.update()
    cams = cafe_lighting.setup(sc, cafe, world_bounds(ns))
    w, h = (int(v) for v in a.res.split("x"))
    cafe_lighting.configure_cycles(sc, spp=a.spp, res=(w, h))
    sc.camera = cams['wide']
    import_spring.set_particle_lod(ns, cafe_lighting.set_hair_lod_for('wide'))
    os.makedirs(a.render, exist_ok=True)
    for fr in (int(x) for x in a.frames.split(",")):
        sc.frame_set(fr)
        sc.render.filepath = os.path.abspath(os.path.join(a.render, "walk_f%03d.png" % fr))
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print("[WALK] rendu", fr, round(time.time() - t, 1), "s", flush=True)


main()
