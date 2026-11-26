"""Construye una prueba de una lámina impulsada por un golpe de audio."""
from array import array
from math import exp, pi, sin, sqrt
from pathlib import Path
from random import Random
import wave

import bpy
from mathutils import Vector


FPS = 24
FRAMES = 96
SAMPLE_RATE = 48_000
HIT_START = 0.75
STEPS_PER_FRAME = 10
OUTPUT = Path(__file__).resolve().parent / "renders" / "v1"
OUTPUT.mkdir(parents=True)


def make_strike():
    """Escribe el mismo golpe PCM que excita la lámina."""
    rng = Random(30)
    samples = array("h", [0]) * (FRAMES * SAMPLE_RATE // FPS)
    start = round(HIT_START * SAMPLE_RATE)
    for offset in range(round(0.35 * SAMPLE_RATE)):
        t = offset / SAMPLE_RATE
        attack = min(t / 0.001, 1.0)
        cutoff = min((0.35 - t) / 0.025, 1.0)
        tone = 0.75 * sin(2 * pi * 116 * t) * exp(-t / 0.040)
        knock = 0.23 * rng.uniform(-1, 1) * exp(-t / 0.010)
        samples[start + offset] = round(32767 * attack * (tone + knock) * cutoff)
    with wave.open(str(OUTPUT / "golpe-v1.wav"), "wb") as audio:
        audio.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        audio.writeframes(samples.tobytes())
    return samples


def animate(pivot, samples):
    """Integra un péndulo amortiguado con la envolvente RMS del WAV."""
    angle = speed = 0.0
    step_rate = FPS * STEPS_PER_FRAME
    dt = 1 / step_rate
    window = SAMPLE_RATE // step_rate
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    for frame in range(1, FRAMES + 1):
        pivot.rotation_euler.x = angle
        pivot.keyframe_insert(data_path="rotation_euler", index=0, frame=frame)
        for step in range(STEPS_PER_FRAME):
            start = ((frame - 1) * STEPS_PER_FRAME + step) * window
            block = samples[start:start + window]
            energy = sqrt(sum((sample / 32768) ** 2 for sample in block) / window)
            acceleration = 170 * energy - 60 * angle - 3.6 * speed
            speed += acceleration * dt
            angle += speed * dt


def material(name, color, metallic, roughness):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return mat


def block(name, size, position, mat, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    obj.parent = parent
    obj.location = position
    if bevel:
        modifier = obj.modifiers.new("Cantos redondeados", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
        obj.modifiers.new("Normales ponderadas", "WEIGHTED_NORMAL")
    return obj


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def area_light(name, location, point, watts, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = watts
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    aim(obj, point)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 8
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 40
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = FRAMES
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(OUTPUT / "fotograma-")
scene.view_settings.view_transform = "AgX"
scene.world = bpy.data.worlds.new("Fondo")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.032, 0.045, 1)

plate_mat = material("Metal satinado", (0.38, 0.25, 0.13), 0.65, 0.33)
steel = material("Acero oscuro", (0.115, 0.14, 0.16), 0.45, 0.4)
floor = material("Suelo mate", (0.037, 0.046, 0.055), 0.0, 0.65)
block("Suelo", (200, 200, 0.1), (0, 0, -0.05), floor)

pivot = bpy.data.objects.new("Eje de la lámina · respuesta al golpe", None)
bpy.context.collection.objects.link(pivot)
pivot.location.z = 2.28
pivot.empty_display_size = 0.13
block("Lámina", (1.23, 0.028, 1.5), (0, 0, -0.76), plate_mat, 0.012, pivot)
block("Eje fijo", (1.58, 0.039, 0.039), (0, 0, 2.28), steel, 0.014)
for x in (-0.71, 0.71):
    block("Suspensión", (0.018, 0.018, 2), (x, 0, 3.28), steel, 0.006)

camera_data = bpy.data.cameras.new("Cámara")
camera = bpy.data.objects.new("Cámara", camera_data)
bpy.context.collection.objects.link(camera)
camera.location = (3.05, -7.2, 2.7)
aim(camera, (0, 0, 1.55))
camera_data.type = "ORTHO"
camera_data.ortho_scale = 3.7
scene.camera = camera

area_light("Luz principal", (-2, -3, 4.1), (0, 0, 1.5), 320, 3.2, (1, 0.85, 0.70))
area_light("Contraluz", (2.6, 2.4, 3.3), (0, 0, 1.55), 500, 2.7, (0.55, 0.72, 1))
area_light("Reflejo frontal", (2.1, -3.5, 2.8), (0, 0, 1.55), 100, 2.8, (0.8, 0.9, 1))

animate(pivot, make_strike())
scene.timeline_markers.new("Golpe", frame=1 + round(HIT_START * FPS))
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / "003-lamina-v1.blend"), compress=True)
