import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../models/app_snapshot.dart';
import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../widgets/ambient_background.dart';
import '../widgets/glass_card.dart';

class AccountSuspendedPage extends StatelessWidget {
  const AccountSuspendedPage({
    super.key,
    required this.user,
    this.contact,
    required this.onSignOut,
    this.onRefresh,
  });

  final UserProfileData user;
  final ContactInfoData? contact;
  final Future<bool> Function() onSignOut;
  final Future<void> Function({bool silent})? onRefresh;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final reasonText = user.suspensionReason.trim();

    return Scaffold(
      body: AmbientBackground(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 520),
            child: GlassCard(
              child: Padding(
                padding: const EdgeInsets.all(32),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Container(
                      width: 60,
                      height: 60,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: AppColors.danger.withValues(alpha: 0.15),
                        border: Border.all(color: AppColors.danger, width: 2),
                      ),
                      child: const Icon(Icons.block_rounded, color: AppColors.danger, size: 30),
                    ),
                    const SizedBox(height: 18),
                    const Text(
                      'Account Suspended',
                      style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: AppColors.danger),
                    ),
                    const SizedBox(height: 10),
                    Text(
                      'Your OmniSeller account (${user.email}) has been suspended. Please review the suspension cause below or contact administration on WhatsApp.',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 13, color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary, height: 1.45),
                    ),
                    const SizedBox(height: 16),

