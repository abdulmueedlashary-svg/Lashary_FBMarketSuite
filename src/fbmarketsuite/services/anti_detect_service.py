"""Ultra Anti-Detection, Fingerprint Masking & Humanized Automation Engine.

Provides:
1. Full stealth script injection (masks navigator.webdriver, canvas/WebGL noise, AudioContext jitter, chrome runtime spoofing)
2. Calibrated humanized typing with Gaussian delays and natural pauses
3. Curved cubic Bezier mouse movements with acceleration and deceleration
4. 4-speed profile timing orchestrator: Super Fast, Fast, Normal, Slow
5. Mobile vs Desktop viewport and User-Agent profile generators
"""

from __future__ import annotations

import json
import math
import random
import time
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Tuple, Union


@dataclass
class FingerprintProfile:
    profile_id: str
    user_agent: str
    platform: str
    gpu_vendor: str
    gpu_renderer: str
    hardware_concurrency: int
    device_memory: int
    screen_width: int
    screen_height: int
    screen_avail_width: int
    screen_avail_height: int
    color_depth: int
    pixel_depth: int
    canvas_noise_seed: float
    audio_noise_seed: float
    webrtc_protect: bool
    is_mobile: bool
    battery_level: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FingerprintProfile":
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__})


class AntiDetectService:
    """Anti-detection stealth, fingerprint defense, rotation, and human simulation service."""

    DESKTOP_GPUS = [
        # Authentic NVIDIA Cards
        ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 4070 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 3080 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce GTX 1660 SUPER Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 4060 Laptop GPU Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        # Authentic AMD Radeon Cards
        ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon RX 6700 XT Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon RX 580 Series Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon(TM) Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        # Authentic Intel Cards
        ("Google Inc. (Intel)", "ANGLE (Intel, Intel(R) Iris(R) Xe Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (Intel)", "ANGLE (Intel, Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ]

    MOBILE_GPUS = [
        ("Qualcomm", "Adreno (TM) 740"),
        ("Qualcomm", "Adreno (TM) 730"),
        ("ARM", "Mali-G715-MC11"),
        ("Apple Inc.", "Apple GPU"),
    ]

    DESKTOP_RESOLUTIONS = [
        (1920, 1080, 1920, 1040),
        (2560, 1440, 2560, 1400),
        (1536, 864, 1536, 824),
        (1440, 900, 1440, 860),
        (1366, 768, 1366, 728),
        (1680, 1050, 1680, 1010),
    ]

    DESKTOP_USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 Edg/125.0.0.0",
    ]

    _account_fingerprints: Dict[str, FingerprintProfile] = {}

    @classmethod
    def generate_fingerprint(
        cls,
        seed: Optional[str] = None,
        is_mobile: bool = False,
    ) -> FingerprintProfile:
        """Generate a realistic, consistent or randomized hardware & browser fingerprint profile."""
        rng = random.Random(seed) if seed is not None else random.Random()

        profile_id = f"fp_{abs(hash(seed or (time.time() + random.random()))) % 10000000:07d}"

        if is_mobile:
            gpu_vendor, gpu_renderer = rng.choice(cls.MOBILE_GPUS)
            user_agent = cls.MOBILE_DEVICES["samsung_galaxy_s23"]["user_agent"]
            platform = "Linux armv81"
            screen_width, screen_height = 412, 915
            screen_avail_width, screen_avail_height = 412, 915
            hardware_concurrency = rng.choice([8, 12])
            device_memory = rng.choice([8, 12])
        else:
            gpu_vendor, gpu_renderer = rng.choice(cls.DESKTOP_GPUS)
            user_agent = rng.choice(cls.DESKTOP_USER_AGENTS)
            platform = "Win32"
            sw, sh, saw, sah = rng.choice(cls.DESKTOP_RESOLUTIONS)
            screen_width, screen_height = sw, sh
            screen_avail_width, screen_avail_height = saw, sah
            hardware_concurrency = rng.choice([4, 8, 12, 16])
            device_memory = rng.choice([8, 16, 32])

        canvas_seed = round(rng.uniform(0.12, 0.98), 6)
        audio_seed = round(rng.uniform(0.12, 0.98), 6)
        battery_level = round(rng.uniform(0.85, 1.0), 2)

        return FingerprintProfile(
            profile_id=profile_id,
            user_agent=user_agent,
            platform=platform,
            gpu_vendor=gpu_vendor,
            gpu_renderer=gpu_renderer,
            hardware_concurrency=hardware_concurrency,
            device_memory=device_memory,
            screen_width=screen_width,
            screen_height=screen_height,
            screen_avail_width=screen_avail_width,
            screen_avail_height=screen_avail_height,
            color_depth=24,
            pixel_depth=24,
            canvas_noise_seed=canvas_seed,
            audio_noise_seed=audio_seed,
            webrtc_protect=True,
            is_mobile=is_mobile,
            battery_level=battery_level,
        )

    @classmethod
    def get_account_fingerprint(
        cls,
        account_id: str = "",
        rotate: bool = False,
        is_mobile: bool = False,
    ) -> FingerprintProfile:
        """Get consistent device fingerprint for an account, or generate a newly rotated profile."""
        acc_key = str(account_id or "").strip().lower()
        if not rotate and acc_key and acc_key in cls._account_fingerprints:
            return cls._account_fingerprints[acc_key]

        seed = None if (rotate or not acc_key) else acc_key
        fp = cls.generate_fingerprint(seed=seed, is_mobile=is_mobile)
        if acc_key:
            cls._account_fingerprints[acc_key] = fp
        return fp

    SPEED_PROFILES = {
        "super_fast": {
            "name": "Super Fast",
            "action_delay_range": (0.1, 0.25),
            "key_delay_range": (0.008, 0.018),
            "word_pause_range": (0.04, 0.09),
            "mouse_steps_range": (8, 15),
            "page_pause_range": (0.3, 0.8),
        },
        "fast": {
            "name": "Fast",
            "action_delay_range": (0.3, 0.65),
            "key_delay_range": (0.02, 0.045),
            "word_pause_range": (0.08, 0.18),
            "mouse_steps_range": (15, 25),
            "page_pause_range": (0.8, 1.5),
        },
        "normal": {
            "name": "Normal (Recommended)",
            "action_delay_range": (0.8, 1.8),
            "key_delay_range": (0.045, 0.095),
            "word_pause_range": (0.15, 0.35),
            "mouse_steps_range": (25, 45),
            "page_pause_range": (1.5, 3.2),
        },
        "slow": {
            "name": "Slow (Maximum Stealth)",
            "action_delay_range": (2.0, 4.5),
            "key_delay_range": (0.09, 0.17),
            "word_pause_range": (0.3, 0.75),
            "mouse_steps_range": (40, 70),
            "page_pause_range": (3.5, 6.5),
        },
    }

    MOBILE_DEVICES = {
        "samsung_galaxy_s23": {
            "user_agent": "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.6367.113 Mobile Safari/537.36",
            "viewport": {"width": 412, "height": 915},
            "device_scale_factor": 2.625,
            "is_mobile": True,
            "has_touch": True,
        },
        "iphone_15_pro": {
            "user_agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4.1 Mobile/15E148 Safari/604.1",
            "viewport": {"width": 393, "height": 852},
            "device_scale_factor": 3.0,
            "is_mobile": True,
            "has_touch": True,
        },
    }

    @classmethod
    def get_speed_config(cls, speed_profile: str) -> Dict[str, Any]:
        """Get calibrated timing parameters for requested speed."""
        key = str(speed_profile or "normal").casefold().replace(" ", "_")
        return cls.SPEED_PROFILES.get(key, cls.SPEED_PROFILES["normal"])

    @classmethod
    def calculate_action_delay(cls, speed_profile: str) -> float:
        """Random delay between actions in seconds."""
        cfg = cls.get_speed_config(speed_profile)
        low, high = cfg["action_delay_range"]
        return random.uniform(low, high)

    @classmethod
    def calculate_typing_delays(cls, text: str, speed_profile: str) -> List[float]:
        """Generate human-like typing delays with word pauses."""
        cfg = cls.get_speed_config(speed_profile)
        k_low, k_high = cfg["key_delay_range"]
        w_low, w_high = cfg["word_pause_range"]

        delays = []
        for char in text:
            if char in (" ", "\n", "\t"):
                # Natural pause at word boundaries
                delays.append(random.uniform(w_low, w_high))
            elif char in (",", ".", ";", ":", "!", "?"):
                # Natural punctuation pause
                delays.append(random.uniform(w_low * 1.2, w_high * 1.5))
            else:
                # Gaussian distributed key strike
                delays.append(max(0.005, random.gauss((k_low + k_high) / 2, (k_high - k_low) / 4)))
        return delays

    @classmethod
    def generate_bezier_curve(
        cls,
        start: Tuple[float, float],
        end: Tuple[float, float],
        steps: int = 30,
        deviation: float = 0.25,
    ) -> List[Tuple[int, int]]:
        """Calculate smooth cubic Bezier curve points with natural human hand tremor and arc."""
        x0, y0 = start
        x3, y3 = end

        dx = x3 - x0
        dy = y3 - y0
        dist = math.hypot(dx, dy)

        # Generate control points with perpendicular deviation
        dev = dist * deviation
        ctrl1_x = x0 + dx * 0.25 + random.uniform(-dev, dev)
        ctrl1_y = y0 + dy * 0.25 + random.uniform(-dev, dev)

        ctrl2_x = x0 + dx * 0.75 + random.uniform(-dev, dev)
        ctrl2_y = y0 + dy * 0.75 + random.uniform(-dev, dev)

        points = []
        for i in range(steps + 1):
            t = i / steps
            # Ease in-out timing parameter
            t_ease = t * t * (3 - 2 * t)

            # Cubic Bezier formula
            cx = (
                (1 - t_ease) ** 3 * x0
                + 3 * (1 - t_ease) ** 2 * t_ease * ctrl1_x
                + 3 * (1 - t_ease) * t_ease ** 2 * ctrl2_x
                + t_ease ** 3 * x3
            )
            cy = (
                (1 - t_ease) ** 3 * y0
                + 3 * (1 - t_ease) ** 2 * t_ease * ctrl1_y
                + 3 * (1 - t_ease) * t_ease ** 2 * ctrl2_y
                + t_ease ** 3 * y3
            )

            # Micro-tremor
            if 0 < i < steps:
                cx += random.gauss(0, 0.8)
                cy += random.gauss(0, 0.8)

            points.append((int(round(cx)), int(round(cy))))

        return points

    @classmethod
    def stealth_init_script(cls, fingerprint: Optional[FingerprintProfile] = None) -> str:
        """JavaScript snippet injected on every page load to defeat bot heuristics and spoof hardware."""
        fp = fingerprint or cls.generate_fingerprint(seed="default")

        gpu_vendor = fp.gpu_vendor.replace("'", "\\'")
        gpu_renderer = fp.gpu_renderer.replace("'", "\\'")
        canvas_seed = float(fp.canvas_noise_seed)
        audio_seed = float(fp.audio_noise_seed)
        hw_concurrency = int(fp.hardware_concurrency)
        dev_mem = int(fp.device_memory)
        sw = int(fp.screen_width)
        sh = int(fp.screen_height)
        saw = int(fp.screen_avail_width)
        sah = int(fp.screen_avail_height)
        cd = int(fp.color_depth)
        battery_level = float(fp.battery_level)
        webrtc_protect = "true" if fp.webrtc_protect else "false"

        return f"""
        (() => {{
            // 1. Mask navigator.webdriver on instance and prototype
            try {{
                delete Object.getPrototypeOf(navigator).webdriver;
            }} catch (e) {{}}
            Object.defineProperty(navigator, 'webdriver', {{
                get: () => undefined,
                configurable: true
            }});

            // 2. Playwright / CDP runtime cleanup
            try {{
                delete window.__playwright;
                delete window.__pw_manual;
            }} catch(e) {{}}
            for (const key of Object.keys(window)) {{
                if (key.match(/^cdc_[a-zA-Z0-9]+_/)) {{
                    try {{ delete window[key]; }} catch(e) {{}}
                }}
            }}

            // 3. Mock window.chrome object
            if (!window.chrome) {{
                window.chrome = {{}};
            }}
            window.chrome.app = {{
                isInstalled: false,
                InstallState: {{ DISABLED: 'disabled', INSTALLED: 'installed', NOT_INSTALLED: 'not_installed' }},
                RunningState: {{ CANNOT_RUN: 'cannot_run', READY_TO_RUN: 'ready_to_run', RUNNING: 'running' }}
            }};
            window.chrome.runtime = {{
                OnInstalledReason: {{}},
                OnRestartRequiredReason: {{}},
                PlatformArch: {{}},
                PlatformNaclArch: {{}},
                PlatformOs: {{}},
                RequestUpdateCheckStatus: {{}}
            }};
            window.chrome.csi = function() {{}};
            window.chrome.loadTimes = function() {{}};

            // 4. Hardware Concurrency & Device Memory Spoofing
            Object.defineProperty(navigator, 'hardwareConcurrency', {{
                get: () => {hw_concurrency},
                configurable: true
            }});
            Object.defineProperty(navigator, 'deviceMemory', {{
                get: () => {dev_mem},
                configurable: true
            }});

            // 5. Languages & Plugins
            Object.defineProperty(navigator, 'languages', {{
                get: () => ['en-US', 'en'],
                configurable: true
            }});

            // 6. Dynamic WebGL vendor & renderer spoofing
            const getParameterProto = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {{
                // 37445 = UNMASKED_VENDOR_WEBGL, 37446 = UNMASKED_RENDERER_WEBGL
                if (parameter === 37445) {{
                    return '{gpu_vendor}';
                }}
                if (parameter === 37446) {{
                    return '{gpu_renderer}';
                }}
                return getParameterProto.apply(this, arguments);
            }};

            if (typeof WebGL2RenderingContext !== 'undefined') {{
                const getParameter2Proto = WebGL2RenderingContext.prototype.getParameter;
                WebGL2RenderingContext.prototype.getParameter = function(parameter) {{
                    if (parameter === 37445) {{
                        return '{gpu_vendor}';
                    }}
                    if (parameter === 37446) {{
                        return '{gpu_renderer}';
                    }}
                    return getParameter2Proto.apply(this, arguments);
                }};
            }}

            // 7. Dynamic Canvas Micro-noise with seeded permutation
            const toDataURLProto = HTMLCanvasElement.prototype.toDataURL;
            HTMLCanvasElement.prototype.toDataURL = function() {{
                try {{
                    const ctx = this.getContext('2d');
                    if (ctx && this.width > 0 && this.height > 0) {{
                        const imgData = ctx.getImageData(0, 0, Math.min(this.width, 16), Math.min(this.height, 16));
                        const seed = {canvas_seed};
                        for (let i = 0; i < imgData.data.length; i += 4) {{
                            imgData.data[i] = (imgData.data[i] + Math.floor(Math.sin(i * seed) * 2 + 1)) % 256;
                        }}
                        ctx.putImageData(imgData, 0, 0);
                    }}
                }} catch (e) {{}}
                return toDataURLProto.apply(this, arguments);
            }};

            // 8. AudioContext Fingerprint Perturbation
            if (typeof AudioBuffer !== 'undefined') {{
                const origGetChannelData = AudioBuffer.prototype.getChannelData;
                AudioBuffer.prototype.getChannelData = function() {{
                    const data = origGetChannelData.apply(this, arguments);
                    const seed = {audio_seed};
                    for (let i = 0; i < data.length; i += 100) {{
                        data[i] += Math.sin(i * seed) * 0.0000001;
                    }}
                    return data;
                }};
            }}
            if (typeof AnalyserNode !== 'undefined') {{
                const origGetFloatFreq = AnalyserNode.prototype.getFloatFrequencyData;
                AnalyserNode.prototype.getFloatFrequencyData = function(array) {{
                    origGetFloatFreq.apply(this, arguments);
                    const seed = {audio_seed};
                    for (let i = 0; i < array.length; i += 10) {{
                        array[i] += Math.sin(i * seed) * 0.001;
                    }}
                }};
            }}

            // 9. WebRTC Candidate IP Leak Shield
            if ({webrtc_protect} && typeof RTCPeerConnection !== 'undefined') {{
                const origCreateOffer = RTCPeerConnection.prototype.createOffer;
                RTCPeerConnection.prototype.createOffer = function() {{
                    return origCreateOffer.apply(this, arguments).then(offer => {{
                        if (offer && offer.sdp) {{
                            offer.sdp = offer.sdp.replace(/a=candidate:.+?\\r\\n/g, "");
                        }}
                        return offer;
                    }});
                }};
            }}

            // 10. Screen & Window Dimensions
            try {{
                Object.defineProperty(screen, 'width', {{ get: () => {sw}, configurable: true }});
                Object.defineProperty(screen, 'height', {{ get: () => {sh}, configurable: true }});
                Object.defineProperty(screen, 'availWidth', {{ get: () => {saw}, configurable: true }});
                Object.defineProperty(screen, 'availHeight', {{ get: () => {sah}, configurable: true }});
                Object.defineProperty(screen, 'colorDepth', {{ get: () => {cd}, configurable: true }});
                Object.defineProperty(screen, 'pixelDepth', {{ get: () => {cd}, configurable: true }});
            }} catch (e) {{}}

            // 11. Battery API Mock
            if (navigator.getBattery) {{
                navigator.getBattery = () => Promise.resolve({{
                    charging: true,
                    chargingTime: 0,
                    dischargingTime: Infinity,
                    level: {battery_level},
                    addEventListener: () => {{}},
                    removeEventListener: () => {{}},
                    dispatchEvent: () => true
                }});
            }}

            // 12. Permissions query mock
            if (navigator.permissions && navigator.permissions.query) {{
                const originalQuery = navigator.permissions.query;
                navigator.permissions.query = (parameters) => (
                    parameters.name === 'notifications' ?
                        Promise.resolve({{ state: Notification.permission }}) :
                        originalQuery(parameters)
                );
            }}
        }})();
        """

    @classmethod
    def apply_stealth_to_page(cls, page: Any, fingerprint: Optional[FingerprintProfile] = None) -> None:
        """Inject stealth script into a Playwright page or context."""
        try:
            script = cls.stealth_init_script(fingerprint)
            if hasattr(page, "add_init_script"):
                page.add_init_script(script)
            elif hasattr(page, "evaluate"):
                page.evaluate(script)
        except Exception:
            pass

    @classmethod
    def human_type(cls, page: Any, selector_or_locator: Any, text: str, speed_profile: str = "normal") -> bool:
        """Human-like character typing into input with pauses."""
        try:
            target = selector_or_locator
            if isinstance(selector_or_locator, str):
                target = page.locator(selector_or_locator).first

            target.scroll_into_view_if_needed()
            target.click()
            target.fill("")  # Clear first

            delays = cls.calculate_typing_delays(text, speed_profile)
            for char, delay in zip(text, delays):
                target.type(char)
                time.sleep(delay)

            return True
        except Exception:
            try:
                # Fallback to direct fill if typing fails
                if isinstance(selector_or_locator, str):
                    page.fill(selector_or_locator, text)
                else:
                    selector_or_locator.fill(text)
                return True
            except Exception:
                return False

    @classmethod
    def human_click(cls, page: Any, selector_or_locator: Any, speed_profile: str = "normal") -> bool:
        """Human-like curved mouse approach and click."""
        try:
            target = selector_or_locator
            if isinstance(selector_or_locator, str):
                target = page.locator(selector_or_locator).first

            target.scroll_into_view_if_needed()
            box = target.bounding_box()
            if box and hasattr(page, "mouse"):
                dest_x = box["x"] + box["width"] * random.uniform(0.3, 0.7)
                dest_y = box["y"] + box["height"] * random.uniform(0.3, 0.7)

                # Move in smooth steps
                cfg = cls.get_speed_config(speed_profile)
                steps = random.randint(*cfg["mouse_steps_range"])
                page.mouse.move(dest_x, dest_y, steps=steps)
                time.sleep(random.uniform(0.05, 0.15))
                page.mouse.down()
                time.sleep(random.uniform(0.04, 0.1))
                page.mouse.up()
            else:
                target.click()

            time.sleep(cls.calculate_action_delay(speed_profile))
            return True
        except Exception:
            try:
                if isinstance(selector_or_locator, str):
                    page.click(selector_or_locator)
                else:
                    selector_or_locator.click()
                return True
            except Exception:
                return False
