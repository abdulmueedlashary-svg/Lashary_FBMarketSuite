import 'package:flutter/material.dart';

import '../services/backend_service.dart';
import '../theme/app_theme.dart';
import '../widgets/auto_clicker_view.dart';

class AutoClickerPage extends StatelessWidget {
  const AutoClickerPage({
    super.key,
    required this.backend,
  });

  final BackendClient backend;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textSecondary = isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  color: isLight ? OmniSellerBrand.orangeTint : const Color(0x28FC5C20),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: OmniSellerBrand.orange.withValues(alpha: 0.35),
                    width: 1.5,
                  ),
                ),
                child: const Icon(
                  Icons.ads_click_rounded,
                  color: OmniSellerBrand.orange,
                  size: 24,
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Text(
                          'Precision Auto Clicker Studio',
                          style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                                fontWeight: FontWeight.w700,
                              ),
                        ),
                        const SizedBox(width: 10),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                          decoration: BoxDecoration(
                            color: isLight ? OmniSellerBrand.orangeTint : const Color(0x28FC5C20),
                            borderRadius: BorderRadius.circular(12),
                            border: Border.all(
                              color: OmniSellerBrand.orange.withValues(alpha: 0.35),
                            ),
                          ),
                          child: const Text(
                            'GLOBAL HOTKEY: [F4]',
                            style: TextStyle(
                              color: OmniSellerBrand.orange,
                              fontSize: 10,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Native Windows ctypes user32 clicker engine with human anti-detection jitter, coordinate sequence recording, and background thread execution.',
                      style: TextStyle(color: textMuted, fontSize: 13),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 18),

          // Hotkey & Safety Notice Banner
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            decoration: BoxDecoration(
              color: surfaceInsetColor,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: borderColor),
            ),
            child: Row(
              children: [
                const Icon(Icons.info_outline_rounded, size: 18, color: OmniSellerBrand.orange),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Tip: Press F4 anytime while working in Facebook or any browser window to instantly toggle the clicker ON or OFF. Press Esc to emergency halt.',
                    style: TextStyle(fontSize: 12, color: textSecondary),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: surfaceColor,
                    borderRadius: BorderRadius.circular(6),
                    border: Border.all(color: borderColor),
                  ),
                  child: Text(
                    'F4 TOGGLE',
                    style: TextStyle(
                      fontSize: 10,
                      fontWeight: FontWeight.w600,
                      color: textColor,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),

          // Auto Clicker Core View
          AutoClickerView(backend: backend),
        ],
      ),
    );
  }
}
