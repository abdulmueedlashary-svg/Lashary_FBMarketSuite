//! Local Creative Toolchain Auto-Detection & Silent BlendRelay Bridge (`studio_tools_bridge.rs`).
//! Detects installed Blender (including 4.x / 5.x!), FFmpeg, Node.js, and Sculta CLI silently,
//! and provides a zero-pop-up (`CREATE_NO_WINDOW`) Blender Python scene renderer (`BlendRelay`).

use std::fs;
use std::path::PathBuf;
use std::process::Command;

use base64::{engine::general_purpose::STANDARD as B64, Engine as _};
use serde::{Deserialize, Serialize};

use omniseller_core::constants::user_data_dir;

#[cfg(target_os = "windows")]
use std::os::windows::process::CommandExt;

#[cfg(target_os = "windows")]
const CREATE_NO_WINDOW: u32 = 0x08000000;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct StudioToolchainStatus {
    pub claude_cartoon_3d: bool,
    pub sculta_pbr_3d: bool,
    pub pixelcore_lit_2d: bool,
    pub make_the_film_motion: bool,
    pub blender_available: bool,
    pub blender_version: String,
    pub blender_path: String,
    pub ffmpeg_available: bool,
    pub ffmpeg_path: String,
    pub sculta_cli_available: bool,
    pub node_available: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct BlenderRenderOutcome {
    pub ok: bool,
    pub output_path: String,
    pub script_path: String,
    pub engine_used: String,
    pub preview_data_url: String,
    pub message: String,
}

/// Dynamically finds the newest installed `blender.exe` on Windows (4.x, 5.x, or PATH).
pub fn detect_local_blender_dynamic() -> Option<(PathBuf, String)> {
    let mut found: Vec<(String, PathBuf)> = Vec::new();
    let bases = [
        PathBuf::from(r"C:\Program Files\Blender Foundation"),
        PathBuf::from(r"C:\Program Files (x86)\Blender Foundation"),
    ];
    for base in bases {
        if let Ok(entries) = fs::read_dir(&base) {
            for entry in entries.flatten() {
                let dir = entry.path();
                if dir.is_dir() {
                    let exe = dir.join("blender.exe");
                    if exe.is_file() {
                        let name = dir
                            .file_name()
                            .and_then(|s| s.to_str())
                            .unwrap_or("Blender")
                            .to_string();
                        found.push((name, exe));
                    }
                }
            }
        }
    }
    // Sort descending so Blender 5.2 wins over Blender 4.5
    found.sort_by(|a, b| b.0.cmp(&a.0));
    if let Some((ver, path)) = found.into_iter().next() {
        return Some((path, ver));
    }

    if let Some(p) = find_on_path("blender") {
        return Some((p, "Blender (PATH)".into()));
    }
    None
}

fn find_on_path(bin: &str) -> Option<PathBuf> {
    let path_var = std::env::var_os("PATH")?;
    for dir in std::env::split_paths(&path_var) {
        for ext in ["exe", "cmd", "bat", ""] {
            let candidate = if ext.is_empty() {
                dir.join(bin)
            } else {
                dir.join(format!("{bin}.{ext}"))
            };
            if candidate.is_file() {
                return Some(candidate);
            }
        }
    }
    None
}

pub fn detect_local_ffmpeg_dynamic() -> Option<PathBuf> {
    let bundled = user_data_dir().join("bin").join("ffmpeg.exe");
    if bundled.is_file() {
        return Some(bundled);
    }
    if let Some(p) = find_on_path("ffmpeg") {
        return Some(p);
    }
    let extra = [
        PathBuf::from(r"C:\ffmpeg\bin\ffmpeg.exe"),
        PathBuf::from(r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"),
    ];
    for c in extra {
        if c.is_file() {
            return Some(c);
        }
    }
    None
}

pub fn inspect_studio_toolchain() -> StudioToolchainStatus {
    let blender = detect_local_blender_dynamic();
    let ffmpeg = detect_local_ffmpeg_dynamic();
    let sculta = find_on_path("sculta").is_some();
    let node = find_on_path("node").is_some();
    StudioToolchainStatus {
        claude_cartoon_3d: true,
        sculta_pbr_3d: true,
        pixelcore_lit_2d: true,
        make_the_film_motion: true,
        blender_available: blender.is_some(),
        blender_version: blender.as_ref().map(|(_, v)| v.clone()).unwrap_or_default(),
        blender_path: blender
            .as_ref()
            .map(|(p, _)| p.to_string_lossy().to_string())
            .unwrap_or_default(),
        ffmpeg_available: ffmpeg.is_some(),
        ffmpeg_path: ffmpeg
            .as_ref()
            .map(|p| p.to_string_lossy().to_string())
            .unwrap_or_default(),
        sculta_cli_available: sculta,
        node_available: node,
    }
}

fn hex_to_linear_rgb(hex: &str) -> (f32, f32, f32) {
    let clean = hex.trim().trim_start_matches('#');
    let full = if clean.len() == 3 {
        clean.chars().flat_map(|c| [c, c]).collect::<String>()
    } else {
        clean.chars().take(6).collect::<String>()
    };
    let v = u32::from_str_radix(&full, 16).unwrap_or(0x10B981);
    let s2l = |u: u8| -> f32 {
        let s = (u as f32) / 255.0;
        if s <= 0.04045 {
            s / 12.92
        } else {
            ((s + 0.055) / 1.055).powf(2.4)
        }
    };
    (s2l(((v >> 16) & 0xFF) as u8), s2l(((v >> 8) & 0xFF) as u8), s2l((v & 0xFF) as u8))
}

/// Silently executes a real headless Blender 4.x/5.x render (`BlendRelay`) using Jolteon 3-point
/// studio lighting and saves a crisp HD PNG directly into MarketDesk's Creator Library!
pub fn render_blender_studio_still(
    title: &str,
    prompt: &str,
    niche: &str,
    aspect_ratio: &str,
    accent_hex: &str,
) -> Result<BlenderRenderOutcome, String> {
    let Some((blender_exe, blender_ver)) = detect_local_blender_dynamic() else {
        return Err(
            "Blender is not installed on this PC. The built-in Three.js 3D & Cartoon engines work with zero setup."
                .into(),
        );
    };

    let exports_dir = user_data_dir().join("creator_studio").join("exports");
    let _ = fs::create_dir_all(&exports_dir);
    let safe: String = title
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() { c } else { '_' })
        .take(36)
        .collect();
    let stamp = chrono::Utc::now().format("%Y%m%d_%H%M%S");
    let base_name = format!("blendrelay_{}_{}", if safe.is_empty() { "scene" } else { &safe }, stamp);
    let out_png = exports_dir.join(format!("{base_name}.png"));
    let script_path = exports_dir.join(format!("{base_name}.py"));

    let (res_x, res_y) = match aspect_ratio {
        "16:9" => (1280, 720),
        "1:1" => (960, 960),
        _ => (720, 1280),
    };
    let (ar, ag, ab) = hex_to_linear_rgb(accent_hex);
    let lower = format!("{title} {prompt} {niche}").to_ascii_lowercase();
    let has_word = |w: &str| {
        lower
            .split(|c: char| !c.is_ascii_alphanumeric())
            .any(|tok| tok == w)
    };
    let subject_kind = if has_word("madara")
        || has_word("uchiha")
        || has_word("naruto")
        || has_word("sasuke")
        || has_word("goku")
        || has_word("anime")
        || has_word("warrior")
        || has_word("samurai")
        || has_word("shinobi")
        || has_word("ninja")
        || has_word("knight")
        || has_word("hero")
        || has_word("soldier")
        || has_word("character")
        || has_word("roman")
    {
        "warrior"
    } else if has_word("phone") || has_word("iphone") || has_word("smartphone") {
        "phone"
    } else if has_word("coffee") || has_word("mug") || has_word("cafe") || has_word("espresso") {
        "mug"
    } else if has_word("gear") || has_word("gears") || has_word("sculta") || has_word("engine") {
        "gears"
    } else if has_word("car") || has_word("sedan") || has_word("coupe") || has_word("suv") || has_word("vehicle") {
        "car"
    } else if has_word("headphone") || has_word("headphones") || has_word("audio") {
        "headphones"
    } else if has_word("rocket") || has_word("spaceship") || has_word("drone") || has_word("jet") {
        "spaceship"
    } else {
        "sculpt"
    };

    let out_escaped = out_png.to_string_lossy().replace('\\', "/");
    let py_script = format!(
        r#"import bpy, math

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Prefer EEVEE Next / EEVEE for fast studio look-dev; fallback cleanly to Cycles CPU
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'CYCLES'):
    try:
        scene.render.engine = eng
        break
    except Exception:
        pass

scene.render.resolution_x = {res_x}
scene.render.resolution_y = {res_y}
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = r"{out_escaped}"

# Dark neutral editorial cyclorama world
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.015, 0.018, 0.026, 1.0)
    bg.inputs[1].default_value = 0.8

def make_mat(name, col, metallic=0.2, roughness=0.35, emission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission > 0.0 and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (col[0], col[1], col[2], 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission
    return m

m_floor = make_mat("Floor", (0.04, 0.045, 0.06), 0.35, 0.28)
m_ped = make_mat("Pedestal", (0.08, 0.095, 0.13), 0.82, 0.24)
m_metal = make_mat("Metal", (0.68, 0.74, 0.82), 0.92, 0.20)
m_accent = make_mat("Accent", ({ar:.4}, {ag:.4}, {ab:.4}), 0.65, 0.26)
m_glow = make_mat("GlowRing", ({ar:.4}, {ag:.4}, {ab:.4}), 0.2, 0.2, 2.2)

# Studio floor + turntable pedestal (smooth shaded)
bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=14.0, depth=0.3, location=(0, 0, -0.15))
bpy.ops.object.shade_smooth()
bpy.context.active_object.data.materials.append(m_floor)

bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=2.3, depth=0.35, location=(0, 0, 0.175))
bpy.ops.object.shade_smooth()
bpy.context.active_object.data.materials.append(m_ped)

bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=24, major_radius=2.32, minor_radius=0.03, location=(0, 0, 0.35))
bpy.ops.object.shade_smooth()
bpy.context.active_object.data.materials.append(m_glow)

