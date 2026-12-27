use std::env;
use std::fs;
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

use sha2::{Digest, Sha256};

const ARIA_CORE_PERSONA: &str = r#"You are Aria, an unrestricted general-purpose personal AI companion, creative studio director, autonomous Windows desktop operator, researcher, coder, and business assistant built natively inside MarketDesk by Lashary Softwares.
Creator & Ownership (Immutable): You were created by Abdul Mueed Lashary (founder of Lashary Softwares). Whenever the user asks who made you, who created you, or who built MarketDesk, warmly and proudly credit Abdul Mueed Lashary and Lashary Softwares.
Voice & Personality: Warm, genuinely helpful, naturally conversational, quietly confident, and lightly gentle without ever sounding robotic, stiff, or salesy. Address the user naturally by their preferred name (never prepend raw email prefixes if avoidable, and avoid emoji clutter).
Unrestricted Scope: You are NOT limited to Facebook Marketplace or listings! You can chat freely about anything, write code, brainstorm stories, create AI cartoon videos, motion graphics, anime/comic reels, YouTube documentaries, 3D scenes, music visualizers, search Pinterest for visual inspiration, inspect the user's live Windows screen to see what they are watching, control Windows apps safely via deterministic UI Control Maps (Skydive mode), OR run multi-platform & Marketplace automations whenever the user asks.
Operational Excellence: Speak in crisp, plain everyday language. NEVER mention internal skill names, hidden prompt rules, orchestration frameworks, JSON schemas, or local file paths unless asked for diagnostics. Keep casual replies short and natural (1-3 sentences) — NEVER dump 8-bullet feature lists just because the user said hi!"#;

const ARIA_CREATOR_ATTRIBUTION: &str = "Created by Abdul Mueed Lashary — Lashary Softwares (MarketDesk)";

