#!/usr/bin/env python3
"""Rendu offline d'un personnage animé (glTF/FBX) avec Blender Cycles (module bpy).

Exemples :
    python pipeline/render.py --character assets/characters/Fox.glb --preset draft --still mid
    python pipeline/render.py --character hero.glb --anim assets/animations/run.glb --preset final
"""
import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent

# Qualité : (résolution, échantillons, seuil adaptatif, moteur, motion blur)
PRESETS = {
    "draft":  dict(res=(960, 540),   samples=32,   noise=0.05,  engine="CYCLES", blur=False, fps=24),
    "review": dict(res=(1280, 720),  samples=64,   noise=0.03,  engine="CYCLES", blur=False, fps=24),
    "final":  dict(res=(3840, 2160), samples=512,  noise=0.005, engine="CYCLES", blur=True,  fps=24),
}


# --------------------------------------------------------------------------- scène
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def import_file(path: Path):
    """Importe un fichier et renvoie les objets créés."""
    before = set(bpy.data.objects)
    ext = path.suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path), automatic_bone_orientation=True)
    elif ext == ".blend":
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            if o is not None:
                bpy.context.scene.collection.objects.link(o)
    else:
        sys.exit(f"Format non supporté : {ext}")
    new = [o for o in bpy.data.objects if o not in before]
    # Les importeurs créent des meshes "bone shape" (Icosphere...) : ce ne sont pas des éléments de rendu
    pbs = [pb for o in new if o.type == "ARMATURE" for pb in o.pose.bones]
    shapes = {pb.custom_shape.name for pb in pbs if pb.custom_shape}
    for pb in pbs:
        pb.custom_shape = None
    keep = [o for o in new if o.name not in shapes]
    for name in shapes:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    return keep


def fcurves_of(action):
    """F-curves d'une action (Blender 5 : actions à slots -> layers/strips/channelbags)."""
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    return [fc for layer in action.layers for strip in layer.strips
            for cb in strip.channelbags for fc in cb.fcurves]


def find_armature(objs):
    return next((o for o in objs if o.type == "ARMATURE"), None)


def apply_external_animation(character_objs, anim_path: Path):
    """Applique l'action d'un autre fichier au squelette du personnage.

    Fonctionne si les deux squelettes ont les MÊMES noms d'os (ex. tout vient de Mixamo
    avec le même rig). Sinon : retargeter dans Blender avant (voir WORKFLOW.md).
    """
    arm = find_armature(character_objs)
    if arm is None:
        sys.exit("Aucun squelette dans le personnage : impossible d'appliquer --anim")
    new_objs = import_file(anim_path)
    src_arm = find_armature(new_objs)
    if src_arm is None or src_arm.animation_data is None or src_arm.animation_data.action is None:
        sys.exit(f"Pas d'animation trouvée dans {anim_path}")
    action = src_arm.animation_data.action
    char_bones = {b.name for b in arm.data.bones}
    anim_bones = {fc.data_path.split('"')[1] for fc in fcurves_of(action)
                  if fc.data_path.startswith("pose.bones[")}
    missing = anim_bones - char_bones
    if missing:
        print(f"[WARN] {len(missing)}/{len(anim_bones)} os de l'animation absents du personnage "
              f"(ex. {sorted(missing)[:4]}). Retarget nécessaire pour un résultat correct.")
    arm.animation_data_create()
    arm.animation_data.action = action
    for o in new_objs:           # on jette le squelette/mesh importé avec l'animation
        bpy.data.objects.remove(o, do_unlink=True)
    return arm


def frame_range(scene, arm):
    if arm and arm.animation_data and arm.animation_data.action:
        a, b = arm.animation_data.action.frame_range
        scene.frame_start, scene.frame_end = int(a), int(math.ceil(b))
    else:  # glTF avec plusieurs actions : on prend la plus longue
        actions = list(bpy.data.actions)
        if actions:
            a = min(x.frame_range[0] for x in actions)
            b = max(x.frame_range[1] for x in actions)
            scene.frame_start, scene.frame_end = int(a), int(math.ceil(b))


def scene_bounds(scene, meshes, samples=6):
    """Boîte englobante (monde) du personnage sur toute l'animation."""
    mn = Vector((1e9,) * 3)
    mx = Vector((-1e9,) * 3)
    n = max(1, samples - 1)
    for i in range(samples):
        f = scene.frame_start + round((scene.frame_end - scene.frame_start) * i / n)
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in meshes:
            ob = o.evaluated_get(dg)
            me = ob.to_mesh()                      # vertices réellement déformés par le squelette
            for v in me.vertices:
                w = ob.matrix_world @ v.co
                mn = Vector(map(min, mn, w))
                mx = Vector(map(max, mx, w))
            ob.to_mesh_clear()
    scene.frame_set(scene.frame_start)
    return mn, mx


