import re

path = 'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/auto_reply_page.dart'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target = '''                    } finally {
                      if (mounted) setState(() => _testingVoice = false);
                    }
                  },
                ),
              ],'''

replacement = '''                    } finally {
                      if (mounted) setState(() => _testingVoice = false);
                    }
                  },
                ),
              ],

              _buildRentalVoiceSection(isLight),'''

if target in content:
    content = content.replace(target, replacement, 1)

methods_to_add = '''  Widget _buildRentalVoiceSection(bool isLight) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 18),
        const Divider(height: 1),
        const SizedBox(height: 18),
        Row(
          children: [
            Container(
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: AppColors.primary.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Icon(Icons.home_work_rounded, size: 20, color: AppColors.primary),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Text(
                        'Realistic Voice Reply for Home Rentals',
                        style: TextStyle(fontWeight: FontWeight.w800, fontSize: 14),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: AppColors.success.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(4),
                          border: Border.all(color: AppColors.success.withValues(alpha: 0.4)),
                        ),
                        child: const Text(
                          'NEURAL LEASING AGENT',
                          style: TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w800,
                            color: AppColors.success,
                            letterSpacing: 0.5,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 3),
                  Text(
                    'When prospective tenants inquire about rent, tours, deposits, or bedrooms, OmniSeller automatically generates and sends an ultra-realistic human leasing agent voice note.',
                    style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextMuted : AppColors.textMuted),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        SwitchListTile(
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
        if (_rentalVoiceEnabled) ...[
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                flex: 2,
                child: DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: const [
                    'en-US-JennyNeural',
                    'en-US-GuyNeural',
                    'en-US-AriaNeural',
                    'en-US-ChristopherNeural',
                    'ur-PK-UzmaNeural',
                    'ur-PK-AsadNeural',
                  ].contains(_rentalVoiceSelected) ? _rentalVoiceSelected : 'en-US-JennyNeural',
                  decoration: const InputDecoration(
                    labelText: 'Leasing Agent Voice Persona',
                    border: OutlineInputBorder(),
                  ),
                  items: const [
                    DropdownMenuItem(
                      value: 'en-US-JennyNeural',
                      child: Text('Jenny (English • Warm & Friendly Property Manager)'),
                    ),
                    DropdownMenuItem(
                      value: 'en-US-GuyNeural',
                      child: Text('Guy (English • Professional Leasing Agent)'),
                    ),
                    DropdownMenuItem(
                      value: 'en-US-AriaNeural',
                      child: Text('Aria (English • Polished Real Estate Specialist)'),
                    ),
                    DropdownMenuItem(
                      value: 'en-US-ChristopherNeural',
                      child: Text('Christopher (English • Experienced Broker)'),
                    ),
                    DropdownMenuItem(
                      value: 'ur-PK-UzmaNeural',
                      child: Text('Uzma (Urdu • Native Pakistani Property Manager)'),
                    ),
                    DropdownMenuItem(
                      value: 'ur-PK-AsadNeural',
                      child: Text('Asad (Urdu • Native Pakistani Real Estate Consultant)'),
                    ),
                  ],
                  onChanged: (val) {
                    if (val != null) setState(() => _rentalVoiceSelected = val);
                  },
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                flex: 1,
                child: DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: const ['voice_and_text', 'voice_only', 'text_only'].contains(_rentalDeliveryMode)
                      ? _rentalDeliveryMode
                      : 'voice_and_text',
                  decoration: const InputDecoration(labelText: 'Delivery Mode', border: OutlineInputBorder()),
                  items: const [
                    DropdownMenuItem(
                      value: 'voice_and_text',
                      child: Text('Voice Note + Text (Recommended)'),
                    ),
                    DropdownMenuItem(
                      value: 'voice_only',
                      child: Text('Voice Note Only'),
                    ),
                    DropdownMenuItem(
                      value: 'text_only',
                      child: Text('Text Only'),
                    ),
                  ],
                  onChanged: (val) {
                    if (val != null) setState(() => _rentalDeliveryMode = val);
                  },
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: DropdownButtonFormField<String>(
                  isExpanded: true,
                  initialValue: const [
                    'AVAILABILITY',
                    'PRICE_DEPOSIT',
                    'TOUR_VIEWING',
                    'APPLICATION',
                    'PETS_POLICIES',
                    'SPECS',
                  ].contains(_rentalPreviewIntent) ? _rentalPreviewIntent : 'AVAILABILITY',
                  decoration: const InputDecoration(
                    labelText: 'Sample Inquiry Scenario',
                    border: OutlineInputBorder(),
                  ),
                  items: const [
                    DropdownMenuItem(
                      value: 'AVAILABILITY',
                      child: Text('Availability ("Is this house available?")'),
                    ),
                    DropdownMenuItem(
                      value: 'PRICE_DEPOSIT',
                      child: Text('Rent & Deposit ("What is the rent and deposit?")'),
                    ),
                    DropdownMenuItem(
                      value: 'TOUR_VIEWING',
                      child: Text('Tour Scheduling ("Can I come see the place today?")'),
                    ),
                    DropdownMenuItem(
                      value: 'APPLICATION',
                      child: Text('Application ("How do I apply and credit requirements?")'),
                    ),
                    DropdownMenuItem(
                      value: 'PETS_POLICIES',
                      child: Text('Pets Policy ("Are dogs or cats allowed?")'),
                    ),
                    DropdownMenuItem(
                      value: 'SPECS',
                      child: Text('Layout & Specs ("How many bedrooms and parking?")'),
                    ),
                  ],
                  onChanged: (val) {
                    if (val != null) setState(() => _rentalPreviewIntent = val);
                  },
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: isLight ? Colors.grey.shade100 : const Color(0xFF161922),
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: isLight ? Colors.grey.shade300 : const Color(0xFF262A36)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.record_voice_over_rounded, size: 14, color: AppColors.primary),
                    const SizedBox(width: 6),
                    Text(
                      'Spoken Voice Script Preview (' + (_rentalVoiceSelected.contains('ur-PK') ? 'Urdu' : 'English') + ')',
                      style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  _getRentalSampleText(_rentalPreviewIntent, _rentalVoiceSelected.contains('ur-PK')),
                  style: TextStyle(
                    fontSize: 12,
                    fontStyle: FontStyle.italic,
                    color: isLight ? Colors.black87 : Colors.white70,
                    height: 1.4,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),
          AudioWaveformPlayer(
            voiceName: _rentalVoiceSelected,
            deliveryMode: _rentalDeliveryMode,
            isPlaying: _testingRentalVoice,
            statusText: _rentalVoiceTestResult,
            sampleDurationSeconds: 6,
            onPlayToggle: () async {
              if (_testingRentalVoice) {
                setState(() {
                  _testingRentalVoice = false;
                  _rentalVoiceTestResult = 'Playback stopped.';
                });
                return;
              }
              setState(() {
                _testingRentalVoice = true;
                _rentalVoiceTestResult = 'Synthesizing realistic rental voice note...';
              });
              try {
                if (widget.onTestRentalVoice != null) {
                  final res = await widget.onTestRentalVoice!(
                    voiceId: _rentalVoiceSelected,
                    intent: _rentalPreviewIntent,
                    price: r'$1,500/mo',
                    location: 'Local Area',
                  );
                  if (mounted) {
                    setState(() {
                      _rentalVoiceTestResult = res['message'] ?? (res['ok'] == true ? 'Playing voice note!' : 'Synthesis failed');
                    });
                  }
                }
              } catch (e) {
                if (mounted) setState(() => _rentalVoiceTestResult = 'Voice error: $e');
              } finally {
                if (mounted) setState(() => _testingRentalVoice = false);
              }
            },
          ),
        ],
      ],
    );
  }

  String _getRentalSampleText(String intent, bool isUrdu) {
    if (isUrdu) {
      if (intent == 'AVAILABILITY') {
        return 'السلام علیکم! رینٹل پراپرٹی کے بارے میں پوچھنے کا شکریہ۔ جی ہاں یہ مکان ابھی بالکل دستیاب ہے۔ کیا آپ اس ہفتے اس کا وزٹ کرنا چاہیں گے؟';
      }
      if (intent == 'PRICE_DEPOSIT') {
        return 'السلام علیکم! اس کا کرایہ پندرہ سو ڈالر ہے، اور سیکیورٹی ڈپازٹ ایک ماہ کا کرایہ ہے۔ کیا آپ وزٹ کا ٹائم فکس کرنا چاہتے ہیں؟';
      }
      if (intent == 'TOUR_VIEWING') {
        return 'السلام علیکم! آپ کا وزٹ شیڈول کرنے میں مجھے خوشی ہوگی۔ ہمارے پاس آج دوپہر اور کل کے ٹائم سلاٹس خالی ہیں۔ آپ کو کون سا وقت مناسب رہے گا؟';
      }
      return 'السلام علیکم! رینٹل پراپرٹی میں دلچسپی لینے کا شکریہ۔ اگر آپ کا کوئی سوال ہے یا وزٹ کرنا چاہتے ہیں تو مجھے ضرور بتائیں۔';
    }

    if (intent == 'AVAILABILITY') {
      return '"Hey Sarah! Thanks so much for reaching out about the rental home. Yes, it is currently available and ready for move-in! It\\'s a wonderful, clean property with great natural lighting. When are you looking to move, and would you like to come by for a quick in-person tour this week?"';
    }
    if (intent == 'PRICE_DEPOSIT') {
      return '"Hey Sarah! The rent is $1,500 per month, and the security deposit is one month\\'s rent. Water and trash services are included, so it\\'s very manageable. Would you like me to send over the application link or schedule a tour?"';
    }
    if (intent == 'TOUR_VIEWING') {
      return '"Hey Sarah! We would love to show you around the property! I have tour openings available both this afternoon and tomorrow morning. What day and time works best for your schedule to come take a look?"';
    }
    if (intent == 'APPLICATION') {
      return '"Hey Sarah! Applying is super quick and straightforward. All we ask for is standard proof of income and a quick background check. Would you like me to drop the online application link right here in chat for you?"';
    }
    if (intent == 'PETS_POLICIES') {
      return '"Hey Sarah! Yes, pets are welcome with a small refundable deposit! The property has great areas nearby for walks as well. What kind of pet do you have, and would you like to schedule a showing?"';
    }
    return '"Hey Sarah! The property offers a spacious, bright layout with generous closets and parking. Everything is clean and move-in ready. Would you like to come tour it this week so you can see the layout firsthand?"';
  }
}
'''

last_brace = content.rfind('}')
content = content[:last_brace] + methods_to_add

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Applied _buildRentalVoiceSection successfully!')
