"""Pose statique du rig Spring (BlenRig). Positions MONDE, jamais de rotation_mode ecrit.
IK/FK (convention BlenRig inversee) : 0.0 = IK, 1.0 = FK."""
import math
from mathutils import Matrix, Vector, Euler


def set_bone_world(rig, bone_name, matrix_world):
    """Pose `bone_name` pour que sa matrice monde soit `matrix_world` (pb.matrix gere le local)."""
    pb = rig.pose.bones[bone_name]
    pb.matrix = rig.matrix_world.inverted() @ matrix_world
    rig.update_tag()
    bpy_update()
    return pb


def bpy_update():
    import bpy
    bpy.context.view_layer.update()


def bone_world(rig, name):
    return rig.matrix_world @ rig.pose.bones[name].matrix


def _clear(rig):
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        if pb.rotation_mode == 'QUATERNION':
            pb.rotation_quaternion = (1, 0, 0, 0)
        elif pb.rotation_mode == 'AXIS_ANGLE':
            pass
        else:
            pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)


def _set_defaults(rig):
    pb = rig.pose.bones
    for s in 'LR':
        pb['properties_arm_' + s]['ik_arm_' + s] = 0.0
        pb['properties_leg_' + s]['ik_leg_' + s] = 0.0
    pb['properties_torso']['ik_torso'] = 1.0
    pb['properties_head']['ik_head'] = 1.0


def look_at(rig, world_point, strength=1.0):
    """Tete vers un point monde via l'os `look` (cible du regard) et legere rotation de tete."""
    import bpy
    p = Vector(world_point)
    lk = bone_world(rig, 'look')
    m = lk.copy()
    m.translation = p
    set_bone_world(rig, 'look', m)


def _hand_matrix(side, pos):
    # doigts vers le bas (-Z), paume vers la cuisse ; ctrl en T-pose : doigts le long de +/-X
    sgn = 1 if side == 'L' else -1
    rot = Matrix.Rotation(sgn * math.radians(-90), 4, 'Y')
    m = rot
    m = m.copy()
    m.translation = Vector(pos)
    return m


def idle_stand(rig, camera_target=(0.0, -3.0, 1.2)):
    _clear(rig)
    _set_defaults(rig)
    import bpy
    bpy.context.view_layer.update()
    # contrapposto : bassin legerement decale, torse compense
    m = bone_world(rig, 'master')
    # (master laisse a z=0 pour garder les pieds au sol ; decalage x infime)
    # torse : leger twist/penche
    t = bone_world(rig, 'torso_fk_ctrl')
    t = Matrix.Translation(t.translation) @ Matrix.Rotation(math.radians(2.5), 4, 'Y') @ t.to_3x3().to_4x4()
    set_bone_world(rig, 'torso_fk_ctrl', t)
    # pieds : au sol, un peu ouverts, une jambe legerement avancee
    for s, dx, dy in (('L', 0.085, 0.0), ('R', -0.085, -0.02)):
        f = bone_world(rig, 'foot_ik_ctrl_' + s)
        f.translation = Vector((dx, f.translation.y + dy, f.translation.z))
        set_bone_world(rig, 'foot_ik_ctrl_' + s, f)
    # mains : le long du corps, a l'exterieur du pull, sous la taille
    for s, x in (('L', 0.24), ('R', -0.24)):
        set_bone_world(rig, 'hand_ik_ctrl_' + s, _hand_matrix(s, (x, 0.01, 0.50)))
    # tete + regard vers la camera
    look_at(rig, camera_target)
    bpy_update()


POSES = {'idle_stand': idle_stand}


def apply(rig, name='idle_stand', **kw):
    if rig.animation_data and rig.animation_data.action:
        rig.animation_data.action = None
    POSES[name](rig, **kw)
    bpy_update()