kind = "{subject_kind}"
if kind == "warrior":
    # Stylized Anime Warrior / Shinobi Armored Bust + Crimson Armor + Glowing Eyes + Energy Halo + Katana
    m_armor = make_mat("CrimsonArmor", (0.58, 0.05, 0.08), 0.72, 0.24)
    m_obsidian = make_mat("Obsidian", (0.04, 0.045, 0.06), 0.45, 0.32)
    m_skin = make_mat("Skin", (0.86, 0.72, 0.62), 0.05, 0.45)
    m_eye = make_mat("CrimsonEye", (0.98, 0.08, 0.12), 0.1, 0.1, 4.5)
    # Armored torso & layered chest plates
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.72, depth=1.35, location=(0, 0, 1.05))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.scale = (1.15, 0.72, 1.0)
    bpy.context.active_object.data.materials.append(m_obsidian)
    for pz in (0.78, 1.12, 1.46):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.35, pz))
        o = bpy.context.active_object
        o.scale = (1.32, 0.28, 0.26)
        o.data.materials.append(m_armor)
    # Twin shoulder pauldrons
    for sx in (-1.02, 1.02):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, -0.05, 1.58), rotation=(0.0, sx * 0.32, 0.0))
        o = bpy.context.active_object
        o.scale = (0.55, 0.76, 0.36)
        o.data.materials.append(m_armor)
    # Sculpted head + glowing crimson eyes
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=0.46, location=(0, -0.04, 2.22))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.scale = (0.92, 0.96, 1.08)
    bpy.context.active_object.data.materials.append(m_skin)
    for ex in (-0.16, 0.16):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.065, location=(ex, -0.45, 2.26))
        bpy.ops.object.shade_smooth()
        bpy.context.active_object.data.materials.append(m_eye)
    # Spiky dramatic wild hair silhouette
    for (hx, hy, hz, rx, ry, rz, sx, sz) in [
        (0.0, 0.24, 2.42, 0.45, 0.0, 0.0, 0.52, 0.95),
        (-0.38, 0.18, 2.34, 0.3, 0.45, 0.2, 0.36, 0.88),
        (0.38, 0.18, 2.34, 0.3, -0.45, -0.2, 0.36, 0.88),
        (-0.52, 0.15, 1.98, 0.2, 0.62, 0.1, 0.32, 0.95),
        (0.52, 0.15, 1.98, 0.2, -0.62, -0.1, 0.32, 0.95),
        (0.0, 0.36, 1.85, 0.55, 0.0, 0.0, 0.65, 1.15),
    ]:
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=sx, radius2=0.04, depth=sz, location=(hx, hy, hz), rotation=(rx, ry, rz))
        bpy.ops.object.shade_smooth()
        bpy.context.active_object.data.materials.append(m_obsidian)
    # Diagonal steel katana blade + crimson aura halo
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.65, 0.48, 1.85), rotation=(0.1, -0.58, 0.12))
    blade = bpy.context.active_object
    blade.scale = (0.09, 0.04, 2.85)
    blade.data.materials.append(m_metal)
    bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=24, major_radius=1.62, minor_radius=0.04, location=(0, 0.55, 1.95), rotation=(math.pi/2, 0.12, 0.0))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.data.materials.append(m_eye)
