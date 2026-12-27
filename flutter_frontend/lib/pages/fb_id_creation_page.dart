import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../services/backend_service.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../widgets/glass_card.dart';
import '../constants/app_nav_routes.dart';

class FbIdCreationPage extends StatefulWidget {
  const FbIdCreationPage({
    super.key,
    required this.backend,
    this.onNavigate,
  });

  final BackendClient backend;
  final ValueChanged<int>? onNavigate;

  @override
  State<FbIdCreationPage> createState() => _FbIdCreationPageState();
}

class _FbIdCreationPageState extends State<FbIdCreationPage> with AutomaticKeepAliveClientMixin {
  @override
  bool get wantKeepAlive => true;

  String _selectedLocale = 'US';
  String _selectedGender = 'random';
  final TextEditingController _proxyCtrl = TextEditingController();
  final TextEditingController _groupCtrl = TextEditingController(text: 'Auto-Created');
  final TextEditingController _customPasswordCtrl = TextEditingController();
  bool _headless = false;
  bool _useCustomPassword = false;

  Map<String, dynamic>? _previewProfile;
  bool _isPreviewLoading = false;

  bool _isCreating = false;
  String _currentStep = 'idle';
  double _progress = 0.0;
  List<String> _logs = [];
  Timer? _statusTimer;
  Map<String, dynamic>? _finalResult;

  // Proxy test state
  bool _testingProxy = false;
  String? _proxyTestResult;
  bool? _proxyTestSuccess;

  // SMS Balance state
  String _smsBalanceText = 'Checking...';
  bool _smsConnected = false;

  // Session history
  final List<Map<String, dynamic>> _sessionCreatedAccounts = [];
  final ScrollController _logScrollCtrl = ScrollController();
  bool _autoScrollLogs = true;

  final Map<String, String> _locales = {
    'US': 'United States (USA)',
    'UK': 'United Kingdom (UK)',
    'CA': 'Canada (CA)',
    'AU': 'Australia (AU)',
    'DE': 'Germany (DE)',
    'FR': 'France (FR)',
    'IN': 'India (IN)',
  };

  final List<String> _pipelineSteps = [
    'Generating Authentic Identity',
    'Launching Stealth Browser Engine',
    'Submitting Registration Details',
    'Purchasing SMS Verification Number',
    'Polling & Auto-Filling SMS OTP',
    'Extracting Browser Session & Cookies',
    'Saving Profile into Accounts Fleet',
  ];

  @override
  void initState() {
    super.initState();
    _loadPreviewIdentity();
    _checkSmsStatus();
    _pollCurrentStatusOnce();
  }

  @override
  void dispose() {
    _statusTimer?.cancel();
    _proxyCtrl.dispose();
    _groupCtrl.dispose();
    _customPasswordCtrl.dispose();
    _logScrollCtrl.dispose();
    super.dispose();
  }

  Future<void> _checkSmsStatus() async {
    try {
      final res = await widget.backend.testSmsConnection();
      if (mounted) {
        setState(() {
          _smsConnected = res['success'] == true;
          if (_smsConnected) {
            final bal = res['balance'];
            _smsBalanceText = 'Active (\$${bal is num ? bal.toStringAsFixed(2) : bal} USD)';
          } else {
            _smsBalanceText = res['message'] ?? 'Not Configured';
          }
        });
      }
    } catch (_) {
      if (mounted) {
        setState(() {
          _smsConnected = false;
          _smsBalanceText = 'Unavailable';
        });
      }
    }
  }

  Future<void> _pollCurrentStatusOnce() async {
    try {
      final res = await widget.backend.getAccountCreationStatus();
      if (mounted && res['running'] == true) {
        setState(() {
          _isCreating = true;
          _currentStep = res['step'] as String? ?? 'working';
          _progress = (res['progress'] as num?)?.toDouble() ?? 0.1;
        });
        _startPollingStatus();
      }
    } catch (e) {
      if (mounted) {
        setState(() => _logs = [..._logs, 'Status check error: $e']);
      }
    }
  }