def build_stage(scene, mn, mx):
    """Sol 'shadow catcher' : ne montre que les ombres/réflexions sur le fond dégradé (pas d'horizon)."""
    size = max((mx - mn).length, 1.0)
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    bpy.ops.mesh.primitive_plane_add(size=size * 60, location=(cx, cy, mn.z))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.is_shadow_catcher = True
    return floor


def add_lighting(scene, mn, mx, hdri: Path | None):
    center = (mn + mx) / 2
    h = max(mx.z - mn.z, 0.5)
    d = h * 2.2

    # Monde : HDRI si fourni, sinon dégradé studio doux
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if hdri and hdri.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri))
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.0
    else:
        # Fond vu par la caméra : dégradé vertical continu (écran) ; éclairage ambiant : gris uniforme
        coord = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.035, 0.037, 0.045, 1)   # bas
        ramp.color_ramp.elements[1].color = (0.16, 0.17, 0.20, 1)      # haut
        lp = nt.nodes.new("ShaderNodeLightPath")
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.inputs["Color1"].default_value = (0.5, 0.52, 0.56, 1)      # lumière ambiante
        nt.links.new(coord.outputs["Window"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], mix.inputs["Color2"])
        nt.links.new(mix.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.0

    def area(name, loc, energy, size, color=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=center + Vector(loc) * d)
        L = bpy.context.active_object
        L.name = name
        L.data.energy = energy * d * d
        L.data.size = size * d
        L.data.color = color
        c = L.constraints.new("TRACK_TO")
        tgt = bpy.data.objects.new(name + "_target", None)
        scene.collection.objects.link(tgt)
        tgt.location = center
        c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"

    # Éclairage 3 points : key chaude, fill froide, rim pour détacher du fond
    area("Key",  (-0.9, -1.0, 0.8), 45, 0.9, (1.0, 0.95, 0.88))
    area("Fill", (1.2, -0.8, 0.3),  12, 1.4, (0.85, 0.92, 1.0))
    area("Rim",  (0.2, 1.1, 0.9),  70, 0.5, (1, 1, 1))


def add_camera(scene, mn, mx, lens=50.0, azimuth=0.0, elevation=8.0):
    center = (mn + mx) / 2
    dims = mx - mn
    aspect = scene.render.resolution_x / scene.render.resolution_y
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_data.sensor_width = 36
    cam_data.dof.use_dof = True
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    fov_v = 2 * math.atan(36 / aspect / 2 / lens)
    fov_h = 2 * math.atan(36 / 2 / lens)
    pad = 1.18                                   # marge autour du sujet
    dist_v = (dims.z * pad / 2) / math.tan(fov_v / 2)
    dist_h = (max(dims.x, dims.y) * pad / 2) / math.tan(fov_h / 2)
    dist = max(dist_v, dist_h) + max(dims.x, dims.y) / 2
    az, el = math.radians(azimuth), math.radians(elevation)
    cam.location = center + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist

    tgt = bpy.data.objects.new("Cam_target", None)
    scene.collection.objects.link(tgt)
    tgt.location = center
    con = cam.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"

    cam_data.dof.focus_object = tgt
    cam_data.dof.aperture_fstop = 8.0   # profondeur de champ discrète, personnage net
    return cam


# --------------------------------------------------------------------------- rendu
def enable_gpu(scene):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type != "CPU"]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type != "CPU" or False
                scene.cycles.device = "GPU"
                print(f"[INFO] GPU {backend}: {[d.name for d in gpus]}")
                return True
        except Exception:
            continue
    scene.cycles.device = "CPU"
    print("[INFO] Pas de GPU : rendu CPU (plus lent)")
    return False


def configure_render(scene, preset, res_override, fps):
    scene.render.engine = preset["engine"]
    w, h = res_override or preset["res"]
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.render.fps = fps or preset["fps"]

    c = scene.cycles
    enable_gpu(scene)
    c.samples = preset["samples"]
    c.use_adaptive_sampling = True
    c.adaptive_threshold = preset["noise"]
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_use_gpu = False
    c.max_bounces = 8
    c.caustics_reflective = c.caustics_refractive = False   # moins de fireflies
    c.sample_clamp_indirect = 10.0
    c.seed = 1
    c.use_animated_seed = False        # bruit stable d'une image à l'autre = pas de scintillement

    scene.render.use_motion_blur = preset["blur"]
    scene.render.motion_blur_shutter = 0.5
    scene.render.filter_size = 1.5     # anti-aliasing propre

    # Couleur : "AgX" donne des hautes lumières douces ; "Khronos PBR Neutral" si fidélité couleur matériau
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.display_settings.display_device = "sRGB"

    img = scene.render.image_settings
    img.file_format = "PNG"
    img.color_mode = "RGB"
    img.color_depth = "16" if preset["blur"] else "8"
    img.compression = 15


