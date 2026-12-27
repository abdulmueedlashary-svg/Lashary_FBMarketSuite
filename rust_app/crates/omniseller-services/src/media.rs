use std::collections::HashMap;
use std::fs;
use std::io::Read;
use std::path::PathBuf;

use image::imageops::FilterType;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

use omniseller_core::constants::user_data_dir;
use omniseller_core::security::validate_local_path;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DuplicateGroup {
    pub sha256: String,
    pub size_bytes: u64,
    pub files: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DuplicateScanReport {
    pub scanned_files: usize,
    pub duplicate_groups: Vec<DuplicateGroup>,
    pub duplicate_count: usize,
    pub reclaimable_bytes: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ImageVariationResult {
    pub output_dir: String,
    pub created_files: Vec<String>,
    pub count: usize,
}

/// Scans a local folder in pure Rust using SHA-256 hashing over image files.
pub fn scan_duplicate_images(folder_path: &str) -> Result<DuplicateScanReport, String> {
    let dir = validate_local_path(folder_path, "Images folder", None, true)?;
    if !dir.is_dir() {
        return Err("Selected path is not a folder.".to_string());
    }

    let mut by_size: HashMap<u64, Vec<PathBuf>> = HashMap::new();
    let mut scanned = 0usize;

    for entry in walkdir::WalkDir::new(&dir).into_iter().filter_map(Result::ok) {
        if !entry.file_type().is_file() {
            continue;
        }
        let ext = entry
            .path()
            .extension()
            .and_then(|e| e.to_str())
            .map(str::to_ascii_lowercase)
            .unwrap_or_default();
        if !matches!(ext.as_str(), "jpg" | "jpeg" | "png" | "webp" | "bmp") {
            continue;
        }
        if let Ok(meta) = entry.metadata() {
            scanned += 1;
            by_size.entry(meta.len()).or_default().push(entry.into_path());
        }
    }

    let mut by_hash: HashMap<String, (u64, Vec<String>)> = HashMap::new();
    for (size, paths) in by_size {
        if paths.len() < 2 {
            continue;
        }
        for path in paths {
            if let Ok(mut file) = fs::File::open(&path) {
                let mut hasher = Sha256::new();
                let mut buf = [0u8; 65_536];
                let mut read_ok = true;
                loop {
                    match file.read(&mut buf) {
                        Ok(0) => break,
                        Ok(n) => hasher.update(&buf[..n]),
                        Err(_) => {
                            read_ok = false;
                            break;
                        }
                    }
                }
                if read_ok {
                    let hash = format!("{:x}", hasher.finalize());
                    by_hash
                        .entry(hash)
                        .or_insert_with(|| (size, Vec::new()))
                        .1
                        .push(path.display().to_string());
                }
            }
        }
    }

    let mut groups = Vec::new();
    let mut duplicate_count = 0usize;
    let mut reclaimable_bytes = 0u64;

    for (sha256, (size_bytes, files)) in by_hash {
        if files.len() > 1 {
            let extra = files.len() - 1;
            duplicate_count += extra;
            reclaimable_bytes += size_bytes * extra as u64;
            groups.push(DuplicateGroup {
                sha256,
                size_bytes,
                files,
            });
        }
    }

    Ok(DuplicateScanReport {
        scanned_files: scanned,
        duplicate_groups: groups,
        duplicate_count,
        reclaimable_bytes,
    })
}

/// Generates `count` unique pixel-level variations (EXIF stripped, micro-crop + brightness shift)
/// of a local photo so multi-city Marketplace uploads avoid duplicate image hash checks.
pub fn generate_image_variations(
    source_image: &str,
    count: usize,
    output_dir: Option<&str>,
) -> Result<ImageVariationResult, String> {
    generate_image_variations_with_watermark(source_image, count, output_dir, None)
}

/// Anti-Detect Image Maker v2: strips EXIF, alters pixel hashes per copy, and optionally burns
/// a crisp semi-transparent brand badge watermark in the bottom-right corner.
pub fn generate_image_variations_with_watermark(
    source_image: &str,
    count: usize,
    output_dir: Option<&str>,
    watermark_text: Option<&str>,
) -> Result<ImageVariationResult, String> {
    let src = validate_local_path(
        source_image,
        "Source image",
        Some(&[".jpg", ".jpeg", ".png", ".webp"]),
        true,
    )?;
    let out_root = match output_dir {
        Some(dir) if !dir.trim().is_empty() => validate_local_path(dir, "Output folder", None, false)?,
        _ => user_data_dir().join("generated_variations"),
    };
    fs::create_dir_all(&out_root).map_err(|e| format!("Failed creating output dir: {e}"))?;

    let img = image::open(&src).map_err(|e| format!("Could not decode source image: {e}"))?;
    let w = img.width().max(32);
    let h = img.height().max(32);
    let stem = src
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("listing");

    let n = count.clamp(1, 50);
    let wm_clean = watermark_text
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(|s| s.chars().take(28).collect::<String>());
    let mut created_files = Vec::with_capacity(n);

    const BRIGHT_DELTAS: [i32; 10] = [-5, -4, -3, -2, -1, 1, 2, 3, 4, 5];
    for idx in 0..n {
        let trim = ((idx % 5) as u32) + 1;
        let crop_w = w.saturating_sub(trim * 2).max(16);
        let crop_h = h.saturating_sub(trim * 2).max(16);
        let cropped = img.crop_imm(trim, trim, crop_w, crop_h);
        let resized = cropped.resize_exact(w, h, FilterType::Triangle);
        let bright_delta = BRIGHT_DELTAS[(idx / 5) % BRIGHT_DELTAS.len()];
        let mut rgb = resized.brighten(bright_delta).to_rgb8();

        if let Some(ref text) = wm_clean {
            stamp_brand_watermark(&mut rgb, text);
        }

        let dest: PathBuf = out_root.join(format!("{stem}_var_{:02}.jpg", idx + 1));
        rgb.save(&dest)
            .map_err(|e| format!("Failed saving {}: {e}", dest.display()))?;
        created_files.push(dest.display().to_string());
    }

    Ok(ImageVariationResult {
        output_dir: out_root.display().to_string(),
        count: created_files.len(),
        created_files,
    })
}

fn glyph_5x7(ch: char) -> [u8; 7] {
    match ch.to_ascii_uppercase() {
        'A' => [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
        'B' => [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
        'C' => [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E],
        'D' => [0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C],
        'E' => [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
        'F' => [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
        'G' => [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F],
        'H' => [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
        'I' => [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
        'J' => [0x07, 0x02, 0x02, 0x02, 0x12, 0x12, 0x0C],
        'K' => [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
        'L' => [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
        'M' => [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
        'N' => [0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11],
        'O' => [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
        'P' => [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
        'Q' => [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
        'R' => [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
        'S' => [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
        'T' => [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
        'U' => [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
        'V' => [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
        'W' => [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
        'X' => [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
        'Y' => [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
        'Z' => [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
        '0' => [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
        '1' => [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
        '2' => [0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F],
        '3' => [0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E],
        '4' => [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
        '5' => [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
        '6' => [0x0E, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x0E],
        '7' => [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
        '8' => [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
        '9' => [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x1C],
        '-' => [0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00],
        '.' => [0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C],
        '+' => [0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00],
        '$' => [0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04],
        _ => [0x00; 7],
    }
}

fn stamp_brand_watermark(img: &mut image::RgbImage, text: &str) {
    let (w, h) = img.dimensions();
    if w < 64 || h < 32 {
        return;
    }
    let scale = (w / 320).clamp(1, 3);
    let chars: Vec<char> = text.chars().collect();
    let text_w = (chars.len() as u32) * (6 * scale);
    let text_h = 7 * scale;
    let pad_x = 8 * scale;
    let pad_y = 5 * scale;
    let box_w = (text_w + pad_x * 2).min(w.saturating_sub(8));
    let box_h = (text_h + pad_y * 2).min(h.saturating_sub(8));
    let x0 = w.saturating_sub(box_w + 8);
    let y0 = h.saturating_sub(box_h + 8);

    // Semi-transparent obsidian backing pill
    for y in y0..(y0 + box_h).min(h) {
        for x in x0..(x0 + box_w).min(w) {
            let p = img.get_pixel_mut(x, y);
            p[0] = ((p[0] as u16 * 40 + 14 * 60) / 100) as u8;
            p[1] = ((p[1] as u16 * 40 + 16 * 60) / 100) as u8;
            p[2] = ((p[2] as u16 * 40 + 23 * 60) / 100) as u8;
        }
    }
    // Crisp white glyph text
    for (ci, ch) in chars.iter().enumerate() {
        let rows = glyph_5x7(*ch);
        let gx = x0 + pad_x + (ci as u32) * (6 * scale);
        for (ry, bits) in rows.iter().enumerate() {
            for rx in 0..5u32 {
                if (bits >> (4 - rx)) & 1 == 1 {
                    for sy in 0..scale {
                        for sx in 0..scale {
                            let px = gx + rx * scale + sx;
                            let py = y0 + pad_y + (ry as u32) * scale + sy;
                            if px < x0 + box_w && py < y0 + box_h && px < w && py < h {
                                img.put_pixel(px, py, image::Rgb([248, 250, 252]));
                            }
                        }
                    }
                }
            }
        }
    }
}
