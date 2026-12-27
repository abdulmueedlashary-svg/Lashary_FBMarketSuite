import 'package:flutter/material.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../services/url_launcher_service.dart';

class ContactSupportDialog extends StatelessWidget {
  const ContactSupportDialog({
    super.key,
    this.diagnosticsSummary,
    this.onOpenLogs,
  });

  final String? diagnosticsSummary;
  final VoidCallback? onOpenLogs;

  static Future<void> show(
    BuildContext context, {
    dynamic contact,
    String? diagnosticsSummary,
    VoidCallback? onOpenLogs,
  }) => showDialog(
    context: context,
    builder: (ctx) => ContactSupportDialog(
      diagnosticsSummary: diagnosticsSummary,
      onOpenLogs: onOpenLogs,
    ),
  );

  static const _primaryName = 'Abdul Mueed Lashary';
  static const _primaryPhone = '+92 334 788 1924';
  static const _secondaryName = 'Aswad Ammar Lashary';
  static const _secondaryPhone = '+92 371 043 4552';
  static const _email = 'abdulmueedlashary@gmail.com';
  static const _youtube = 'https://youtube.com/@lasharysoftwares';
  static const _facebook = 'https://www.facebook.com/share/1FKbh53VjD/';
  static const _instagram = 'https://www.instagram.com/lashary_softwares';
  static const _tiktok = 'https://www.tiktok.com/@lashary_softwares';
  static const _website = 'https://lasharyfbmarketsuite.pages.dev';
  static const _developerWebsite = 'https://lasharysoftwares.online';

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;

    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textSecondary = isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;
    final dividerColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;

    return Dialog(
      backgroundColor: Colors.transparent,
      insetPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 24),
      child: Container(
        width: 580,
        padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(
          color: surfaceColor,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: borderColor, width: 1),
          boxShadow: [
            BoxShadow(
              color: isLight ? const Color(0x14000000) : const Color(0x66000000),
              blurRadius: 28,
              offset: const Offset(0, 12),
            ),
          ],
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Header
            Row(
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
                    Icons.headset_mic_rounded,
                    color: OmniSellerBrand.orange,
                    size: 22,
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Lashary Support & Contact',
                        style: TextStyle(
                          color: textColor,
                          fontSize: 18,
                          fontWeight: FontWeight.w800,
                          letterSpacing: -0.2,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        'Official developer assistance & direct contact channels',
                        style: TextStyle(
                          color: textSecondary,
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ),
                ),
                IconButton(
                  icon: Icon(Icons.close_rounded, size: 20, color: textSecondary),
                  onPressed: () => Navigator.of(context).pop(),
                  tooltip: 'Close',
                ),
              ],
            ),
            const SizedBox(height: 18),
            Divider(height: 1, color: dividerColor),
            const SizedBox(height: 18),