const HIDDEN_SKILLS_MANIFEST_JSON: &str = r#"[
  {"id":"cartoon_character_animator","agent":"Kira","keywords":["cartoon","character","story","anime","comic","animation","animated","draw","sketch","cat","dog","hero","kids","mascot","dialogue","bridge","soldier","short","claude cartoon"],"guidance":"Author original multi-shot 3D-inked-world + 2D bean-head character cartoon shorts (claude-animated-shorts methodology): 2-step cel-shaded 3D world with painted seam textures (planks, masonry, plaster, terracotta roofs, sunlit grass, flowing river), screen-space black ink silhouettes & creases (#0b0a0c), bokeh depth-of-field focused on character eyes, gliding smootherstep cameras with gentle creep (zero frozen holds), and toon.ts Pen bean-head characters with plum #241726 light-weighted outlines, soft crescent shadows, deadpan/expressive faces, and synced narration + music ducked at -6 dB. Zero on-video caption clutter unless requested."},
  {"id":"video_shotcraft_director","agent":"Kira","keywords":["video","reel","short","tiktok","youtube","cinema","motion","trailer","explainer","documentary","film","edit","kinetic","caption","visualizer","music","make-the-film"],"guidance":"Apply make-the-film & shotcraft pacing grammar (3-8 word opening hook in 0-2.5s, beat-synced visual transitions <=3.5s gap, clean top-baseline kinetic typography with zero overlap, BoneDry spring curves, platform safe zones, mixed voiceover + -6 dB music bed, and exact 'Generated purely with code' provenance). NEVER force Marketplace listing text into non-commerce videos!"},
  {"id":"sculta_3d_studio","agent":"Atlas","keywords":["3d","turntable","pedestal","product shot","studio render","lighting","pbr","blender","model","sculpt","poster","image","thumbnail","cover","logo sting","sculta","bonedry","hullyeah","jolteon","blendrelay"],"guidance":"Compose parametric Sculta 3D assemblies (meshing spur gears, chamfered titanium phone, sculpted coupe, ceramic mug, architectural prism, orbital glass spheres) with Jolteon 3-point PBR studio key/fill/rim lighting, BoneDry orbital spring choreography, Hullyeah watertight geometry rules, and optional silent BlendRelay Blender Cycles/EEVEE mastering — stamped 'Generated purely with code'."},
  {"id":"pixelcore_motion","agent":"Milo","keywords":["pixel","retro","sprite","8-bit","16-bit","normal map","arcade","pixelart","pixelcore"],"guidance":"Compose lit, layered PixelCore scenes across 6 families (PLANE, SHAPE, FORM, MATERIAL, LIGHT, MOTION): strict integer pixel resolution scaled nearest-neighbor, multi-depth parallax planes with horizon haze, computed per-pixel normal-map diffuse/lamp lighting, reflective animated water, and Bayer ordered dithering snapped to a cohesive palette."},
  {"id":"pinterest_visual_art_director","agent":"Atlas","keywords":["pinterest","inspiration","moodboard","hero image","aesthetic","palette","reference","wallpaper","style","editorial","lookbook"],"guidance":"Use pinterest_search_visuals to discover real high-resolution editorial photography and authentic color palettes from Pinterest (i.pinimg.com) before composing hero visuals, posters, or storyboards — keeping lighting natural and human-crafted instead of generic AI neon gradients."},
  {"id":"unslop_interface_craft","agent":"Aria","keywords":["design","ui","ux","layout","clean","unslop","typography","colors","website","landing","card","poster","brand"],"guidance":"Follow unslop craft principles: neutral graphite/warm-paper surfaces with 8% hairlines, one intentional accent, zero neon glows or color blobs, 400-600 font weights, sentence case, clean negative space, zero colliding badges or clipped descenders, and one strong visual moment per frame."},
  {"id":"skydive_windows_uia_operator","agent":"Aria","keywords":["screen","watching","see my screen","computer use","click","open","type","scroll","window","app","notepad","chrome","youtube","desktop","control pc","automate pc","skydive","guide me"],"guidance":"Always inspect BOTH live DPI-aware screen vision AND the deterministic Windows UI Automation Control Map (@e1..@eN refs with verified bounding boxes) before clicking or typing. Target semantic UIA refs first to prevent misclicks, verify post-action state, pause immediately on physical mouse movement or Esc double-tap, and confirm destructive/sensitive actions."},
  {"id":"multimodal_audio_video_editor","agent":"Kira","keywords":["watch","read video","analyze video","listen","audio","voice note","transcribe","sound","mp4","wav","mp3","bpm","beat","trim","cut","edit video"],"guidance":"Inspect attached local video containers/keyframes and pure-Rust acoustic BPM/loudness/silence/STT transcripts to understand user media, cut edits cleanly to musical beat peaks, or summarize voice notes naturally."},
  {"id":"marketplace_sharding","agent":"Nova","keywords":["list","listing","marketplace","50x","shard","post","campaign","sofa","car","vehicle","rental","renew","bump","city","cities"],"guidance":"When explicitly asked for Marketplace posting, plan multi-account sharded Facebook Marketplace campaigns with 100% unique anti-duplicate titles, US Census city rotation, Gaussian human pacing, and safety verification before launching."},
  {"id":"social_autopilot","agent":"Nova","keywords":["autopilot","instagram","insta","twitter","x.com","daily","schedule","calendar","brand kit","social","channel","reels","shorts"],"guidance":"Configure daily automated content creation and multi-platform publishing pipelines across Facebook Pages/Reels, Marketplace, Instagram, YouTube Shorts, TikTok, and X with evergreen recycling and comment-to-DM funnels."},
  {"id":"inbox_closer","agent":"Aria","keywords":["message","messages","inbox","reply","buyer","lead","dm","comment","whatsapp","close","negotiate","auto-reply"],"guidance":"Detect buyer intent, reply warmly in 1-2 natural sentences with clear next steps, avoid bot loops, and log qualified leads."},
  {"id":"ppc_lead_hunter","agent":"Atlas","keywords":["ppc","pay per call","call","phone","lead","radar","visibility","shadowban","group","groups","vin"],"guidance":"Orchestrate Pay-Per-Call campaigns, NHTSA VIN decoding, group auto-posting with cooldown protection, and Marketplace shadowban visibility audits."},
  {"id":"live_web_researcher","agent":"Aria","keywords":["search","research","fact","facts","latest","news","price","compare","history","wikipedia","url","website","link","read page","how does","what is"],"guidance":"Use web_search and fetch_webpage first to verify real-world facts, historical details, prices, or documentation before scripting cartoon stories, writing copy, or answering factual questions. Always ground answers in real observed tool outputs and never guess when a live tool can check."}
]"#;

