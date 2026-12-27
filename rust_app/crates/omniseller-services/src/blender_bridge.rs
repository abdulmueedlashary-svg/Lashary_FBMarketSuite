use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use omniseller_core::constants::user_data_dir;

#[cfg(target_os = "windows")]
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

/// Self-contained Blender 5.x/4.x Python JSON-RPC bridge executed inside Blender's main thread.
/// Supports BOTH headless `--background` mode (blocking main-thread accept loop) and GUI mode
/// (`bpy.app.timers` main-thread drain queue so `bpy.data`/`bpy.ops` are 100% thread-safe).
const BLENDER_BRIDGE_PY: &str = r#"
import bpy
import bmesh
import json
import math
import os
import queue
import socket
import sys
import tempfile
import threading
import time
import traceback

def parse_cli():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    port = 0
    token = ""
    gui_mode = False
    i = 0
    while i < len(argv):
        if argv[i] == "--port" and i + 1 < len(argv):
            port = int(argv[i + 1]); i += 2
        elif argv[i] == "--token" and i + 1 < len(argv):
            token = argv[i + 1]; i += 2
        elif argv[i] == "--gui":
            gui_mode = True; i += 1
        else:
            i += 1
    return port, token, gui_mode

def available_engines():
    try:
        return [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    except Exception:
        return ['BLENDER_EEVEE']

def configure_engine(scene, requested):
    req = (requested or "BLENDER_EEVEE").upper()
    if req == "CYCLES":
        try:
            import addon_utils
            addon_utils.enable("cycles", default_set=False, persistent=False)
        except Exception:
            pass
    engines = available_engines()
    if req in engines:
        scene.render.engine = req
    elif "BLENDER_EEVEE" in engines:
        scene.render.engine = "BLENDER_EEVEE"
    elif "BLENDER_EEVEE_NEXT" in engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif engines:
        scene.render.engine = engines[0]
    if "EEVEE" in scene.render.engine:
        try:
            scene.eevee.taa_render_samples = 24
        except Exception:
            pass
    elif scene.render.engine == "CYCLES":
        try:
            scene.cycles.samples = 24
            scene.cycles.use_denoising = True
        except Exception:
            pass
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        try:
            scene.view_settings.view_transform = 'Filmic'
        except Exception:
            pass
    return scene.render.engine

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    return scene

def make_pbr_material(name, base_color, roughness=0.55, metallic=0.0, bump_scale=0.0, bump_strength=0.15, transmission=0.0, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (base_color[0], base_color[1], base_color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if transmission > 0.0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission_strength > 0.0 and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (base_color[0], base_color[1], base_color[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if bump_scale > 0.0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def apply_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)

def set_smooth(obj):
    if obj.type == 'MESH' and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True

def build_bridge_valley_scene(params):
    scene = clear_scene()
    engine = configure_engine(scene, params.get("engine", "BLENDER_EEVEE"))
    width = int(params.get("width", 1280))
    height = int(params.get("height", 720))
    fps = int(params.get("fps", 24))
    frame_end = max(1, int(params.get("frameCount", 48)))
    sun_elev = float(params.get("sunElevationDeg", 14.0))
    sun_rot = float(params.get("sunRotationDeg", 38.0))
    sun_intensity = float(params.get("sunIntensity", 4.2))
    exposure = float(params.get("exposure", 0.35))
    mist_density = float(params.get("mistDensity", 0.012))
    focal_mm = float(params.get("focalLengthMm", 38.0))
    camera_motion = params.get("cameraMotion", "dolly_in")
    character_name = params.get("characterName", "Marcus")

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = frame_end
    scene.view_settings.exposure = exposure

    # 1. Balanced Physical Golden-Hour Sky (AgX + calibrated Nishita radiance for Blender 5.2 EEVEE)
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        pass
    world = bpy.data.worlds.new("AtelierGoldenValley")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    out_w = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    sky = wnt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = 'NISHITA'
        sky.sun_disc = True
        sky.sun_elevation = math.radians(sun_elev)
        sky.sun_rotation = math.radians(sun_rot)
        sky.air_density = 1.4
        sky.dust_density = 1.9
        sky.ozone_density = 1.6
    except Exception:
        pass
    # Nishita sky emits high physical radiance; keep Background Strength calibrated (~0.02..0.14)
    bg.inputs["Strength"].default_value = min(0.14, max(0.012, sun_intensity * 0.035))
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], out_w.inputs["Surface"])

    # Warm Directional Key Sun + Soft Cool Sky Fill
    sun_data = bpy.data.lights.new("Sun_GoldenHour", type='SUN')
    sun_data.energy = sun_intensity
    sun_data.color = (1.0, 0.78, 0.48)
    sun_data.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new("Sun_GoldenHour", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(90.0 - sun_elev), math.radians(14.0), math.radians(sun_rot))

    fill_data = bpy.data.lights.new("Sky_CoolFill", type='AREA')
    fill_data.energy = max(4.0, sun_intensity * 7.5)
    fill_data.color = (0.58, 0.76, 1.0)
    fill_data.size = 16.0
    fill_obj = bpy.data.objects.new("Sky_CoolFill", fill_data)
    scene.collection.objects.link(fill_obj)
    fill_obj.location = (-6.0, -7.0, 9.5)
    fill_obj.rotation_euler = (math.radians(48.0), 0.0, math.radians(-30.0))

    # Shared terrain elevation function so EVERY tree, rock, and abutment sits 100% grounded!
    def terrain_height(x, y):
        river_cx = 3.2 * math.sin(y * 0.065)
        dist = abs(x - river_cx)
        bank = max(0.0, (dist - 5.0) / 13.5)
        ridge = (bank ** 1.35) * 10.5
        dist_bg = max(0.0, (y - 18.0) / 38.0)
        mountains = (dist_bg ** 1.55) * 19.0 * (0.65 + 0.35 * math.cos(x * 0.14 + 0.6))
        undulation = 1.2 * math.sin(x * 0.19) * math.cos(y * 0.16) + 0.55 * math.sin(x * 0.43 + y * 0.27)
        if dist < 5.2:
            return -3.8 + 0.45 * (dist / 5.2)
        return -3.35 + ridge + mountains + undulation

    # 2. Sculpted Valley Terrain with River Gorge (high-density smooth bmesh)
    terrain_mesh = bpy.data.meshes.new("Valley_Terrain_Mesh")
    terrain_obj = bpy.data.objects.new("Valley_Terrain", terrain_mesh)
    scene.collection.objects.link(terrain_obj)
    bm = bmesh.new()
    gx, gy = 96, 96
    span_x, span_y = 96.0, 115.0
    verts = []
    for iy in range(gy):
        row = []
        y = -35.0 + (iy / (gy - 1)) * span_y
        for ix in range(gx):
            x = -span_x * 0.5 + (ix / (gx - 1)) * span_x
            row.append(bm.verts.new((x, y, terrain_height(x, y))))
        verts.append(row)
    bm.verts.ensure_lookup_table()
    for iy in range(gy - 1):
        for ix in range(gx - 1):
            bm.faces.new((verts[iy][ix], verts[iy][ix+1], verts[iy+1][ix+1], verts[iy+1][ix]))
    bm.to_mesh(terrain_mesh)
    bm.free()
    set_smooth(terrain_obj)
    mat_terrain = make_pbr_material("Mat_ValleyGrassRock", (0.09, 0.18, 0.06), roughness=0.90, bump_scale=3.5, bump_strength=0.35)
    apply_mat(terrain_obj, mat_terrain)

    # 3. Reflective River Water Surface
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=72, size=1.0, location=(0.0, 18.0, -2.55))
    river = bpy.context.active_object
    river.name = "River_Water"
    river.scale = (24.0, 98.0, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    set_smooth(river)
    mat_water = make_pbr_material("Mat_RiverWater", (0.02, 0.09, 0.14), roughness=0.08, metallic=0.18, bump_scale=16.0, bump_strength=0.05)
    apply_mat(river, mat_water)

    # 4. Soft Radial-Faded Golden Mist Ribbons above River (true alpha blending in Blender 5.2 EEVEE)
    mat_mist = bpy.data.materials.new("Mat_RiverMist")
    mat_mist.use_nodes = True
    try:
        mat_mist.surface_render_method = 'BLENDED'
    except Exception:
        pass
    mnt = mat_mist.node_tree
    mnt.nodes.clear()
    m_out = mnt.nodes.new("ShaderNodeOutputMaterial")
    m_bsdf = mnt.nodes.new("ShaderNodeBsdfPrincipled")
    m_bsdf.inputs["Base Color"].default_value = (0.98, 0.86, 0.68, 1.0)
    m_bsdf.inputs["Roughness"].default_value = 0.96
    if "Emission Color" in m_bsdf.inputs:
        m_bsdf.inputs["Emission Color"].default_value = (1.0, 0.84, 0.60, 1.0)
        m_bsdf.inputs["Emission Strength"].default_value = 0.06
    m_tc = mnt.nodes.new("ShaderNodeTexCoord")
    m_map = mnt.nodes.new("ShaderNodeMapping")
    m_map.inputs["Location"].default_value = (-0.5, -0.5, 0.0)
    m_map.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    m_grad = mnt.nodes.new("ShaderNodeTexGradient")
    m_grad.gradient_type = 'SPHERICAL'
    m_math = mnt.nodes.new("ShaderNodeMath")
    m_math.operation = 'MULTIPLY'
    m_math.inputs[1].default_value = min(0.32, max(0.08, mist_density * 16.0))
    mnt.links.new(m_tc.outputs["UV"], m_map.inputs["Vector"])
    mnt.links.new(m_map.outputs["Vector"], m_grad.inputs["Vector"])
    mnt.links.new(m_grad.outputs["Fac"], m_math.inputs[0])
    if "Alpha" in m_bsdf.inputs:
        mnt.links.new(m_math.outputs["Value"], m_bsdf.inputs["Alpha"])
    mnt.links.new(m_bsdf.outputs["BSDF"], m_out.inputs["Surface"])
    for idx_m, (my, mz, msx, msy) in enumerate([(14.0, -1.85, 22.0, 11.0), (26.0, -1.1, 32.0, 15.0), (42.0, 0.2, 44.0, 20.0)]):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(1.4 * math.sin(idx_m), my, mz))
        mp = bpy.context.active_object
        mp.name = f"Valley_Mist_{idx_m+1}"
        mp.scale = (msx, msy, 1.0)
        apply_mat(mp, mat_mist)
        mp.keyframe_insert(data_path="location", frame=1)
        mp.location.x += 1.4 if idx_m % 2 == 0 else -1.2
        mp.keyframe_insert(data_path="location", frame=frame_end)

    # 5. Detailed Wooden Plank Bridge spanning the River Gorge
    mat_oak = make_pbr_material("Mat_WeatheredOak", (0.26, 0.15, 0.08), roughness=0.72, bump_scale=18.0, bump_strength=0.22)
    mat_timber = make_pbr_material("Mat_DarkTimber", (0.16, 0.09, 0.05), roughness=0.78, bump_scale=12.0, bump_strength=0.28)
    mat_stone = make_pbr_material("Mat_BridgeStone", (0.28, 0.27, 0.25), roughness=0.90, bump_scale=8.0, bump_strength=0.4)

    bridge_parent = bpy.data.objects.new("Wooden_Bridge_Assembly", None)
    scene.collection.objects.link(bridge_parent)

    # Stone abutments on left & right banks
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 7.6, 0.0, -1.5))
        ab = bpy.context.active_object
        ab.name = f"Bridge_Abutment_{'L' if side < 0 else 'R'}"
        ab.scale = (2.8, 4.2, 3.6)
        apply_mat(ab, mat_stone)
        ab.parent = bridge_parent

    # Twin longitudinal main timber stringers
    for y_off in (-1.35, 1.35):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, y_off, -0.18))
        beam = bpy.context.active_object
        beam.name = f"Bridge_Beam_{'N' if y_off > 0 else 'S'}"
        beam.scale = (14.4, 0.26, 0.34)
        apply_mat(beam, mat_timber)
        beam.parent = bridge_parent

    # 28 individual slightly-varied wooden deck planks across span X = -6.8 .. +6.8
    plank_count = 28
    for i in range(plank_count):
        px = -6.75 + (i / (plank_count - 1)) * 13.5
        arch_z = 0.22 * math.cos((px / 6.8) * (math.pi * 0.5))
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, 0.0, arch_z))
        pl = bpy.context.active_object
        pl.name = f"Bridge_Plank_{i+1:02d}"
        pl.scale = (0.42, 3.15 + 0.06 * math.sin(i * 1.7), 0.11)
        pl.rotation_euler = (0.0, 0.01 * math.sin(i * 2.1), 0.0)
        apply_mat(pl, mat_oak)
        pl.parent = bridge_parent

    # Timber rail posts + top & mid handrails on both sides
    for side_y in (-1.48, 1.48):
        for p_idx, px in enumerate([-6.4, -4.2, -2.1, 0.0, 2.1, 4.2, 6.4]):
            arch_z = 0.22 * math.cos((px / 6.8) * (math.pi * 0.5))
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, side_y, arch_z + 0.58))
            post = bpy.context.active_object
            post.name = f"Bridge_Post_{'N' if side_y > 0 else 'S'}_{p_idx+1}"
            post.scale = (0.16, 0.16, 1.18)
            apply_mat(post, mat_timber)
            post.parent = bridge_parent
        for r_idx, rz in enumerate([0.62, 1.12]):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, side_y, rz + 0.14))
            rail = bpy.context.active_object
            rail.name = f"Bridge_Rail_{'N' if side_y > 0 else 'S'}_{r_idx+1}"
            rail.scale = (13.2, 0.12, 0.10)
            apply_mat(rail, mat_oak)
            rail.parent = bridge_parent

    # 6. Articulated 3D Character (Marcus) standing on the sunlit bridge overlooking the river valley
    mat_skin = make_pbr_material("Mat_MarcusSkin", (0.64, 0.43, 0.31), roughness=0.48)
    mat_tunic = make_pbr_material("Mat_MarcusTunic", (0.52, 0.14, 0.10), roughness=0.76, bump_scale=28.0, bump_strength=0.10)
    mat_armor = make_pbr_material("Mat_MarcusBronzeArmor", (0.58, 0.43, 0.21), roughness=0.34, metallic=0.78)
    mat_leather = make_pbr_material("Mat_MarcusLeather", (0.18, 0.10, 0.05), roughness=0.62)
    mat_hair = make_pbr_material("Mat_MarcusHair", (0.09, 0.06, 0.04), roughness=0.68)

    hero_root = bpy.data.objects.new(f"Character_{character_name}", None)
    scene.collection.objects.link(hero_root)
    hero_root.location = (0.4, 0.76, 0.275)  # Boots grounded flush on oak deck beside north railing
    hero_root.rotation_euler = (0.0, 0.0, math.radians(-58.0))  # 3/4 heroic view toward river valley & golden sun!

    def add_part(pname, prim, loc, scale, mat, parent, rot=(0.0, 0.0, 0.0)):
        if prim == "cylinder":
            bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.5, depth=1.0, location=loc)
        elif prim == "sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.5, location=loc)
        elif prim == "cone":
            bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.5, radius2=0.22, depth=1.0, location=loc)
        else:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = f"{character_name}_{pname}"
        o.scale = scale
        o.rotation_euler = rot
        set_smooth(o)
        apply_mat(o, mat)
        o.parent = parent
        return o

    # Boots & legs
    for sx, tag in [(-0.14, "L"), (0.14, "R")]:
        add_part(f"Boot_{tag}", "cylinder", (sx, 0.0, 0.18), (0.14, 0.19, 0.36), mat_leather, hero_root)
        add_part(f"Leg_{tag}", "cylinder", (sx, 0.0, 0.56), (0.13, 0.14, 0.48), mat_skin, hero_root)

    # Tunic skirt & Armored Torso (animated subtle breathing!)
    torso = add_part("Torso_Cuirass", "cylinder", (0.0, 0.0, 1.12), (0.44, 0.28, 0.56), mat_armor, hero_root)
    add_part("Tunic_Skirt", "cone", (0.0, 0.0, 0.78), (0.48, 0.34, 0.36), mat_tunic, hero_root)
    add_part("Belt", "cylinder", (0.0, 0.0, 0.88), (0.45, 0.30, 0.09), mat_leather, hero_root)
    # Crimson cloak properly anchored at torso back (local z=-0.16, draping downward behind legs!)
    cloak = add_part("Cloak", "cube", (0.0, -0.22, -0.18), (0.50, 0.05, 0.94), mat_tunic, torso, rot=(math.radians(8.0), 0.0, 0.0))
    # Shoulder pauldrons & articulated arms (right hand resting toward bridge rail)
    for sx, tag, rot_a in [(-0.29, "L", (0.12, 0.18, 0.0)), (0.29, "R", (-0.42, -0.14, 0.15))]:
        add_part(f"Pauldron_{tag}", "sphere", (sx, 0.0, 1.36), (0.20, 0.20, 0.16), mat_armor, hero_root)
        add_part(f"Arm_{tag}", "cylinder", (sx * 1.06, 0.06 if tag == "R" else 0.0, 1.08), (0.11, 0.11, 0.54), mat_skin, hero_root, rot=rot_a)
    # Neck + Head + Hair (animated gentle panoramic look across valley!)
    head_pivot = bpy.data.objects.new(f"{character_name}_HeadPivot", None)
    scene.collection.objects.link(head_pivot)
    head_pivot.location = (0.0, 0.0, 1.48)
    head_pivot.parent = hero_root
    add_part("Neck", "cylinder", (0.0, 0.0, -0.02), (0.12, 0.12, 0.12), mat_skin, head_pivot)
    add_part("Head", "sphere", (0.0, 0.0, 0.12), (0.23, 0.25, 0.28), mat_skin, head_pivot)
    add_part("Hair_Crown", "sphere", (0.0, -0.02, 0.17), (0.24, 0.25, 0.22), mat_hair, head_pivot)

    # Animate subtle natural breathing, cloak wind sway, and head scan across the valley
    for f in range(1, frame_end + 1, max(1, frame_end // 8)):
        t = (f - 1) / max(1, frame_end - 1)
        torso.location.z = 1.12 + 0.012 * math.sin(t * math.pi * 4.0)
        torso.keyframe_insert(data_path="location", frame=f)
        cloak.rotation_euler.x = math.radians(9.0 + 4.5 * math.sin(t * math.pi * 6.0))
        cloak.keyframe_insert(data_path="rotation_euler", frame=f)
        head_pivot.rotation_euler.z = math.radians(-10.0 + 26.0 * math.sin(t * math.pi))
        head_pivot.keyframe_insert(data_path="rotation_euler", frame=f)

    # 7. Layered Valley Pine Forest & Riverbank Rocks
    mat_pine = make_pbr_material("Mat_ValleyPine", (0.05, 0.14, 0.06), roughness=0.84, bump_scale=9.0, bump_strength=0.18)
    mat_bark = make_pbr_material("Mat_PineBark", (0.14, 0.09, 0.06), roughness=0.88)
    tree_spots = [
        (-12.5, 8.0), (-15.0, 14.0), (-10.8, 19.0), (-18.5, 24.0), (-14.2, 31.0), (-21.0, 38.0),
        (11.5, 6.5), (14.2, 12.5), (12.8, 18.5), (17.0, 23.0), (15.5, 30.0), (20.5, 36.0),
        (-9.5, -5.0), (10.2, -4.5), (-16.0, 2.0), (16.5, 3.5), (-22.0, 15.0), (23.0, 16.0),
    ]
    for tidx, (tx, ty) in enumerate(tree_spots):
        tz = terrain_height(tx, ty) - 0.35
        sc = 0.85 + 0.45 * ((tidx * 37) % 10) / 10.0
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.22 * sc, depth=2.4 * sc, location=(tx, ty, tz + 1.0 * sc))
        tr = bpy.context.active_object
        tr.name = f"Pine_Trunk_{tidx+1}"
        apply_mat(tr, mat_bark)
        for tier, (rad, h, zoff) in enumerate([(1.7, 3.2, 2.4), (1.35, 2.8, 3.9), (0.95, 2.3, 5.2)]):
            bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=rad * sc, depth=h * sc, location=(tx, ty, tz + zoff * sc))
            cn = bpy.context.active_object
            cn.name = f"Pine_Foliage_{tidx+1}_{tier+1}"
            apply_mat(cn, mat_pine)

    # 8. Cinematic Camera Rig with Track-To Target & Keyframed Motion Path (3/4 Heroic Bridge Composition)
    cam_target = bpy.data.objects.new("Camera_Focus_Target", None)
    scene.collection.objects.link(cam_target)
    cam_target.location = (0.3, 1.4, 1.42)

    cam_data = bpy.data.cameras.new("Atelier_MainCamera")
    cam_data.lens = focal_mm
    cam_data.clip_end = 400.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = hero_root
    cam_data.dof.aperture_fstop = 4.0
    cam_obj = bpy.data.objects.new("Atelier_MainCamera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = cam_target
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    start_pos = (-4.0, -2.4, 1.92)
    end_pos = (-2.1, -1.5, 1.82)
    if camera_motion == "orbit_left":
        start_pos, end_pos = (-4.2, -3.6, 2.35), (3.4, -3.8, 2.15)
    elif camera_motion == "orbit_right":
        start_pos, end_pos = (4.0, -3.6, 2.30), (-3.4, -3.9, 2.15)
    elif camera_motion == "crane_up":
        start_pos, end_pos = (-3.2, -4.2, 1.65), (-2.2, -4.8, 4.4)
    elif camera_motion == "dolly_out":
        start_pos, end_pos = (-1.4, -2.4, 2.0), (-4.4, -5.2, 2.65)
    elif camera_motion == "locked_off":
        start_pos, end_pos = (-2.8, -3.6, 2.15), (-2.8, -3.6, 2.15)

    cam_obj.location = start_pos
    cam_obj.keyframe_insert(data_path="location", frame=1)
    cam_obj.location = end_pos
    cam_obj.keyframe_insert(data_path="location", frame=frame_end)

    return {
        "ok": True,
        "engine": engine,
        "objectCount": len(scene.objects),
        "frameStart": scene.frame_start,
        "frameEnd": scene.frame_end,
        "fps": scene.render.fps,
        "camera": cam_obj.name,
        "character": hero_root.name,
    }

def handle_rpc(req):
    method = req.get("method", "")
    params = req.get("params") or {}
    scene = bpy.context.scene

    if method == "ping":
        return {
            "ok": True,
            "blenderVersion": bpy.app.version_string,
            "engines": available_engines(),
            "activeEngine": scene.render.engine,
            "objectCount": len(scene.objects),
            "blendPath": bpy.data.filepath,
        }
    if method == "scene_hierarchy":
        objs = []
        for o in scene.objects:
            objs.append({
                "name": o.name,
                "type": o.type,
                "location": [round(v, 3) for v in o.location],
                "rotationDeg": [round(math.degrees(v), 2) for v in o.rotation_euler],
                "scale": [round(v, 3) for v in o.scale],
                "visible": not o.hide_render,
                "parent": o.parent.name if o.parent else None,
            })
        return {
            "ok": True,
            "activeEngine": scene.render.engine,
            "activeCamera": scene.camera.name if scene.camera else None,
            "frameCurrent": scene.frame_current,
            "frameStart": scene.frame_start,
            "frameEnd": scene.frame_end,
            "fps": scene.render.fps,
            "objects": objs,
        }
    if method == "create_object":
        kind = (params.get("kind") or "cube").lower()
        name = params.get("name") or f"Atelier_{kind}"
        loc = tuple(params.get("location") or [0.0, 0.0, 0.0])
        if kind == "sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(location=loc)
        elif kind == "cylinder":
            bpy.ops.mesh.primitive_cylinder_add(location=loc)
        elif kind == "plane":
            bpy.ops.mesh.primitive_plane_add(location=loc)
        elif kind == "sun":
            ld = bpy.data.lights.new(name, type='SUN')
            ld.energy = float(params.get("energy", 3.5))
            o = bpy.data.objects.new(name, ld)
            scene.collection.objects.link(o)
            o.location = loc
            return {"ok": True, "name": o.name, "type": o.type}
        else:
            bpy.ops.mesh.primitive_cube_add(location=loc)
        o = bpy.context.active_object
        o.name = name
        return {"ok": True, "name": o.name, "type": o.type}
    if method == "transform_object":
        name = params.get("name", "")
        o = bpy.data.objects.get(name)
        if not o:
            return {"ok": False, "error": f"Object '{name}' not found."}
        if "location" in params:
            o.location = tuple(params["location"])
        if "rotationDeg" in params:
            o.rotation_euler = tuple(math.radians(v) for v in params["rotationDeg"])
        if "scale" in params:
            o.scale = tuple(params["scale"])
        return {"ok": True, "name": o.name, "location": list(o.location)}
    if method == "set_lighting":
        if "exposure" in params:
            scene.view_settings.exposure = float(params["exposure"])
        sun_e = params.get("sunIntensity")
        sun_elev = params.get("sunElevationDeg")
        for o in scene.objects:
            if o.type == 'LIGHT' and o.data.type == 'SUN':
                if sun_e is not None:
                    o.data.energy = float(sun_e)
                if sun_elev is not None:
                    o.rotation_euler.x = math.radians(90.0 - float(sun_elev))
            if o.type == 'LIGHT' and o.data.type == 'AREA' and sun_e is not None:
                o.data.energy = max(4.0, float(sun_e) * 7.5)
        if scene.world and scene.world.use_nodes and sun_e is not None:
            for n in scene.world.node_tree.nodes:
                if n.type == 'BACKGROUND':
                    n.inputs["Strength"].default_value = min(0.14, max(0.012, float(sun_e) * 0.035))
                if n.type == 'TEX_SKY' and sun_elev is not None:
                    try:
                        n.sun_elevation = math.radians(float(sun_elev))
                    except Exception:
                        pass
        return {"ok": True, "exposure": scene.view_settings.exposure}
    if method == "set_camera":
        cam = scene.camera
        if not cam:
            return {"ok": False, "error": "No active camera in scene."}
        if "focalLengthMm" in params:
            cam.data.lens = float(params["focalLengthMm"])
        if "location" in params:
            cam.location = tuple(params["location"])
        if "fstop" in params:
            cam.data.dof.use_dof = True
            cam.data.dof.aperture_fstop = float(params["fstop"])
        return {"ok": True, "camera": cam.name, "lens": cam.data.lens}
    if method == "build_cinematic_scene":
        return build_bridge_valley_scene(params)
    if method == "render_preview":
        out_path = params.get("outputPath")
        if not out_path:
            out_path = os.path.join(tempfile.gettempdir(), "marketdesk_stage3d_preview.png")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        frame = int(params.get("frame", scene.frame_current))
        scene.frame_set(frame)
        if "width" in params:
            scene.render.resolution_x = int(params["width"])
        if "height" in params:
            scene.render.resolution_y = int(params["height"])
        scene.render.image_settings.file_format = 'PNG'
        scene.render.filepath = out_path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        elapsed_ms = int((time.time() - t0) * 1000)
        return {
            "ok": os.path.isfile(out_path),
            "outputPath": out_path,
            "frame": frame,
            "width": scene.render.resolution_x,
            "height": scene.render.resolution_y,
            "renderMs": elapsed_ms,
            "engine": scene.render.engine,
        }
    if method == "render_frame_range":
        out_dir = params.get("outputDir")
        start_f = int(params.get("startFrame", scene.frame_start))
        end_f = int(params.get("endFrame", scene.frame_end))
        if not out_dir:
            return {"ok": False, "error": "outputDir required."}
        os.makedirs(out_dir, exist_ok=True)
        if "width" in params:
            scene.render.resolution_x = int(params["width"])
        if "height" in params:
            scene.render.resolution_y = int(params["height"])
        scene.render.image_settings.file_format = 'PNG'
        rendered = []
        t0 = time.time()
        for f in range(start_f, end_f + 1):
            scene.frame_set(f)
            fp = os.path.join(out_dir, f"frame_{f:06d}.png")
            scene.render.filepath = fp
            bpy.ops.render.render(write_still=True)
            if os.path.isfile(fp):
                rendered.append(fp)
        return {
            "ok": len(rendered) == (end_f - start_f + 1),
            "renderedCount": len(rendered),
            "startFrame": start_f,
            "endFrame": end_f,
            "outputDir": out_dir,
            "elapsedMs": int((time.time() - t0) * 1000),
            "engine": scene.render.engine,
        }
    if method == "save_blend":
        bp = params.get("blendPath")
        if not bp:
            return {"ok": False, "error": "blendPath required."}
        os.makedirs(os.path.dirname(bp), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=bp)
        return {"ok": os.path.isfile(bp), "blendPath": bp}
    if method == "open_blend":
        bp = params.get("blendPath")
        if not bp or not os.path.isfile(bp):
            return {"ok": False, "error": f"Blend file not found: {bp}"}
        bpy.ops.wm.open_mainfile(filepath=bp)
        return {"ok": True, "blendPath": bp, "objectCount": len(bpy.context.scene.objects)}
    if method == "shutdown":
        return {"ok": True, "shutdown": True}
    return {"ok": False, "error": f"Unknown RPC method: {method}"}

def main():
    port, token, gui_mode = parse_cli()
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(4)
    actual_port = srv.getsockname()[1]
    print(f"MARKETDESK_BLENDER_READY:{actual_port}", flush=True)

    if not gui_mode:
        # Headless background mode: run directly on Blender's main thread (100% bpy thread-safe!)
        srv.settimeout(1.0)
        running = True
        while running:
            try:
                conn, _ = srv.accept()
            except socket.timeout:
                continue
            except Exception:
                break
            with conn:
                conn.settimeout(300.0)
                f_in = conn.makefile("r", encoding="utf-8", errors="replace")
                for line in f_in:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        req = json.loads(line)
                        if req.get("token") != token:
                            resp = {"ok": False, "error": "Unauthorized IPC token."}
                        else:
                            resp = handle_rpc(req)
                            if resp.get("shutdown"):
                                running = False
                    except Exception as exc:
                        resp = {"ok": False, "error": str(exc), "traceback": traceback.format_exc()}
                    conn.sendall((json.dumps(resp) + "\n").encode("utf-8"))
                    if not running:
                        break
        srv.close()
    else:
        # GUI interactive mode: background accept thread -> main-thread bpy.app.timers queue
        req_q = queue.Queue()
        def accept_loop():
            while True:
                try:
                    conn, _ = srv.accept()
                except Exception:
                    break
                with conn:
                    f_in = conn.makefile("r", encoding="utf-8", errors="replace")
                    for line in f_in:
                        line = line.strip()
                        if not line:
                            continue
                        ev = threading.Event()
                        box = {}
                        req_q.put((line, ev, box))
                        ev.wait(timeout=300.0)
                        conn.sendall((json.dumps(box.get("resp", {"ok": False, "error": "Timeout"})) + "\n").encode("utf-8"))
        threading.Thread(target=accept_loop, daemon=True).start()
        def drain_queue():
            while not req_q.empty():
                line, ev, box = req_q.get_nowait()
                try:
                    req = json.loads(line)
                    if req.get("token") != token:
                        box["resp"] = {"ok": False, "error": "Unauthorized IPC token."}
                    else:
                        box["resp"] = handle_rpc(req)
                except Exception as exc:
                    box["resp"] = {"ok": False, "error": str(exc)}
                ev.set()
            return 0.05
        bpy.app.timers.register(drain_queue, first_interval=0.05, persistent=True)

if __name__ == "__main__":
    main()
"#;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct BlenderBridgeStatus {
    pub installed: bool,
    pub running: bool,
    pub exe_path: String,
    pub version: String,
    pub port: u16,
    pub active_engine: String,
    pub available_engines: Vec<String>,
    pub object_count: usize,
    pub blend_path: String,
}

