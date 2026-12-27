use std::collections::HashSet;
use std::path::Path;

use rand::seq::{IndexedRandom, SliceRandom};
use walkdir::WalkDir;

use omniseller_core::Database;

const VALID_EXTENSIONS: &[&str] = &[".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".mp4", ".mov", ".m4v", ".webm"];

pub fn scan_image_folder(folder: &str) -> Vec<String> {
    let root = Path::new(folder.trim());
    if !root.is_dir() {
        return Vec::new();
    }
    let mut files = Vec::new();
    for entry in WalkDir::new(root).follow_links(false).into_iter().filter_map(Result::ok) {
        if !entry.file_type().is_file() {
            continue;
        }
        let ext = entry
            .path()
            .extension()
            .and_then(|e| e.to_str())
            .map(|e| format!(".{}", e.to_ascii_lowercase()))
            .unwrap_or_default();
        if VALID_EXTENSIONS.contains(&ext.as_str()) {
            files.push(entry.path().to_string_lossy().replace('\\', "/"));
        }
    }
    files.sort();
    files
}

pub fn allocate_images(
    image_pool: &[String],
    listing_count: usize,
    images_per_listing: usize,
    strategy: &str,
) -> Vec<Vec<String>> {
    if listing_count == 0 {
        return Vec::new();
    }
    let mut pool: Vec<String> = image_pool
        .iter()
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .collect();
    if pool.is_empty() {
        return vec![Vec::new(); listing_count];
    }

    let strat = strategy.trim().to_ascii_lowercase();
    let all_in_each = matches!(
        strat.as_str(),
        "all_in_each" | "all" | "all_photos" | "all_pictures" | "all in each" | "all photos in every ad" | "all_in_every_ad"
    ) || (strat.contains("all") && (strat.contains("each") || strat.contains("every")));

    if all_in_each {
        let cap = pool.len().min(10);
        return vec![pool[..cap].to_vec(); listing_count];
    }

    if strat == "random" {
        let mut rng = rand::rng();
        pool.shuffle(&mut rng);
    }

    let len = pool.len();
    let per_item = images_per_listing.clamp(1, 10).min(len);
    (0..listing_count)
        .map(|listing_idx| {
            (0..per_item)
                .map(|slot| {
                    let g_idx = (listing_idx * per_item + slot) % len;
                    pool[g_idx].clone()
                })
                .collect()
        })
        .collect()
}

pub fn allocate_descriptions(
    descriptions: &[String],
    listing_count: usize,
    fallback: &str,
    strategy: &str,
) -> Vec<String> {
    let clean: Vec<String> = descriptions
        .iter()
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .collect();
    if clean.is_empty() {
        return vec![fallback.trim().to_string(); listing_count];
    }
    let strat = strategy.trim().to_ascii_lowercase();
    let mut rng = rand::rng();
    (0..listing_count)
        .map(|i| {
            if strat == "random" {
                clean.choose(&mut rng).cloned().unwrap_or_default()
            } else if strat == "per_listing" || strat == "per-listing" {
                clean.get(i).cloned().unwrap_or_else(|| fallback.trim().to_string())
            } else {
                clean[i % clean.len()].clone()
            }
        })
        .collect()
}

pub fn allocate_tags(tags_pool: &[String], listing_count: usize, strategy: &str) -> Vec<Vec<String>> {
    let mut seen = HashSet::new();
    let mut normalized = Vec::new();
    for raw in tags_pool {
        let clean = raw.trim().trim_start_matches('#').trim().to_string();
        if clean.len() >= 2 && seen.insert(clean.to_ascii_lowercase()) {
            normalized.push(clean);
            if normalized.len() >= 20 {
                break;
            }
        }
    }
    if normalized.is_empty() {
        return vec![Vec::new(); listing_count];
    }
    let strat = strategy.trim().to_ascii_lowercase();
    if strat == "all" {
        return vec![normalized.into_iter().take(18).collect(); listing_count];
    }
    (0..listing_count)
        .map(|i| vec![normalized[i % normalized.len()].clone()])
        .collect()
}

pub fn allocate_locations(db: &Database, entries: &[String], listing_count: usize) -> Vec<String> {
    let mut expanded = Vec::new();
    let mut seen = HashSet::new();
    for raw in entries {
        let clean = raw.trim();
        if clean.is_empty() {
            continue;
        }
        let state_code = clean
            .strip_prefix("US-")
            .or_else(|| clean.strip_prefix("us-"))
            .unwrap_or(clean)
            .trim();
        if state_code.len() == 2 && state_code.chars().all(|c| c.is_ascii_alphabetic()) {
            let cities = db.get_top_cities_for_state(state_code, listing_count.max(30));
            for c in cities {
                if seen.insert(c.to_ascii_lowercase()) {
                    expanded.push(c);
                }
            }
        } else if seen.insert(clean.to_ascii_lowercase()) {
            expanded.push(clean.to_string());
        }
    }
    if expanded.is_empty() {
        expanded.push("Dallas, TX".to_string());
    }
    (0..listing_count)
        .map(|i| expanded[i % expanded.len()].clone())
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn allocates_round_robin_images_tags_and_descriptions() {
        let imgs = vec!["a.jpg".into(), "b.jpg".into(), "c.jpg".into()];
        let alloc = allocate_images(&imgs, 3, 2, "sequential");
        assert_eq!(alloc[0], vec!["a.jpg", "b.jpg"]);
        assert_eq!(alloc[1], vec!["c.jpg", "a.jpg"]);
        // Never duplicate within a single listing even if requested > pool size
        let capped = allocate_images(&imgs, 2, 10, "sequential");
        assert_eq!(capped[0].len(), 3);

        let tags = allocate_tags(&["#Oak".into(), "oak".into(), "#Desk".into(), "a".into()], 2, "all");
        assert_eq!(tags[0], vec!["Oak", "Desk"]);

        let descs = allocate_descriptions(&["One".into(), "Two".into()], 3, "", "rotate");
        assert_eq!(descs, vec!["One", "Two", "One"]);
    }
}
