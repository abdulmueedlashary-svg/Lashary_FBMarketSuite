use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct FingerprintProfile {
    pub profile_id: String,
    pub user_agent: String,
    pub platform: String,
    pub gpu_vendor: String,
    pub gpu_renderer: String,
    pub hardware_concurrency: u32,
    pub device_memory: u32,
    pub screen_width: u32,
    pub screen_height: u32,
    pub screen_avail_width: u32,
    pub screen_avail_height: u32,
    pub color_depth: u32,
    pub pixel_depth: u32,
    pub canvas_noise_seed: f64,
    pub audio_noise_seed: f64,
    pub webrtc_protect: bool,
    pub is_mobile: bool,
    pub battery_level: f64,
}

const DESKTOP_RESOLUTIONS: &[(u32, u32, u32, u32)] = &[
    (1920, 1080, 1920, 1040),
    (2560, 1440, 2560, 1400),
    (1536, 864, 1536, 824),
    (1440, 900, 1440, 860),
    (1366, 768, 1366, 728),
    (1680, 1050, 1680, 1010),
];

const DESKTOP_GPUS: &[(&str, &str)] = &[
    ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 4070 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 3080 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce GTX 1660 SUPER Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 4060 Laptop GPU Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon RX 6700 XT Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon RX 580 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon(TM) Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ("Google Inc. (Intel)", "ANGLE (Intel, Intel(R) Iris(R) Xe Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ("Google Inc. (Intel)", "ANGLE (Intel, Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
];

const DESKTOP_UAS: &[&str] = &[
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0",
];

const MOBILE_GPUS: &[(&str, &str)] = &[
    ("Qualcomm", "Adreno (TM) 740"),
    ("Qualcomm", "Adreno (TM) 730"),
    ("ARM", "Mali-G715-MC11"),
    ("Apple Inc.", "Apple GPU"),
];

pub fn generate_fingerprint(account_id: &str, is_mobile: bool) -> FingerprintProfile {
    let key = account_id.trim().to_ascii_lowercase();
    let digest = Sha256::digest(key.as_bytes());
    let u = |idx: usize| -> usize {
        let a = digest[idx % 32] as usize;
        let b = digest[(idx + 7) % 32] as usize;
        (a << 8) | b
    };

    let pid = format!("fp_{:07}", u(0) % 10_000_000);
    let canvas_seed = 0.12 + ((u(2) % 860_000) as f64) / 1_000_000.0;
    let audio_seed = 0.12 + ((u(4) % 860_000) as f64) / 1_000_000.0;
    let battery = 0.85 + ((u(6) % 15) as f64) / 100.0;

    if is_mobile {
        let gpu = MOBILE_GPUS[u(8) % MOBILE_GPUS.len()];
        return FingerprintProfile {
            profile_id: pid,
            user_agent: "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.6998.89 Mobile Safari/537.36".into(),
            platform: "Linux armv81".into(),
            gpu_vendor: gpu.0.into(),
            gpu_renderer: gpu.1.into(),
            hardware_concurrency: [8, 12][u(10) % 2],
            device_memory: [8, 12][u(12) % 2],
            screen_width: 412,
            screen_height: 915,
            screen_avail_width: 412,
            screen_avail_height: 915,
            color_depth: 24,
            pixel_depth: 24,
            canvas_noise_seed: canvas_seed,
            audio_noise_seed: audio_seed,
            webrtc_protect: true,
            is_mobile: true,
            battery_level: battery,
        };
    }

    let res = DESKTOP_RESOLUTIONS[u(8) % DESKTOP_RESOLUTIONS.len()];
    let gpu = DESKTOP_GPUS[u(10) % DESKTOP_GPUS.len()];
    let ua = DESKTOP_UAS[u(12) % DESKTOP_UAS.len()];
    FingerprintProfile {
        profile_id: pid,
        user_agent: ua.into(),
        platform: "Win32".into(),
        gpu_vendor: gpu.0.into(),
        gpu_renderer: gpu.1.into(),
        hardware_concurrency: [4, 8, 12, 16][u(14) % 4],
        device_memory: [8, 16, 32][u(16) % 3],
        screen_width: res.0,
        screen_height: res.1,
        screen_avail_width: res.2,
        screen_avail_height: res.3,
        color_depth: 24,
        pixel_depth: 24,
        canvas_noise_seed: canvas_seed,
        audio_noise_seed: audio_seed,
        webrtc_protect: true,
        is_mobile: false,
        battery_level: battery,
    }
}

/// Builds `Emulation.setUserAgentOverride` parameters whose `userAgent` and `userAgentMetadata`
/// align cleanly with the running host Chromium/Edge version so Client Hints never mismatch JS `navigator.userAgent`.
pub fn ua_override_params(fp: &FingerprintProfile, host_browser_version: Option<&str>) -> Value {
    let raw_ver = host_browser_version.unwrap_or("").trim();
    let is_edge = raw_ver.to_ascii_lowercase().contains("edg");
    let full_ver = raw_ver
        .split('/')
        .nth(1)
        .map(str::trim)
        .filter(|v| !v.is_empty() && v.chars().next().is_some_and(|c| c.is_ascii_digit()))
        .unwrap_or("134.0.0.0");
    let major = full_ver.split('.').next().unwrap_or("134");

    let user_agent = if fp.is_mobile {
        fp.user_agent.clone()
    } else if !raw_ver.is_empty() {
        if is_edge {
            format!(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{major}.0.0.0 Safari/537.36 Edg/{full_ver}"
            )
        } else {
            format!(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{full_ver} Safari/537.36"
            )
        }
    } else {
        fp.user_agent.clone()
    };

    let mut brands = vec![
        json!({ "brand": "Not:A-Brand", "version": "24" }),
        json!({ "brand": "Chromium", "version": major }),
    ];
    let mut full_brands = vec![
        json!({ "brand": "Not:A-Brand", "version": "24.0.0.0" }),
        json!({ "brand": "Chromium", "version": full_ver }),
    ];
    if is_edge {
        brands.push(json!({ "brand": "Microsoft Edge", "version": major }));
        full_brands.push(json!({ "brand": "Microsoft Edge", "version": full_ver }));
    } else {
        brands.push(json!({ "brand": "Google Chrome", "version": major }));
        full_brands.push(json!({ "brand": "Google Chrome", "version": full_ver }));
    }

    json!({
        "userAgent": user_agent,
        "acceptLanguage": "en-US,en;q=0.9",
        "platform": if fp.is_mobile { "Android" } else { "Windows" },
        "userAgentMetadata": {
            "brands": brands,
            "fullVersionList": full_brands,
            "platform": if fp.is_mobile { "Android" } else { "Windows" },
            "platformVersion": if fp.is_mobile { "14.0.0" } else { "15.0.0" },
            "architecture": if fp.is_mobile { "arm" } else { "x86" },
            "model": if fp.is_mobile { "SM-S918B" } else { "" },
            "mobile": fp.is_mobile,
            "bitness": "64",
            "wow64": false
        }
    })
}

pub fn quiet_chromium_args(fp: &FingerprintProfile) -> Vec<String> {
    let mut args = vec![
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-notifications",
        "--disable-save-password-bubble",
        "--disable-search-engine-choice-screen",
        "--disable-features=PasswordManagerOnboarding,AutofillServerCommunication,OptimizationHints,Translate,MediaRouter,DialMediaRouteProvider,LockProfileCookieDatabase",
        "--disable-background-networking",
        "--disable-component-update",
        "--disable-domain-reliability",
        "--disable-client-side-phishing-detection",
        "--disable-default-apps",
        "--disable-hang-monitor",
        "--disable-popup-blocking",
        "--disable-prompt-on-repost",
        "--disable-sync",
        "--metrics-recording-only",
        "--safebrowsing-disable-auto-update",
        "--lang=en-US",
        "--accept-lang=en-US,en;q=0.9",
        "--disable-blink-features=AutomationControlled",
        "--enforce-webrtc-ip-permission-check",
        "--force-webrtc-ip-handling-policy=default_public_interface_only",
        "--disable-infobars",
    ]
    .into_iter()
    .map(ToString::to_string)
    .collect::<Vec<_>>();

    args.push("--remote-allow-origins=*".into());
    args.push(format!("--window-size={},{}", fp.screen_width, fp.screen_height));
    if fp.is_mobile {
        args.push("--touch-events=enabled".into());
        args.push("--force-device-scale-factor=3".into());
    }
    args
}

/// Chromium flags keeping background unfocused visible windows responsive (never throttled
/// when user works in other apps) and cutting per-browser RAM footprint by ~50-65%.
pub fn low_ram_chromium_args(enable_low_ram: bool) -> Vec<String> {
    let mut args = vec![
        "--disable-background-timer-throttling".to_string(),
        "--disable-renderer-backgrounding".to_string(),
        "--disable-backgrounding-occluded-windows".to_string(),
        "--mute-audio".to_string(),
    ];
    if enable_low_ram {
        args.extend([
            "--renderer-process-limit=2".to_string(),
            "--js-flags=--max-old-space-size=256".to_string(),
            "--disk-cache-size=33554432".to_string(),
            "--media-cache-size=16777216".to_string(),
            "--disable-gpu-shader-disk-cache".to_string(),
            "--disable-dev-shm-usage".to_string(),
            "--disable-extensions".to_string(),
        ]);
    }
    args
}

pub fn stealth_init_script(fp: &FingerprintProfile) -> String {
    let vendor = serde_json::to_string(&fp.gpu_vendor).unwrap_or_else(|_| "\"Intel\"".into());
    let renderer = serde_json::to_string(&fp.gpu_renderer).unwrap_or_else(|_| "\"ANGLE\"".into());
    let tpl = omniseller_core::vault::reveal(omniseller_core::vault::VaultKey::StealthInitTemplate);
    tpl.as_str()
        .replace("__HW__", &fp.hardware_concurrency.to_string())
        .replace("__MEM__", &fp.device_memory.to_string())
        .replace("__VENDOR__", &vendor)
        .replace("__RENDERER__", &renderer)
        .replace("__CSEED__", &fp.canvas_noise_seed.to_string())
        .replace("__ASEED__", &fp.audio_noise_seed.to_string())
        .replace("__WEBRTC__", if fp.webrtc_protect { "true" } else { "false" })
        .replace("__SW__", &fp.screen_width.to_string())
        .replace("__SH__", &fp.screen_height.to_string())
        .replace("__SAW__", &fp.screen_avail_width.to_string())
        .replace("__SAH__", &fp.screen_avail_height.to_string())
        .replace("__BAT__", &fp.battery_level.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generates_deterministic_fingerprint_and_stealth_script() {
        let a = generate_fingerprint("acc_dallas_01", false);
        let b = generate_fingerprint("acc_dallas_01", false);
        assert_eq!(a.profile_id, b.profile_id);
        assert_eq!(a.gpu_renderer, b.gpu_renderer);
        let js = stealth_init_script(&a);
        assert!(js.contains("__mdStealthInstalled"));
        assert!(js.contains("WebGLRenderingContext"));
        assert!(js.contains("RTCPeerConnection"));
        assert!(js.contains("Function.prototype.toString"));
        assert!(quiet_chromium_args(&a).iter().any(|x| x.contains("AutomationControlled")));

        let ua_cfg = ua_override_params(&a, Some("Chrome/134.0.6998.89"));
        assert!(ua_cfg["userAgent"].as_str().unwrap().contains("Chrome/134.0.6998.89"));
        assert_eq!(ua_cfg["userAgentMetadata"]["mobile"], false);
    }
}
