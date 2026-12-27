import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../services/backend_service.dart';
import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../widgets/glass_card.dart';

class SmsVerificationPage extends StatefulWidget {
  const SmsVerificationPage({
    super.key,
    required this.backend,
  });

  final BackendClient backend;

  @override
  State<SmsVerificationPage> createState() => _SmsVerificationPageState();
}

class _SmsVerificationPageState extends State<SmsVerificationPage> {
  // Settings state
  final TextEditingController _apiKeyCtrl = TextEditingController();
  String _provider = 'smsotps';
  String _country = 'US';
  int _timeoutSeconds = 120;
  int _maxRetries = 3;
  bool _autoVerify = true;
  String _workflowRoute = 'ad_and_verify';
  bool _obscureKey = true;
  bool _savingSettings = false;

  // Live balance state
  bool _checkingBalance = false;
  double _balance = 0.0;
  bool _balanceConnected = false;
  String _balanceStatus = 'Checking...';

  // Manual Playground state
  String _orderService = 'fb';
  String _orderCountry = 'US';
  bool _orderingNumber = false;
  Map<String, dynamic>? _activeOrder; // { 'order_id', 'phone_number', 'remaining_seconds', 'otp_code', 'raw_sms', 'status' }
  Timer? _countdownTimer;
  Timer? _pollingTimer;

  // Verification History
  final List<Map<String, dynamic>> _verificationHistory = [];

  final List<Map<String, String>> _providers = [
    {
      'id': 'smsotps',
      'name': 'SMSOTPs (api.smsotps.com)',
      'desc': 'Recommended physical non-VoIP SIMs with auto-refund',
      'topup': 'https://smsotps.com',
    },
    {
      'id': 'sms_activate',
      'name': 'SMS-Activate (sms-activate.org)',
      'desc': 'Standard SMS-Activate protocol',
      'topup': 'https://sms-activate.org',
    },
    {
      'id': '5sim',
      'name': '5SIM (5sim.net)',
      'desc': 'Global virtual numbers',
      'topup': 'https://5sim.net',
    },
    {
      'id': 'daisysms',
      'name': 'DaisySMS (daisysms.com)',
      'desc': 'US non-VoIP physical numbers',
      'topup': 'https://daisysms.com',
    },
  ];

  final List<Map<String, String>> _countries = [
    {'code': 'US', 'name': 'United States (US)'},
    {'code': 'GB', 'name': 'United Kingdom (UK)'},
    {'code': 'CA', 'name': 'Canada (CA)'},
    {'code': 'AU', 'name': 'Australia (AU)'},
    {'code': 'DE', 'name': 'Germany (DE)'},
    {'code': 'FR', 'name': 'France (FR)'},
    {'code': 'IN', 'name': 'India (IN)'},
    {'code': 'ANY', 'name': 'Cheapest Available'},
  ];

  final List<Map<String, String>> _services = [
    {'code': 'fb', 'name': 'Facebook (fb)'},
    {'code': 'wa', 'name': 'WhatsApp (wa)'},
    {'code': 'tg', 'name': 'Telegram (tg)'},
    {'code': 'ig', 'name': 'Instagram (ig)'},
    {'code': 'go', 'name': 'Google / Gmail (go)'},
  ];

  @override
  void initState() {
    super.initState();
    _loadSettings();
  }

  @override
  void dispose() {
    _countdownTimer?.cancel();
    _pollingTimer?.cancel();
    _apiKeyCtrl.dispose();
    super.dispose();
  }

  String? _pageError;

  Future<void> _loadSettings() async {
    try {
      final res = await widget.backend.getSmsSettings();
      if (mounted) {
        setState(() {
          _provider = res['provider'] as String? ?? 'smsotps';
          _country = res['country'] as String? ?? 'US';
          _timeoutSeconds = res['timeout_seconds'] as int? ?? 120;
          _maxRetries = res['max_retries'] as int? ?? 3;
          _autoVerify = res['auto_verify_checkpoint'] as bool? ?? true;
          _workflowRoute = res['workflow_route'] as String? ?? 'ad_and_verify';
          if (res['key_configured'] == true) {
            _apiKeyCtrl.text = '••••••••••••••••••••••••';
          }
        });
        _fetchBalance();
      }
    } catch (e) {
      if (mounted) {
        setState(() => _pageError = 'Could not load SMS settings: $e');
      }
    }
  }

