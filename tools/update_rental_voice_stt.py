path = 'G:/Saas Softwares/Lashary_FBMarketSuite/src/fbmarketsuite/services/rental_voice_service.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target = '''    def generate_rental_voice_script(
        cls,
        buyer_name: str,
        inquiry_text: str = "",
        listing_title: str = "",
        price: str = "",
        location: str = "",
        sub_intent: str | None = None,
        is_urdu: bool = False,
    ) -> str:'''

replacement = '''    def generate_rental_voice_script(
        cls,
        buyer_name: str,
        inquiry_text: str = "",
        listing_title: str = "",
        price: str = "",
        location: str = "",
        sub_intent: str | None = None,
        is_urdu: bool = False,
        is_voice_inquiry: bool = False,
    ) -> str:'''

assert target in content, 'target not found in rental_voice_service'
content = content.replace(target, replacement, 1)

# Add acknowledgment of voice note if is_voice_inquiry
voice_check = '''        # Check if buyer sent a voice note
        is_voice = is_voice_inquiry or "[Voice" in inquiry_text or "voice note" in inquiry_text.lower()
        voice_opener_en = "Thanks so much for sending over your voice message! " if is_voice else "Thanks so much for reaching out about the rental home. "
        voice_opener_ur = "آپ کے وائس میسج کا بہت شکریہ۔ " if is_voice else "رینٹل پراپرٹی کے بارے میں پوچھنے کا شکریہ۔ "'''

seed_target = '        seed = abs(hash(name + inquiry_text + listing_title)) % 3'
content = content.replace(seed_target, voice_check + '\n\n' + seed_target, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated rental_voice_service.py with voice inquiry acknowledgment!')
