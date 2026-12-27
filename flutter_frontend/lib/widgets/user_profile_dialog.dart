import 'package:flutter/material.dart';
import '../theme/app_theme.dart';
import '../models/app_snapshot.dart';
import 'account_timer_badge.dart';

class UserProfileDialog extends StatefulWidget {
  const UserProfileDialog({
    super.key,
    required this.user,
    required this.onSignIn,
    required this.onSignOut,
    required this.onActivateDemo,
  });

  final UserProfileData? user;
  final Future<void> Function(String email, String password) onSignIn;
  final Future<void> Function() onSignOut;
  final Future<void> Function(int hours) onActivateDemo;

  static Future<void> show(
    BuildContext context, {
    UserProfileData? auth,
    required Future<dynamic> Function(String email, String password) onSignIn,
    required Future<bool> Function() onSignOut,
    required Future<bool> Function([int hours]) onActivateDemo,
  }) => showDialog(
    context: context,
    builder: (ctx) => UserProfileDialog(
      user: auth,
      onSignIn: (e, p) async => {await onSignIn(e, p)},
      onSignOut: () async => {await onSignOut()},
      onActivateDemo: (h) async => {await onActivateDemo(h)},
    ),
  );

  @override
  State<UserProfileDialog> createState() => _UserProfileDialogState();
}

class _UserProfileDialogState extends State<UserProfileDialog> {
  final TextEditingController _emailCtrl = TextEditingController();
  final TextEditingController _passCtrl = TextEditingController();
  bool _isLoading = false;
  String _errorMessage = '';
  String _successMessage = '';

  @override
  void dispose() {
    _emailCtrl.dispose();
    _passCtrl.dispose();
    super.dispose();
  }

  Future<void> _handleSignIn() async {
    final email = _emailCtrl.text.trim();
    final password = _passCtrl.text.trim();
    if (email.isEmpty || password.isEmpty) {
      setState(() => _errorMessage = 'Please enter email and password.');
      return;
    }
    setState(() {
      _isLoading = true;
      _errorMessage = '';
      _successMessage = '';
    });
    try {
      await widget.onSignIn(email, password);
      if (mounted) {
        setState(() {
          _isLoading = false;
          _successMessage = 'Successfully authenticated!';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _isLoading = false;
          _errorMessage = e.toString().replaceAll('Exception:', '').trim();
        });
      }
    }
  }

  Future<void> _handleDemo() async {
    if (widget.user == null) {
      setState(() {
        _errorMessage =
            'Account Required: You must sign in to your Lashary account before activating a demo trial.';
        _successMessage = '';
      });
      return;
    }
    setState(() {
      _isLoading = true;
      _errorMessage = '';
      _successMessage = '';
    });
    try {
      await widget.onActivateDemo(24);
      if (mounted) {
        setState(() {
          _isLoading = false;
          _successMessage = '24-Hour Free Demo activated successfully!';
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _isLoading = false;
          _errorMessage = e.toString().replaceAll('Exception:', '').trim();
        });
      }
    }
  }