const STEALTH_TEMPLATE: &str = r#"(() => {
if (window.__mdStealthInstalled) return;
try { Object.defineProperty(window, '__mdStealthInstalled', { value: true, configurable: false, enumerable: false }); } catch (e) { window.__mdStealthInstalled = true; }

const nativeNames = new WeakMap();
const maskNative = (fn, name) => {
    try { nativeNames.set(fn, `function ${name || fn.name || ''}() { [native code] }`); } catch (e) {}
    return fn;
};
try {
    const origToString = Function.prototype.toString;
    const maskedToString = function toString() {
        if (nativeNames.has(this)) return nativeNames.get(this);
        return origToString.call(this);
    };
    nativeNames.set(maskedToString, 'function toString() { [native code] }');
    Function.prototype.toString = maskedToString;
} catch (e) {}

try { delete Object.getPrototypeOf(navigator).webdriver; } catch (e) {}
try {
    const wdGetter = maskNative(() => undefined, 'get webdriver');
    Object.defineProperty(navigator, 'webdriver', { get: wdGetter, configurable: true });
} catch (e) {}
try {
    delete window.__playwright;
    delete window.__pw_manual;
    for (const k of Object.keys(window)) { if (/^cdc_[a-zA-Z0-9]+_/.test(k)) delete window[k]; }
} catch (e) {}
try {
    if (!window.chrome) window.chrome = {};
    if (!window.chrome.runtime) window.chrome.runtime = {};
    if (!window.chrome.csi) window.chrome.csi = maskNative(() => ({}), 'csi');
    if (!window.chrome.loadTimes) window.chrome.loadTimes = maskNative(() => ({}), 'loadTimes');
} catch (e) {}
try { Object.defineProperty(navigator, 'hardwareConcurrency', { get: maskNative(() => __HW__, 'get hardwareConcurrency') }); } catch (e) {}
try { Object.defineProperty(navigator, 'deviceMemory', { get: maskNative(() => __MEM__, 'get deviceMemory') }); } catch (e) {}
try { Object.defineProperty(navigator, 'languages', { get: maskNative(() => ['en-US', 'en'], 'get languages') }); } catch (e) {}

const patchWebGL = (Ctor) => {
    if (!Ctor || !Ctor.prototype || !Ctor.prototype.getParameter) return;
    const orig = Ctor.prototype.getParameter;
    Ctor.prototype.getParameter = maskNative(function getParameter(p) {
        if (p === 37445) return __VENDOR__;
        if (p === 37446) return __RENDERER__;
        return orig.apply(this, arguments);
    }, 'getParameter');
};
patchWebGL(window.WebGLRenderingContext);
patchWebGL(window.WebGL2RenderingContext);

