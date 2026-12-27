use std::collections::{BTreeSet, HashMap};
use std::sync::OnceLock;

use rand::seq::IndexedRandom;
use regex::Regex;
use serde::{Deserialize, Serialize};

const POLICY_FLAGGED_WORDS: &[&str] = &[
    "replica",
    "counterfeit",
    "fake",
    "copy",
    "first copy",
    "1st copy",
    "gun",
    "weapon",
    "ammo",
    "cbd",
    "tobacco",
    "vape",
    "nicotine",
    "prescription",
    "medical",
    "cashapp",
    "venmo",
    "wire transfer",
    "western union",
    "gift card",
    "crypto",
    "bitcoin",
];

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ListingQualityScore {
    pub score: i32,
    pub grade: String,
    pub warnings: Vec<String>,
    pub suggestions: Vec<String>,
    pub flagged_words: Vec<String>,
}

/// Recursively resolves nested Spintax `{A|B|C}` expressions.
pub fn spin_once(template: &str) -> String {
    let re = spintax_regex();
    let mut current = template.to_string();
    let mut rng = rand::rng();
    for _ in 0..20 {
        if !current.contains('{') || !current.contains('}') {
            break;
        }
        let next = re
            .replace_all(&current, |caps: &regex::Captures| {
                let choices: Vec<&str> = caps[1].split('|').collect();
                choices.choose(&mut rng).copied().unwrap_or("").to_string()
            })
            .into_owned();
        if next == current {
            break;
        }
        current = next;
    }
    current
}

pub fn spin_variations(template: &str, count: usize) -> Vec<String> {
    let target = count.clamp(1, 200);
    let mut set = BTreeSet::new();
    for _ in 0..(target * 8) {
        let s = spin_once(template).trim().to_string();
        if !s.is_empty() {
            set.insert(s);
            if set.len() >= target {
                break;
            }
        }
    }
    set.into_iter().collect()
}

pub fn to_fancy_font(text: &str, style: &str) -> String {
    let table = match style.to_ascii_lowercase().as_str() {
        "italic" => font_italic(),
        "monospace" | "mono" => font_monospace(),
        _ => font_bold(),
    };
    text.chars()
        .map(|ch| table.get(&ch).copied().unwrap_or(ch))
        .collect()
}

pub fn all_fancy_fonts(text: &str) -> HashMap<String, String> {
    let mut out = HashMap::new();
    out.insert("bold".into(), to_fancy_font(text, "bold"));
    out.insert("italic".into(), to_fancy_font(text, "italic"));
    out.insert("monospace".into(), to_fancy_font(text, "monospace"));
    out
}

fn policy_word_regexes() -> &'static [(&'static str, Regex)] {
    static RES: OnceLock<Vec<(&'static str, Regex)>> = OnceLock::new();
    RES.get_or_init(|| {
        POLICY_FLAGGED_WORDS
            .iter()
            .filter_map(|&word| {
                let pat = format!(r"(?i)\b{}\b", regex::escape(word));
                Regex::new(&pat).ok().map(|re| (word, re))
            })
            .collect()
    })
}

pub fn score_listing_content(title: &str, description: &str, price: &str) -> ListingQualityScore {
    let mut score = 100i32;
    let mut warnings = Vec::new();
    let mut suggestions = Vec::new();
    let mut flagged = Vec::new();

    let t = title.trim();
    let d = description.trim();
    let title_chars = t.chars().count();
    let desc_chars = d.chars().count();
    if title_chars < 8 {
        score -= 25;
        warnings.push("Title is too short; buyers search descriptive keywords.".into());
    } else if title_chars > 95 {
        score -= 10;
        warnings.push("Title is long and may truncate on mobile Marketplace cards.".into());
    }

    if desc_chars < 30 {
        score -= 20;
        suggestions.push("Add 2-3 clear sentences on condition, dimensions, and pickup details.".into());
    }

    if price.trim().is_empty() {
        score -= 10;
        warnings.push("Price is empty.".into());
    }

    let combined = format!("{t} {d}");
    for (word, re) in policy_word_regexes() {
        if re.is_match(&combined) {
            flagged.push((*word).to_string());
            score -= 18;
        }
    }
    if !flagged.is_empty() {
        warnings.push(format!("Policy-sensitive terms found: {}", flagged.join(", ")));
    }

    let clamped = score.clamp(0, 100);
    let grade = match clamped {
        90..=100 => "A+",
        75..=89 => "A",
        60..=74 => "B",
        40..=59 => "C",
        _ => "Risk",
    }
    .to_string();

    ListingQualityScore {
        score: clamped,
        grade,
        warnings,
        suggestions,
        flagged_words: flagged,
    }
}

fn spintax_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"\{([^{}]+)\}").unwrap())
}