  Future<void> _fetchBalance() async {
    setState(() {
      _checkingBalance = true;
      _balanceStatus = 'Checking balance...';
    });
    try {
      final key = _apiKeyCtrl.text.trim();
      final sendingKey = key.contains('•') ? null : (key.isNotEmpty ? key : null);
      final res = await widget.backend.testSmsConnection(
        apiKey: sendingKey,
        provider: _provider,
      );
      if (mounted) {
        final ok = res['success'] == true;
        setState(() {
          _checkingBalance = false;
          _balanceConnected = ok;
          if (ok) {
            _balance = (res['balance'] as num?)?.toDouble() ?? 0.0;
            _balanceStatus = 'Connected: \$${_balance.toStringAsFixed(2)} USD';
          } else {
            _balance = 0.0;
            _balanceStatus = res['message'] ?? 'Connection error';
          }
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _checkingBalance = false;
          _balanceConnected = false;
          _balanceStatus = 'Error: $e';
        });
      }
    }
  }

  Future<void> _saveSettings() async {
    setState(() => _savingSettings = true);
    final key = _apiKeyCtrl.text.trim();
    final sendingKey = key.contains('•') ? null : (key.isNotEmpty ? key : null);

    final payload = <String, dynamic>{
      'sms_provider': _provider,
      'sms_country': _country,
      'sms_timeout_seconds': _timeoutSeconds,
      'sms_max_retries': _maxRetries,
      'auto_verify_checkpoint': _autoVerify,
      'workflow_route': _workflowRoute,
      'apiKey': ?sendingKey,
    };

    try {
      final res = await widget.backend.saveSmsSettings(payload);
      if (mounted) {
        setState(() => _savingSettings = false);
        final ok = res['ok'] == true;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(ok ? 'SMS settings saved successfully!' : 'Save failed: ${res['message']}'),
            backgroundColor: ok ? AppColors.success : AppColors.danger,
            behavior: SnackBarBehavior.floating,
          ),
        );
        _fetchBalance();
      }
    } catch (e) {
      if (mounted) {
        setState(() => _savingSettings = false);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error: $e'), backgroundColor: AppColors.danger),
        );
      }
    }
  }

  // --- Manual Number Order & OTP Playground ---

  Future<void> _orderNumber() async {
    setState(() => _orderingNumber = true);
    try {
      final res = await widget.backend.orderSmsNumber(
        service: _orderService,
        country: _orderCountry,
      );

      if (mounted) {
        setState(() => _orderingNumber = false);
        if (res['ok'] == true && res['order_id'] != null && res['phone_number'] != null) {
          final orderId = res['order_id'].toString();
          final phone = res['phone_number'].toString();

          setState(() {
            _activeOrder = {
              'order_id': orderId,
              'phone_number': phone,
              'remaining_seconds': _timeoutSeconds,
              'otp_code': null,
              'raw_sms': '',
              'status': 'WAITING',
              'timestamp': DateTime.now().toLocal().toString().substring(11, 19),
            };
          });

          _startCountdownTimer();
          _startOtpPolling();

          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Phone number allocated: $phone'),
              backgroundColor: AppColors.success,
              behavior: SnackBarBehavior.floating,
            ),
          );
        } else {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(res['message'] ?? 'Could not allocate number. Please check balance.'),
              backgroundColor: AppColors.danger,
              behavior: SnackBarBehavior.floating,
            ),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        setState(() => _orderingNumber = false);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error ordering number: $e'), backgroundColor: AppColors.danger),
        );
      }
    }
  }

  void _startCountdownTimer() {
    _countdownTimer?.cancel();
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (_activeOrder == null || !mounted) {
        timer.cancel();
        return;
      }
      final rem = (_activeOrder!['remaining_seconds'] as int) - 1;
      if (rem <= 0) {
        timer.cancel();
        _cancelOrder(isTimeout: true);
      } else {
        setState(() {
          _activeOrder!['remaining_seconds'] = rem;
        });
      }
    });
  }

  void _startOtpPolling() {
    _pollingTimer?.cancel();
    _pollingTimer = Timer.periodic(const Duration(seconds: 3), (timer) async {
      if (_activeOrder == null || !mounted) {
        timer.cancel();
        return;
      }

      final orderId = _activeOrder!['order_id'] as String;
      try {
        final res = await widget.backend.checkSmsCode(orderId: orderId);
        if (!mounted || _activeOrder == null) return;
        if (_pageError != null) {
          setState(() => _pageError = null);
        }

        final hasCode = res['has_code'] == true;
        final otp = res['otp_code'] as String?;
        final raw = res['raw_sms'] as String? ?? '';

        if (hasCode && otp != null && otp.isNotEmpty) {
          timer.cancel();
          _countdownTimer?.cancel();

          setState(() {
            _activeOrder!['otp_code'] = otp;
            _activeOrder!['raw_sms'] = raw;
            _activeOrder!['status'] = 'RECEIVED';

            _verificationHistory.insert(0, {
              'order_id': orderId,
              'phone_number': _activeOrder!['phone_number'],
              'otp_code': otp,
              'status': 'SUCCESS',
              'timestamp': _activeOrder!['timestamp'],
            });
          });

          // Also mark finish on provider
          widget.backend.finishSmsOrder(orderId: orderId);
          _fetchBalance();

          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('OTP Received: $otp'),
              backgroundColor: AppColors.success,
              behavior: SnackBarBehavior.floating,
            ),
          );
        }
      } catch (e) {
        if (mounted) {
          setState(() => _pageError = 'OTP status check failed: $e');
        }
      }
    });
  }

  Future<void> _cancelOrder({bool isTimeout = false}) async {
    if (_activeOrder == null) return;
    final orderId = _activeOrder!['order_id'] as String;
    final phone = _activeOrder!['phone_number'] as String;

    _countdownTimer?.cancel();
    _pollingTimer?.cancel();

    try {
      await widget.backend.cancelSmsOrder(orderId: orderId);
      if (mounted) {
        setState(() {
          _verificationHistory.insert(0, {
            'order_id': orderId,
            'phone_number': phone,
            'otp_code': '-',
            'status': isTimeout ? 'TIMEOUT_REFUNDED' : 'CANCELLED_REFUNDED',
            'timestamp': _activeOrder!['timestamp'],
          });
          _activeOrder = null;
        });

        _fetchBalance();

        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(isTimeout
                ? 'Order timed out. Balance automatically refunded.'
                : 'Order cancelled. Balance refunded.'),
            backgroundColor: AppColors.warning,
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _activeOrder = null;
          _pageError = 'Could not cancel SMS order cleanly: $e';
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final currentProviderInfo = _providers.firstWhere(
      (p) => p['id'] == _provider,
      orElse: () => _providers.first,
    );

    return LayoutBuilder(
      builder: (context, constraints) {
        final isWide = constraints.maxWidth >= 1050;
        final isLight = Theme.of(context).brightness == Brightness.light;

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
                      color: isLight ? OmniSellerBrand.orangeTint : OmniSellerBrand.orange.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: isLight ? OmniSellerBrand.orange.withValues(alpha: 0.3) : OmniSellerBrand.orange.withValues(alpha: 0.4),
                      ),
                    ),
                    child: const Icon(
                      Icons.verified_user_rounded,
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
                              'SMS & OTP Verification Hub',
                              style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                                    fontWeight: FontWeight.w900,
                                  ),
                            ),
                            const SizedBox(width: 10),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                              decoration: BoxDecoration(
                                color: isLight ? OmniSellerBrand.orangeTint : OmniSellerBrand.orange.withValues(alpha: 0.15),
                                borderRadius: BorderRadius.circular(12),
                                border: Border.all(
                                  color: isLight ? OmniSellerBrand.orange.withValues(alpha: 0.4) : OmniSellerBrand.orange.withValues(alpha: 0.35),
                                ),
                              ),
                              child: const Text(
                                'AUTO-BUY & SOLVER',
                                style: TextStyle(
                                  color: OmniSellerBrand.orange,
                                  fontSize: 10,
                                  fontWeight: FontWeight.w800,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Automated phone number acquisition, real-time OTP polling, auto-refund safeguards, and seamless Facebook checkpoint resolution.',
                          style: TextStyle(
                            color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textMuted,
                            fontSize: 13,
                          ),
                        ),
                      ],
                    ),
                  ),
                  FilledButton.icon(
                    onPressed: () => UrlLauncherService.openUrl(currentProviderInfo['topup'] ?? 'https://smsotps.com'),
                    icon: const Icon(Icons.add_card_rounded, size: 16),
                    label: const Text('Add Funds / Top-Up', style: TextStyle(fontWeight: FontWeight.w700)),
                    style: FilledButton.styleFrom(
                      backgroundColor: OmniSellerBrand.orange,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 20),

              if (_pageError != null) ...[
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                  decoration: BoxDecoration(
                    color: AppColors.danger.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: AppColors.danger.withValues(alpha: 0.35)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.warning_amber_rounded, color: AppColors.danger, size: 18),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          _pageError!,
                          style: TextStyle(
                            fontSize: 12,
                            color: isLight ? OmniSellerLightTokens.text : Colors.white,
                          ),
                        ),
                      ),
                      IconButton(
                        tooltip: 'Dismiss',
                        onPressed: () => setState(() => _pageError = null),
                        icon: const Icon(Icons.close_rounded, size: 16),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
              ],

              // Live Balance Hero Card
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  color: isLight ? OmniSellerBrand.orangeTint : OmniSellerDarkTokens.surface,
                  borderRadius: BorderRadius.circular(18),
                  border: Border.all(
                    color: isLight ? OmniSellerBrand.orange.withValues(alpha: 0.3) : OmniSellerBrand.orange.withValues(alpha: 0.4),
                  ),
                  boxShadow: [
                    BoxShadow(
                      color: OmniSellerBrand.orange.withValues(alpha: isLight ? 0.08 : 0.15),
                      blurRadius: 24,
                      offset: const Offset(0, 6),
                    ),
                  ],
                ),
                child: Row(
                  children: [
                    Container(
                      width: 54,
                      height: 54,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: isLight
                            ? OmniSellerBrand.orange.withValues(alpha: 0.15)
                            : OmniSellerBrand.orange.withValues(alpha: 0.2),
                        border: Border.all(
                          color: isLight ? OmniSellerBrand.orange.withValues(alpha: 0.4) : OmniSellerBrand.orange.withValues(alpha: 0.5),
                        ),
                      ),
                      child: const Icon(Icons.account_balance_wallet_rounded, color: OmniSellerBrand.orange, size: 28),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'AVAILABLE SMS BALANCE',
                            style: TextStyle(
                              color: isLight ? const Color(0xFFC2410C) : OmniSellerBrand.orange,
                              fontSize: 10,
                              fontWeight: FontWeight.w900,
                              letterSpacing: 1.2,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Row(
                            children: [
                              Text(
                                _balanceConnected ? '\$${_balance.toStringAsFixed(2)} USD' : 'Not Connected',
                                style: TextStyle(
                                  fontSize: 26,
                                  fontWeight: FontWeight.w900,
                                  color: isLight ? OmniSellerLightTokens.text : Colors.white,
                                ),
                              ),
                              const SizedBox(width: 10),
                              StatusPill(
                                label: _balanceConnected ? 'Active Gateway' : 'Key Required',
                                color: _balanceConnected ? AppColors.success : AppColors.warning,
                                icon: _balanceConnected ? Icons.check_circle_rounded : Icons.vpn_key_rounded,
                              ),
                            ],
                          ),
                          const SizedBox(height: 2),
                          Text(
                            _balanceStatus,
                            style: TextStyle(
                              color: _balanceConnected
                                  ? (isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted)
                                  : AppColors.danger,
                              fontSize: 11,
                            ),
                          ),
                        ],
                      ),
                    ),
                    IconButton(
                      icon: _checkingBalance
                          ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                          : Icon(
                              Icons.refresh_rounded,
                              size: 20,
                              color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerBrand.orange,
                            ),
                      tooltip: 'Refresh Balance',
                      onPressed: _fetchBalance,
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 20),

              // Dual Columns
              if (isWide)
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(flex: 5, child: _buildSettingsPanel()),
                    const SizedBox(width: 20),
                    Expanded(flex: 6, child: _buildPlaygroundPanel()),
                  ],
                )
              else
                Column(
                  children: [
                    _buildSettingsPanel(),
                    const SizedBox(height: 20),
                    _buildPlaygroundPanel(),
                  ],
                ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildSettingsPanel() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final surfaceColor = isLight ? OmniSellerLightTokens.surfaceInset : AppColors.surface;
    final dropdownColor = isLight ? OmniSellerLightTokens.surface : AppColors.surfaceStrong;
    final borderColor = isLight ? OmniSellerLightTokens.border : AppColors.border;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Row(
                children: [
                  Icon(Icons.tune_rounded, size: 18, color: OmniSellerBrand.orange),
                  SizedBox(width: 8),
                  Text('Gateway & Protocol Settings', style: TextStyle(fontSize: 15, fontWeight: FontWeight.w800)),
                ],
              ),
              const SizedBox(height: 14),

              // Provider dropdown
              const Text('Provider Gateway', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.textSecondary)),
              const SizedBox(height: 6),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12),
                decoration: BoxDecoration(
                  color: surfaceColor,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: borderColor),
                ),
                child: DropdownButtonHideUnderline(
                  child: DropdownButton<String>(
                    isExpanded: true,
                    value: _provider,
                    dropdownColor: dropdownColor,
                    items: _providers
                        .map((p) => DropdownMenuItem(
                              value: p['id'],
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisAlignment: MainAxisAlignment.center,
                                children: [
                                  Text(p['name']!, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
                                  Text(p['desc']!, style: const TextStyle(fontSize: 9, color: AppColors.textMuted)),
                                ],
                              ),
                            ))
                        .toList(),
                    onChanged: (val) {
                      if (val != null) {
                        setState(() => _provider = val);
                      }
                    },
                  ),
                ),
              ),
              const SizedBox(height: 14),

              // API Key input
              const Text('API Key / Bearer Token', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.textSecondary)),
              const SizedBox(height: 6),
              TextField(
                controller: _apiKeyCtrl,
                obscureText: _obscureKey,
                decoration: InputDecoration(
                  hintText: 'Enter API Key from SMSOTPs / provider',
                  isDense: true,
                  prefixIcon: const Icon(Icons.vpn_key_rounded, size: 16),
                  suffixIcon: IconButton(
                    icon: Icon(_obscureKey ? Icons.visibility_rounded : Icons.visibility_off_rounded, size: 16),
                    onPressed: () => setState(() => _obscureKey = !_obscureKey),
                  ),
                ),
              ),
              const SizedBox(height: 14),

              // Country & Timeout
              Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text('Default Country', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.textSecondary)),
                        const SizedBox(height: 6),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 12),
                          decoration: BoxDecoration(
                            color: surfaceColor,
                            borderRadius: BorderRadius.circular(10),
                            border: Border.all(color: borderColor),
                          ),
                          child: DropdownButtonHideUnderline(
                            child: DropdownButton<String>(
                              isExpanded: true,
                              value: _country,
                              dropdownColor: dropdownColor,
                              items: _countries
                                  .map((c) => DropdownMenuItem(value: c['code'], child: Text(c['name']!, style: const TextStyle(fontSize: 12))))
                                  .toList(),
                              onChanged: (val) => setState(() => _country = val ?? 'US'),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('Timeout: ${_timeoutSeconds}s', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.textSecondary)),
                        SliderTheme(
                          data: SliderTheme.of(context).copyWith(
                            trackHeight: 3,
                            thumbShape: const RoundSliderThumbShape(enabledThumbRadius: 6),
                          ),
                          child: Slider(
                            value: _timeoutSeconds.toDouble(),
                            min: 60,
                            max: 300,
                            divisions: 8,
                            activeColor: OmniSellerBrand.orange,
                            onChanged: (v) => setState(() => _timeoutSeconds = v.round()),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),

              // Toggles
              Theme(
                data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
                child: Column(
                  children: [
                    CheckboxListTile(
                      contentPadding: EdgeInsets.zero,
                      dense: true,
                      title: const Text('Auto-Solve Checkpoints in Marketplace', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
                      subtitle: const Text('Automatically order phone number & verify when Facebook requires SMS verification', style: TextStyle(fontSize: 10, color: AppColors.textMuted)),
                      value: _autoVerify,
                      onChanged: (v) => setState(() => _autoVerify = v ?? true),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 14),

              // Save button
              SizedBox(
                width: double.infinity,
                child: FilledButton.icon(
                  onPressed: _savingSettings ? null : _saveSettings,
                  style: FilledButton.styleFrom(
                    backgroundColor: OmniSellerBrand.orange,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 12),
                  ),
                  icon: _savingSettings
                      ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                      : const Icon(Icons.save_rounded, size: 16),
                  label: const Text('Save SMS Configuration', style: TextStyle(fontWeight: FontWeight.w800)),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildPlaygroundPanel() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Number order & OTP Playground
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.phone_iphone_rounded, size: 18, color: OmniSellerBrand.orange),
                  const SizedBox(width: 8),
                  const Text('Live Number Rental & OTP Playground', style: TextStyle(fontSize: 15, fontWeight: FontWeight.w800)),
                  const Spacer(),
                  if (_activeOrder != null)
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                      decoration: BoxDecoration(
                        color: AppColors.warning.withValues(alpha: 0.2),
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Text(
                        '${_activeOrder!['remaining_seconds']}s remaining',
                        style: const TextStyle(color: AppColors.warning, fontWeight: FontWeight.w800, fontSize: 11),
                      ),
                    ),
                ],
              ),
              const SizedBox(height: 6),
              const Text(
                'Rent a real-time non-VoIP temporary number on-demand to test incoming SMS delivery or verify accounts manually.',
                style: TextStyle(color: AppColors.textMuted, fontSize: 11),
              ),
              const SizedBox(height: 14),

              // Selector Row
              if (_activeOrder == null) ...[
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        isExpanded: true,
                        initialValue: _orderService,
                        decoration: const InputDecoration(labelText: 'Target Service', isDense: true),
                        items: _services
                            .map((s) => DropdownMenuItem(value: s['code'], child: Text(s['name']!, style: const TextStyle(fontSize: 12))))
                            .toList(),
                        onChanged: (v) => setState(() => _orderService = v ?? 'fb'),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        isExpanded: true,
                        initialValue: _orderCountry,
                        decoration: const InputDecoration(labelText: 'Country', isDense: true),
                        items: _countries
                            .map((c) => DropdownMenuItem(value: c['code'], child: Text(c['name']!, style: const TextStyle(fontSize: 12))))
                            .toList(),
                        onChanged: (v) => setState(() => _orderCountry = v ?? 'US'),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                SizedBox(
                  width: double.infinity,
                  height: 44,
                  child: FilledButton.icon(
                    onPressed: _orderingNumber ? null : _orderNumber,
                    style: FilledButton.styleFrom(
                      backgroundColor: const Color(0xFF0D9488),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                    ),
                    icon: _orderingNumber
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Icon(Icons.add_shopping_cart_rounded, size: 16),
                    label: const Text('ORDER NEW VERIFICATION NUMBER', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
                  ),
                ),
              ] else ...[
                // Active Order Card
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: AppColors.surfaceStrong,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: AppColors.cyan.withValues(alpha: 0.4)),
                  ),
                  child: Column(
                    children: [
                      Row(
                        children: [
                          const Icon(Icons.sim_card_rounded, color: AppColors.cyan, size: 28),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                const Text('ALLOCATED PHONE NUMBER', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w900, color: AppColors.textMuted)),
                                const SizedBox(height: 2),
                                Text(
                                  _activeOrder!['phone_number'] as String,
                                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w900, letterSpacing: 1.2),
                                ),
                              ],
                            ),
                          ),
                          IconButton(
                            icon: const Icon(Icons.copy_rounded, color: AppColors.cyan, size: 18),
                            tooltip: 'Copy Number',
                            onPressed: () {
                              Clipboard.setData(ClipboardData(text: _activeOrder!['phone_number'] as String));
                              ScaffoldMessenger.of(context).showSnackBar(
                                const SnackBar(content: Text('Phone number copied!')),
                              );
                            },
                          ),
                        ],
                      ),
                      const Divider(height: 20, color: AppColors.border),

                      // Code Display / Waiting State
                      if (_activeOrder!['otp_code'] != null) ...[
                        const Text('VERIFICATION CODE RECEIVED', style: TextStyle(color: AppColors.success, fontWeight: FontWeight.w900, fontSize: 11)),
                        const SizedBox(height: 8),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            for (final digit in (_activeOrder!['otp_code'] as String).characters) ...[
                              Container(
                                width: 38,
                                height: 46,
                                margin: const EdgeInsets.symmetric(horizontal: 3),
                                decoration: BoxDecoration(
                                  color: AppColors.success.withValues(alpha: 0.15),
                                  borderRadius: BorderRadius.circular(8),
                                  border: Border.all(color: AppColors.success, width: 1.5),
                                ),
                                child: Center(
                                  child: Text(
                                    digit,
                                    style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: AppColors.success),
                                  ),
                                ),
                              ),
                            ],
                          ],
                        ),
                        const SizedBox(height: 10),
                        ElevatedButton.icon(
                          onPressed: () {
                            Clipboard.setData(ClipboardData(text: _activeOrder!['otp_code'] as String));
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(content: Text('OTP code copied!')),
                            );
                          },
                          icon: const Icon(Icons.copy_rounded, size: 14),
                          label: const Text('COPY OTP CODE'),
                        ),
                      ] else ...[
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.cyan)),
                            const SizedBox(width: 10),
                            Text(
                              'Listening for incoming SMS... (${_activeOrder!['remaining_seconds']}s left)',
                              style: const TextStyle(fontSize: 12, color: AppColors.cyan, fontWeight: FontWeight.w700),
                            ),
                          ],
                        ),
                      ],
                      const SizedBox(height: 14),

                      // Cancel & Refund Button
                      OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(
                          side: BorderSide(color: AppColors.danger.withValues(alpha: 0.5)),
                        ),
                        onPressed: () => _cancelOrder(isTimeout: false),
                        icon: const Icon(Icons.cancel_rounded, size: 14, color: AppColors.danger),
                        label: const Text('Cancel & Refund Balance', style: TextStyle(color: AppColors.danger, fontSize: 11)),
                      ),
                    ],
                  ),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 16),

        // History
        if (_verificationHistory.isNotEmpty) ...[
          GlassCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Row(
                  children: [
                    Icon(Icons.history_rounded, size: 18, color: AppColors.textMuted),
                    SizedBox(width: 8),
                    Text('Session Verifications', style: TextStyle(fontSize: 15, fontWeight: FontWeight.w800)),
                  ],
                ),
                const SizedBox(height: 10),
                for (final item in _verificationHistory) ...[
                  Container(
                    margin: const EdgeInsets.only(bottom: 6),
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                    decoration: BoxDecoration(
                      color: isLight ? OmniSellerLightTokens.surfaceInset : AppColors.surface,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: isLight ? OmniSellerLightTokens.border : AppColors.border),
                    ),
                    child: Row(
                      children: [
                        Icon(
                          item['status'] == 'SUCCESS' ? Icons.check_circle_rounded : Icons.replay_rounded,
                          size: 16,
                          color: item['status'] == 'SUCCESS' ? AppColors.success : AppColors.warning,
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Text(
                            '${item['phone_number']} • OTP: ${item['otp_code']}',
                            style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700),
                          ),
                        ),
                        Text(
                          item['timestamp'] ?? '',
                          style: const TextStyle(fontSize: 10, color: AppColors.textMuted),
                        ),
                      ],
                    ),
                  ),
                ],
              ],
            ),
          ),
        ],
      ],
    );
  }
}
