"""
Patch pay_per_call_page.dart:
1. Insert an API-key-required banner + tab explainer panel after the page header SizedBox(height:18)
   and before '// 4 High-Impact Metric Cards'.
2. Append two helper widget classes (_ApiKeyChip, _TabExplainer) before the closing }
   of the last class in the file.
"""
import re

path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\pages\pay_per_call_page.dart'

with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# ── 1. INSERT BANNER BEFORE METRIC CARDS ─────────────────────────────────────
ANCHOR = '                  // 4 High-Impact Metric Cards\n'

BANNER = r"""                  // ─── API Keys Required ────────────────────────────────────────────
                  _ApiKeyRequiredBanner(isLight: isLight),
                  const SizedBox(height: 14),

                  // ─── What Each Tab Does ───────────────────────────────────────────
                  _TabGuidePanel(isLight: isLight),
                  const SizedBox(height: 18),

                  // 4 High-Impact Metric Cards
"""

if ANCHOR not in text:
    print("ANCHOR not found, aborting.")
    exit(1)

text = text.replace(ANCHOR, BANNER, 1)

# ── 2. APPEND HELPER CLASSES AT THE END ──────────────────────────────────────
HELPER_CLASSES = r"""

// ─── Helper Widgets ───────────────────────────────────────────────────────────

class _ApiKeyRequiredBanner extends StatelessWidget {
  const _ApiKeyRequiredBanner({required this.isLight});
  final bool isLight;

  @override
  Widget build(BuildContext context) {
    final chips = [
      _ApiKeyChipData(
        label: 'Gemini API Key',
        purpose: 'Admin Question Auto-Solver, AI ad hook generation, listing content AI',
        getKeyUrl: 'aistudio.google.com → Get API Key (Free)',
      ),
      _ApiKeyChipData(
        label: 'Telegram Bot Token + Chat ID',
        purpose: '1-Tap Mobile Closing Bot — receive instant buyer lead push alerts on your phone',
        getKeyUrl: 't.me/BotFather → /newbot',
      ),
      _ApiKeyChipData(
        label: 'Ringba / Retreaver / Twilio (Optional)',
        purpose: 'Trackable rotating phone numbers for Pay-Per-Call affiliate campaigns',
        getKeyUrl: 'ringba.com or twilio.com',
      ),
    ];

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: OmniSellerBrand.orange.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: OmniSellerBrand.orange.withValues(alpha: 0.35)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.key_rounded, size: 16, color: OmniSellerBrand.orange),
              SizedBox(width: 8),
              Text(
                'API KEYS REQUIRED TO UNLOCK FULL FEATURES',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w900,
                  color: OmniSellerBrand.orange,
                  letterSpacing: 0.4,
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: chips.map((c) => _ApiKeyChipWidget(data: c, isLight: isLight)).toList(),
          ),
          const SizedBox(height: 10),
          Text(
            'Configure all keys in Settings → AI Engine & Mobile Alerts. Features show placeholder data until keys are added.',
            style: TextStyle(
              fontSize: 11,
              color: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
            ),
          ),
        ],
      ),
    );
  }
}

class _ApiKeyChipData {
  const _ApiKeyChipData({
    required this.label,
    required this.purpose,
    required this.getKeyUrl,
  });
  final String label;
  final String purpose;
  final String getKeyUrl;
}

class _ApiKeyChipWidget extends StatelessWidget {
  const _ApiKeyChipWidget({required this.data, required this.isLight});
  final _ApiKeyChipData data;
  final bool isLight;

  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: const BoxConstraints(maxWidth: 340),
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        color: isLight ? Colors.white : AppColors.surface,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: OmniSellerBrand.orange.withValues(alpha: 0.25)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.vpn_key_rounded, size: 13, color: OmniSellerBrand.orange),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  data.label,
                  style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: OmniSellerBrand.orange),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            data.purpose,
            style: TextStyle(fontSize: 11, color: isLight ? AppColors.lightTextMuted : AppColors.textMuted),
          ),
          const SizedBox(height: 4),
          Row(
            children: [
              const Icon(Icons.open_in_new_rounded, size: 11, color: AppColors.cyan),
              const SizedBox(width: 4),
              Expanded(
                child: SelectableText(
                  data.getKeyUrl,
                  style: const TextStyle(
                    fontSize: 10,
                    color: AppColors.cyan,
                    decoration: TextDecoration.underline,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _TabGuidePanel extends StatelessWidget {
  const _TabGuidePanel({required this.isLight});
  final bool isLight;

  static const _tabs = [
    _TabGuideEntry(
      icon: Icons.campaign_rounded,
      label: 'Affiliate Niches & Ad Studio',
      description:
          'Build high-payout phone call ad campaigns for Auto Insurance (\$40–\$80/call), '
          'Roofing (\$75–\$150/call), Solar (\$80–\$160/call), ACA Healthcare, and more. '
          'Generate AI ad hooks and deploy trackable phone numbers that earn you per qualifying call.',
      requiresKey: 'Gemini API Key (for AI hook generation)',
    ),
    _TabGuideEntry(
      icon: Icons.groups_rounded,
      label: 'Auto Group Posting & 4h Bump',
      description:
          'Paste Facebook group entry questions and let the Gemini AI Auto-Solver generate '
          '100% compliant, human-sounding answers to guarantee group approval. '
          'Tracks your active group posts and automatically re-bumps them every 4 hours.',
      requiresKey: 'Gemini API Key (for Admin Question Auto-Solver)',
    ),
    _TabGuideEntry(
      icon: Icons.radar_rounded,
      label: 'AI Client Hunting Radar',
      description:
          'Scans Facebook Groups for buyer-intent posts containing keywords like '
          '"ISO", "looking for", "need", or "anyone sell". Surfaces them as hot leads '
          'you can message first. Includes Admin Whitelist Defense to suppress false positives.',
      requiresKey: 'Gemini API Key (for intent scoring)',
    ),
    _TabGuideEntry(
      icon: Icons.security_rounded,
      label: 'Ghosting Radar & Telegram Closing',
      description:
          'Detects which of your marketplace listings are ghosted (not indexed by Facebook search). '
          'Also connects your Telegram Bot so when a buyer messages you, '
          'you get an instant push notification on your phone and can reply with '
          '1-tap closing messages from anywhere — no PC required.',
      requiresKey: 'Telegram Bot Token + Chat ID (from @BotFather)',
    ),
  ];

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: isLight ? Colors.white : AppColors.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: isLight ? AppColors.lightBorder : AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'WHAT EACH TAB DOES',
            style: TextStyle(fontSize: 11, fontWeight: FontWeight.w900, letterSpacing: 0.5),
          ),
          const SizedBox(height: 10),
          ..._tabs.expand((entry) => [
            _TabGuideRow(entry: entry, isLight: isLight),
            if (entry != _tabs.last) const Divider(height: 16),
          ]),
        ],
      ),
    );
  }
}

class _TabGuideEntry {
  const _TabGuideEntry({
    required this.icon,
    required this.label,
    required this.description,
    required this.requiresKey,
  });
  final IconData icon;
  final String label;
  final String description;
  final String requiresKey;
}

class _TabGuideRow extends StatelessWidget {
  const _TabGuideRow({required this.entry, required this.isLight});
  final _TabGuideEntry entry;
  final bool isLight;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          padding: const EdgeInsets.all(6),
          decoration: BoxDecoration(
            color: OmniSellerBrand.orange.withValues(alpha: 0.12),
            borderRadius: BorderRadius.circular(6),
          ),
          child: Icon(entry.icon, size: 16, color: OmniSellerBrand.orange),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(entry.label, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800)),
              const SizedBox(height: 3),
              Text(
                entry.description,
                style: TextStyle(
                  fontSize: 11,
                  color: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
                  height: 1.45,
                ),
              ),
              const SizedBox(height: 4),
              Row(
                children: [
                  const Icon(Icons.key_rounded, size: 11, color: AppColors.cyan),
                  const SizedBox(width: 4),
                  Expanded(
                    child: Text(
                      'Requires: ${entry.requiresKey}',
                      style: const TextStyle(fontSize: 10, color: AppColors.cyan, fontWeight: FontWeight.w700),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }
}
"""

text = text + HELPER_CLASSES

with open(path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(text)

print("Patched successfully.")