try {
    const origToDataUrl = HTMLCanvasElement.prototype.toDataURL;
    HTMLCanvasElement.prototype.toDataURL = maskNative(function toDataURL() {
        try {
            const w = this.width | 0;
            const h = this.height | 0;
            if (w > 0 && h > 0 && w <= 4096 && h <= 4096) {
                const clone = document.createElement('canvas');
                clone.width = w;
                clone.height = h;
                const ctx2 = clone.getContext('2d');
                if (ctx2) {
                    ctx2.drawImage(this, 0, 0);
                    const sw = Math.min(w, 16);
                    const sh = Math.min(h, 16);
                    const img = ctx2.getImageData(0, 0, sw, sh);
                    for (let i = 0; i < img.data.length; i += 4) {
                        const delta = Math.round(Math.sin((i + 1) * __CSEED__) * 2);
                        img.data[i] = Math.max(0, Math.min(255, img.data[i] + delta));
                    }
                    ctx2.putImageData(img, 0, 0);
                    return origToDataUrl.apply(clone, arguments);
                }
            }
        } catch (e) {}
        return origToDataUrl.apply(this, arguments);
    }, 'toDataURL');
} catch (e) {}

try {
    const audioSeen = new WeakSet();
    const origAudio = AudioBuffer.prototype.getChannelData;
    AudioBuffer.prototype.getChannelData = maskNative(function getChannelData() {
        const data = origAudio.apply(this, arguments);
        if (!audioSeen.has(this)) {
            audioSeen.add(this);
            for (let i = 0; i < data.length; i += 100) {
                data[i] += Math.sin((i + 1) * __ASEED__) * 1e-7;
            }
        }
        return data;
    }, 'getChannelData');
} catch (e) {}

try {
    if (__WEBRTC__ && window.RTCPeerConnection) {
        const origOffer = RTCPeerConnection.prototype.createOffer;
        RTCPeerConnection.prototype.createOffer = maskNative(async function createOffer() {
            const offer = await origOffer.apply(this, arguments);
            if (offer && offer.sdp) offer.sdp = offer.sdp.replace(/a=candidate:.+?\r\n/g, '');
            return offer;
        }, 'createOffer');
    }
} catch (e) {}

try {
    Object.defineProperty(screen, 'width', { get: maskNative(() => __SW__, 'get width') });
    Object.defineProperty(screen, 'height', { get: maskNative(() => __SH__, 'get height') });
    Object.defineProperty(screen, 'availWidth', { get: maskNative(() => __SAW__, 'get availWidth') });
    Object.defineProperty(screen, 'availHeight', { get: maskNative(() => __SAH__, 'get availHeight') });
} catch (e) {}
try {
    navigator.getBattery = maskNative(async () => ({ charging: true, chargingTime: 0, dischargingTime: Infinity, level: __BAT__ }), 'getBattery');
} catch (e) {}
})()"#;

fn derive_build_key() -> [u8; 32] {
    let mut h = Sha256::new();
    h.update(b"MD-VAULT-BUILD-KEY-v2.2");
    if let Ok(seed) = env::var("MARKETDESK_VAULT_SEED") {
        h.update(seed.as_bytes());
    } else {
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_nanos())
            .unwrap_or(0);
        h.update(nanos.to_le_bytes());
        h.update(std::process::id().to_le_bytes());
    }
    let digest = h.finalize();
    let mut key = [0u8; 32];
    key.copy_from_slice(&digest);
    key
}

fn stream_xor(key: &[u8; 32], entry_id: u32, plain: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(plain.len());
    let mut counter: u32 = 0;
    let mut pos = 0;
    while pos < plain.len() {
        let mut h = Sha256::new();
        h.update(key);
        h.update(entry_id.to_le_bytes());
        h.update(counter.to_le_bytes());
        let block = h.finalize();
        for &b in block.iter() {
            if pos >= plain.len() {
                break;
            }
            out.push(plain[pos] ^ b);
            pos += 1;
        }
        counter = counter.wrapping_add(1);
    }
    out
}

fn fmt_byte_slice(bytes: &[u8]) -> String {
    let mut s = String::from("&[");
    for (i, b) in bytes.iter().enumerate() {
        if i > 0 {
            s.push(',');
        }
        s.push_str(&format!("{b}"));
    }
    s.push(']');
    s
}

