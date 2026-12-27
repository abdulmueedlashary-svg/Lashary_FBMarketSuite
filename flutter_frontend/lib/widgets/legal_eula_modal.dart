import 'package:flutter/material.dart';

import '../constants/app_strings.dart';
import '../theme/app_theme.dart';
import 'glass_card.dart';

/// First-time launch EULA, Terms of Service & Anonymous Crash Diagnostics modal.
class LegalEulaModal extends StatefulWidget {
  const LegalEulaModal({
    super.key,
    required this.onAccept,
  });

  final Future<void> Function({required bool telemetryOptIn}) onAccept;

  static Future<void> showIfRequired({
    required BuildContext context,
    required bool eulaAccepted,
    required Future<void> Function({required bool telemetryOptIn}) onAccept,
  }) async {
    if (eulaAccepted) return;
    await showDialog<void>(
      context: context,
      barrierDismissible: false,
      barrierColor: Colors.black.withValues(alpha: 0.85),
      builder: (ctx) => LegalEulaModal(onAccept: onAccept),
    );
  }

  @override
  State<LegalEulaModal> createState() => _LegalEulaModalState();
}

class _LegalEulaModalState extends State<LegalEulaModal> {
  bool _eulaAccepted = false;
  bool _telemetryOptIn = true;
  bool _isSubmitting = false;

