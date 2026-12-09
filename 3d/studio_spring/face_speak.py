"""face_speak : poses de visage de Spring lues dans l'action `Spring.facials_spread`.

Interface : list_poses(), apply_pose(rig, name, weight=1.0), rest(rig).
Les valeurs sont celles des F-curves de l'action au frame du marqueur (location / rotation /
scale / props d'os). On n'assigne aucune action, ne touche pas aux zrig_* ni a rotation_mode.
"""
import bpy

SRC = "/home/user/DevWeb/3d/assets/spring_dl/spring/spring/spring.blend"
ACTION = "Spring.facials_spread"
_CACHE = {}  # name -> list[(data_path, index, value)]
_NAMES = []
_REST = {}   # (data_path, index) -> valeur Relaxed (pour un blend par poids)


def _action():
    act = bpy.data.actions.get(ACTION)
    if act is None:
        with bpy.data.libraries.load(SRC, link=False) as (src, dst):
            dst.actions = [ACTION]
        act = bpy.data.actions.get(ACTION)
    return act


def _fcurves(act):
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                yield from cb.fcurves


def _load():
    if _CACHE:
        return
    act = _action()
    markers = sorted(act.pose_markers, key=lambda m: m.frame)
    fcs = [f for f in _fcurves(act) if f.data_path.startswith('pose.bones["')]
    # Les marqueurs sont numerotes 1..27 mais les poses sont cle-framees tous les 12 frames
    # (1, 13, 25 ... 313) : frame reel = 1 + 12 * (m.frame - 1).
    for m in markers:
        fr = 1 + 12 * (m.frame - 1)
        _CACHE[m.name] = [(f.data_path, f.array_index, f.evaluate(fr)) for f in fcs]
        _NAMES.append(m.name)
    for dp, i, v in _CACHE["Relaxed"]:
        _REST[(dp, i)] = v


def list_poses():
    _load()
    return list(_NAMES)


def _set(rig, dp, idx, val):
    try:
        prop_path, _, prop = dp.rpartition(".")
        bone = rig.path_resolve(prop_path)
        cur = getattr(bone, prop)
        if hasattr(cur, "__len__"):
            cur[idx] = val
        else:
            setattr(bone, prop, val)
    except (ValueError, AttributeError, TypeError, KeyError):
        pass  # os absent / propriete non resolue : ignore


def apply_pose(rig, name, weight=1.0):
    """Pose le visage ; weight interpole depuis Relaxed (0 = Relaxed, 1 = pose)."""
    _load()
    if name not in _CACHE:
        raise KeyError("pose inconnue %r ; connues : %s" % (name, _NAMES))
    for dp, i, v in _CACHE[name]:
        r = _REST[(dp, i)]
        _set(rig, dp, i, r + (v - r) * weight)
    bpy.context.view_layer.update()


def rest(rig):
    apply_pose(rig, "Relaxed", 1.0)
