import 'dart:async';
import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../widgets/ambient_background.dart';
import '../widgets/glass_card.dart';

class DeviceApprovalPage extends StatefulWidget {
  const DeviceApprovalPage({
    super.key,
    required this.user,
    this.contact,
    required this.onRefresh,
    required this.onSignOut,
    this.busy = false,
  });

  final UserProfileData user;
  final ContactInfoData? contact;
  final Future<void> Function({bool silent}) onRefresh;
  final Future<bool> Function() onSignOut;
  final bool busy;

  @override
  State<DeviceApprovalPage> createState() => _DeviceApprovalPageState();
}

class _DeviceApprovalPageState extends State<DeviceApprovalPage> {
  bool _isRefreshing = false;
  bool _isSigningOut = false;
  String _refreshStatus = '';
  bool _isError = false;

  void _copyDeviceId() {
    UrlLauncherService.copyToClipboard(widget.user.deviceId);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Hardware ID copied: ${widget.user.deviceId}'),
        duration: const Duration(seconds: 3),
        backgroundColor: AppColors.cyan.withValues(alpha: 0.9),
      ),
    );
  }

  Future<void> _handleRefresh() async {
    if (_isRefreshing) return;
    setState(() {
      _isRefreshing = true;
      _refreshStatus = 'Checking Firebase for device approval...';
      _isError = false;
    });

    try {
      await widget.onRefresh(silent: false);
      if (mounted) {
        setState(() {
          _refreshStatus = 'Checked. If your PC was approved, the workspace will open automatically.';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _refreshStatus = 'Could not refresh status: $e';
          _isError = true;
        });
      }
    } finally {
      if (mounted) {
        setState(() => _isRefreshing = false);
      }
    }
  }

  void _openWhatsAppSupport([int admin = 1]) {
    final contact = widget.contact;
    final phone = admin == 2
        ? (contact?.secondarySupportWhatsappNumber.isNotEmpty == true
            ? contact!.secondarySupportWhatsappNumber
            : '923710434552')
        : (contact?.supportWhatsappNumber.isNotEmpty == true
            ? contact!.supportWhatsappNumber
            : '923347881924');

    final msg = UrlLauncherService.buildWhatsAppDeviceSupportMessage(
      displayName: widget.user.displayName,
      email: widget.user.email,
      accountId: widget.user.friendlyAccountId,
      planName: widget.user.planName,
      seatLimit: widget.user.seatLimit,
      approvedCount: widget.user.approvedDevicesCount,
      newDeviceId: widget.user.deviceId,
      appVersion: contact?.version.isNotEmpty == true ? contact!.version : '1.5.0-rc.3',
    );

    UrlLauncherService.openWhatsApp(phone, text: msg);
  }

  @override
  Widget build(BuildContext context) {
    final user = widget.user;
    final isLimitReached = user.seatLimit > 0 && user.approvedDevicesCount >= user.seatLimit;

    return Scaffold(
      body: AmbientBackground(
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 580),
                child: GlassCard(
                  child: Padding(
                    padding: const EdgeInsets.all(32),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        // Icon Badge
                        Center(
                          child: Container(
                            width: 64,
                            height: 64,
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              color: (isLimitReached ? AppColors.danger : AppColors.warning).withValues(alpha: 0.15),
                              border: Border.all(
                                color: isLimitReached ? AppColors.danger : AppColors.warning,
                                width: 2,
                              ),
                              boxShadow: [
                                BoxShadow(
                                  color: (isLimitReached ? AppColors.danger : AppColors.warning).withValues(alpha: 0.3),
                                  blurRadius: 20,
                                  offset: const Offset(0, 6),
                                ),
                              ],
                            ),
                            child: Icon(
                              isLimitReached ? Icons.devices_other_rounded : Icons.lock_person_rounded,
                              size: 32,
                              color: isLimitReached ? AppColors.danger : AppColors.warning,
                            ),
                          ),
                        ),

                        const SizedBox(height: 20),

                        // Title
                        Text(
                          isLimitReached ? 'Device Seat Limit Reached' : 'Device Approval Required',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 22,
                            fontWeight: FontWeight.w900,
                            color: isLimitReached ? AppColors.danger : AppColors.warning,
                          ),
                        ),

                        const SizedBox(height: 10),

                        // Description
                        Text(
                          isLimitReached
                              ? 'All ${user.seatLimit} computer seat${user.seatLimit > 1 ? 's' : ''} on your ${user.planName} plan are currently in use. Contact support on WhatsApp to replace an old PC or upgrade your plan.'
                              : 'Your account is active, but this computer is not registered yet. Copy your Hardware ID below and send it to support on WhatsApp to approve this PC.',
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            fontSize: 13,
                            height: 1.5,
                            color: AppColors.textSecondary,
                          ),
                        ),

                        const SizedBox(height: 24),

                        // Hardware ID & Details Box
                        Container(
                          padding: const EdgeInsets.all(18),
                          decoration: BoxDecoration(
                            color: Colors.black.withValues(alpha: 0.35),
                            borderRadius: BorderRadius.circular(16),
                            border: Border.all(color: AppColors.border),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text(
                                'THIS COMPUTER HARDWARE ID',
                                style: TextStyle(
                                  fontSize: 10,
                                  fontWeight: FontWeight.w900,
                                  letterSpacing: 1.1,
                                  color: AppColors.textMuted,
                                ),
                              ),
                              const SizedBox(height: 6),
                              Row(
                                children: [
                                  Expanded(
                                    child: SelectableText(
                                      user.deviceId,
                                      style: const TextStyle(
                                        fontFamily: 'monospace',
                                        fontSize: 16,
                                        fontWeight: FontWeight.w900,
                                        color: AppColors.cyan,
                                        letterSpacing: 1.2,
                                      ),
                                    ),
                                  ),
                                  IconButton(
                                    onPressed: _copyDeviceId,
                                    tooltip: 'Copy Hardware ID',
                                    icon: const Icon(Icons.copy_rounded, size: 18, color: AppColors.cyan),
                                  ),
                                ],
                              ),

                              const SizedBox(height: 12),
                              const Divider(color: AppColors.border, height: 1),
                              const SizedBox(height: 12),

                              // Account & Seat Stats Row
                              Row(
                                children: [
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        const Text('Active Plan', style: TextStyle(fontSize: 11, color: AppColors.textMuted)),
                                        const SizedBox(height: 2),
                                        Text(user.planName, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: AppColors.textPrimary)),
                                      ],
                                    ),
                                  ),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        const Text('Approved Seats', style: TextStyle(fontSize: 11, color: AppColors.textMuted)),
                                        const SizedBox(height: 2),
                                        Text(
                                          '${user.approvedDevicesCount} / ${user.seatLimit} Registered',
                                          style: TextStyle(
                                            fontSize: 13,
                                            fontWeight: FontWeight.w800,
                                            color: isLimitReached ? AppColors.danger : AppColors.success,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        const Text('Account ID', style: TextStyle(fontSize: 11, color: AppColors.textMuted)),
                                        const SizedBox(height: 2),
                                        Text(user.friendlyAccountId, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: AppColors.indigo)),
                                      ],
                                    ),
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),

                        const SizedBox(height: 20),

                        // Status / Notification
                        if (_refreshStatus.isNotEmpty) ...[
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                            decoration: BoxDecoration(
                              color: _isError ? AppColors.danger.withValues(alpha: 0.12) : AppColors.cyan.withValues(alpha: 0.12),
                              borderRadius: BorderRadius.circular(10),
                              border: Border.all(color: _isError ? AppColors.danger.withValues(alpha: 0.4) : AppColors.cyan.withValues(alpha: 0.4)),
                            ),
                            child: Row(
                              children: [
                                Icon(_isError ? Icons.error_outline_rounded : Icons.info_outline_rounded, size: 16, color: _isError ? AppColors.danger : AppColors.cyan),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Text(
                                    _refreshStatus,
                                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: _isError ? AppColors.danger : AppColors.cyan),
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(height: 18),
                        ],

                        // WhatsApp Support Button
                        FilledButton.icon(
                          onPressed: () => _openWhatsAppSupport(1),
                          style: FilledButton.styleFrom(
                            backgroundColor: const Color(0xFF25D366),
                            foregroundColor: Colors.white,
                            padding: const EdgeInsets.symmetric(vertical: 14),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                            elevation: 4,
                            shadowColor: const Color(0xFF25D366).withValues(alpha: 0.4),
                          ),
                          icon: const Icon(Icons.chat_bubble_rounded, size: 18),
                          label: const Text('Contact Support on WhatsApp', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800)),
                        ),
                        const SizedBox(height: 8),

                        // Direct WhatsApp Numbers Row
                        Row(
                          children: [
                            Expanded(
                              child: OutlinedButton.icon(
                                onPressed: () => _openWhatsAppSupport(1),
                                style: OutlinedButton.styleFrom(
                                  foregroundColor: const Color(0xFF25D366),
                                  side: const BorderSide(color: Color(0xFF25D366)),
                                  padding: const EdgeInsets.symmetric(vertical: 10),
                                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                                ),
                                icon: const Icon(Icons.chat_bubble_outline_rounded, size: 14),
                                label: const Text('+92 334 7881924', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
                              ),
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: OutlinedButton.icon(
                                onPressed: () => _openWhatsAppSupport(2),
                                style: OutlinedButton.styleFrom(
                                  foregroundColor: const Color(0xFF128C7E),
                                  side: const BorderSide(color: Color(0xFF128C7E)),
                                  padding: const EdgeInsets.symmetric(vertical: 10),
                                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                                ),
                                icon: const Icon(Icons.support_agent_rounded, size: 14),
                                label: const Text('+92 371 0434552', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700)),
                              ),
                            ),
                          ],
                        ),

                        const SizedBox(height: 10),

                        // Copy Device ID Button
                        OutlinedButton.icon(
                          onPressed: _copyDeviceId,
                          style: OutlinedButton.styleFrom(
                            foregroundColor: AppColors.cyan,
                            side: const BorderSide(color: AppColors.cyan),
                            padding: const EdgeInsets.symmetric(vertical: 13),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          ),
                          icon: const Icon(Icons.copy_rounded, size: 16),
                          label: const Text('Copy Hardware ID to Clipboard', style: TextStyle(fontWeight: FontWeight.w700)),
                        ),

                        const SizedBox(height: 10),

                        // Refresh Button
                        OutlinedButton.icon(
                          onPressed: _isRefreshing ? null : _handleRefresh,
                          style: OutlinedButton.styleFrom(
                            padding: const EdgeInsets.symmetric(vertical: 13),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                          ),
                          icon: _isRefreshing
                              ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                              : const Icon(Icons.refresh_rounded, size: 16),
                          label: const Text('Refresh Account Status', style: TextStyle(fontWeight: FontWeight.w600)),
                        ),

                        const SizedBox(height: 12),

                        // Sign Out Button
                        Center(
                          child: TextButton.icon(
                            onPressed: (_isSigningOut || _isRefreshing)
                                ? null
                                : () async {
                                    setState(() => _isSigningOut = true);
                                    try {
                                      await widget.onSignOut();
                                    } finally {
                                      if (mounted) setState(() => _isSigningOut = false);
                                    }
                                  },
                            style: TextButton.styleFrom(foregroundColor: AppColors.textMuted),
                            icon: _isSigningOut
                                ? const SizedBox(
                                    width: 14,
                                    height: 14,
                                    child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.textMuted),
                                  )
                                : const Icon(Icons.logout_rounded, size: 16),
                            label: Text(_isSigningOut ? 'Signing Out...' : 'Sign Out'),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
