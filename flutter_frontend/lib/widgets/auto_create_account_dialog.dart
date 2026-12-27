import 'dart:async';
import 'package:flutter/material.dart';

import '../services/backend_service.dart';
import '../theme/app_theme.dart';
import '../widgets/glass_card.dart';

class AutoCreateAccountDialog extends StatefulWidget {
  const AutoCreateAccountDialog({
    super.key,
    required this.backend,
  });

  final BackendClient backend;

  @override
  State<AutoCreateAccountDialog> createState() => _AutoCreateAccountDialogState();
}

class _AutoCreateAccountDialogState extends State<AutoCreateAccountDialog> {
  String _selectedLocale = 'US';
  String _selectedGender = 'random';
  final TextEditingController _proxyCtrl = TextEditingController();
  final TextEditingController _groupCtrl = TextEditingController(text: 'Auto-Created');
  final TextEditingController _customPasswordCtrl = TextEditingController();
  bool _headless = false;

  Map<String, dynamic>? _previewProfile;
  bool _isPreviewLoading = false;

  bool _isCreating = false;
  String _currentStep = 'idle';
  double _progress = 0.0;
  List<String> _logs = [];
  Timer? _statusTimer;
  Map<String, dynamic>? _finalResult;

  final Map<String, String> _locales = {
    'US': 'United States (USA)',
    'UK': 'United Kingdom (UK)',
    'CA': 'Canada (CA)',
    'AU': 'Australia (AU)',
    'DE': 'Germany (DE)',
    'FR': 'France (FR)',
    'IN': 'India (IN)',
  };

  @override
  void initState() {
    super.initState();
    _loadPreviewIdentity();
  }