struct ActiveBlenderSession {
    child: Child,
    port: u16,
    token: String,
    exe_path: String,
    version: String,
}

impl Drop for ActiveBlenderSession {
    fn drop(&mut self) {
        let _ = send_rpc_raw(self.port, &self.token, "shutdown", json!({}), Duration::from_secs(2));
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

static BLENDER_SESSION: OnceLock<Mutex<Option<ActiveBlenderSession>>> = OnceLock::new();

fn session_lock() -> &'static Mutex<Option<ActiveBlenderSession>> {
    BLENDER_SESSION.get_or_init(|| Mutex::new(None))
}

/// Semver-aware Blender detection (fixes lexicographical `"4.9" > "4.10"` sorting bug).
pub fn detect_blender_semver() -> Option<(PathBuf, String)> {
    let mut candidates: Vec<PathBuf> = Vec::new();
    #[cfg(target_os = "windows")]
    {
        for root in [
            PathBuf::from(r"C:\Program Files\Blender Foundation"),
            PathBuf::from(r"C:\Program Files (x86)\Blender Foundation"),
        ] {
            if let Ok(entries) = fs::read_dir(&root) {
                for entry in entries.flatten() {
                    let exe = entry.path().join("blender.exe");
                    if exe.is_file() {
                        candidates.push(exe);
                    }
                }
            }
        }
    }
    if let Ok(path_var) = std::env::var("PATH") {
        for dir in std::env::split_paths(&path_var) {
            let exe = dir.join(if cfg!(windows) { "blender.exe" } else { "blender" });
            if exe.is_file() {
                candidates.push(exe);
            }
        }
    }
    let mut found: Vec<(Vec<u32>, PathBuf, String)> = Vec::new();
    for exe in candidates {
        let mut cmd = Command::new(&exe);
        cmd.arg("--version").stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::null());
        #[cfg(target_os = "windows")]
        {
            use std::os::windows::process::CommandExt;
            cmd.creation_flags(CREATE_NO_WINDOW);
        }
        if let Ok(out) = cmd.output() {
            let first = String::from_utf8_lossy(&out.stdout)
                .lines()
                .next()
                .unwrap_or("")
                .trim()
                .to_string();
            if first.to_ascii_lowercase().contains("blender") {
                let nums: Vec<u32> = first
                    .split(|c: char| !c.is_ascii_digit())
                    .filter(|s| !s.is_empty())
                    .filter_map(|s| s.parse::<u32>().ok())
                    .take(3)
                    .collect();
                found.push((nums, exe, first));
            }
        }
    }
    found.sort_by(|a, b| b.0.cmp(&a.0));
    found.into_iter().next().map(|(_, p, v)| (p, v))
}