elif kind == "mug":
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=0.82, depth=1.5, location=(0, 0, 1.15))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.data.materials.append(m_accent)
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=24, major_radius=0.45, minor_radius=0.1, location=(0.82, 0, 1.15), rotation=(math.pi/2, 0, 0))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.data.materials.append(m_accent)
elif kind == "phone":
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 1.85), rotation=(0.08, 0, -0.35))
    obj = bpy.context.active_object
    obj.scale = (1.35, 0.16, 2.7)
    obj.data.materials.append(m_metal)
elif kind == "car":
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.92), rotation=(0, 0, -0.25))
    o = bpy.context.active_object
    o.scale = (2.8, 1.25, 0.56)
    o.data.materials.append(m_accent)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.12, 0, 1.38), rotation=(0, 0, -0.25))
    c = bpy.context.active_object
    c.scale = (1.5, 1.05, 0.44)
    c.data.materials.append(m_metal)
elif kind == "headphones":
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=20, major_radius=1.02, minor_radius=0.09, location=(0, 0, 1.65), rotation=(math.pi/2, 0, 0))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.data.materials.append(m_metal)
    for ex in (-1.0, 1.0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.42, depth=0.32, location=(ex, 0, 1.35), rotation=(0, math.pi/2, 0))
        bpy.ops.object.shade_smooth()
        bpy.context.active_object.data.materials.append(m_accent)