  Future<void> _handleConfirm() async {
    if (!_eulaAccepted || _isSubmitting) return;
    setState(() => _isSubmitting = true);
    try {
      await widget.onAccept(telemetryOptIn: _telemetryOptIn);
      if (mounted) {
        Navigator.of(context, rootNavigator: true).pop();
      }
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textSecondary = isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;

    return Dialog(
      backgroundColor: Colors.transparent,
      insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 680, maxHeight: 720),
        child: GlassCard(
          child: Padding(
            padding: const EdgeInsets.all(28),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Header
                Row(
                  children: [
                    Container(
                      width: 48,
                      height: 48,
                      decoration: BoxDecoration(
                        color: isLight ? OmniSellerBrand.orangeTint : const Color(0x28FC5C20),
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: OmniSellerBrand.orange.withValues(alpha: 0.35)),
                      ),
                      child: const Icon(
                        Icons.verified_user_rounded,
                        color: OmniSellerBrand.orange,
                        size: 26,
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Text(
                                AppStrings.appName,
                                style: TextStyle(
                                  fontSize: 20,
                                  fontWeight: FontWeight.w900,
                                  color: textColor,
                                  letterSpacing: -0.4,
                                ),
                              ),
                              const SizedBox(width: 8),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                decoration: BoxDecoration(
                                  color: isLight ? OmniSellerBrand.orangeTint : const Color(0x28FC5C20),
                                  borderRadius: BorderRadius.circular(6),
                                  border: Border.all(color: OmniSellerBrand.orange.withValues(alpha: 0.3)),
                                ),
                                child: const Text(
                                  'v2.0 OS',
                                  style: TextStyle(
                                    fontSize: 10,
                                    fontWeight: FontWeight.w800,
                                    color: OmniSellerBrand.orange,
                                  ),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 2),
                          Text(
                            'Terms of Service, EULA & Diagnostic Telemetry Setup',
                            style: TextStyle(
                              fontSize: 12,
                              color: textSecondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 20),

                // Scrollable Terms Document
                Expanded(
                  child: Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: surfaceInsetColor,
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: borderColor),
                    ),
                    child: ListView(
                      children: [
                        _sectionTitle('1. End User License Agreement (EULA)'),
                        _sectionBody(
                          'OmniSeller is proprietary commercial software licensed by Lashary Softwares. '
                          'Your subscription grants a non-exclusive license to operate automation runners '
                          'on your subscribed cryptographic hardware seats (1 to 15 PCs). Reverse engineering, '
                          'cracking, unauthorized redistribution, or sub-licensing is strictly prohibited.',
                          textSecondary,
                        ),
                        const SizedBox(height: 14),
                        _sectionTitle('2. Independent Marketplace Automation Notice'),
                        _sectionBody(
                          'OmniSeller is an independent productivity suite and is not affiliated, sponsored, '
                          'or endorsed by Meta Platforms, Inc. or Facebook. Users remain solely responsible '
                          'for the content of their commercial listings, compliance with local marketplace policies, '
                          'and adhering to responsible publication velocity limits.',
                          textSecondary,
                        ),
                        const SizedBox(height: 14),
                        _sectionTitle('3. Privacy & Zero-Credential Policy'),
                        _sectionBody(
                          'Your Facebook session cookies, passwords, and private chats remain 100% stored on your '
                          'local workstation and are never transmitted to Lashary Softwares. We have zero access '
                          'to your private commerce inboxes or banking accounts.',
                          textSecondary,
                        ),
                        const SizedBox(height: 14),
                        _sectionTitle('4. Automated Crash Telemetry & Diagnostics'),
                        _sectionBody(
                          'To continuously improve runner stability across different Windows editions, '
                          'OmniSeller includes an anonymous crash reporting engine. When enabled, only sanitized '
                          'stack traces, OS release, CPU core counts, and total system RAM are sent to help us '
                          'patch bugs before they disrupt your business.',
                          textSecondary,
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 18),

                // Mandatory Checkbox
                InkWell(
                  onTap: () => setState(() => _eulaAccepted = !_eulaAccepted),
                  borderRadius: BorderRadius.circular(8),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(vertical: 4),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Checkbox(
                          value: _eulaAccepted,
                          activeColor: OmniSellerBrand.orange,
                          checkColor: Colors.white,
                          onChanged: (val) => setState(() => _eulaAccepted = val ?? false),
                        ),
                        Expanded(
                          child: Padding(
                            padding: const EdgeInsets.only(top: 8),
                            child: Text(
                              'I have read and accept the OmniSeller EULA, Terms of Service, and Independent Usage Disclaimer. (Mandatory)',
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w700,
                                color: textColor,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),

                // Optional Telemetry Opt-in Checkbox
                InkWell(
                  onTap: () => setState(() => _telemetryOptIn = !_telemetryOptIn),
                  borderRadius: BorderRadius.circular(8),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(vertical: 4),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Checkbox(
                          value: _telemetryOptIn,
                          activeColor: OmniSellerBrand.orange,
                          checkColor: Colors.white,
                          onChanged: (val) => setState(() => _telemetryOptIn = val ?? false),
                        ),
                        Expanded(
                          child: Padding(
                            padding: const EdgeInsets.only(top: 8),
                            child: Text(
                              'Share anonymous crash reports and hardware specifications (CPU, RAM, GPU, OS) to help improve OmniSeller stability. (Recommended)',
                              style: TextStyle(
                                fontSize: 11,
                                color: textSecondary,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 18),

                // Hero CTA Button
                SizedBox(
                  width: double.infinity,
                  height: 44,
                  child: FilledButton(
                    onPressed: _eulaAccepted ? _handleConfirm : null,
                    style: FilledButton.styleFrom(
                      backgroundColor: _eulaAccepted
                          ? OmniSellerBrand.orange
                          : (isLight ? const Color(0xFFE5E7EB) : const Color(0xFF292C33)),
                      foregroundColor: _eulaAccepted
                          ? Colors.white
                          : (isLight ? const Color(0xFF9CA3AF) : const Color(0xFF6B7280)),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                      elevation: _eulaAccepted ? 2 : 0,
                    ),
                    child: _isSubmitting
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                          )
                        : const Text(
                            'Accept & Launch OmniSeller',
                            style: TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w800,
                              letterSpacing: 0.2,
                            ),
                          ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _sectionTitle(String title) {
    return Text(
      title,
      style: const TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w800,
        color: OmniSellerBrand.orange,
      ),
    );
  }

  Widget _sectionBody(String body, Color textColor) {
    return Padding(
      padding: const EdgeInsets.only(top: 4),
      child: Text(
        body,
        style: TextStyle(
          fontSize: 11,
          height: 1.45,
          color: textColor,
        ),
      ),
    );
  }
}
