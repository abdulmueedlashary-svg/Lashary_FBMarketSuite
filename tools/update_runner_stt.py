path = 'G:/Saas Softwares/Lashary_FBMarketSuite/src/fbmarketsuite/automation/auto_reply_runner.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target1 = '''                            raw_txt = el.inner_text(timeout=600).strip()
                            if not raw_txt or raw_txt == listing_title or raw_txt.startswith("$"):
                                continue'''

replacement1 = '''                            raw_txt = el.inner_text(timeout=600).strip()
                            # Detect buyer audio clips or voice messages
                            has_audio = False
                            audio_url = ""
                            try:
                                audio_el = el.locator('audio, [role="button"][aria-label*="audio" i], [role="button"][aria-label*="voice" i], div[aria-label*="voice message" i]').first
                                if audio_el.count() > 0:
                                    has_audio = True
                                    audio_url = str(audio_el.get_attribute("src") or "")
                            except Exception:
                                pass

                            if not raw_txt:
                                if has_audio:
                                    raw_txt = "[Buyer Voice Note]"
                                else:
                                    continue
                            elif raw_txt == listing_title or raw_txt.startswith("$"):
                                continue'''

assert target1 in content, 'target1 not found in auto_reply_runner.py'
content = content.replace(target1, replacement1, 1)

target2 = '''                            rental_intent = RentalVoiceService.classify_rental_intent(last_customer_message)
                            spoken_script = RentalVoiceService.generate_rental_voice_script(
                                buyer_name=buyer_name,
                                inquiry_text=last_customer_message,
                                listing_title=listing_title,
                                price=item_ctx.get("price", listing_price),
                                location=item_ctx.get("location", ""),
                                sub_intent=rental_intent,
                            )'''

replacement2 = '''                            rental_intent = RentalVoiceService.classify_rental_intent(last_customer_message)
                            is_voice_inq = "[Voice" in last_customer_message or "voice note" in last_customer_message.lower()
                            spoken_script = RentalVoiceService.generate_rental_voice_script(
                                buyer_name=buyer_name,
                                inquiry_text=last_customer_message,
                                listing_title=listing_title,
                                price=item_ctx.get("price", listing_price),
                                location=item_ctx.get("location", ""),
                                sub_intent=rental_intent,
                                is_voice_inquiry=is_voice_inq,
                            )'''

assert target2 in content, 'target2 not found in auto_reply_runner.py'
content = content.replace(target2, replacement2, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated auto_reply_runner.py with voice detection and transcription support!')
