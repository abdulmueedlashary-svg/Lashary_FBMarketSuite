use sha2::{Digest, Sha256};
use zeroize::Zeroizing;

include!(concat!(env!("OUT_DIR"), "/vault_generated.rs"));

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum VaultKey {
    FirebaseApiKey,
    FirebaseProjectId,
    FirebaseAuthDomain,
    GoogleOauthClientId,
    DpapiEntropyTag,
    HmacDomainSalt,
    RegistryEd25519PubHex,
    FbCreateItemUrl,
    FbCreateVehicleUrl,
    FbCreateRentalUrl,
    FbSellingUrl,
    StealthInitTemplate,
    OffersGithubDefaultUrl,
    ToolsGithubDefaultUrl,
    AriaCorePersona,
    AriaCreatorAttribution,
    HiddenSkillsManifest,
}

fn reconstruct_key() -> Zeroizing<[u8; 32]> {
    let mut k = Zeroizing::new([0u8; 32]);
    for i in 0..32 {
        k[i] = VAULT_KEY_MASKED[i] ^ VAULT_KEY_MASK[i];
    }
    k
}

fn decrypt_slice(entry_id: u32, ct: &[u8]) -> Zeroizing<String> {
    let key = reconstruct_key();
    let mut plain = Zeroizing::new(Vec::with_capacity(ct.len()));
    let mut counter: u32 = 0;
    let mut pos = 0;
    while pos < ct.len() {
        let mut h = Sha256::new();
        h.update(&*key);
        h.update(entry_id.to_le_bytes());
        h.update(counter.to_le_bytes());
        let block = h.finalize();
        for &b in block.iter() {
            if pos >= ct.len() {
                break;
            }
            plain.push(ct[pos] ^ b);
            pos += 1;
        }
        counter = counter.wrapping_add(1);
    }
    let text = String::from_utf8(plain.to_vec()).unwrap_or_default();
    Zeroizing::new(text)
}

/// Decrypts a compile-time encrypted secret or proprietary workflow string strictly into
/// a `Zeroizing<String>` RAM buffer that wipes itself on drop.
pub fn reveal(slot: VaultKey) -> Zeroizing<String> {
    match slot {
        VaultKey::FirebaseApiKey => decrypt_slice(1, CT_FIREBASE_API_KEY),
        VaultKey::FirebaseProjectId => decrypt_slice(2, CT_FIREBASE_PROJECT_ID),
        VaultKey::FirebaseAuthDomain => decrypt_slice(3, CT_FIREBASE_AUTH_DOMAIN),
        VaultKey::GoogleOauthClientId => decrypt_slice(4, CT_GOOGLE_OAUTH_CLIENT_ID),
        VaultKey::DpapiEntropyTag => decrypt_slice(5, CT_DPAPI_ENTROPY_TAG),
        VaultKey::HmacDomainSalt => decrypt_slice(6, CT_HMAC_DOMAIN_SALT),
        VaultKey::RegistryEd25519PubHex => decrypt_slice(7, CT_REGISTRY_ED25519_PUB_HEX),
        VaultKey::FbCreateItemUrl => decrypt_slice(8, CT_FB_CREATE_ITEM_URL),
        VaultKey::FbCreateVehicleUrl => decrypt_slice(9, CT_FB_CREATE_VEHICLE_URL),
        VaultKey::FbCreateRentalUrl => decrypt_slice(10, CT_FB_CREATE_RENTAL_URL),
        VaultKey::FbSellingUrl => decrypt_slice(11, CT_FB_SELLING_URL),
        VaultKey::StealthInitTemplate => decrypt_slice(12, CT_STEALTH_INIT_TEMPLATE),
        VaultKey::OffersGithubDefaultUrl => decrypt_slice(13, CT_OFFERS_GITHUB_DEFAULT_URL),
        VaultKey::ToolsGithubDefaultUrl => decrypt_slice(14, CT_TOOLS_GITHUB_DEFAULT_URL),
        VaultKey::AriaCorePersona => decrypt_slice(15, CT_ARIA_CORE_PERSONA),
        VaultKey::AriaCreatorAttribution => decrypt_slice(16, CT_ARIA_CREATOR_ATTRIBUTION),
        VaultKey::HiddenSkillsManifest => decrypt_slice(17, CT_HIDDEN_SKILLS_MANIFEST),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn decrypts_compile_time_vault_entries_accurately() {
        let proj = reveal(VaultKey::FirebaseProjectId);
        assert_eq!(proj.as_str(), "lashary-fbmarketsuite");

        let dpapi = reveal(VaultKey::DpapiEntropyTag);
        assert_eq!(dpapi.as_str(), "LasharyFBMS");

        let item_url = reveal(VaultKey::FbCreateItemUrl);
        assert!(item_url.starts_with("https://www.facebook.com/"));

        let stealth = reveal(VaultKey::StealthInitTemplate);
        assert!(stealth.contains("__mdStealthInstalled"));
        assert!(stealth.contains("__VENDOR__"));

        let persona = reveal(VaultKey::AriaCorePersona);
        assert!(persona.contains("Abdul Mueed Lashary"));
        let creator = reveal(VaultKey::AriaCreatorAttribution);
        assert!(creator.contains("Lashary Softwares"));
        let skills = reveal(VaultKey::HiddenSkillsManifest);
        assert!(skills.contains("marketplace_sharding"));

        // Verify ciphertext itself does not equal plaintext
        assert_ne!(CT_FIREBASE_PROJECT_ID, b"lashary-fbmarketsuite");
        assert_ne!(CT_DPAPI_ENTROPY_TAG, b"LasharyFBMS");
        assert_ne!(CT_ARIA_CREATOR_ATTRIBUTION, b"Created by Abdul Mueed Lashary");
    }
}