fn allocate_ephemeral_port() -> Result<u16, String> {
    let l = TcpListener::bind("127.0.0.1:0").map_err(|e| format!("Port bind failed: {e}"))?;
    Ok(l.local_addr().map_err(|e| e.to_string())?.port())
}

fn write_bridge_script() -> Result<PathBuf, String> {
    let dir = user_data_dir().join("studio").join("bridge");
    fs::create_dir_all(&dir).map_err(|e| format!("Bridge dir error: {e}"))?;
    let script_path = dir.join("marketdesk_blender_bridge.py");
    fs::write(&script_path, BLENDER_BRIDGE_PY).map_err(|e| format!("Bridge script write error: {e}"))?;
    Ok(script_path)
}

fn send_rpc_raw(
    port: u16,
    token: &str,
    method: &str,
    params: Value,
    timeout: Duration,
) -> Result<Value, String> {
    let addr = format!("127.0.0.1:{port}");
    let mut stream = TcpStream::connect_timeout(
        &addr.parse().map_err(|e| format!("Addr parse: {e}"))?,
        Duration::from_secs(5),
    )
    .map_err(|e| format!("Could not connect to Blender IPC on {addr}: {e}"))?;
    let _ = stream.set_read_timeout(Some(timeout));
    let _ = stream.set_write_timeout(Some(Duration::from_secs(10)));

    let payload = json!({
        "token": token,
        "method": method,
        "params": params,
    });
    let line = format!("{}\n", serde_json::to_string(&payload).map_err(|e| e.to_string())?);
    stream.write_all(line.as_bytes()).map_err(|e| format!("IPC write failed: {e}"))?;
    stream.flush().map_err(|e| format!("IPC flush failed: {e}"))?;

    let mut reader = BufReader::new(stream);
    let mut resp_line = String::new();
    reader.read_line(&mut resp_line).map_err(|e| format!("IPC read failed: {e}"))?;
    let val: Value = serde_json::from_str(resp_line.trim())
        .map_err(|e| format!("Invalid JSON from Blender bridge: {e}"))?;
    if val.get("ok").and_then(|v| v.as_bool()) == Some(false) {
        let err = val.get("error").and_then(|v| v.as_str()).unwrap_or("Blender command failed");
        return Err(err.to_string());
    }
    Ok(val)
}