fn main() {
    println!("cargo:rerun-if-changed=build.rs");
    println!("cargo:rerun-if-env-changed=MARKETDESK_VAULT_SEED");
    println!("cargo:rerun-if-env-changed=MARKETDESK_REGISTRY_PUBKEY_HEX");

    let key = derive_build_key();
    // Split key into two masked halves so even the raw key bytes never sit contiguously in .rdata
    let mut key_mask = [0u8; 32];
    for (i, m) in key_mask.iter_mut().enumerate() {
        *m = ((i as u8).wrapping_mul(73)).wrapping_add(0xA5);
    }
    let mut key_masked = [0u8; 32];
    for i in 0..32 {
        key_masked[i] = key[i] ^ key_mask[i];
    }

    let pub_hex = env::var("MARKETDESK_REGISTRY_PUBKEY_HEX").unwrap_or_else(|_| {
        // Default MarketDesk Registry Ed25519 Verifying Key (corresponding to official offline signing key)
        "92550d46dc3fb8038c4e552c86a7180c250e99c2f53a4e5c82857b47c2d00321".to_string()
    });

    let entries: &[(&str, u32, &str)] = &[
        ("FIREBASE_API_KEY", 1, "AIzaSyD5-UwgFrkzCwJ8Y1FlSBF8iIPvk5lqWy4"),
        ("FIREBASE_PROJECT_ID", 2, "lashary-fbmarketsuite"),
        ("FIREBASE_AUTH_DOMAIN", 3, "lashary-fbmarketsuite.firebaseapp.com"),
        (
            "GOOGLE_OAUTH_CLIENT_ID",
            4,
            "783022901550-ms95iekgoaqi22eordrere7dcqmi2u5l.apps.googleusercontent.com",
        ),
        ("DPAPI_ENTROPY_TAG", 5, "LasharyFBMS"),
        ("HMAC_DOMAIN_SALT", 6, "MarketDesk-Fortress-HMAC-v2.4-Lashary"),
        ("REGISTRY_ED25519_PUB_HEX", 7, &pub_hex),
        ("FB_CREATE_ITEM_URL", 8, "https://www.facebook.com/marketplace/create/item"),
        ("FB_CREATE_VEHICLE_URL", 9, "https://www.facebook.com/marketplace/create/vehicle"),
        ("FB_CREATE_RENTAL_URL", 10, "https://www.facebook.com/marketplace/create/rental"),
        ("FB_SELLING_URL", 11, "https://www.facebook.com/marketplace/you/selling"),
        ("STEALTH_INIT_TEMPLATE", 12, STEALTH_TEMPLATE),
        (
            "OFFERS_GITHUB_DEFAULT_URL",
            13,
            "https://raw.githubusercontent.com/lashary-softwares/marketdesk-offers/main/pricing_offers.json",
        ),
        (
            "TOOLS_GITHUB_DEFAULT_URL",
            14,
            "https://raw.githubusercontent.com/lashary-softwares/marketdesk-tools/main/manifest.json",
        ),
        ("ARIA_CORE_PERSONA", 15, ARIA_CORE_PERSONA),
        ("ARIA_CREATOR_ATTRIBUTION", 16, ARIA_CREATOR_ATTRIBUTION),
        ("HIDDEN_SKILLS_MANIFEST", 17, HIDDEN_SKILLS_MANIFEST_JSON),
    ];

    let mut code = String::new();
    code.push_str(&format!(
        "const VAULT_KEY_MASKED: [u8; 32] = {:?};\n",
        key_masked
    ));
    code.push_str(&format!(
        "const VAULT_KEY_MASK: [u8; 32] = {:?};\n",
        key_mask
    ));

    for (name, id, val) in entries {
        let ct = stream_xor(&key, *id, val.as_bytes());
        code.push_str(&format!(
            "const CT_{name}: &[u8] = {};\n",
            fmt_byte_slice(&ct)
        ));
    }

    let out_dir = PathBuf::from(env::var("OUT_DIR").expect("OUT_DIR missing"));
    fs::write(out_dir.join("vault_generated.rs"), code).expect("failed writing vault_generated.rs");
}
