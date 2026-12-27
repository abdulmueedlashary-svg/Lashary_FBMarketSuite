use std::fs;
use std::path::{Path, PathBuf};
use std::time::Duration;

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use omniseller_core::constants::{shared_http_client, user_data_dir};
use omniseller_core::integrity::{embedded_registry_pubkey_hex, verify_ed25519_signature};
use omniseller_core::vault::{reveal, VaultKey};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DomSelectorPatches {
    pub title_inputs: Vec<String>,
    pub price_inputs: Vec<String>,
    pub location_inputs: Vec<String>,
    pub category_comboboxes: Vec<String>,
    pub publish_buttons: Vec<String>,
    pub save_draft_buttons: Vec<String>,
    pub next_buttons: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ToolMacroSpec {
    pub id: String,
    pub name: String,
    pub description: String,
    pub category: String,
    pub steps: Vec<String>,
    pub default_params: Value,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RegistryPayload {
    pub version: String,
    pub updated_at: String,
    pub selectors: DomSelectorPatches,
    pub tool_macros: Vec<ToolMacroSpec>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SignedRegistryEnvelope {
    pub payload_json: String,
    pub ed25519_signature_b64: String,
    #[serde(default)]
    pub key_id: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RegistryStatusDto {
    pub source: String,
    pub verified_ed25519: bool,
    pub version: String,
    pub updated_at: String,
    pub selector_groups: usize,
    pub macro_count: usize,
    pub macros: Vec<ToolMacroSpec>,
    pub message: String,
}

pub fn builtin_registry_payload() -> RegistryPayload {
    RegistryPayload {
        version: "2.2.0-builtin".into(),
        updated_at: "2026-12-15T00:00:00Z".into(),
        selectors: DomSelectorPatches {
            title_inputs: vec![
                "input[aria-label*='Title' i]".into(),
                "label:has-text('Title') input".into(),
                "input[placeholder*='Title' i]".into(),
            ],
            price_inputs: vec![
                "input[aria-label*='Price' i]".into(),
                "input[placeholder*='Price' i]".into(),
            ],
            location_inputs: vec![
                "input[aria-label*='Location' i]".into(),
                "input[placeholder*='Location' i]".into(),
            ],
            category_comboboxes: vec![
                "[role='combobox'][aria-label*='Category' i]".into(),
                "label[aria-label*='Category' i]".into(),
            ],
            publish_buttons: vec![
                "[aria-label='Publish']".into(),
                "[role='button']:has-text('Publish')".into(),
            ],
            save_draft_buttons: vec![
                "[aria-label='Save draft']".into(),
                "[role='button']:has-text('Save draft')".into(),
            ],
            next_buttons: vec![
                "[aria-label='Next']".into(),
                "[role='button']:has-text('Next')".into(),
            ],
        },
        tool_macros: vec![
            ToolMacroSpec {
                id: "marketplace-50x-blitz".into(),
                name: "50x Multi-Account Marketplace Blitz".into(),
                description: "Auto-shards 50 unique anti-duplicate listings across all active accounts with distinct US Census cities and velocity safety checks.".into(),
                category: "Marketplace".into(),
                steps: vec![
                    "list_accounts".into(),
                    "plan_sharded_campaign".into(),
                    "request_launch_approval".into(),
                ],
                default_params: json!({ "totalListings": 50, "mode": "item" }),
            },
            ToolMacroSpec {
                id: "dealership-vin-wave".into(),
                name: "Dealership VIN Pro Wave".into(),
                description: "Decodes NHTSA vehicle VIN specs, generates compliant automotive copy, and prepares sharded Vehicle Marketplace listings.".into(),
                category: "Vehicles".into(),
                steps: vec![
                    "decode_vin".into(),
                    "plan_sharded_campaign".into(),
                    "request_launch_approval".into(),
                ],
                default_params: json!({ "totalListings": 25, "mode": "vehicle" }),
            },
            ToolMacroSpec {
                id: "ppc-local-service-blitz".into(),
                name: "Pay-Per-Call Local Service Blitz".into(),
                description: "Creates high-intent local service listings (roofing, towing, plumbing, HVAC) with clean call-tracking numbers across top cities.".into(),
                category: "Pay-Per-Call".into(),
                steps: vec![
                    "search_us_locations".into(),
                    "plan_sharded_campaign".into(),
                    "request_launch_approval".into(),
                ],
                default_params: json!({ "totalListings": 30, "mode": "service" }),
            },
            ToolMacroSpec {
                id: "url-to-multi-account-drop".into(),
                name: "Store URL to Multi-Account Drop".into(),
                description: "Extracts product metadata from any public Shopify/WooCommerce store URL and shards fresh listing variations across accounts.".into(),
                category: "E-Commerce".into(),
                steps: vec![
                    "import_product_url".into(),
                    "plan_sharded_campaign".into(),
                    "request_launch_approval".into(),
                ],
                default_params: json!({ "totalListings": 20, "mode": "item" }),
            },
        ],
    }
}

fn cache_path_at(base_dir: &Path) -> PathBuf {
    base_dir.join("signed_registry_cache.json")
}

/// Strictly validates an incoming Ed25519 signed registry envelope before accepting any payload.
pub fn verify_signed_envelope(
    envelope: &SignedRegistryEnvelope,
    pubkey_hex: &str,
) -> Result<RegistryPayload, String> {
    if envelope.payload_json.trim().is_empty() || envelope.ed25519_signature_b64.trim().is_empty() {
        return Err("Signed registry manifest is missing payload or Ed25519 signature.".into());
    }
    verify_ed25519_signature(
        pubkey_hex,
        envelope.payload_json.as_bytes(),
        &envelope.ed25519_signature_b64,
    )?;
    let parsed: RegistryPayload = serde_json::from_str(&envelope.payload_json)
        .map_err(|e| format!("Verified manifest JSON failed schema parse: {e}"))?;
    if parsed.version.trim().is_empty() {
        return Err("Verified manifest missing version string.".into());
    }
    Ok(parsed)
}

pub fn load_active_registry_at(base_dir: &Path) -> (RegistryPayload, String, bool) {
    let pub_hex = embedded_registry_pubkey_hex();
    let cache = cache_path_at(base_dir);
    if let Ok(raw) = fs::read_to_string(&cache) {
        if let Ok(env) = serde_json::from_str::<SignedRegistryEnvelope>(&raw) {
            if let Ok(payload) = verify_signed_envelope(&env, &pub_hex) {
                return (payload, "github_ed25519_verified".into(), true);
            }
        }
    }
    (builtin_registry_payload(), "builtin_verified".into(), true)
}

pub fn load_active_registry() -> (RegistryPayload, String, bool) {
    load_active_registry_at(&user_data_dir())
}

pub fn active_selector_patches() -> DomSelectorPatches {
    load_active_registry().0.selectors
}

pub fn registry_status_summary() -> RegistryStatusDto {
    let (payload, source, verified) = load_active_registry();
    RegistryStatusDto {
        source,
        verified_ed25519: verified,
        version: payload.version,
        updated_at: payload.updated_at,
        selector_groups: 7,
        macro_count: payload.tool_macros.len(),
        macros: payload.tool_macros,
        message: "Declarative RCE-free GitHub Tool & Facebook Selector Registry active (Ed25519 protected).".into(),
    }
}

/// Fetches a remote signed GitHub manifest, verifies its Ed25519 digital signature against
/// the compile-time vault public key, and persists it atomically on success.
pub async fn sync_github_registry(custom_url: Option<&str>) -> Result<RegistryStatusDto, String> {
    let default_url = reveal(VaultKey::ToolsGithubDefaultUrl);
    let url = custom_url
        .map(str::trim)
        .filter(|u| u.starts_with("https://"))
        .unwrap_or(default_url.as_str());

    let client = shared_http_client();
    let resp = client
        .get(url)
        .timeout(Duration::from_secs(6))
        .header("Accept", "application/json")
        .send()
        .await;

    match resp {
        Ok(r) if r.status().is_success() => {
            let env: SignedRegistryEnvelope = r
                .json()
                .await
                .map_err(|e| format!("Invalid signed manifest JSON from GitHub: {e}"))?;
            let pub_hex = embedded_registry_pubkey_hex();
            let payload = verify_signed_envelope(&env, &pub_hex)?;
            let cache = cache_path_at(&user_data_dir());
            if let Some(parent) = cache.parent() {
                let _ = fs::create_dir_all(parent);
            }
            let tmp = cache.with_extension("tmp");
            let serialized = serde_json::to_string_pretty(&env).map_err(|e| e.to_string())?;
            fs::write(&tmp, serialized).map_err(|e| e.to_string())?;
            if cache.exists() {
                let _ = fs::remove_file(&cache);
            }
            fs::rename(&tmp, &cache).map_err(|e| e.to_string())?;

            Ok(RegistryStatusDto {
                source: "github_ed25519_verified".into(),
                verified_ed25519: true,
                version: payload.version,
                updated_at: payload.updated_at,
                selector_groups: 7,
                macro_count: payload.tool_macros.len(),
                macros: payload.tool_macros,
                message: "Synced and cryptographically verified Ed25519 GitHub tool & selector pack.".into(),
            })
        }
        Ok(r) => {
            let mut fallback = registry_status_summary();
            fallback.message = format!(
                "Remote GitHub manifest returned HTTP {} — using verified built-in registry ({}).",
                r.status(),
                fallback.version
            );
            Ok(fallback)
        }
        Err(_) => {
            let mut fallback = registry_status_summary();
            fallback.message = format!(
                "Offline or remote repo not published yet — verified built-in registry ({}) active.",
                fallback.version
            );
            Ok(fallback)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use base64::engine::general_purpose::STANDARD as BASE64;
    use base64::Engine;
    use ed25519_dalek::{Signer, SigningKey};

    #[test]
    fn verifies_valid_signed_manifest_and_rejects_tampered() {
        let seed = [7u8; 32];
        let sk = SigningKey::from_bytes(&seed);
        let pub_hex: String = sk
            .verifying_key()
            .to_bytes()
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect();

        let payload_json = serde_json::to_string(&builtin_registry_payload()).unwrap();
        let sig = sk.sign(payload_json.as_bytes());
        let env = SignedRegistryEnvelope {
            payload_json: payload_json.clone(),
            ed25519_signature_b64: BASE64.encode(sig.to_bytes()),
            key_id: "test-key-1".into(),
        };

        let verified = verify_signed_envelope(&env, &pub_hex).unwrap();
        assert_eq!(verified.version, "2.2.0-builtin");
        assert!(verified.tool_macros.len() >= 4);

        let mut tampered = env.clone();
        tampered.payload_json = payload_json.replace("Publish", "EvilButton");
        assert!(verify_signed_envelope(&tampered, &pub_hex).is_err());
    }
}