def encode_video(frames_dir: Path, name: str, fps: int, final: bool):
    pattern = str(frames_dir / "frame_%04d.png")
    mp4 = frames_dir / f"{name}.mp4"
    crf = "14" if final else "20"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", pattern,
                    "-c:v", "libx264", "-preset", "slow" if final else "fast", "-crf", crf,
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)], check=True)
    print(f"[OK] vidéo : {mp4}")
    if final:   # master intermédiaire pour étalonnage / montage
        mov = frames_dir / f"{name}_master.mov"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", pattern,
                        "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", str(mov)],
                       check=True)
        print(f"[OK] master ProRes : {mov}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--character", required=True)
    ap.add_argument("--anim", help="fichier d'animation externe (même squelette)")
    ap.add_argument("--preset", choices=PRESETS, default="draft")
    ap.add_argument("--still", help="image fixe : numéro de frame ou 'mid'")
    ap.add_argument("--res", help="override LxH ex. 1920x1080")
    ap.add_argument("--fps", type=int)
    ap.add_argument("--hdri", help="fichier .hdr/.exr d'éclairage")
    ap.add_argument("--lens", type=float, default=50.0, help="focale mm (50 neutre, 85 portrait)")
    ap.add_argument("--azimuth", type=float, default=25.0, help="angle caméra en degrés (0 = face)")
    ap.add_argument("--elevation", type=float, default=8.0)
    ap.add_argument("--turntable", action="store_true", help="caméra qui tourne autour (vérif modèle/shaders)")
    ap.add_argument("--name", default="shot")
    ap.add_argument("--save-blend", action="store_true", help="sauvegarde aussi le .blend pour retouche")
    a = ap.parse_args()

    t0 = time.time()
    preset = PRESETS[a.preset]
    scene = reset_scene()
    objs = import_file(Path(a.character))
    arm = find_armature(objs)
    if a.anim:
        arm = apply_external_animation(objs, Path(a.anim))
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes:
        sys.exit("Aucun mesh trouvé dans le personnage")
    frame_range(scene, arm)

    res = tuple(int(x) for x in a.res.lower().split("x")) if a.res else None
    configure_render(scene, preset, res, a.fps)
    mn, mx = scene_bounds(scene, meshes)
    print('[INFO] bounds', tuple(round(v,2) for v in mn), tuple(round(v,2) for v in mx))
    build_stage(scene, mn, mx)
    add_lighting(scene, mn, mx, Path(a.hdri) if a.hdri else None)
    cam = add_camera(scene, mn, mx, a.lens, a.azimuth, a.elevation)

    if a.turntable:
        cam.parent = bpy.data.objects.new("Pivot", None)
        scene.collection.objects.link(cam.parent)
        cam.parent.location = (mn + mx) / 2
        cam.location -= cam.parent.location
        cam.parent.rotation_euler = (0, 0, 0)
        cam.parent.keyframe_insert("rotation_euler", frame=scene.frame_start)
        cam.parent.rotation_euler = (0, 0, math.tau)
        cam.parent.keyframe_insert("rotation_euler", frame=scene.frame_end + 1)
        for fc in fcurves_of(cam.parent.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    out_dir = ROOT / "out" / a.name
    out_dir.mkdir(parents=True, exist_ok=True)

    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(out_dir / f"{a.name}.blend"))

    if a.still:
        f = (scene.frame_start + scene.frame_end) // 2 if a.still == "mid" else int(a.still)
        scene.frame_set(f)
        scene.render.filepath = str(out_dir / "frame_0001.png")
        bpy.ops.render.render(write_still=True)
        n = 1
    else:
        scene.render.filepath = str(out_dir / "frame_")
        scene.render.filepath = str(out_dir / "frame_####")
        bpy.ops.render.render(animation=True)
        # Blender nomme frame_0001.png.. selon le numéro de frame ; on renumérote à partir de 1
        files = sorted(out_dir.glob("frame_*.png"))
        tmp = [p.rename(p.with_name(f"t_{i + 1:04d}.png")) for i, p in enumerate(files)]
        for p in tmp:
            p.rename(p.with_name(p.name.replace("t_", "frame_")))
        n = len(files)
        encode_video(out_dir, a.name, scene.render.fps, a.preset == "final")

    meta = dict(character=a.character, anim=a.anim, preset=a.preset, frames=n,
                resolution=[scene.render.resolution_x, scene.render.resolution_y],
                samples=preset["samples"], seconds=round(time.time() - t0, 1))
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2))
    print("[OK]", meta)


if __name__ == "__main__":
    main()
