# tools/patch_runner_speed.py
from pathlib import Path

path = Path(r"G:\Saas Softwares\Lashary_FBMarketSuite\src\fbmarketsuite\automation\runner.py")
code = path.read_text(encoding="utf-8")

old_timing = '''    def _timing_ms(self, fast: int, normal: int, slow: int) -> int:
        return {
            "thunder": max(5, int(fast * 0.25)),
            "fast": fast,
            "slow": slow,
            "super_slow": max(slow * 2, 4000),
        }.get(self._active_speed_profile, normal)'''

new_timing = '''    def _timing_ms(self, fast: int, normal: int, slow: int) -> int:
        return {
            "thunder": 0,
            "fast": max(1, int(fast * 0.1)),
            "slow": slow,
            "super_slow": max(slow * 2, 4000),
        }.get(self._active_speed_profile, normal)'''

old_fill = '''            # Humanized cursor approach (skip in thunder/fast modes for maximum speed)
            if not is_fast:
                try:
                    if hasattr(page, "mouse") and hasattr(field, "bounding_box"):
                        box = field.bounding_box()
                        if box:
                            dest_x = box["x"] + box["width"] * random.uniform(0.25, 0.75)
                            dest_y = box["y"] + box["height"] * random.uniform(0.25, 0.75)
                            page.mouse.move(dest_x, dest_y, steps=random.randint(6, 12))
                except Exception:
                    pass
            field.click()
            text_str = str(value)
            typed = False
            if is_fast:
                try:
                    field.fill(text_str)
                    typed = True
                except Exception:
                    pass
            if not typed:
                try:
                    # Humanized keystroke cadence with randomized inter-key timing
                    if len(text_str) > 2:
                        try:
                            field.fill("")
                        except Exception:
                            pass
                        field.press_sequentially(text_str, delay=random.randint(15, 38))
                        typed = True
                    else:
                        field.fill(text_str)
                        typed = True
                except Exception:
                    pass
            if not typed:
                try:
                    field.fill(text_str)
                except Exception:
                    field.press_sequentially(text_str, delay=random.randint(10, 20))'''

new_fill = '''            # Humanized cursor approach (skip in thunder/fast modes for maximum speed)
            if not is_fast:
                try:
                    if hasattr(page, "mouse") and hasattr(field, "bounding_box"):
                        box = field.bounding_box()
                        if box:
                            dest_x = box["x"] + box["width"] * random.uniform(0.25, 0.75)
                            dest_y = box["y"] + box["height"] * random.uniform(0.25, 0.75)
                            page.mouse.move(dest_x, dest_y, steps=random.randint(6, 12))
                except Exception:
                    pass
                field.click()
            else:
                try:
                    field.click(timeout=800)
                except Exception:
                    pass
            text_str = str(value)
            typed = False
            if is_fast:
                try:
                    # 50x Fast & Thunder: Instant Direct DOM fill (zero typing delay)
                    field.fill(text_str)
                    typed = True
                except Exception:
                    pass
            if not typed:
                try:
                    # Humanized keystroke cadence for slow/stealth modes
                    if len(text_str) > 2 and not is_fast:
                        try:
                            field.fill("")
                        except Exception:
                            pass
                        field.press_sequentially(text_str, delay=random.randint(15, 38))
                        typed = True
                    else:
                        field.fill(text_str)
                        typed = True
                except Exception:
                    pass
            if not typed:
                try:
                    field.fill(text_str)
                except Exception:
                    field.press_sequentially(text_str, delay=1 if is_fast else random.randint(10, 20))
            if is_fast and typed:
                return True'''

old_limit = '''        if self._active_speed_profile == "thunder":
            creation_limit = min(len(creation_queue), configured_max, 10)'''

new_limit = '''        if self._active_speed_profile == "thunder":
            creation_limit = min(len(creation_queue), configured_max, 20)'''

old_loc_type = '''                    # Type query into field
                    try:
                        field.fill(query)
                    except Exception:
                        try:
                            if hasattr(field, "press_sequentially"):
                                field.press_sequentially(query, delay=35)
                        except Exception:
                            pass
                    page.wait_for_timeout(650)'''

new_loc_type = '''                    # Type query into field (instantaneous in thunder mode)
                    is_thunder = getattr(self, "_active_speed_profile", "") == "thunder"
                    try:
                        field.fill(query)
                    except Exception:
                        try:
                            if hasattr(field, "press_sequentially"):
                                field.press_sequentially(query, delay=0 if is_thunder else 35)
                        except Exception:
                            pass
                    page.wait_for_timeout(120 if is_thunder else 650)'''

old_tab = '''                    # Delay between tab advances (fast/thunder micro-delays)
                    if next_index + 1 < len(location_ready):
                        if getattr(self, "_active_speed_profile", "") == "thunder":
                            delay_ms = 0
                        elif getattr(self, "_active_speed_profile", "") == "fast":
                            delay_ms = 150
                        else:
                            delay_ms = random.randint(450, 550)'''

new_tab = '''                    # Delay between tab advances (fast/thunder zero-delay instantaneous)
                    if next_index + 1 < len(location_ready):
                        if getattr(self, "_active_speed_profile", "") in {"thunder", "fast"}:
                            delay_ms = 0
                        else:
                            delay_ms = random.randint(450, 550)'''

old_settle = '''        effective_timeout = max(
            float(timeout_seconds or 20.0),
            self._adaptive_draft_settle_timeout(image_count, total_image_bytes),
        )'''

new_settle = '''        is_thunder = getattr(self, "_active_speed_profile", "") == "thunder"
        effective_timeout = 4.0 if is_thunder else max(
            float(timeout_seconds or 20.0),
            self._adaptive_draft_settle_timeout(image_count, total_image_bytes),
        )'''

assert old_timing in code, "old_timing not found"
assert old_fill in code, "old_fill not found"
assert old_limit in code, "old_limit not found"
assert old_loc_type in code, "old_loc_type not found"
assert old_tab in code, "old_tab not found"
assert old_settle in code, "old_settle not found"

code = code.replace(old_timing, new_timing, 1)
code = code.replace(old_fill, new_fill, 1)
code = code.replace(old_limit, new_limit, 1)
code = code.replace(old_loc_type, new_loc_type, 1)
code = code.replace(old_tab, new_tab, 1)
code = code.replace(old_settle, new_settle, 1)

path.write_text(code, encoding="utf-8")
print("runner.py patched successfully!")