                    // Exact Suspension Cause Box
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: AppColors.danger.withValues(alpha: 0.08),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: AppColors.danger.withValues(alpha: 0.35)),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Row(
                            children: [
                              Icon(Icons.report_problem_rounded, color: AppColors.danger, size: 16),
                              SizedBox(width: 8),
                              Text(
                                'Suspension Cause / Reason:',
                                style: TextStyle(
                                  fontWeight: FontWeight.w800,
                                  color: AppColors.danger,
                                  fontSize: 12,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),
                          Text(
                            reasonText.isNotEmpty
                                ? reasonText
                                : 'Account has been suspended by administration. Contact support on WhatsApp for details.',
                            style: TextStyle(
                              fontSize: 13,
                              color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                              height: 1.4,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          const SizedBox(height: 8),
                          Row(
                            children: [
                              Text(
                                'Account ID: ${user.friendlyAccountId}',
                                style: const TextStyle(
                                  fontSize: 11,
                                  color: AppColors.textMuted,
                                  fontFamily: 'monospace',
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                              if (user.deviceId.isNotEmpty) ...[
                                const Text(' • ', style: TextStyle(color: AppColors.textMuted, fontSize: 11)),
                                Expanded(
                                  child: Text(
                                    'HWID: ${user.shortDeviceId}',
                                    style: const TextStyle(
                                      fontSize: 11,
                                      color: AppColors.textMuted,
                                      fontFamily: 'monospace',
                                    ),
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                              ],
                            ],
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 20),

                    // WhatsApp Contact Button
                    FilledButton.icon(
                      onPressed: () {
                        final phone = contact?.supportWhatsappNumber.isNotEmpty == true
                            ? contact!.supportWhatsappNumber
                            : '923347881924';
                        final extraReason = reasonText.isNotEmpty ? ' Cause: $reasonText.' : '';
                        UrlLauncherService.openWhatsApp(
                          phone,
                          text: 'Hello, my account (${user.email}, ID: ${user.friendlyAccountId}) is showing Suspended.$extraReason Please check.',
                        );
                      },
                      style: FilledButton.styleFrom(
                        backgroundColor: const Color(0xFF25D366),
                        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 13),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      icon: const Icon(Icons.chat_bubble_rounded, size: 16),
                      label: const Text('Contact Support on WhatsApp', style: TextStyle(fontWeight: FontWeight.w800)),
                    ),

                    // Refresh Button (Checks Firebase directly)
                    if (onRefresh != null) ...[
                      const SizedBox(height: 10),
                      _RefreshStatusButton(onRefresh: onRefresh!),
                    ],

                    const SizedBox(height: 12),
                    _SignOutLoadingButton(onSignOut: onSignOut),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class AccountExpiredPage extends StatelessWidget {
  const AccountExpiredPage({
    super.key,
    required this.user,
    this.contact,
    required this.onSignOut,
    required this.onRefresh,
  });

  final UserProfileData user;
  final ContactInfoData? contact;
  final Future<bool> Function() onSignOut;
  final Future<void> Function({bool silent}) onRefresh;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;

    return Scaffold(
      body: AmbientBackground(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 520),
            child: GlassCard(
              child: Padding(
                padding: const EdgeInsets.all(32),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Container(
                      width: 60,
                      height: 60,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: AppColors.warning.withValues(alpha: 0.15),
                        border: Border.all(color: AppColors.warning, width: 2),
                      ),
                      child: const Icon(Icons.schedule_rounded, color: AppColors.warning, size: 30),
                    ),
                    const SizedBox(height: 18),
                    const Text(
                      'Subscription Expired',
                      style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: AppColors.warning),
                    ),
                    const SizedBox(height: 10),
                    Text(
                      'Your subscription period for plan ${user.planName} has ended. Your saved accounts and workspace data are safely preserved. Contact support on WhatsApp to renew your subscription.',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 13, color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary, height: 1.45),
                    ),
                    const SizedBox(height: 16),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                      decoration: BoxDecoration(
                        color: isLight ? OmniSellerLightTokens.surfaceInset : Colors.white.withValues(alpha: 0.04),
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: isLight ? OmniSellerLightTokens.border : Colors.white.withValues(alpha: 0.08)),
                      ),
                      child: Row(
                        children: [
                          const Icon(Icons.fingerprint_rounded, size: 20, color: AppColors.warning),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'Account: ${user.friendlyAccountId}',
                                  style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted),
                                ),
                                SelectableText(
                                  user.deviceId.isNotEmpty ? user.deviceId : user.shortDeviceId,
                                  style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, fontFamily: 'monospace', color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary),
                                ),
                              ],
                            ),
                          ),
                          IconButton(
                            icon: const Icon(Icons.copy_rounded, size: 16, color: OmniSellerBrand.orange),
                            tooltip: 'Copy Hardware ID',
                            onPressed: () {
                              Clipboard.setData(ClipboardData(text: user.deviceId.isNotEmpty ? user.deviceId : user.friendlyAccountId));
                              ScaffoldMessenger.of(context).showSnackBar(
                                const SnackBar(
                                  content: Text('Hardware ID copied to clipboard!'),
                                  duration: Duration(seconds: 2),
                                ),
                              );
                            },
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 20),
                    FilledButton.icon(
                      onPressed: () {
                        final phone = contact?.supportWhatsappNumber.isNotEmpty == true
                            ? contact!.supportWhatsappNumber
                            : '923347881924';
                        UrlLauncherService.openWhatsApp(
                          phone,
                          text: 'Hello, I would like to renew my OmniSeller subscription (${user.email}, ID: ${user.friendlyAccountId}, Plan: ${user.planName}).',
                        );
                      },
                      style: FilledButton.styleFrom(
                        backgroundColor: const Color(0xFF25D366),
                        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 13),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      icon: const Icon(Icons.chat_bubble_rounded, size: 16),
                      label: const Text('Renew on WhatsApp', style: TextStyle(fontWeight: FontWeight.w800)),
                    ),
                    const SizedBox(height: 10),
                    _RefreshStatusButton(onRefresh: onRefresh),
                    const SizedBox(height: 12),
                    _SignOutLoadingButton(onSignOut: onSignOut),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _RefreshStatusButton extends StatefulWidget {
  const _RefreshStatusButton({required this.onRefresh});
  final Future<void> Function({bool silent}) onRefresh;

  @override
  State<_RefreshStatusButton> createState() => _RefreshStatusButtonState();
}

class _RefreshStatusButtonState extends State<_RefreshStatusButton> {
  bool _isRefreshing = false;

  @override
  Widget build(BuildContext context) {
    return OutlinedButton.icon(
      onPressed: _isRefreshing
          ? null
          : () async {
              setState(() => _isRefreshing = true);
              try {
                await widget.onRefresh(silent: false);
              } finally {
                if (mounted) setState(() => _isRefreshing = false);
              }
            },
      style: OutlinedButton.styleFrom(
        foregroundColor: AppColors.cyan,
        side: const BorderSide(color: AppColors.cyan),
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
      icon: _isRefreshing
          ? const SizedBox(
              width: 14,
              height: 14,
              child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.cyan),
            )
          : const Icon(Icons.refresh_rounded, size: 16),
      label: Text(
        _isRefreshing ? 'Checking Firebase...' : 'Refresh Status',
        style: const TextStyle(fontWeight: FontWeight.w700),
      ),
    );
  }
}

class _SignOutLoadingButton extends StatefulWidget {
  const _SignOutLoadingButton({required this.onSignOut});
  final Future<bool> Function() onSignOut;

  @override
  State<_SignOutLoadingButton> createState() => _SignOutLoadingButtonState();
}

class _SignOutLoadingButtonState extends State<_SignOutLoadingButton> {
  bool _isLoading = false;

  @override
  Widget build(BuildContext context) {
    return TextButton.icon(
      onPressed: _isLoading
          ? null
          : () async {
              setState(() => _isLoading = true);
              try {
                await widget.onSignOut();
              } finally {
                if (mounted) setState(() => _isLoading = false);
              }
            },
      icon: _isLoading
          ? const SizedBox(
              width: 14,
              height: 14,
              child: CircularProgressIndicator(
                strokeWidth: 2,
                color: AppColors.textMuted,
              ),
            )
          : const Icon(Icons.logout_rounded, size: 16, color: AppColors.textMuted),
      label: Text(
        _isLoading ? 'Signing Out...' : 'Sign Out',
        style: const TextStyle(color: AppColors.textMuted),
      ),
    );
  }
}