fn map_from_ranges(pairs: &[(char, char, u32)]) -> HashMap<char, char> {
    let mut m = HashMap::new();
    for &(start_ascii, end_ascii, start_unicode) in pairs {
        for (offset, ch) in (start_ascii..=end_ascii).enumerate() {
            if let Some(mapped) = char::from_u32(start_unicode + offset as u32) {
                m.insert(ch, mapped);
            }
        }
    }
    m
}

fn font_bold() -> &'static HashMap<char, char> {
    static MAP: OnceLock<HashMap<char, char>> = OnceLock::new();
    MAP.get_or_init(|| {
        map_from_ranges(&[
            ('A', 'Z', 0x1D5D4), // Sans-Serif Bold A-Z
            ('a', 'z', 0x1D5EE), // Sans-Serif Bold a-z
            ('0', '9', 0x1D7EC), // Sans-Serif Bold 0-9
        ])
    })
}

fn font_italic() -> &'static HashMap<char, char> {
    static MAP: OnceLock<HashMap<char, char>> = OnceLock::new();
    MAP.get_or_init(|| {
        map_from_ranges(&[
            ('A', 'Z', 0x1D608), // Sans-Serif Italic A-Z
            ('a', 'z', 0x1D622), // Sans-Serif Italic a-z
        ])
    })
}

fn font_monospace() -> &'static HashMap<char, char> {
    static MAP: OnceLock<HashMap<char, char>> = OnceLock::new();
    MAP.get_or_init(|| {
        map_from_ranges(&[
            ('A', 'Z', 0x1D670),
            ('a', 'z', 0x1D68A),
            ('0', '9', 0x1D7F6),
        ])
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn verifies_spintax_unicode_fonts_and_policy_scorer() {
        let vars = spin_variations("{Fast|Clean} {Oak|Walnut} Desk", 4);
        assert_eq!(vars.len(), 4);
        assert!(vars.iter().all(|v| v.ends_with("Desk")));

        assert_eq!(to_fancy_font("abcXYZ09", "bold"), "𝗮𝗯𝗰𝗫𝗬𝗭𝟬𝟵");
        assert_eq!(to_fancy_font("Hi", "italic"), "𝘏𝘪");
        assert_eq!(to_fancy_font("A0", "monospace"), "𝙰𝟶");

        let clean = score_listing_content("Solid Oak Dining Table", "Clean condition solid wood dining table seats 6 people comfortably.", "450");
        assert_eq!(clean.score, 100);
        let safe_substrings = score_listing_content(
            "Burgundy Hammock Chair",
            "Includes copyright owner manual and snowflake winter throw pillow.",
            "180",
        );
        assert!(safe_substrings.flagged_words.is_empty(), "{:?}", safe_substrings.flagged_words);
        assert_eq!(safe_substrings.score, 100);
        let risky = score_listing_content("Replica Designer Watch", "Message for bitcoin or venmo payment", "");
        assert!(risky.score < 50);
        assert!(!risky.flagged_words.is_empty());
    }
}
