"""hadal_rig.py - Hadal's skeleton. Every chain bone's local X is its curl axis: turning about +X bends all bones of a chain the same way."""
import bpy, numpy as np
from mathutils import Vector
def roll_to(n, h, t):
    """Direction the bone's local Z should face: up for tentacles, skirt and filaments, the glowing inside for the cloak (K.rolls), back of the hand for fingers, forward for limbs."""
    if n.startswith(('tent_', 'skirt_', 'filament')): return (0, 0, 1)
    if n.startswith('cloak'): return (0, -1, .15)
    if n.startswith(('finger', 'thumb')): return (1 if h[0] > 0 else -1, 0, .4)
    if n.startswith(('crown', 'shoulderfin')): return (0, -1, 0)
    return (0, -1, 0) if abs((t - h)[1]) < .8 * np.linalg.norm(t - h) else (0, 0, 1)
def make(K, name='HadalRig'):
    d = bpy.data.armatures.new(name); o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    for n, (h, t, p) in K.bones.items(): b = d.edit_bones.new(n); b.head, b.tail = Vector(h), Vector(t); b.align_roll(Vector(tuple(map(float, K.rolls[n]))) if n in K.rolls else Vector(roll_to(n, h, t))); b.use_deform = n not in ('root', 'trident_tip')
    for n, (h, t, p) in K.bones.items():
        if p: b, q = d.edit_bones[n], d.edit_bones[p]; b.parent = q; b.use_connect = (q.tail - b.head).length < 1e-5 and n not in ('hips', 'trident')
    for s in 'LR': d.edit_bones['elbow_' + s].roll = d.edit_bones['forearm_' + s].roll
    bpy.ops.object.mode_set(mode='OBJECT'); d.display_type = 'STICK'; o.show_in_front = True
    for b in o.pose.bones: b.rotation_mode = 'QUATERNION'
    for s in 'LR':      # helper: turns half as far as the forearm and keeps the elbow full
        c = o.pose.bones['elbow_' + s].constraints.new('COPY_ROTATION'); c.target = o; c.subtarget = 'forearm_' + s; c.owner_space = c.target_space = 'LOCAL'; c.influence = .5
    return o
