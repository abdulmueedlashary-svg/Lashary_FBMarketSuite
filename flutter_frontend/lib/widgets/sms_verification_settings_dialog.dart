import 'package:flutter/material.dart';

import '../services/backend_service.dart';
import '../theme/app_theme.dart';
import 'glass_card.dart';

class SmsVerificationSettingsDialog extends StatefulWidget {
  const SmsVerificationSettingsDialog({
    super.key,
    required this.backend,
  });

  final BackendClient backend;

  static Future<void> show(BuildContext context, BackendClient backend) {
    return showDialog(
      context: context,
      barrierDismissible: true,
      builder: (ctx) => SmsVerificationSettingsDialog(backend: backend),
    );
  }

  @override
  State<SmsVerificationSettingsDialog> createState() =>
      _SmsVerificationSettingsDialogState();
}

class _SmsVerificationSettingsDialogState
    extends State<SmsVerificationSettingsDialog> {
  final TextEditingController _apiKeyCtrl = TextEditingController();
  String _provider = 'smsotps';
  String _country = 'US';
  int _timeoutSeconds = 120;
  int _maxRetries = 3;
  bool _autoVerify = true;
  String _workflowRoute = 'ad_and_verify';

  bool _loading = true;
  bool _testing = false;
  bool _saving = false;
  bool _obscureKey = true;
  String? _balanceMsg;
  bool? _testSuccess;

  final List<Map<String, String>> _providers = [
    {
      'id': 'smsotps',
      'name': 'SMSOTPs (api.smsotps.com)',
      'desc': 'Recommended physical non-VoIP SIMs',
    },
    {
      'id': 'sms_activate',
      'name': 'SMS-Activate (sms-activate.org)',
      'desc': 'Standard SMS-Activate protocol',
    },
    {
      'id': '5sim',
      'name': '5SIM (5sim.net)',
      'desc': 'Global virtual numbers',
    },
    {
      'id': 'daisysms',
      'name': 'DaisySMS (daisysms.com)',
      'desc': 'US non-VoIP physical numbers',
    },
  ];

  final List<Map<String, String>> _countries = [
    {'code': 'US', 'name': 'United States (US)'},
    {'code': 'GB', 'name': 'United Kingdom (UK)'},
    {'code': 'CA', 'name': 'Canada (CA)'},
    {'code': 'DE', 'name': 'Germany (DE)'},
    {'code': 'FR', 'name': 'France (FR)'},
    {'code': 'AU', 'name': 'Australia (AU)'},
    {'code': 'ANY', 'name': 'Cheapest Available'},
  ];

  @override
  void initState() {
    super.initState();
    _loadSettings();
  }

  @override
  void dispose() {
    _apiKeyCtrl.dispose();
    super.dispose();
  }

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
          _loading = false;
        });
      }
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _testConnection() async {
    final key = _apiKeyCtrl.text.trim();
    final sendingKey = key.contains('•') ? null : (key.isNotEmpty ? key : null);

    setState(() {
      _testing = true;
      _balanceMsg = null;
      _testSuccess = null;
    });

    try {
      final res = await widget.backend.testSmsConnection(
        apiKey: sendingKey,
        provider: _provider,
      );
      if (mounted) {
        setState(() {
          _testing = false;
          _testSuccess = res['success'] == true;
          if (_testSuccess == true) {
            final bal = res['balance'];
            _balanceMsg = 'Balance: \$$bal USD';
          } else {
            _balanceMsg = res['message'] as String? ?? 'Connection test failed';
          }
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _testing = false;
          _testSuccess = false;
          _balanceMsg = 'Error: $e';
        });
      }
    }
  }

  Future<void> _saveSettings() async {
    final key = _apiKeyCtrl.text.trim();
    final sendingKey = key.contains('•') ? null : key;

    setState(() => _saving = true);

    try {
      final payload = <String, dynamic>{
        'sms_provider': _provider,
        'sms_country': _country,
        'sms_timeout_seconds': _timeoutSeconds,
        'sms_max_retries': _maxRetries,
        'auto_verify_checkpoint': _autoVerify,
        'workflow_route': _workflowRoute,
      };
      if (sendingKey != null && sendingKey.isNotEmpty) {
        payload['apiKey'] = sendingKey;
      }
      await widget.backend.saveSmsSettings(payload);
      if (mounted) {
        Navigator.of(context).pop();
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('SMS & Verification settings saved successfully!'),
            backgroundColor: Colors.green,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        setState(() => _saving = false);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Failed to save settings: $e'),
            backgroundColor: Colors.red,
          ),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;

    return Dialog(
      backgroundColor: Colors.transparent,
      insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 620, maxHeight: 680),
        child: GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _buildHeader(isLight),
              Divider(height: 1, color: borderColor),
              Expanded(
                child: _loading
                    ? const Center(child: CircularProgressIndicator(color: OmniSellerBrand.orange))
                    : SingleChildScrollView(
                        padding: const EdgeInsets.all(20),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            _buildProviderSection(isLight),
                            const SizedBox(height: 18),
                            _buildApiKeySection(),
                            const SizedBox(height: 18),
                            _buildWorkflowRouteSection(),
                            const SizedBox(height: 18),
                            _buildCountryAndTimeoutSection(isLight),
                            const SizedBox(height: 14),
                            _buildAutoVerifyToggle(),
                          ],
                        ),
                      ),
              ),
              Divider(height: 1, color: borderColor),
              _buildActions(),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildHeader(bool isLight) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 16),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: isLight ? OmniSellerBrand.orangeTint : const Color(0x28FC5C20),
              borderRadius: BorderRadius.circular(8),
            ),
            child: const Icon(Icons.verified_user_outlined, color: OmniSellerBrand.orange, size: 22),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Auto-Buy OTP & Verification Settings',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
                Text(
                  'Automatically buy numbers and solve Facebook phone checkpoints',
                  style: TextStyle(
                    fontSize: 12,
                    color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textMuted,
                  ),
                ),
              ],
            ),
          ),
          IconButton(
            icon: const Icon(Icons.close, size: 20),
            onPressed: () => Navigator.of(context).pop(),
          ),
        ],
      ),
    );
  }

  Widget _buildProviderSection(bool isLight) {
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'SMS API Provider',
          style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 6),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 12),
          decoration: BoxDecoration(
            color: surfaceInsetColor,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: borderColor),
          ),
          child: DropdownButtonHideUnderline(
            child: DropdownButton<String>(
              value: _provider,
              isExpanded: true,
              dropdownColor: surfaceColor,
              items: _providers.map((p) {
                return DropdownMenuItem<String>(
                  value: p['id'],
                  child: Row(
                    children: [
                      Text(p['name']!, style: const TextStyle(fontSize: 13)),
                      const Spacer(),
                      Text(
                        p['desc']!,
                        style: TextStyle(fontSize: 11, color: textMuted),
                      ),
                    ],
                  ),
                );
              }).toList(),
              onChanged: (v) {
                if (v != null) setState(() => _provider = v);
              },
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildApiKeySection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            const Text(
              'API Key / Token',
              style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold),
            ),
            const Spacer(),
            if (_balanceMsg != null)
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                decoration: BoxDecoration(
                  color: (_testSuccess == true ? Colors.green : Colors.red)
                      .withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: _testSuccess == true ? Colors.green : Colors.red,
                    width: 0.8,
                  ),
                ),
                child: Text(
                  _balanceMsg!,
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.bold,
                    color: _testSuccess == true ? Colors.greenAccent : Colors.redAccent,
                  ),
                ),
              ),
          ],
        ),
        const SizedBox(height: 6),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _apiKeyCtrl,
                obscureText: _obscureKey,
                style: const TextStyle(fontSize: 13, fontFamily: 'monospace'),
                decoration: InputDecoration(
                  hintText: 'Enter your SMS provider API token',
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                  contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                  suffixIcon: IconButton(
                    icon: Icon(
                      _obscureKey ? Icons.visibility_off : Icons.visibility,
                      size: 18,
                    ),
                    onPressed: () => setState(() => _obscureKey = !_obscureKey),
                  ),
                ),
              ),
            ),
            const SizedBox(width: 8),
            FilledButton.tonal(
              onPressed: _testing ? null : _testConnection,
              child: _testing
                  ? const SizedBox(
                      width: 14,
                      height: 14,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.flash_on, size: 16),
                        SizedBox(width: 4),
                        Text('Test & Balance', style: TextStyle(fontSize: 12)),
                      ],
                    ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildWorkflowRouteSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Workflow Route Strategy',
          style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 6),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(
              value: 'ad_and_verify',
              label: Text('Ad + Auto-Verify'),
              icon: Icon(Icons.auto_fix_high, size: 16),
            ),
            ButtonSegment(
              value: 'verify_only',
              label: Text('Verify Only'),
              icon: Icon(Icons.shield, size: 16),
            ),
            ButtonSegment(
              value: 'ad_only',
              label: Text('Ad Only (Skip)'),
              icon: Icon(Icons.play_circle_outline, size: 16),
            ),
          ],
          selected: {_workflowRoute},
          onSelectionChanged: (val) {
            setState(() => _workflowRoute = val.first);
          },
        ),
      ],
    );
  }

  Widget _buildCountryAndTimeoutSection(bool isLight) {
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;

    return Row(
      children: [
        Expanded(
          flex: 3,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Target Country', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
              const SizedBox(height: 6),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10),
                decoration: BoxDecoration(
                  color: surfaceInsetColor,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: borderColor),
                ),
                child: DropdownButtonHideUnderline(
                  child: DropdownButton<String>(
                    value: _country,
                    isExpanded: true,
                    dropdownColor: surfaceColor,
                    items: _countries.map((c) {
                      return DropdownMenuItem(
                        value: c['code'],
                        child: Text(c['name']!, style: const TextStyle(fontSize: 12)),
                      );
                    }).toList(),
                    onChanged: (v) {
                      if (v != null) setState(() => _country = v);
                    },
                  ),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(width: 14),
        Expanded(
          flex: 2,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Timeout: ${_timeoutSeconds}s', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
              Slider(
                value: _timeoutSeconds.toDouble(),
                min: 60,
                max: 300,
                divisions: 8,
                activeColor: OmniSellerBrand.orange,
                label: '${_timeoutSeconds}s',
                onChanged: (v) => setState(() => _timeoutSeconds = v.toInt()),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildAutoVerifyToggle() {
    return SwitchListTile(
      value: _autoVerify,
      activeThumbColor: OmniSellerBrand.orange,
      onChanged: (v) => setState(() => _autoVerify = v),
      title: const Text('Auto-Resolve Checkpoints', style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold)),
      subtitle: const Text(
        'If a phone verification checkpoint appears, automatically buy a number and enter OTP without interrupting automation',
        style: TextStyle(fontSize: 11),
      ),
      contentPadding: EdgeInsets.zero,
    );
  }

  Widget _buildActions() {
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 12),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.end,
        children: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cancel'),
          ),
          const SizedBox(width: 10),
          FilledButton(
            onPressed: _saving ? null : _saveSettings,
            style: FilledButton.styleFrom(
              backgroundColor: OmniSellerBrand.orange,
              foregroundColor: Colors.white,
            ),
            child: _saving
                ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                : const Text('Save Settings'),
          ),
        ],
      ),
    );
  }
}