  Future<void> _handleSignOut() async {
    setState(() => _isLoading = true);
    try {
      await widget.onSignOut();
      if (mounted) {
        Navigator.of(context).pop();
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _isLoading = false;
          _errorMessage = e.toString();
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final user = widget.user;
    final isSignedIn = user != null && user.email.isNotEmpty;
    final isLight = Theme.of(context).brightness == Brightness.light;

    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textSecondary = isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;
    final dividerColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;

    return Dialog(
      backgroundColor: Colors.transparent,
      insetPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 24),
      child: Container(
        width: 480,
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
                    shape: BoxShape.circle,
                    border: Border.all(
                      color: OmniSellerBrand.orange.withValues(alpha: 0.35),
                      width: 1.5,
                    ),
                  ),
                  alignment: Alignment.center,
                  child: Text(
                    (user?.displayName.isNotEmpty == true
                            ? user!.displayName
                            : 'Guest')
                        .substring(0, 1)
                        .toUpperCase(),
                    style: const TextStyle(
                      color: OmniSellerBrand.orange,
                      fontSize: 18,
                      fontWeight: FontWeight.w900,
                    ),
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        isSignedIn ? user.displayName : 'User Account',
                        style: TextStyle(
                          color: textColor,
                          fontSize: 17,
                          fontWeight: FontWeight.w800,
                          letterSpacing: -0.2,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        isSignedIn
                            ? user.email
                            : 'Sign in to access licensed features',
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

            if (_errorMessage.isNotEmpty) ...[
              Container(
                padding: const EdgeInsets.all(10),
                margin: const EdgeInsets.only(bottom: 14),
                decoration: BoxDecoration(
                  color: (isLight ? OmniSellerLightTokens.dangerBackground : OmniSellerDarkTokens.dangerBackground),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                    color: (isLight ? OmniSellerLightTokens.danger : OmniSellerDarkTokens.danger).withValues(alpha: 0.4),
                  ),
                ),
                child: Row(
                  children: [
                    Icon(
                      Icons.error_outline_rounded,
                      size: 16,
                      color: isLight ? OmniSellerLightTokens.danger : OmniSellerDarkTokens.danger,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        _errorMessage,
                        style: TextStyle(
                          color: isLight ? OmniSellerLightTokens.danger : OmniSellerDarkTokens.danger,
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],

            if (_successMessage.isNotEmpty) ...[
              Container(
                padding: const EdgeInsets.all(10),
                margin: const EdgeInsets.only(bottom: 14),
                decoration: BoxDecoration(
                  color: (isLight ? OmniSellerLightTokens.successBackground : OmniSellerDarkTokens.successBackground),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                    color: (isLight ? OmniSellerLightTokens.success : OmniSellerDarkTokens.success).withValues(alpha: 0.4),
                  ),
                ),
                child: Row(
                  children: [
                    Icon(
                      Icons.check_circle_outline_rounded,
                      size: 16,
                      color: isLight ? OmniSellerLightTokens.success : OmniSellerDarkTokens.success,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        _successMessage,
                        style: TextStyle(
                          color: isLight ? OmniSellerLightTokens.success : OmniSellerDarkTokens.success,
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],

            if (isSignedIn) ...[
              _InfoRow(
                label: 'Account Status',
                value: user.status.toUpperCase(),
                isPill: true,
                pillColor: user.status.toLowerCase() == 'active'
                    ? (isLight ? OmniSellerLightTokens.success : OmniSellerDarkTokens.success)
                    : (isLight ? OmniSellerLightTokens.warning : OmniSellerDarkTokens.warning),
                textColor: textColor,
                textSecondary: textSecondary,
              ),
              _InfoRow(
                label: 'Account ID',
                value: user.friendlyAccountId,
                textColor: textColor,
                textSecondary: textSecondary,
              ),
              if (user.deviceId.isNotEmpty)
                _InfoRow(
                  label: 'Hardware ID (HWID)',
                  value: user.deviceId,
                  textColor: textColor,
                  textSecondary: textSecondary,
                ),
              _InfoRow(
                label: 'Subscription Plan',
                value: user.planName.isNotEmpty
                    ? user.planName
                    : 'Standard',
                textColor: textColor,
                textSecondary: textSecondary,
              ),
              _InfoRow(
                label: 'PC Seat Allocation',
                value: '${user.approvedDevicesCount} / ${user.seatLimit} Approved',
                textColor: textColor,
                textSecondary: textSecondary,
              ),
              if (user.expiresAt.isNotEmpty) ...[
                _InfoRow(
                  label: 'Time Remaining',
                  value: '${AccountTimer.formatRemaining(AccountTimer.getRemaining(user.expiresAt))} (${AccountTimer.getStatusLabel(user.status, AccountTimer.getRemaining(user.expiresAt))})',
                  isPill: true,
                  pillColor: AccountTimer.getStatusColor(user.status, AccountTimer.getRemaining(user.expiresAt)),
                  textColor: textColor,
                  textSecondary: textSecondary,
                ),
                _InfoRow(
                  label: 'License Expiration',
                  value: user.expiresAt.split('T')[0],
                  textColor: textColor,
                  textSecondary: textSecondary,
                ),
              ],
              const SizedBox(height: 20),
              Row(
                children: [
                  OutlinedButton.icon(
                    onPressed: _isLoading ? null : _handleSignOut,
                    icon: Icon(
                      Icons.logout_rounded,
                      size: 16,
                      color: isLight ? OmniSellerLightTokens.danger : OmniSellerDarkTokens.danger,
                    ),
                    label: Text(
                      'Sign Out',
                      style: TextStyle(
                        color: isLight ? OmniSellerLightTokens.danger : OmniSellerDarkTokens.danger,
                      ),
                    ),
                    style: OutlinedButton.styleFrom(
                      side: BorderSide(
                        color: (isLight ? OmniSellerLightTokens.danger : OmniSellerDarkTokens.danger).withValues(alpha: 0.5),
                      ),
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
            ] else ...[
              // Sign In Form
              TextField(
                controller: _emailCtrl,
                keyboardType: TextInputType.emailAddress,
                style: TextStyle(
                  color: textColor,
                  fontSize: 13,
                ),
                decoration: const InputDecoration(
                  labelText: 'Account Email',
                  prefixIcon: Icon(Icons.email_outlined, size: 18),
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _passCtrl,
                obscureText: true,
                style: TextStyle(
                  color: textColor,
                  fontSize: 13,
                ),
                decoration: const InputDecoration(
                  labelText: 'Password',
                  prefixIcon: Icon(Icons.lock_outline_rounded, size: 18),
                ),
              ),
              const SizedBox(height: 16),
              Row(
                children: [
                  Expanded(
                    child: FilledButton.icon(
                      onPressed: _isLoading ? null : _handleSignIn,
                      icon: _isLoading
                          ? const SizedBox(
                              width: 14,
                              height: 14,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : const Icon(Icons.login_rounded, size: 16),
                      label: const Text('Sign In'),
                      style: FilledButton.styleFrom(
                        backgroundColor: OmniSellerBrand.orange,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(vertical: 12),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: _isLoading ? null : _handleDemo,
                      icon: const Icon(
                        Icons.bolt_rounded,
                        size: 16,
                        color: OmniSellerBrand.orange,
                      ),
                      label: const Text(
                        'Activate 24h Free Demo',
                        style: TextStyle(color: OmniSellerBrand.orange, fontWeight: FontWeight.w700),
                      ),
                      style: OutlinedButton.styleFrom(
                        side: BorderSide(
                          color: OmniSellerBrand.orange.withValues(alpha: 0.5),
                        ),
                        padding: const EdgeInsets.symmetric(vertical: 12),
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({
    required this.label,
    required this.value,
    this.isPill = false,
    this.pillColor = OmniSellerBrand.orange,
    required this.textColor,
    required this.textSecondary,
  });

  final String label;
  final String value;
  final bool isPill;
  final Color pillColor;
  final Color textColor;
  final Color textSecondary;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        children: [
          Text(
            label,
            style: TextStyle(
              color: textSecondary,
              fontSize: 13,
            ),
          ),
          const Spacer(),
          if (isPill)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              decoration: BoxDecoration(
                color: pillColor.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: pillColor.withValues(alpha: 0.4)),
              ),
              child: Text(
                value,
                style: TextStyle(
                  color: pillColor,
                  fontSize: 11,
                  fontWeight: FontWeight.w800,
                ),
              ),
            )
          else
            Text(
              value,
              style: TextStyle(
                color: textColor,
                fontSize: 13,
                fontWeight: FontWeight.w700,
              ),
            ),
        ],
      ),
    );
  }
}