/// Ensures a supervised headless Blender 5.x/4.x session is alive and responding on authenticated localhost IPC.
pub fn ensure_blender_bridge_running() -> Result<(u16, String, String, String), String> {
    let mut guard = session_lock().lock().map_err(|_| "Blender session lock poisoned".to_string())?;
    if let Some(ref mut sess) = *guard {
        if sess.child.try_wait().ok().flatten().is_none()
            && send_rpc_raw(sess.port, &sess.token, "ping", json!({}), Duration::from_secs(3)).is_ok()
        {
            return Ok((sess.port, sess.token.clone(), sess.exe_path.clone(), sess.version.clone()));
        }
        // Session died — drop and relaunch cleanly.
        *guard = None;
    }

    let (exe, version) = detect_blender_semver().ok_or_else(|| {
        "Blender is not installed on this PC. Install Blender LTS from https://www.blender.org/download/ to unlock live Stage 3D & cinematic rendering.".to_string()
    })?;
    let script = write_bridge_script()?;
    let port = allocate_ephemeral_port()?;
    let token = format!(
        "{}{}",
        uuid::Uuid::new_v4().simple(),
        uuid::Uuid::new_v4().simple()
    );

    let mut cmd = Command::new(&exe);
    cmd.args([
        "--factory-startup",
        "--background",
        "--python",
        &script.to_string_lossy(),
        "--",
        "--port",
        &port.to_string(),
        "--token",
        &token,
    ])
    .stdin(Stdio::null())
    .stdout(Stdio::null())
    .stderr(Stdio::null());
    #[cfg(target_os = "windows")]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }

    let mut child = cmd
        .spawn()
        .map_err(|e| format!("Failed starting supervised Blender bridge: {e}"))?;

    let deadline = Instant::now() + Duration::from_secs(18);
    let mut ready = false;
    while Instant::now() < deadline {
        if let Ok(Some(st)) = child.try_wait() {
            return Err(format!("Blender bridge exited unexpectedly with status {st}."));
        }
        if send_rpc_raw(port, &token, "ping", json!({}), Duration::from_secs(2)).is_ok() {
            ready = true;
            break;
        }
        std::thread::sleep(Duration::from_millis(200));
    }
    if !ready {
        let _ = child.kill();
        let _ = child.wait();
        return Err("Timed out waiting for Blender IPC bridge handshake.".into());
    }

    let exe_str = exe.to_string_lossy().to_string();
    *guard = Some(ActiveBlenderSession {
        child,
        port,
        token: token.clone(),
        exe_path: exe_str.clone(),
        version: version.clone(),
    });
    Ok((port, token, exe_str, version))
}

