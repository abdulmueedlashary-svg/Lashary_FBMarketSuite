use std::sync::OnceLock;

use rand::seq::IndexedRandom;
use rand::Rng;
use serde::{Deserialize, Serialize};

const USA_MALE: &str = include_str!("../../../../src/fbmarketsuite/data/names/top_male_names_usa.txt");
const USA_FEMALE: &str = include_str!("../../../../src/fbmarketsuite/data/names/top_female_names_usa.txt");
const USA_FAMILY: &str = include_str!("../../../../src/fbmarketsuite/data/names/top_family_names_usa.txt");
const CA_MALE: &str = include_str!("../../../../src/fbmarketsuite/data/names/top_male_names_canada.txt");
const CA_FEMALE: &str = include_str!("../../../../src/fbmarketsuite/data/names/top_female_names_canada.txt");
const AU_MALE: &str = include_str!("../../../../src/fbmarketsuite/data/names/top_male_names_australia.txt");
const AU_FEMALE: &str = include_str!("../../../../src/fbmarketsuite/data/names/top_female_names_australia.txt");
const IN_MALE: &str = include_str!("../../../../src/fbmarketsuite/data/names/top_male_names_india.txt");
const IN_FEMALE: &str = include_str!("../../../../src/fbmarketsuite/data/names/top_female_names_india.txt");

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct GeneratedIdentity {
    pub first_name: String,
    pub last_name: String,
    pub full_name: String,
    pub gender: String,
    pub locale: String,
    pub birth_day: u8,
    pub birth_month: u8,
    pub birth_year: u16,
    pub password: String,
}

fn parse_lines(raw: &'static str) -> Vec<&'static str> {
    raw.lines()
        .map(str::trim)
        .filter(|l| !l.is_empty() && !l.starts_with('#'))
        .collect()
}

macro_rules! cached_pool {
    ($fn_name:ident, $src:expr) => {
        fn $fn_name() -> &'static [&'static str] {
            static POOL: OnceLock<Vec<&'static str>> = OnceLock::new();
            POOL.get_or_init(|| parse_lines($src)).as_slice()
        }
    };
}

cached_pool!(pool_usa_male, USA_MALE);
cached_pool!(pool_usa_female, USA_FEMALE);
cached_pool!(pool_usa_family, USA_FAMILY);
cached_pool!(pool_ca_male, CA_MALE);
cached_pool!(pool_ca_female, CA_FEMALE);
cached_pool!(pool_au_male, AU_MALE);
cached_pool!(pool_au_female, AU_FEMALE);
cached_pool!(pool_in_male, IN_MALE);
cached_pool!(pool_in_female, IN_FEMALE);

pub fn generate_strong_password(len: usize) -> String {
    let target = len.max(12);
    let upper = b"ABCDEFGHJKLMNPQRSTUVWXYZ";
    let lower = b"abcdefghjkmnpqrstuvwxyz";
    let digits = b"23456789";
    let syms = b"!@#$%&*";
    let all = b"ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789!@#$%&*";

    let mut rng = rand::rng();
    let mut chars = Vec::with_capacity(target);
    chars.push(*upper.choose(&mut rng).unwrap() as char);
    chars.push(*lower.choose(&mut rng).unwrap() as char);
    chars.push(*digits.choose(&mut rng).unwrap() as char);
    chars.push(*syms.choose(&mut rng).unwrap() as char);
    for _ in 4..target {
        chars.push(*all.choose(&mut rng).unwrap() as char);
    }
    for i in (1..chars.len()).rev() {
        let j = rng.random_range(0..=i);
        chars.swap(i, j);
    }
    chars.into_iter().collect()
}

pub fn generate_identity(locale: &str, gender: &str) -> GeneratedIdentity {
    let mut rng = rand::rng();
    let norm_loc = locale.trim().to_ascii_lowercase();
    let resolved_gender = match gender.trim().to_ascii_lowercase().as_str() {
        "male" => "male",
        "female" => "female",
        _ => if rng.random_bool(0.5) { "male" } else { "female" },
    };

    let first_pool: &'static [&'static str] = match (norm_loc.as_str(), resolved_gender) {
        ("ca" | "canada" | "en-ca", "male") => pool_ca_male(),
        ("ca" | "canada" | "en-ca", "female") => pool_ca_female(),
        ("au" | "aus" | "australia" | "en-au", "male") => pool_au_male(),
        ("au" | "aus" | "australia" | "en-au", "female") => pool_au_female(),
        ("in" | "ind" | "india" | "en-in", "male") => pool_in_male(),
        ("in" | "ind" | "india" | "en-in", "female") => pool_in_female(),
        (_, "female") => pool_usa_female(),
        _ => pool_usa_male(),
    };
    let last_pool = pool_usa_family();

    let first_name = first_pool.choose(&mut rng).copied().unwrap_or("Jordan").to_string();
    let last_name = last_pool.choose(&mut rng).copied().unwrap_or("Miller").to_string();
    let full_name = format!("{first_name} {last_name}");

    GeneratedIdentity {
        first_name,
        last_name,
        full_name,
        gender: resolved_gender.to_string(),
        locale: if norm_loc.is_empty() { "usa".into() } else { norm_loc },
        birth_day: rng.random_range(1..=28),
        birth_month: rng.random_range(1..=12),
        birth_year: rng.random_range(1982..=2002),
        password: generate_strong_password(13),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generates_localized_identity_from_embedded_name_datasets() {
        let id = generate_identity("usa", "female");
        assert!(!id.first_name.is_empty());
        assert!(!id.last_name.is_empty());
        assert!(id.password.len() >= 12);
        assert!((1982..=2002).contains(&id.birth_year));

        // Exact locale match should fall back cleanly for unrelated countries instead of substring-matching "in" or "au"
        let sp = generate_identity("spain", "male");
        assert_eq!(sp.locale, "spain");
        assert!(!sp.first_name.is_empty());
    }
}
