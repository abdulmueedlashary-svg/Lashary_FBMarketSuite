use std::net::IpAddr;
use std::sync::OnceLock;
use std::time::Duration;

use regex::Regex;
use serde::{Deserialize, Serialize};
use serde_json::Value;

use omniseller_core::constants::shared_http_client;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DecodedVehicle {
    pub vin: String,
    pub year: String,
    pub make: String,
    pub model: String,
    pub trim: String,
    pub body_style: String,
    pub fuel_type: String,
    pub transmission: String,
    pub drive_type: String,
    pub doors: String,
    pub suggested_title: String,
    pub summary: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ImportedProduct {
    pub url: String,
    pub title: String,
    pub price: String,
    pub description: String,
    pub image_urls: Vec<String>,
    pub category_hint: String,
}

pub fn validate_vin(raw: &str) -> Result<String, String> {
    let cleaned: String = raw
        .trim()
        .chars()
        .filter(|c| !c.is_whitespace() && *c != '-')
        .map(|c| c.to_ascii_uppercase())
        .collect();
    if cleaned.len() != 17 {
        return Err("VIN must be exactly 17 alphanumeric characters.".to_string());
    }
    if !cleaned
        .chars()
        .all(|c| c.is_ascii_alphanumeric() && !matches!(c, 'I' | 'O' | 'Q'))
    {
        return Err("VIN contains invalid characters (I, O, Q are not valid in VINs).".to_string());
    }
    Ok(cleaned)
}

fn map_fb_body_style(raw: &str) -> String {
    let l = raw.to_ascii_lowercase();
    if l.contains("sedan") {
        "Sedan".into()
    } else if l.contains("suv") || l.contains("sport utility") || l.contains("multipurpose") {
        "SUV".into()
    } else if l.contains("truck") || l.contains("pickup") {
        "Truck".into()
    } else if l.contains("coupe") {
        "Coupe".into()
    } else if l.contains("convertible") {
        "Convertible".into()
    } else if l.contains("hatchback") {
        "Hatchback".into()
    } else if l.contains("wagon") {
        "Wagon".into()
    } else if l.contains("van") || l.contains("minivan") {
        "Minivan".into()
    } else {
        raw.trim().to_string()
    }
}

fn map_fb_fuel(raw: &str) -> String {
    let l = raw.to_ascii_lowercase();
    if l.contains("electric") && l.contains("gas") || l.contains("hybrid") {
        "Hybrid".into()
    } else if l.contains("electric") {
        "Electric".into()
    } else if l.contains("diesel") {
        "Diesel".into()
    } else if l.contains("gas") || l.contains("petrol") {
        "Gasoline".into()
    } else if l.contains("flex") {
        "Flex".into()
    } else {
        "Gasoline".into()
    }
}

fn map_fb_transmission(raw: &str) -> String {
    let l = raw.to_ascii_lowercase();
    if l.contains("manual") {
        "Manual".into()
    } else {
        "Automatic".into()
    }
}

pub fn parse_nhtsa_vin_response(vin: &str, body: &Value) -> Result<DecodedVehicle, String> {
    let row = body
        .get("Results")
        .and_then(|r| r.as_array())
        .and_then(|a| a.first())
        .ok_or_else(|| "NHTSA VIN decoder returned no vehicle record.".to_string())?;

    let get = |k: &str| -> String {
        row.get(k)
            .and_then(|v| v.as_str())
            .map(str::trim)
            .filter(|s| !s.is_empty() && !s.eq_ignore_ascii_case("not applicable"))
            .unwrap_or("")
            .to_string()
    };

    let year = get("ModelYear");
    let make = get("Make");
    let model = get("Model");
    if year.is_empty() && make.is_empty() && model.is_empty() {
        let err_txt = get("ErrorText");
        return Err(if err_txt.is_empty() {
            "Could not decode this VIN. Verify all 17 characters.".to_string()
        } else {
            format!("VIN decode notice: {err_txt}")
        });
    }

    let trim = get("Trim");
    let body_style = map_fb_body_style(&get("BodyClass"));
    let fuel_type = map_fb_fuel(&get("FuelTypePrimary"));
    let transmission = map_fb_transmission(&get("TransmissionStyle"));
    let drive_type = get("DriveType");
    let doors = get("Doors");

    let suggested_title = [year.as_str(), make.as_str(), model.as_str(), trim.as_str()]
        .into_iter()
        .filter(|s| !s.is_empty())
        .collect::<Vec<_>>()
        .join(" ");
    let summary = format!(
        "{suggested_title} ({body_style} • {fuel_type} • {transmission}{})",
        if drive_type.is_empty() {
            String::new()
        } else {
            format!(" • {drive_type}")
        }
    );

    Ok(DecodedVehicle {
        vin: vin.to_string(),
        year,
        make,
        model,
        trim,
        body_style,
        fuel_type,
        transmission,
        drive_type,
        doors,
        suggested_title,
        summary,
    })
}

/// Decodes a 17-character North American VIN via the free public NHTSA vPIC API (no API key required).
pub async fn decode_vin_nhtsa(raw_vin: &str) -> Result<DecodedVehicle, String> {
    let vin = validate_vin(raw_vin)?;
    let url = format!("https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/{vin}?format=json");
    let resp = shared_http_client()
        .get(&url)
        .timeout(Duration::from_secs(10))
        .send()
        .await
        .map_err(|e| format!("NHTSA VIN API network error: {e}"))?;
    if !resp.status().is_success() {
        return Err(format!("NHTSA VIN API HTTP {}", resp.status()));
    }
    let body: Value = resp
        .json()
        .await
        .map_err(|e| format!("Invalid NHTSA VIN payload: {e}"))?;
    parse_nhtsa_vin_response(&vin, &body)
}

fn is_safe_public_product_url(raw_url: &str) -> Result<reqwest::Url, String> {
    let parsed = reqwest::Url::parse(raw_url.trim())
        .map_err(|_| "Enter a valid http:// or https:// product URL.".to_string())?;
    if !matches!(parsed.scheme(), "http" | "https") {
        return Err("Only http:// and https:// URLs are supported.".to_string());
    }
    let host = parsed
        .host_str()
        .ok_or_else(|| "URL is missing a hostname.".to_string())?
        .to_ascii_lowercase();
    if matches!(
        host.as_str(),
        "localhost" | "metadata.google.internal" | "169.254.169.254"
    ) || host.ends_with(".local")
        || host.ends_with(".internal")
    {
        return Err("Refusing to fetch private/local network addresses.".to_string());
    }
    if let Ok(ip) = host.parse::<IpAddr>() {
        let blocked = match ip {
            IpAddr::V4(v4) => {
                v4.is_loopback() || v4.is_private() || v4.is_link_local() || v4.is_unspecified()
            }
            IpAddr::V6(v6) => v6.is_loopback() || v6.is_unspecified(),
        };
        if blocked {
            return Err("Refusing to fetch private IP addresses.".to_string());
        }
    }
    Ok(parsed)
}

fn html_unescape(s: &str) -> String {
    s.replace("&amp;", "&")
        .replace("&quot;", "\"")
        .replace("&#39;", "'")
        .replace("&apos;", "'")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&nbsp;", " ")
        .trim()
        .to_string()
}

pub fn parse_product_html(url: &str, html: &str) -> ImportedProduct {
    static META_RX: OnceLock<Regex> = OnceLock::new();
    static TITLE_RX: OnceLock<Regex> = OnceLock::new();
    static PRICE_RX: OnceLock<Regex> = OnceLock::new();
    static JSONLD_RX: OnceLock<Regex> = OnceLock::new();

    let meta_rx = META_RX.get_or_init(|| {
        Regex::new(r#"(?is)<meta\s+[^>]*?(?:property|name)\s*=\s*["']([^"']+)["'][^>]*?content\s*=\s*["']([^"']*)["'][^>]*?>"#)
            .unwrap()
    });
    let title_rx = TITLE_RX.get_or_init(|| Regex::new(r"(?is)<title[^>]*>(.*?)</title>").unwrap());
    let price_rx = PRICE_RX.get_or_init(|| Regex::new(r"\$\s?([0-9][0-9,]*(?:\.[0-9]{2})?)").unwrap());
    let jsonld_rx = JSONLD_RX.get_or_init(|| {
        Regex::new(r#"(?is)<script[^>]*type\s*=\s*["']application/ld\+json["'][^>]*>(.*?)</script>"#)
            .unwrap()
    });

    let mut title = String::new();
    let mut description = String::new();
    let mut price = String::new();
    let mut image_urls: Vec<String> = Vec::new();
    let mut category_hint = String::new();

    for cap in meta_rx.captures_iter(html) {
        let key = cap[1].to_ascii_lowercase();
        let val = html_unescape(&cap[2]);
        if val.is_empty() {
            continue;
        }
        match key.as_str() {
            "og:title" | "twitter:title" if title.is_empty() => title = val,
            "og:description" | "description" | "twitter:description" if description.is_empty() => {
                description = val
            }
            "product:price:amount" | "og:price:amount" if price.is_empty() => price = val,
            "og:image" | "og:image:secure_url" | "twitter:image" => {
                if val.starts_with("http") && !image_urls.contains(&val) && image_urls.len() < 8 {
                    image_urls.push(val);
                }
            }
            "product:category" if category_hint.is_empty() => category_hint = val,
            _ => {}
        }
    }

    for cap in jsonld_rx.captures_iter(html) {
        if let Ok(val) = serde_json::from_str::<Value>(cap[1].trim()) {
            let nodes: Vec<&Value> = match &val {
                Value::Array(arr) => arr.iter().collect(),
                Value::Object(map) => {
                    if let Some(graph) = map.get("@graph").and_then(|g| g.as_array()) {
                        graph.iter().collect()
                    } else {
                        vec![&val]
                    }
                }
                _ => vec![],
            };
            for node in nodes {
                let ty = node.get("@type").and_then(|v| v.as_str()).unwrap_or("");
                if !ty.eq_ignore_ascii_case("Product") {
                    continue;
                }
                if title.is_empty() {
                    if let Some(n) = node.get("name").and_then(|v| v.as_str()) {
                        title = html_unescape(n);
                    }
                }
                if description.is_empty() {
                    if let Some(d) = node.get("description").and_then(|v| v.as_str()) {
                        description = html_unescape(d);
                    }
                }
                if category_hint.is_empty() {
                    if let Some(c) = node.get("category").and_then(|v| v.as_str()) {
                        category_hint = html_unescape(c);
                    }
                }
                if price.is_empty() {
                    if let Some(offers) = node.get("offers") {
                        let p = offers
                            .get("price")
                            .or_else(|| offers.as_array().and_then(|a| a.first()).and_then(|o| o.get("price")));
                        if let Some(p_val) = p {
                            price = match p_val {
                                Value::String(s) => s.trim().to_string(),
                                Value::Number(n) => n.to_string(),
                                _ => String::new(),
                            };
                        }
                    }
                }
                if let Some(img) = node.get("image") {
                    match img {
                        Value::String(s) if s.starts_with("http") && !image_urls.contains(s) => {
                            image_urls.push(s.clone());
                        }
                        Value::Array(arr) => {
                            for item in arr.iter().take(6) {
                                if let Some(s) = item.as_str().filter(|s| s.starts_with("http")) {
                                    if !image_urls.contains(&s.to_string()) {
                                        image_urls.push(s.to_string());
                                    }
                                }
                            }
                        }
                        _ => {}
                    }
                }
            }
        }
    }

    if title.is_empty() {
        if let Some(cap) = title_rx.captures(html) {
            title = html_unescape(&cap[1]);
        }
    }
    if price.is_empty() {
        if let Some(cap) = price_rx.captures(html) {
            price = cap[1].replace(',', "");
        }
    }

    ImportedProduct {
        url: url.to_string(),
        title: if title.is_empty() {
            "Imported Product".to_string()
        } else {
            title.chars().take(120).collect()
        },
        price,
        description: description.chars().take(1200).collect(),
        image_urls,
        category_hint,
    }
}

/// Fetches a public product URL (Shopify, eBay, dealership, retail) and extracts Marketplace listing fields.
pub async fn import_product_from_url(raw_url: &str) -> Result<ImportedProduct, String> {
    let parsed = is_safe_public_product_url(raw_url)?;
    let resp = shared_http_client()
        .get(parsed.as_str())
        .header("Accept", "text/html,application/xhtml+xml")
        .timeout(Duration::from_secs(12))
        .send()
        .await
        .map_err(|e| format!("Failed fetching product page: {e}"))?;
    if !resp.status().is_success() {
        return Err(format!("Product URL returned HTTP {}", resp.status()));
    }
    let bytes = resp
        .bytes()
        .await
        .map_err(|e| format!("Failed reading product HTML: {e}"))?;
    let capped = &bytes[..bytes.len().min(512 * 1024)];
    let html = String::from_utf8_lossy(capped);
    Ok(parse_product_html(parsed.as_str(), &html))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn validates_vin_and_parses_nhtsa_json() {
        assert!(validate_vin("SHORT").is_err());
        assert!(validate_vin("1HGCM82633A00435I").is_err());
        let valid = validate_vin("1hgcm82633a004352").unwrap();
        assert_eq!(valid, "1HGCM82633A004352");

        let sample = json!({
            "Results": [{
                "ModelYear": "2022",
                "Make": "HONDA",
                "Model": "Accord",
                "Trim": "Sport",
                "BodyClass": "Sedan/Saloon",
                "FuelTypePrimary": "Gasoline",
                "TransmissionStyle": "Automatic",
                "DriveType": "FWD",
                "Doors": "4"
            }]
        });
        let decoded = parse_nhtsa_vin_response(&valid, &sample).unwrap();
        assert_eq!(decoded.year, "2022");
        assert_eq!(decoded.make, "HONDA");
        assert_eq!(decoded.body_style, "Sedan");
        assert_eq!(decoded.fuel_type, "Gasoline");
        assert_eq!(decoded.transmission, "Automatic");
        assert!(decoded.suggested_title.contains("2022 HONDA Accord"));
    }

    #[test]
    fn extracts_product_metadata_from_html_and_blocks_ssrf() {
        assert!(is_safe_public_product_url("http://127.0.0.1/admin").is_err());
        assert!(is_safe_public_product_url("http://169.254.169.254/latest").is_err());
        assert!(is_safe_public_product_url("https://example.com/item/1").is_ok());

        let html = r#"<html><head>
            <meta property="og:title" content="Oak Sectional Sofa &amp; Ottoman" />
            <meta property="og:description" content="Clean plush sectional ready for pickup." />
            <meta property="product:price:amount" content="699.00" />
            <meta property="og:image" content="https://cdn.example.com/sofa.jpg" />
        </head><body></body></html>"#;
        let parsed = parse_product_html("https://example.com/sofa", html);
        assert_eq!(parsed.title, "Oak Sectional Sofa & Ottoman");
        assert_eq!(parsed.price, "699.00");
        assert_eq!(parsed.image_urls.len(), 1);
    }
}