  Future<void> _loadPreviewIdentity() async {
    setState(() => _isPreviewLoading = true);
    try {
      final res = await widget.backend.previewIdentity(
        locale: _selectedLocale,
        gender: _selectedGender,
      );
      if (mounted && res['ok'] == true) {
        setState(() {
          _previewProfile = res['profile'] as Map<String, dynamic>?;
        });
      }
    } catch (_) {
    } finally {
      if (mounted) setState(() => _isPreviewLoading = false);
    }
  }

  Future<void> _testProxy() async {
    final proxy = _proxyCtrl.text.trim();
    if (proxy.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enter a proxy string to test (e.g. http://ip:port)')),
      );
      return;
    }

    setState(() {
      _testingProxy = true;
      _proxyTestResult = null;
      _proxyTestSuccess = null;
    });

    try {
      final res = await widget.backend.testAccountProxy(proxy);
      if (mounted) {
        final ok = res['ok'] == true;
        final latency = res['latency_ms'] ?? 0;
        final ip = res['egress_ip'] ?? 'Unknown';
        setState(() {
          _testingProxy = false;
          _proxyTestSuccess = ok;
          _proxyTestResult = ok ? 'Connected: $ip (${latency}ms)' : (res['error'] ?? 'Connection timed out');
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _testingProxy = false;
          _proxyTestSuccess = false;
          _proxyTestResult = 'Error: $e';
        });
      }
    }
  }