  @override
  void dispose() {
    _statusTimer?.cancel();
    _proxyCtrl.dispose();
    _groupCtrl.dispose();
    _customPasswordCtrl.dispose();
    super.dispose();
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

        if (!running) {
          timer.cancel();
          if (lastRes != null && lastRes['ok'] == true) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(lastRes['message'] ?? 'Account created successfully!'),
                backgroundColor: AppColors.success,
              ),
            );
          }
        }
      } catch (_) {}
    });
  }

  Future<void> _handleStartCreation() async {
    setState(() {
      _isCreating = true;
      _currentStep = 'initializing';
      _progress = 0.05;
      _logs = ['[${DateTime.now().toIso8601String().substring(11, 19)}] Starting automated registration...'];
      _finalResult = null;
    });

    try {
      final res = await widget.backend.startAccountCreation(
        locale: _selectedLocale,
        gender: _selectedGender,
        proxy: _proxyCtrl.text.trim(),
        headless: _headless,
        groupName: _groupCtrl.text.trim().isNotEmpty ? _groupCtrl.text.trim() : 'Auto-Created',
        customPassword: _customPasswordCtrl.text.trim().isNotEmpty ? _customPasswordCtrl.text.trim() : null,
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
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Cancellation requested...')),
        );
      }
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textSecondary = isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;

    return Dialog(
      backgroundColor: Colors.transparent,
      insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 820, maxHeight: 720),
        child: GlassCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Dialog Header
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: isLight ? OmniSellerBrand.orangeTint : const Color(0x28FC5C20),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: OmniSellerBrand.orange.withValues(alpha: 0.35),
                        width: 1.5,
                      ),
                    ),
                    child: const Icon(Icons.person_add_alt_1_rounded, color: OmniSellerBrand.orange, size: 24),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Automated Facebook Account Creator',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                            color: textColor,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          'Generate authentic profiles, auto-order SMS numbers, and save ready-to-use accounts.',
                          style: TextStyle(fontSize: 12, color: textSecondary),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    icon: Icon(Icons.close, color: textMuted),
                    onPressed: () => Navigator.of(context).pop(_finalResult?['ok'] == true),
                  ),
                ],
              ),
              Divider(height: 24, color: borderColor),

              // Body Content
              Expanded(
                child: SingleChildScrollView(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      // Config Row: Locale & Gender
                      Row(
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text('Target Country & Names Dataset:', style: TextStyle(fontSize: 12, color: textSecondary)),
                                const SizedBox(height: 6),
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 12),
                                  decoration: BoxDecoration(
                                    color: surfaceInsetColor,
                                    borderRadius: BorderRadius.circular(10),
                                    border: Border.all(color: borderColor),
                                  ),
                                  child: DropdownButton<String>(
                                    value: _selectedLocale,
                                    isExpanded: true,
                                    underline: const SizedBox.shrink(),
                                    dropdownColor: surfaceInsetColor,
                                    items: _locales.entries
                                        .map((e) => DropdownMenuItem(value: e.key, child: Text(e.value)))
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
                              ],
                            ),
                          ),
                          const SizedBox(width: 16),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text('Profile Gender:', style: TextStyle(fontSize: 12, color: textSecondary)),
                                const SizedBox(height: 6),
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 12),
                                  decoration: BoxDecoration(
                                    color: surfaceInsetColor,
                                    borderRadius: BorderRadius.circular(10),
                                    border: Border.all(color: borderColor),
                                  ),
                                  child: DropdownButton<String>(
                                    value: _selectedGender,
                                    isExpanded: true,
                                    underline: const SizedBox.shrink(),
                                    dropdownColor: surfaceInsetColor,
                                    items: const [
                                      DropdownMenuItem(value: 'random', child: Text('Random (Male or Female)')),
                                      DropdownMenuItem(value: 'female', child: Text('Female')),
                                      DropdownMenuItem(value: 'male', child: Text('Male')),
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
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 16),

                      // Identity Preview Card
                      Container(
                        padding: const EdgeInsets.all(16),
                        decoration: BoxDecoration(
                          color: surfaceInsetColor,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(color: borderColor),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Row(
                                  children: [
                                    const Icon(Icons.badge_outlined, size: 18, color: OmniSellerBrand.orange),
                                    const SizedBox(width: 8),
                                    Text('Generated Identity Preview', style: TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: textColor)),
                                  ],
                                ),
                                TextButton.icon(
                                  icon: const Icon(Icons.refresh, size: 16),
                                  label: const Text('Reroll Identity'),
                                  onPressed: _isCreating || _isPreviewLoading ? null : _loadPreviewIdentity,
                                ),
                              ],
                            ),
                            const SizedBox(height: 8),
                            if (_previewProfile != null)
                              Row(
                                children: [
                                  Expanded(
                                    child: Text(
                                      'Name: ${_previewProfile!['first_name']} ${_previewProfile!['last_name']}',
                                      style: TextStyle(fontWeight: FontWeight.w600, color: textColor),
                                    ),
                                  ),
                                  Expanded(
                                    child: Text(
                                      'DOB: ${_previewProfile!['dob_month']}/${_previewProfile!['dob_day']}/${_previewProfile!['dob_year']}',
                                      style: TextStyle(color: textSecondary),
                                    ),
                                  ),
                                  Expanded(
                                    child: Text(
                                      'Password: ${_previewProfile!['password']}',
                                      style: const TextStyle(color: OmniSellerBrand.orange, fontFamily: 'monospace'),
                                    ),
                                  ),
                                ],
                              ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 16),

                      // Network & Execution Settings
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _proxyCtrl,
                              enabled: !_isCreating,
                              decoration: InputDecoration(
                                labelText: 'Proxy URL (Optional)',
                                hintText: 'http://ip:port or ip:port:user:pass',
                                isDense: true,
                                border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                              ),
                            ),
                          ),
                          const SizedBox(width: 16),
                          Expanded(
                            child: TextField(
                              controller: _groupCtrl,
                              enabled: !_isCreating,
                              decoration: InputDecoration(
                                labelText: 'Account Category Group',
                                hintText: 'Personal / Work / Bulk',
                                isDense: true,
                                border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),

                      // Headless Toggle
                      SwitchListTile(
                        contentPadding: EdgeInsets.zero,
                        activeThumbColor: OmniSellerBrand.orange,
                        title: const Text('Watch Browser in Real Time', style: TextStyle(fontSize: 13)),
                        subtitle: Text('Keeps Chrome window visible so you can inspect form filling and OTP entry', style: TextStyle(fontSize: 11, color: textMuted)),
                        value: !_headless,
                        onChanged: _isCreating ? null : (val) => setState(() => _headless = !val),
                      ),
                      const SizedBox(height: 12),

                      // Progress Bar & Real-Time Step
                      if (_isCreating || _logs.isNotEmpty) ...[
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text('Progress: ${(_progress * 100).toInt()}%', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: OmniSellerBrand.orange)),
                            Text(_currentStep.toUpperCase(), style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: textMuted)),
                          ],
                        ),
                        const SizedBox(height: 6),
                        LinearProgressIndicator(
                          value: _progress,
                          backgroundColor: surfaceInsetColor,
                          valueColor: const AlwaysStoppedAnimation<Color>(OmniSellerBrand.orange),
                          borderRadius: BorderRadius.circular(6),
                          minHeight: 8,
                        ),
                        const SizedBox(height: 12),

                        // Terminal Log Viewer
                        Container(
                          height: 150,
                          width: double.infinity,
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: const Color(0xFF07090E),
                            borderRadius: BorderRadius.circular(10),
                            border: Border.all(color: AppColors.border),
                          ),
                          child: ListView.builder(
                            itemCount: _logs.length,
                            itemBuilder: (context, idx) {
                              return Padding(
                                padding: const EdgeInsets.symmetric(vertical: 2),
                                child: Text(
                                  _logs[idx],
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontFamily: 'monospace',
                                    color: _logs[idx].contains('successfully')
                                        ? AppColors.success
                                        : _logs[idx].contains('failed') || _logs[idx].contains('Error')
                                            ? AppColors.danger
                                            : AppColors.textSecondary,
                                  ),
                                ),
                              );
                            },
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
              const Divider(height: 24, color: AppColors.border),

              // Bottom Actions
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  if (_isCreating)
                    OutlinedButton.icon(
                      style: OutlinedButton.styleFrom(foregroundColor: AppColors.danger),
                      icon: const Icon(Icons.stop_circle_outlined, size: 18),
                      label: const Text('Cancel Creation'),
                      onPressed: _handleStopCreation,
                    )
                  else
                    const Text('Uses SMSOTPs physical SIM balance', style: TextStyle(fontSize: 12, color: AppColors.textMuted)),

                  Row(
                    children: [
                      TextButton(
                        onPressed: () => Navigator.of(context).pop(_finalResult?['ok'] == true),
                        child: Text(_isCreating ? 'Dismiss Window' : 'Close'),
                      ),
                      const SizedBox(width: 12),
                      FilledButton.icon(
                        style: FilledButton.styleFrom(
                          backgroundColor: _isCreating
                              ? (Theme.of(context).brightness == Brightness.light
                                    ? OmniSellerLightTokens.surfaceInset
                                    : AppColors.surfaceStrong)
                              : AppColors.success,
                          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                        ),
                        icon: _isCreating
                            ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                            : const Icon(Icons.rocket_launch_rounded, size: 18),
                        label: Text(_isCreating ? 'Creating Account...' : 'Start Creation'),
                        onPressed: _isCreating ? null : _handleStartCreation,
                      ),
                    ],
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
