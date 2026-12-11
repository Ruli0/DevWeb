"""Outils partagés (NE PAS MODIFIER sans accord de l'architecte). Tous les modules les utilisent."""
import math
import bmesh
import bpy
from mathutils import Vector


def _to_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def ellipsoid(name, center, radii, u=32, v=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    for vt in bm.verts:
        vt.co = Vector((vt.co.x * radii[0], vt.co.y * radii[1], vt.co.z * radii[2])) + Vector(center)
    return _to_obj(name, bm)


def limb(name, p0, p1, r0, r1, seg=24):
    """Cône arrondi de p0 (rayon r0) à p1 (rayon r1)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r0, radius2=r1, depth=d.length)
    rot = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    for vt in bm.verts:
        vt.co = rot @ vt.co + (p0 + p1) / 2
    return _to_obj(name, bm)


def bind_rigid(ctx, obj, bone):
    """Attache tout l'objet à UN os (poids 1.0). Pour un skin lisse : voir bind_weights."""
    vg = obj.vertex_groups.new(name=bone)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    _armature_mod(ctx, obj)


def bind_weights(ctx, obj, weight_fn):
    """weight_fn(world_co) -> {bone: poids}. Skin lisse multi-os."""
    for v in obj.data.vertices:
        for bone, w in weight_fn(obj.matrix_world @ v.co).items():
            if w > 0:
                vg = obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
                vg.add([v.index], w, "REPLACE")
    _armature_mod(ctx, obj)


def _armature_mod(ctx, obj):
    m = obj.modifiers.new("Armature", "ARMATURE")
    m.object = ctx.rig
    obj.parent = ctx.rig


def finish(ctx, obj, mat, subsurf=1, smooth=True):
    """À appeler APRÈS bind_*. mat = étiquette de matériau : skin|hair|eye|cloth|shoe|accent|teeth|..."""
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if subsurf:
        s = obj.modifiers.new("Subsurf", "SUBSURF")
        s.levels = s.render_levels = subsurf
    obj["mat"] = mat
    ctx.meshes.append(obj)
    return obj


def key_rot(ctx, bone, frame, x=0.0, y=0.0, z=0.0):
    pb = ctx.rig.pose.bones[bone]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = (x, y, z)
    pb.keyframe_insert("rotation_euler", frame=frame)


def key_loc(ctx, bone, frame, x=0.0, y=0.0, z=0.0):
    pb = ctx.rig.pose.bones[bone]
    pb.location = (x, y, z)
    pb.keyframe_insert("location", frame=frame)


def deg(x):
    return math.radians(x)