  void _startPollingStatus() {
    _statusTimer?.cancel();
    _statusTimer = Timer.periodic(const Duration(milliseconds: 600), (timer) async {
      try {
        final res = await widget.backend.getAccountCreationStatus();
        if (!mounted) return;
        final running = res['running'] == true;
        final step = res['step'] as String? ?? 'idle';
        final prog = (res['progress'] as num?)?.toDouble() ?? 0.0;
        final logs = (res['logs'] as List?)?.map((e) => e.toString()).toList() ?? [];
        final lastRes = res['last_result'] as Map<String, dynamic>?;

        setState(() {
          _isCreating = running;
          _currentStep = step;
          _progress = prog;
          _logs = logs;
          _finalResult = lastRes;
        });

        if (_autoScrollLogs && _logScrollCtrl.hasClients) {
          _logScrollCtrl.jumpTo(_logScrollCtrl.position.maxScrollExtent);
        }

        if (!running) {
          timer.cancel();
          if (lastRes != null && lastRes['ok'] == true) {
            final accRaw = lastRes['account'];
            final acc = accRaw is Map
                ? Map<String, dynamic>.from(accRaw)
                : lastRes;
            setState(() {
              _sessionCreatedAccounts.insert(0, {
                'id': acc['id'] ??
                    acc['account_id'] ??
                    'fb_${DateTime.now().millisecondsSinceEpoch}',
                'name': acc['name'] ??
                    '${_previewProfile?['first_name']} ${_previewProfile?['last_name']}',
                'email': acc['email'] ?? _previewProfile?['email'] ?? '',
                'country': _selectedLocale,
                'status': acc['status'] ?? 'Active',
                'timestamp': DateTime.now().toLocal().toString().substring(11, 19),
              });
            });
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(lastRes['message'] ?? 'Account created successfully! Profile saved to fleet.'),
                backgroundColor: AppColors.success,
                behavior: SnackBarBehavior.floating,
              ),
            );
            // Refresh preview for next account
            _loadPreviewIdentity();
          } else if (lastRes != null && lastRes['ok'] == false) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(
                  lastRes['message']?.toString() ??
                      lastRes['error']?.toString() ??
                      'Account creation failed. Check workflow logs.',
                ),
                backgroundColor: AppColors.danger,
                behavior: SnackBarBehavior.floating,
              ),
            );
          }
        }
      } catch (e) {
        if (mounted) {
          setState(() => _logs = [..._logs, 'Status poll warning: $e']);
        }
      }
    });
  }

  Future<void> _handleStartCreation() async {
    setState(() {
      _isCreating = true;
      _currentStep = 'initializing';
      _progress = 0.05;
      _logs = ['[${DateTime.now().toIso8601String().substring(11, 19)}] Initializing Stealth Registration Pipeline...'];
      _finalResult = null;
    });

    try {
      final res = await widget.backend.startAccountCreation(
        locale: _selectedLocale,
        gender: _selectedGender,
        proxy: _proxyCtrl.text.trim(),
        headless: _headless,
        groupName: _groupCtrl.text.trim().isNotEmpty ? _groupCtrl.text.trim() : 'Auto-Created',
        customPassword: _useCustomPassword && _customPasswordCtrl.text.trim().isNotEmpty
            ? _customPasswordCtrl.text.trim()
            : null,
      );

      if (res['ok'] == true) {
        _startPollingStatus();
      } else {
        setState(() => _isCreating = false);
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(res['message'] ?? 'Could not start account creator.'),
              backgroundColor: AppColors.danger,
              behavior: SnackBarBehavior.floating,
            ),
          );
        }
      }
    } catch (e) {
      setState(() => _isCreating = false);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error: $e'), backgroundColor: AppColors.danger),
        );
      }
    }
  }

  Future<void> _handleStopCreation() async {
    try {
      await widget.backend.stopAccountCreation();
      setState(() {
        _isCreating = false;
        _currentStep = 'stopped';
      });
      _statusTimer?.cancel();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Account creation process halted.'),
            backgroundColor: AppColors.warning,
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error stopping: $e'), backgroundColor: AppColors.danger),
        );
      }
    }
  }

  int _getStepIndex(String step) {
    switch (step.toLowerCase()) {
      case 'generating_identity':
      case 'identity':
        return 0;
      case 'launching_browser':
      case 'browser':
        return 1;
      case 'filling_form':
      case 'registration':
        return 2;
      case 'ordering_sms':
      case 'sms_buy':
        return 3;
      case 'waiting_otp':
      case 'otp':
        return 4;
      case 'extracting_session':
      case 'cookies':
        return 5;
      case 'saving':
      case 'finished':
      case 'done':
        return 6;
      default:
        return 0;
    }
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    return LayoutBuilder(
      builder: (context, constraints) {
        final isWide = constraints.maxWidth >= 1050;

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
                    width: 32,
                    height: 32,
                    decoration: BoxDecoration(
                      color: OmniSellerBrand.orange.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(
                        color: OmniSellerBrand.orange.withValues(alpha: 0.25),
                        width: 1,
                      ),
                    ),
                    child: const Icon(
                      PhosphorIcons.userCirclePlus,
                      size: 16,
                      color: OmniSellerBrand.orange,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Text(
                              'Facebook ID Creator Studio',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w700,
                                color: Theme.of(context).brightness == Brightness.light
                                    ? OmniSellerLightTokens.text
                                    : AppColors.textPrimary,
                                letterSpacing: -0.3,
                              ),
                            ),
                            const SizedBox(width: 8),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                              decoration: BoxDecoration(
                                color: Theme.of(context).brightness == Brightness.light
                                    ? OmniSellerLightTokens.surfaceInset
                                    : OmniSellerDarkTokens.surfaceInset,
                                borderRadius: BorderRadius.circular(4),
                                border: Border.all(
                                  color: Theme.of(context).brightness == Brightness.light
                                      ? OmniSellerLightTokens.border
                                      : OmniSellerDarkTokens.controlBorder,
                                  width: 1,
                                ),
                              ),
                              child: Text(
                                'v1.5 AUTOMATION',
                                style: TextStyle(
                                  color: Theme.of(context).brightness == Brightness.light
                                      ? OmniSellerLightTokens.textSecondary
                                      : AppColors.textSecondary,
                                  fontSize: 9.5,
                                  fontWeight: FontWeight.w600,
                                  letterSpacing: 0.5,
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        const Text(
                          'Generate authentic multi-country identities, auto-buy SMS verification numbers, solve OTP checkpoints, and create live Facebook accounts.',
                          style: TextStyle(color: AppColors.textMuted, fontSize: 13),
                        ),
                      ],
                    ),
                  ),
                  Wrap(
                    spacing: 8,
                    children: [
                      StatusPill(
                        label: 'SMS Service: $_smsBalanceText',
                        color: _smsConnected ? AppColors.violet : AppColors.warning,
                        icon: _smsConnected ? Icons.verified_rounded : Icons.info_outline_rounded,
                      ),
                      if (widget.onNavigate != null)
                        OutlinedButton.icon(
                          onPressed: () => widget.onNavigate!(AppNavRoutes.smsVerification),
                          icon: const Icon(Icons.settings_phone_rounded, size: 14),
                          label: const Text('SMS Hub', style: TextStyle(fontSize: 11)),
                          style: OutlinedButton.styleFrom(
                            side: BorderSide(color: AppColors.violet.withValues(alpha: 0.4)),
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                          ),
                        ),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 22),

              // Main Body Columns
              if (isWide)
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(flex: 5, child: _buildConfigurationPanel()),
                    const SizedBox(width: 20),
                    Expanded(flex: 6, child: _buildExecutionPanel()),
                  ],
                )
              else
                Column(
                  children: [
                    _buildConfigurationPanel(),
                    const SizedBox(height: 20),
                    _buildExecutionPanel(),
                  ],
                ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildConfigurationPanel() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final surfaceColor = isLight ? OmniSellerLightTokens.surfaceInset : AppColors.surface;
    final dropdownColor = isLight ? OmniSellerLightTokens.surface : AppColors.surfaceStrong;
    final borderColor = isLight ? OmniSellerLightTokens.border : AppColors.border;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // 1. Identity & Country Generator
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.badge_rounded, size: 18, color: OmniSellerBrand.orange),
                  const SizedBox(width: 8),
                  const Text(
                    'Identity & Country Localization',
                    style: TextStyle(fontSize: 15, fontWeight: FontWeight.w800),
                  ),
                  const Spacer(),
                  IconButton(
                    icon: _isPreviewLoading
                        ? const SizedBox(
                            width: 14,
                            height: 14,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.refresh_rounded, size: 18, color: OmniSellerBrand.orange),
                    tooltip: 'Regenerate Random Identity',
                    onPressed: _isCreating ? null : _loadPreviewIdentity,
                  ),
                ],
              ),
              const SizedBox(height: 14),

              // Country & Gender row
              Row(
                children: [
                  Expanded(
                    flex: 3,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Target Country',
                          style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.textSecondary),
                        ),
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
                              value: _selectedLocale,
                              dropdownColor: dropdownColor,
                              items: _locales.entries
                                  .map((e) => DropdownMenuItem(value: e.key, child: Text(e.value, style: const TextStyle(fontSize: 12))))
                                  .toList(),
                              onChanged: _isCreating
                                  ? null
                                  : (val) {
                                      if (val != null) {
                                        setState(() => _selectedLocale = val);
                                        _loadPreviewIdentity();
                                      }
                                    },
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    flex: 2,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Gender',
                          style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.textSecondary),
                        ),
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
                              value: _selectedGender,
                              dropdownColor: dropdownColor,
                              items: const [
                                DropdownMenuItem(value: 'random', child: Text('Any (50/50)', style: TextStyle(fontSize: 12))),
                                DropdownMenuItem(value: 'male', child: Text('Male', style: TextStyle(fontSize: 12))),
                                DropdownMenuItem(value: 'female', child: Text('Female', style: TextStyle(fontSize: 12))),
                              ],
                              onChanged: _isCreating
                                  ? null
                                  : (val) {
                                      if (val != null) {
                                        setState(() => _selectedGender = val);
                                        _loadPreviewIdentity();
                                      }
                                    },
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),

              // Generated Identity Card Preview
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: AppColors.surfaceStrong.withValues(alpha: 0.6),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: AppColors.cyan.withValues(alpha: 0.3)),
                ),
                child: Column(
                  children: [
                    Row(
                      children: [
                        CircleAvatar(
                          radius: 18,
                          backgroundColor: AppColors.cyan.withValues(alpha: 0.2),
                          child: Text(
                            (_previewProfile?['first_name'] as String?)?.isNotEmpty == true
                                ? (_previewProfile!['first_name'] as String)[0]
                                : 'F',
                            style: const TextStyle(fontWeight: FontWeight.w900, color: AppColors.cyan),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                _previewProfile != null
                                    ? '${_previewProfile!['first_name']} ${_previewProfile!['last_name']}'
                                    : 'Generating Identity...',
                                style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 14),
                              ),
                              Text(
                                _previewProfile != null
                                    ? 'DOB: ${_previewProfile!['birthday']} • Age: ${_previewProfile!['age']} • ${_previewProfile!['gender']?.toString().toUpperCase()}'
                                    : 'DOB: 1996-04-12',
                                style: const TextStyle(color: AppColors.textMuted, fontSize: 11),
                              ),
                            ],
                          ),
                        ),
                        IconButton(
                          icon: const Icon(Icons.copy_rounded, size: 16, color: AppColors.textMuted),
                          tooltip: 'Copy Full Name',
                          onPressed: () {
                            if (_previewProfile != null) {
                              Clipboard.setData(ClipboardData(
                                text: '${_previewProfile!['first_name']} ${_previewProfile!['last_name']}',
                              ));
                              ScaffoldMessenger.of(context).showSnackBar(
                                const SnackBar(content: Text('Name copied to clipboard!')),
                              );
                            }
                          },
                        ),
                      ],
                    ),
                    const Divider(height: 16, color: AppColors.border),
                    Row(
                      children: [
                        const Icon(Icons.key_rounded, size: 14, color: AppColors.textMuted),
                        const SizedBox(width: 6),
                        const Text('Generated Password: ', style: TextStyle(fontSize: 11, color: AppColors.textMuted)),
                        Expanded(
                          child: Text(
                            _previewProfile?['password'] ?? '********',
                            style: const TextStyle(
                              fontFamily: 'monospace',
                              fontWeight: FontWeight.w700,
                              fontSize: 11,
                              color: AppColors.cyan,
                            ),
                          ),
                        ),
                        IconButton(
                          icon: const Icon(Icons.copy_rounded, size: 14, color: AppColors.cyan),
                          padding: EdgeInsets.zero,
                          constraints: const BoxConstraints(),
                          tooltip: 'Copy Password',
                          onPressed: () {
                            if (_previewProfile?['password'] != null) {
                              Clipboard.setData(ClipboardData(text: _previewProfile!['password']));
                              ScaffoldMessenger.of(context).showSnackBar(
                                const SnackBar(content: Text('Password copied!')),
                              );
                            }
                          },
                        ),
                      ],
                    ),
                  ],
                ),
              ),

              // Custom Password override
              const SizedBox(height: 10),
              Theme(
                data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
                child: CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  dense: true,
                  title: const Text('Use custom password instead of random', style: TextStyle(fontSize: 12)),
                  value: _useCustomPassword,
                  onChanged: (val) => setState(() => _useCustomPassword = val ?? false),
                ),
              ),
              if (_useCustomPassword) ...[
                const SizedBox(height: 4),
                TextField(
                  controller: _customPasswordCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Custom Password',
                    hintText: 'Enter strong password for new account',
                    isDense: true,
                    prefixIcon: Icon(Icons.lock_rounded, size: 16),
                  ),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 16),

        // 2. Network & Proxy Configuration
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Row(
                children: [
                  Icon(Icons.vpn_lock_rounded, size: 18, color: AppColors.violet),
                  SizedBox(width: 8),
                  Text(
                    'Network Egress & Proxy Binding',
                    style: TextStyle(fontSize: 15, fontWeight: FontWeight.w800),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              const Text(
                'Bind account creation to a clean residential or mobile proxy to avoid anti-bot registration blocks.',
                style: TextStyle(color: AppColors.textMuted, fontSize: 11),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _proxyCtrl,
                      decoration: const InputDecoration(
                        hintText: 'http://user:pass@host:port or direct',
                        labelText: 'Residential Proxy (Optional)',
                        isDense: true,
                        prefixIcon: Icon(Icons.language_rounded, size: 16),
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  OutlinedButton.icon(
                    onPressed: _testingProxy ? null : _testProxy,
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
                    ),
                    icon: _testingProxy
                        ? const SizedBox(width: 12, height: 12, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.network_ping_rounded, size: 16),
                    label: const Text('Ping Proxy', style: TextStyle(fontSize: 12)),
                  ),
                ],
              ),
              if (_proxyTestResult != null) ...[
                const SizedBox(height: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(
                    color: (_proxyTestSuccess == true ? AppColors.success : AppColors.danger).withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(
                      color: (_proxyTestSuccess == true ? AppColors.success : AppColors.danger).withValues(alpha: 0.3),
                    ),
                  ),
                  child: Row(
                    children: [
                      Icon(
                        _proxyTestSuccess == true ? Icons.check_circle_rounded : Icons.error_rounded,
                        size: 14,
                        color: _proxyTestSuccess == true ? AppColors.success : AppColors.danger,
                      ),
                      const SizedBox(width: 6),
                      Expanded(
                        child: Text(
                          _proxyTestResult!,
                          style: TextStyle(
                            fontSize: 11,
                            color: _proxyTestSuccess == true ? AppColors.success : AppColors.danger,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 16),

        // 3. Execution Settings & Actions
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Row(
                children: [
                  Icon(Icons.tune_rounded, size: 18, color: AppColors.warning),
                  SizedBox(width: 8),
                  Text(
                    'Fleet Storage & Runner Options',
                    style: TextStyle(fontSize: 15, fontWeight: FontWeight.w800),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _groupCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Account Fleet Group',
                        hintText: 'Auto-Created',
                        isDense: true,
                        prefixIcon: Icon(Icons.folder_shared_rounded, size: 16),
                      ),
                    ),
                  ),
                  const SizedBox(width: 14),
                  Row(
                    children: [
                      Checkbox(
                        value: _headless,
                        onChanged: _isCreating ? null : (v) => setState(() => _headless = v ?? false),
                      ),
                      const Text('Headless (Background)', style: TextStyle(fontSize: 12)),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 18),

              // Big Action Button
              SizedBox(
                width: double.infinity,
                height: 42,
                child: _isCreating
                    ? FilledButton.icon(
                        style: FilledButton.styleFrom(
                          backgroundColor: AppColors.danger,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                        onPressed: _handleStopCreation,
                        icon: const Icon(PhosphorIcons.stopCircle, size: 16),
                        label: const Text(
                          'Halt Account Creator',
                          style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                        ),
                      )
                    : FilledButton.icon(
                        style: FilledButton.styleFrom(
                          backgroundColor: OmniSellerBrand.orange,
                          foregroundColor: Colors.white,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                        onPressed: _handleStartCreation,
                        icon: const Icon(PhosphorIcons.playCircle, size: 16),
                        label: const Text(
                          'Start Automated Creation',
                          style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                        ),
                      ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildExecutionPanel() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final activeStepIdx = _getStepIndex(_currentStep);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // 1. Pipeline Progress Stepper
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.schema_rounded, size: 18, color: AppColors.success),
                  const SizedBox(width: 8),
                  const Text(
                    'Multi-Stage Automation Pipeline',
                    style: TextStyle(fontSize: 15, fontWeight: FontWeight.w800),
                  ),
                  const Spacer(),
                  if (_isCreating)
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                      decoration: BoxDecoration(
                        color: AppColors.success.withValues(alpha: 0.2),
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Text(
                        '${(_progress * 100).toStringAsFixed(0)}%',
                        style: const TextStyle(
                          color: AppColors.success,
                          fontWeight: FontWeight.w900,
                          fontSize: 11,
                        ),
                      ),
                    ),
                ],
              ),
              const SizedBox(height: 14),

              // Progress Bar
              ClipRRect(
                borderRadius: BorderRadius.circular(6),
                child: LinearProgressIndicator(
                  value: _isCreating ? _progress.clamp(0.05, 1.0) : 0.0,
                  minHeight: 6,
                  backgroundColor: Colors.white10,
                  valueColor: const AlwaysStoppedAnimation<Color>(AppColors.success),
                ),
              ),
              const SizedBox(height: 16),

              // Steps List
              for (int i = 0; i < _pipelineSteps.length; i++) ...[
                _buildPipelineStepItem(
                  stepNum: i + 1,
                  title: _pipelineSteps[i],
                  isActive: _isCreating && activeStepIdx == i,
                  isDone: _isCreating ? activeStepIdx > i : (_finalResult != null && _finalResult!['ok'] == true),
                  isPending: _isCreating ? activeStepIdx < i : true,
                ),
                if (i < _pipelineSteps.length - 1) const SizedBox(height: 8),
              ],
            ],
          ),
        ),
        const SizedBox(height: 16),

        // 2. Real-Time Terminal Log Viewer
        GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.terminal_rounded, size: 18, color: AppColors.cyan),
                  const SizedBox(width: 8),
                  const Text(
                    'Real-Time Registration Stream',
                    style: TextStyle(fontSize: 15, fontWeight: FontWeight.w800),
                  ),
                  const Spacer(),
                  IconButton(
                    icon: Icon(
                      _autoScrollLogs ? Icons.arrow_downward_rounded : Icons.pause_rounded,
                      size: 16,
                      color: _autoScrollLogs ? AppColors.cyan : AppColors.textMuted,
                    ),
                    tooltip: _autoScrollLogs ? 'Auto-scroll Enabled' : 'Auto-scroll Paused',
                    onPressed: () => setState(() => _autoScrollLogs = !_autoScrollLogs),
                  ),
                  IconButton(
                    icon: const Icon(Icons.clear_all_rounded, size: 16, color: AppColors.textMuted),
                    tooltip: 'Clear Stream',
                    onPressed: () => setState(() => _logs.clear()),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Container(
                height: 220,
                width: double.infinity,
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFF070C16),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: Colors.white.withValues(alpha: 0.08)),
                ),
                child: _logs.isEmpty
                    ? const Center(
                        child: Text(
                          'No creation jobs running. Click "Start Automated Creation" to view live events.',
                          style: TextStyle(color: AppColors.textMuted, fontSize: 11),
                        ),
                      )
                    : ListView.builder(
                        controller: _logScrollCtrl,
                        itemCount: _logs.length,
                        itemBuilder: (context, idx) {
                          final log = _logs[idx];
                          Color logColor = const Color(0xFFCBD5E1);
                          if (log.contains('ERROR') || log.contains('Failed')) {
                            logColor = AppColors.danger;
                          } else if (log.contains('SUCCESS') || log.contains('Saved')) {
                            logColor = AppColors.success;
                          } else if (log.contains('SMS') || log.contains('OTP')) {
                            logColor = AppColors.violet;
                          } else if (log.contains('Stealth') || log.contains('Playwright')) {
                            logColor = AppColors.cyan;
                          }

                          return Padding(
                            padding: const EdgeInsets.symmetric(vertical: 2),
                            child: Text(
                              log,
                              style: TextStyle(
                                fontFamily: 'monospace',
                                fontSize: 11,
                                color: logColor,
                                height: 1.35,
                              ),
                            ),
                          );
                        },
                      ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),

        // 3. Accounts Created this Session
        if (_sessionCreatedAccounts.isNotEmpty) ...[
          GlassCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.how_to_reg_rounded, size: 18, color: AppColors.success),
                    const SizedBox(width: 8),
                    Text(
                      'Created Profiles (${_sessionCreatedAccounts.length})',
                      style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w800),
                    ),
                    const Spacer(),
                    if (widget.onNavigate != null)
                      TextButton.icon(
                        onPressed: () => widget.onNavigate!(AppNavRoutes.accounts),
                        icon: const Icon(Icons.people_alt_rounded, size: 14),
                        label: const Text('View in Accounts Fleet', style: TextStyle(fontSize: 11)),
                      ),
                  ],
                ),
                const SizedBox(height: 10),
                for (final acc in _sessionCreatedAccounts) ...[
                  Container(
                    margin: const EdgeInsets.only(bottom: 8),
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                    decoration: BoxDecoration(
                      color: isLight ? OmniSellerLightTokens.surfaceInset : AppColors.surface,
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: AppColors.success.withValues(alpha: 0.3)),
                    ),
                    child: Row(
                      children: [
                        CircleAvatar(
                          radius: 14,
                          backgroundColor: AppColors.success.withValues(alpha: 0.2),
                          child: const Icon(Icons.check_rounded, size: 14, color: AppColors.success),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                acc['name'] ?? 'Facebook Profile',
                                style: TextStyle(
                                  fontWeight: FontWeight.w800,
                                  fontSize: 12,
                                  color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                                ),
                              ),
                              Text(
                                'UID: ${acc['id']} • ${acc['country']} • ${acc['timestamp']}',
                                style: TextStyle(
                                  color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                                  fontSize: 10,
                                ),
                              ),
                            ],
                          ),
                        ),
                        if (widget.onNavigate != null)
                          FilledButton.tonal(
                            onPressed: () => widget.onNavigate!(AppNavRoutes.idWarmup),
                            style: FilledButton.styleFrom(
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                            ),
                            child: const Text('Warmup', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700)),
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

  Widget _buildPipelineStepItem({
    required int stepNum,
    required String title,
    required bool isActive,
    required bool isDone,
    required bool isPending,
  }) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    Color indicatorColor = isLight ? const Color(0xFFCBD5E1) : AppColors.textMuted.withValues(alpha: 0.4);
    Widget icon = Text('$stepNum', style: TextStyle(fontSize: 10, color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted));

    if (isDone) {
      indicatorColor = AppColors.success;
      icon = const Icon(Icons.check_rounded, size: 13, color: Colors.white);
    } else if (isActive) {
      indicatorColor = OmniSellerBrand.orange;
      icon = const SizedBox(
        width: 10,
        height: 10,
        child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
      );
    }

    return Row(
      children: [
        Container(
          width: 22,
          height: 22,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: indicatorColor.withValues(alpha: isDone || isActive ? 0.9 : 0.15),
            border: Border.all(color: indicatorColor),
          ),
          child: Center(child: icon),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            title,
            style: TextStyle(
              fontSize: 12,
              fontWeight: isActive ? FontWeight.w800 : (isDone ? FontWeight.w700 : FontWeight.w500),
              color: isActive
                  ? OmniSellerBrand.orange
                  : (isDone
                      ? (isLight ? OmniSellerLightTokens.text : AppColors.textPrimary)
                      : (isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted)),
            ),
          ),
        ),
        if (isActive)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1.5),
            decoration: BoxDecoration(
              color: OmniSellerBrand.orange.withValues(alpha: 0.15),
              borderRadius: BorderRadius.circular(4),
            ),
            child: const Text(
              'RUNNING',
              style: TextStyle(fontSize: 9, fontWeight: FontWeight.w900, color: OmniSellerBrand.orange),
            ),
          ),
      ],
    );
  }
}
