path = 'G:/Saas Softwares/Lashary_FBMarketSuite/src/fbmarketsuite/services/rental_voice_service.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target = '''        # GENERAL_RENTAL
        scripts = ['''

replacement = '''        # GENERAL_RENTAL
        if is_voice:
            return (
                f"Hey {name}! Thanks so much for sending over your voice message about our rental home{loc_str}. "
                f"It's a wonderful, clean property with plenty of space. "
                f"Would you like to schedule a quick tour this week to check it out in person?"
            )
        scripts = ['''

assert target in content, 'target not found'
content = content.replace(target, replacement, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated rental_voice_service.py successfully!')