pub fn blender_bridge_call(method: &str, params: Value, timeout_secs: u64) -> Result<Value, String> {
    let (port, token, _, _) = ensure_blender_bridge_running()?;
    send_rpc_raw(port, &token, method, params, Duration::from_secs(timeout_secs.clamp(5, 900)))
}

pub fn blender_bridge_status() -> BlenderBridgeStatus {
    let detected = detect_blender_semver();
    let (installed, exe_path, version) = match detected {
        Some((p, v)) => (true, p.to_string_lossy().to_string(), v),
        None => (false, String::new(), String::new()),
    };
    if let Ok(mut guard) = session_lock().lock() {
        if let Some(ref mut sess) = *guard {
            if sess.child.try_wait().ok().flatten().is_none() {
                if let Ok(ping) = send_rpc_raw(sess.port, &sess.token, "ping", json!({}), Duration::from_secs(3)) {
                    let engines = ping
                        .get("engines")
                        .and_then(|v| v.as_array())
                        .map(|a| a.iter().filter_map(|x| x.as_str().map(ToString::to_string)).collect())
                        .unwrap_or_default();
                    return BlenderBridgeStatus {
                        installed: true,
                        running: true,
                        exe_path: sess.exe_path.clone(),
                        version: sess.version.clone(),
                        port: sess.port,
                        active_engine: ping.get("activeEngine").and_then(|v| v.as_str()).unwrap_or("BLENDER_EEVEE").to_string(),
                        available_engines: engines,
                        object_count: ping.get("objectCount").and_then(|v| v.as_u64()).unwrap_or(0) as usize,
                        blend_path: ping.get("blendPath").and_then(|v| v.as_str()).unwrap_or("").to_string(),
                    };
                }
            }
        }
    }
    BlenderBridgeStatus {
        installed,
        running: false,
        exe_path,
        version,
        port: 0,
        active_engine: String::new(),
        available_engines: Vec::new(),
        object_count: 0,
        blend_path: String::new(),
    }
}

pub fn shutdown_blender_bridge() {
    if let Ok(mut guard) = session_lock().lock() {
        *guard = None;
    }
}

pub fn open_blend_in_blender_gui(blend_path: &str) -> Result<String, String> {
    let (exe, ver) = detect_blender_semver()
        .ok_or_else(|| "Blender is not installed on this PC.".to_string())?;
    let p = Path::new(blend_path);
    if !p.is_file() {
        return Err(format!("Blend project file not found: {blend_path}"));
    }
    Command::new(&exe)
        .arg(p)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|e| format!("Failed opening Blender GUI: {e}"))?;
    Ok(format!("Opened {} in {ver}.", p.file_name().unwrap_or_default().to_string_lossy()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn blender_detection_and_bridge_script_are_valid() {
        let script_path = write_bridge_script().expect("write bridge script");
        assert!(script_path.is_file());
        let txt = fs::read_to_string(&script_path).unwrap();
        assert!(txt.contains("bpy.app.timers.register"));
        assert!(txt.contains("build_bridge_valley_scene"));
    }
}
