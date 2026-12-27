import 'dart:ui';
import 'package:flutter/material.dart';
import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';

class DiagnosticErrorDialog extends StatelessWidget {
  const DiagnosticErrorDialog({
    super.key,
    required this.onOpenWhatsApp,
    required this.onOpenFolder,
  });

  final VoidCallback onOpenWhatsApp;
  final VoidCallback onOpenFolder;

  static const String supportWhatsAppNumber = '923347881924';
  static const String supportMessage =
      'I had an error in OmniSeller. My diagnostic report is ready. I will attach the ZIP file now.';

  static String buildWhatsAppUrl({
    String phone = supportWhatsAppNumber,
    String message = supportMessage,
  }) {
    final clean = phone.replaceAll(RegExp(r'[^0-9]'), '');
    return 'https://wa.me/$clean?text=${Uri.encodeComponent(message)}';
  }

  static Future<void> show(
    BuildContext context, {
    VoidCallback? onOpenWhatsApp,
    VoidCallback? onOpenFolder,
  }) => showDialog(
    context: context,
    barrierDismissible: true,
    builder: (ctx) => DiagnosticErrorDialog(
      onOpenWhatsApp:
          onOpenWhatsApp ??
          () => UrlLauncherService.openWhatsApp(
            supportWhatsAppNumber,
            text: supportMessage,
          ),
      onOpenFolder: onOpenFolder ?? () => UrlLauncherService.openLogsFolder(),
    ),
  );

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Dialog(
      backgroundColor: Colors.transparent,
      insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(20),
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: 20, sigmaY: 20),
          child: Container(
            width: 520,
            padding: const EdgeInsets.all(24),
            decoration: BoxDecoration(
              color: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface,
              borderRadius: BorderRadius.circular(20),
              border: Border.all(
                color: isLight
                    ? OmniSellerLightTokens.border
                    : const Color(0xFFF59E0B).withValues(alpha: 0.4),
                width: 1.5,
              ),
              boxShadow: [
                BoxShadow(
                  color: isLight
                      ? Colors.black.withValues(alpha: 0.08)
                      : Colors.black.withValues(alpha: 0.5),
                  blurRadius: 32,
                  offset: const Offset(0, 16),
                ),
              ],
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Header Row with Warning Icon & Title
                Row(
                  children: [
                    Container(
                      width: 42,
                      height: 42,
                      decoration: BoxDecoration(
                        color: const Color(0xFFF59E0B).withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                          color: const Color(0xFFF59E0B).withValues(alpha: 0.3),
                        ),
                      ),
                      child: const Icon(
                        Icons.warning_amber_rounded,
                        color: Color(0xFFF59E0B),
                        size: 24,
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Something went wrong',
                            style: TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.w900,
                              color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            'Diagnostic Report Generated',
                            style: TextStyle(
                              fontSize: 12,
                              color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 18),

                // Privacy explanation container
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: isLight
                        ? OmniSellerLightTokens.surfaceInset
                        : AppColors.surface.withValues(alpha: 0.6),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: isLight
                          ? OmniSellerLightTokens.border
                          : AppColors.border.withValues(alpha: 0.5),
                    ),
                  ),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(
                        Icons.security_rounded,
                        color: OmniSellerBrand.orange,
                        size: 18,
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'A safe diagnostic report was created. It does not contain passwords, cookies, tokens, typed text, or screenshots.',
                          style: TextStyle(
                            fontSize: 13,
                            height: 1.45,
                            color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 22),

                // Action buttons row
                Wrap(
                  spacing: 10,
                  runSpacing: 10,
                  alignment: WrapAlignment.end,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    // Button 1: Open WhatsApp Support
                    FilledButton.icon(
                      onPressed: () {
                        onOpenWhatsApp();
                      },
                      style: FilledButton.styleFrom(
                        backgroundColor: const Color(0xFF25D366),
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(
                          horizontal: 14,
                          vertical: 10,
                        ),
                      ),
                      icon: const Icon(Icons.chat_rounded, size: 16),
                      label: const Text(
                        'Open WhatsApp Support',
                        style: TextStyle(
                          fontWeight: FontWeight.w700,
                          fontSize: 12,
                        ),
                      ),
                    ),

                    // Button 2: Open Report Folder
                    OutlinedButton.icon(
                      onPressed: () {
                        onOpenFolder();
                      },
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 14,
                          vertical: 10,
                        ),
                        side: const BorderSide(color: OmniSellerBrand.orange),
                      ),
                      icon: const Icon(
                        Icons.folder_open_rounded,
                        size: 16,
                        color: OmniSellerBrand.orange,
                      ),
                      label: const Text(
                        'Open Report Folder',
                        style: TextStyle(
                          color: OmniSellerBrand.orange,
                          fontWeight: FontWeight.w700,
                          fontSize: 12,
                        ),
                      ),
                    ),

                    // Button 3: Close
                    TextButton(
                      onPressed: () => Navigator.of(context).pop(),
                      style: TextButton.styleFrom(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 14,
                          vertical: 10,
                        ),
                      ),
                      child: Text(
                        'Close',
                        style: TextStyle(
                          color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                          fontWeight: FontWeight.w600,
                          fontSize: 12,
                        ),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