            // Contact Cards
            Row(
              children: [
                Expanded(
                  child: _ContactCard(
                    title: _primaryName,
                    subtitle: 'Lead Developer & Architect',
                    phone: _primaryPhone,
                    onWhatsApp: () =>
                        UrlLauncherService.openWhatsApp('923347881924'),
                    color: OmniSellerBrand.orange,
                    isLight: isLight,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _ContactCard(
                    title: _secondaryName,
                    subtitle: 'Co-Developer & Support Lead',
                    phone: _secondaryPhone,
                    onWhatsApp: () =>
                        UrlLauncherService.openWhatsApp('923710434552'),
                    color: OmniSellerBrand.orange,
                    isLight: isLight,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),

            // Email & Website row
            Container(
              padding: const EdgeInsets.symmetric(
                horizontal: 14,
                vertical: 12,
              ),
              decoration: BoxDecoration(
                color: surfaceInsetColor,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: borderColor),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.email_outlined,
                    size: 18,
                    color: OmniSellerBrand.orange,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      _email,
                      style: TextStyle(
                        color: textColor,
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                  FilledButton.icon(
                    onPressed: () => UrlLauncherService.openEmail(
                      _email,
                      subject: 'OmniSeller Support',
                    ),
                    icon: const Icon(Icons.send_rounded, size: 14),
                    label: const Text(
                      'Email',
                      style: TextStyle(fontSize: 12),
                    ),
                    style: FilledButton.styleFrom(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 12,
                        vertical: 8,
                      ),
                      backgroundColor: OmniSellerBrand.orange,
                      foregroundColor: Colors.white,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Social Links Strip
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                _SocialChip(
                  label: 'Official Website',
                  icon: Icons.language_rounded,
                  color: OmniSellerBrand.orange,
                  onTap: () => UrlLauncherService.openBrowser(_website),
                  isLight: isLight,
                ),
                _SocialChip(
                  label: 'Developer Website',
                  icon: Icons.business_rounded,
                  color: OmniIconColors.purple,
                  onTap: () => UrlLauncherService.openBrowser(_developerWebsite),
                  isLight: isLight,
                ),
                _SocialChip(
                  label: 'YouTube',
                  icon: Icons.play_circle_fill_rounded,
                  color: const Color(0xFFFF0000),
                  onTap: () => UrlLauncherService.openUrl(_youtube),
                  isLight: isLight,
                ),
                _SocialChip(
                  label: 'Facebook',
                  icon: Icons.facebook_rounded,
                  color: const Color(0xFF1877F2),
                  onTap: () => UrlLauncherService.openUrl(_facebook),
                  isLight: isLight,
                ),
                _SocialChip(
                  label: 'Instagram',
                  icon: Icons.camera_alt_rounded,
                  color: const Color(0xFFE1306C),
                  onTap: () => UrlLauncherService.openUrl(_instagram),
                  isLight: isLight,
                ),
                _SocialChip(
                  label: 'TikTok',
                  icon: Icons.music_note_rounded,
                  color: isLight ? const Color(0xFF0F172A) : const Color(0xFF25F4EE),
                  onTap: () => UrlLauncherService.openUrl(_tiktok),
                  isLight: isLight,
                ),
              ],
            ),
            const SizedBox(height: 18),
            Divider(height: 1, color: dividerColor),
            const SizedBox(height: 14),

            // Actions: Copy Diagnostics & Open Logs
            Row(
              children: [
                OutlinedButton.icon(
                  onPressed: () async {
                    final text =
                        diagnosticsSummary ??
                        'OmniSeller v2.0\nOS: Windows\nStatus: Operational';
                    await UrlLauncherService.copyToClipboard(text);
                    if (context.mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                          content: Text('Diagnostics copied to clipboard'),
                          behavior: SnackBarBehavior.floating,
                        ),
                      );
                    }
                  },
                  icon: const Icon(Icons.copy_rounded, size: 15),
                  label: const Text('Copy Diagnostics'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: textSecondary,
                    side: BorderSide(color: borderColor),
                  ),
                ),
                const SizedBox(width: 10),
                if (onOpenLogs != null)
                  OutlinedButton.icon(
                    onPressed: onOpenLogs,
                    icon: const Icon(Icons.folder_open_rounded, size: 15),
                    label: const Text('Open Logs'),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: textSecondary,
                      side: BorderSide(color: borderColor),
                    ),
                  ),
                const Spacer(),
                FilledButton(
                  onPressed: () => Navigator.of(context).pop(),
                  style: FilledButton.styleFrom(
                    backgroundColor: OmniSellerBrand.orange,
                    foregroundColor: Colors.white,
                  ),
                  child: const Text('Done'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _ContactCard extends StatelessWidget {
  const _ContactCard({
    required this.title,
    required this.subtitle,
    required this.phone,
    required this.onWhatsApp,
    required this.color,
    required this.isLight,
  });

  final String title;
  final String subtitle;
  final String phone;
  final VoidCallback onWhatsApp;
  final Color color;
  final bool isLight;

  @override
  Widget build(BuildContext context) {
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textSecondary = isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: surfaceInsetColor,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: borderColor),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  border: Border.all(color: color, width: 2),
                ),
                child: ClipOval(
                  child: Image.asset(
                    title.contains('Abdul')
                        ? 'assets/brand/abdul_avatar.jpg'
                        : 'assets/brand/aswad_avatar.png',
                    fit: BoxFit.cover,
                    errorBuilder: (_, _, _) => CircleAvatar(
                      backgroundColor: color.withValues(alpha: 0.15),
                      child: Text(
                        title.split(' ').map((w) => w[0]).take(2).join(),
                        style: TextStyle(
                          color: color,
                          fontSize: 11,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  title,
                  style: TextStyle(
                    color: textColor,
                    fontSize: 13,
                    fontWeight: FontWeight.w800,
                  ),
                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            subtitle,
            style: TextStyle(color: textMuted, fontSize: 11),
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              Text(
                phone,
                style: TextStyle(
                  color: textSecondary,
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  fontFamily: 'monospace',
                ),
              ),
              const Spacer(),
              InkWell(
                onTap: onWhatsApp,
                borderRadius: BorderRadius.circular(8),
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 4,
                  ),
                  decoration: BoxDecoration(
                    color: const Color(0xFF25D366).withValues(alpha: 0.18),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(
                      color: const Color(0xFF25D366).withValues(alpha: 0.4),
                    ),
                  ),
                  child: const Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        Icons.chat_rounded,
                        size: 12,
                        color: Color(0xFF25D366),
                      ),
                      SizedBox(width: 4),
                      Text(
                        'WhatsApp',
                        style: TextStyle(
                          color: Color(0xFF25D366),
                          fontSize: 11,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ],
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

class _SocialChip extends StatefulWidget {
  const _SocialChip({
    required this.label,
    required this.icon,
    required this.color,
    required this.onTap,
    required this.isLight,
  });

  final String label;
  final IconData icon;
  final Color color;
  final VoidCallback onTap;
  final bool isLight;

  @override
  State<_SocialChip> createState() => _SocialChipState();
}

class _SocialChipState extends State<_SocialChip> {
  bool _isHovered = false;

  @override
  Widget build(BuildContext context) {
    final surfaceInsetColor = widget.isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final borderColor = widget.isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textSecondary = widget.isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;
    final textColor = widget.isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;

    return MouseRegion(
      onEnter: (_) => setState(() => _isHovered = true),
      onExit: (_) => setState(() => _isHovered = false),
      child: InkWell(
        onTap: widget.onTap,
        borderRadius: BorderRadius.circular(10),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 140),
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
          decoration: BoxDecoration(
            color: _isHovered
                ? widget.color.withValues(alpha: 0.15)
                : surfaceInsetColor,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(
              color: _isHovered
                  ? widget.color.withValues(alpha: 0.5)
                  : borderColor,
            ),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(widget.icon, size: 14, color: widget.color),
              const SizedBox(width: 6),
              Text(
                widget.label,
                style: TextStyle(
                  color: _isHovered ? textColor : textSecondary,
                  fontSize: 11.5,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