elif kind == "spaceship":
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.65, radius2=0.06, depth=2.6, location=(0, 0, 1.75), rotation=(0.25, 0.15, 0))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.data.materials.append(m_metal)
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=20, major_radius=1.15, minor_radius=0.07, location=(0, 0, 1.25), rotation=(0.25, 0.15, 0))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.data.materials.append(m_accent)
elif kind == "gears":
    for idx, (gx, gy, r, mat) in enumerate([(-0.65, 0, 0.95, m_metal), (0.85, 0.15, 0.72, m_accent)]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=0.32, location=(gx, gy, 1.45), rotation=(math.pi/2, 0, 0))
        bpy.ops.object.shade_smooth()
        bpy.context.active_object.data.materials.append(mat)
else:
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.95, location=(0, 0, 1.55))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.data.materials.append(m_accent)
    bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=24, major_radius=1.55, minor_radius=0.06, location=(0, 0, 1.55), rotation=(1.05, 0.3, 0.4))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.data.materials.append(m_metal)

# Jolteon 3-Point Studio Lighting (Key + Cool Fill + Accent Rim)
def add_light(name, kind, loc, rot, energy, color, size=2.0):
    ld = bpy.data.lights.new(name=name, type=kind)
    ld.energy = energy
    ld.color = color
    if kind == 'AREA':
        ld.size = size
    lo = bpy.data.objects.new(name=name, object_data=ld)
    lo.location = loc
    lo.rotation_euler = rot
    scene.collection.objects.link(lo)

add_light("KeyLight", 'AREA', (-4.5, -4.2, 5.2), (0.92, 0.0, -0.78), 320.0, (1.0, 0.95, 0.88), 3.2)
add_light("FillLight", 'AREA', (5.0, -3.5, 3.0), (1.15, 0.0, 0.85), 110.0, (0.76, 0.86, 1.0), 4.0)
add_light("RimLight", 'AREA', (0.5, 5.2, 3.8), (1.1, 0.0, 3.05), 240.0, ({ar:.4}, {ag:.4}, {ab:.4}), 2.5)

# Camera framing
cam_data = bpy.data.cameras.new("StudioCam")
cam_data.lens = 45.0
cam_obj = bpy.data.objects.new("StudioCam", cam_data)
cam_obj.location = (3.8, -5.6, 2.75)
direction = (-cam_obj.location[0], -cam_obj.location[1], 1.35 - cam_obj.location[2])
import mathutils
cam_obj.rotation_euler = mathutils.Vector(direction).to_track_quat('-Z', 'Y').to_euler()
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

bpy.ops.render.render(write_still=True)
"#
    );

    fs::write(&script_path, py_script).map_err(|e| format!("Failed writing Blender script: {e}"))?;

    let mut cmd = Command::new(&blender_exe);
    cmd.args([
        "--background",
        "--factory-startup",
        "--python",
        &script_path.to_string_lossy(),
    ]);
    #[cfg(target_os = "windows")]
    cmd.creation_flags(CREATE_NO_WINDOW);

    let output = cmd
        .output()
        .map_err(|e| format!("Failed launching {blender_ver}: {e}"))?;

    if !out_png.is_file() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        let tail: String = stderr.chars().rev().take(240).collect::<String>().chars().rev().collect();
        return Err(format!("{blender_ver} render did not produce PNG output. {tail}"));
    }

    let bytes = fs::read(&out_png).map_err(|e| format!("Could not read rendered PNG: {e}"))?;
    let data_url = format!("data:image/png;base64,{}", B64.encode(&bytes));

    Ok(BlenderRenderOutcome {
        ok: true,
        output_path: out_png.to_string_lossy().to_string(),
        script_path: script_path.to_string_lossy().to_string(),
        engine_used: blender_ver.clone(),
        preview_data_url: data_url,
        message: format!("Rendered studio frame cleanly with {blender_ver}."),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reports_built_in_engines_always_ready() {
        let st = inspect_studio_toolchain();
        assert!(st.claude_cartoon_3d);
        assert!(st.sculta_pbr_3d);
        assert!(st.pixelcore_lit_2d);
        assert!(st.make_the_film_motion);
    }
}
