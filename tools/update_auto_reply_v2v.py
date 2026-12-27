path = 'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/auto_reply_page.dart'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. State variable
s_target = '  bool _rentalVoiceEnabled = true;'
s_repl = '''  bool _rentalVoiceEnabled = true;
  bool _voiceToVoiceLoop = true;'''
content = content.replace(s_target, s_repl, 1)

# 2. _loadData
l_target = "          _rentalDeliveryMode = _settings['rental_voice_delivery_mode'] ?? 'voice_and_text';"
l_repl = """          _rentalDeliveryMode = _settings['rental_voice_delivery_mode'] ?? 'voice_and_text';
          _voiceToVoiceLoop = _settings['voice_to_voice_loop'] != false;"""
content = content.replace(l_target, l_repl, 1)

# 3. onSaveSettings
save_target = "                    'rental_voice_delivery_mode': _rentalDeliveryMode,"
save_repl = """                    'rental_voice_delivery_mode': _rentalDeliveryMode,
                    'voice_to_voice_loop': _voiceToVoiceLoop,"""
content = content.replace(save_target, save_repl, 1)

# 4. In _buildRentalVoiceSection
switch_target = '''        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text(
            'Enable Realistic Voice Replies for Rental Inquiries',
            style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
          ),
          subtitle: const Text(
            'Automatically detects property & rental questions and dispatches a warm, authentic human voice note into Messenger',
            style: TextStyle(fontSize: 11),
          ),
          value: _rentalVoiceEnabled,
          onChanged: (v) => setState(() => _rentalVoiceEnabled = v),
        ),'''

switch_repl = '''        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text(
            'Enable Realistic Voice Replies for Rental Inquiries',
            style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
          ),
          subtitle: const Text(
            'Automatically detects property & rental questions and dispatches a warm, authentic human voice note into Messenger',
            style: TextStyle(fontSize: 11),
          ),
          value: _rentalVoiceEnabled,
          onChanged: (v) => setState(() => _rentalVoiceEnabled = v),
        ),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text(
            'Buyer Voice-to-Text & Voice-to-Voice Loop',
            style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
          ),
          subtitle: const Text(
            'Automatically transcribes incoming buyer audio notes and acknowledges their voice message directly',
            style: TextStyle(fontSize: 11),
          ),
          value: _voiceToVoiceLoop,
          onChanged: (v) => setState(() => _voiceToVoiceLoop = v),
        ),'''
content = content.replace(switch_target, switch_repl, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated auto_reply_page.dart with voice-to-voice loop switch!')
