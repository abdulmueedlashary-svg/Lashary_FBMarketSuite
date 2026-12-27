import 'dart:async';
import 'package:flutter/material.dart';

import '../services/backend_service.dart';
import '../theme/app_theme.dart';
import '../widgets/glass_card.dart';

class AutoClickerView extends StatefulWidget {
  const AutoClickerView({
    super.key,
    required this.backend,
  });

  final BackendClient backend;

  @override
  State<AutoClickerView> createState() => _AutoClickerViewState();
}

class _AutoClickerViewState extends State<AutoClickerView> {
  String _mode = 'cursor'; // 'cursor' or 'coordinates'
  String _action = 'left'; // 'left', 'double', 'right', 'middle'
  int _intervalMs = 100;
  bool _jitterEnabled = true;
  final int _jitterPercent = 15;
  int _pixelJitterPx = 2;
  final TextEditingController _repeatCountCtrl = TextEditingController(text: '0');

  final List<Map<String, dynamic>> _targets = [];

  bool _isActive = false;
  int _clicksCount = 0;
  double _elapsedSeconds = 0.0;
  Timer? _statusTimer;

  bool _isPickingCoordinate = false;
  int _pickCountdown = 3;
  Timer? _countdownTimer;

  @override
  void initState() {
    super.initState();
    _refreshStatus();
  }

  @override
  void dispose() {
    _statusTimer?.cancel();
    _countdownTimer?.cancel();
    _repeatCountCtrl.dispose();
    super.dispose();
  }

  Future<void> _refreshStatus() async {
    try {
      final res = await widget.backend.getAutoClickerStatus();
      if (mounted) {
        setState(() {
          _isActive = res['active'] == true;
          _clicksCount = (res['clicks_count'] as num?)?.toInt() ?? 0;
          _elapsedSeconds = (res['elapsed_seconds'] as num?)?.toDouble() ?? 0.0;
        });
      }
    } catch (_) {}
  }

  void _startPolling() {
    _statusTimer?.cancel();
    _statusTimer = Timer.periodic(const Duration(milliseconds: 250), (_) async {
      await _refreshStatus();
      if (!_isActive) {
        _statusTimer?.cancel();
      }
    });
  }

  Future<void> _toggleClicker() async {
    try {
      if (_isActive) {
        final res = await widget.backend.stopAutoClicker();
        setState(() => _isActive = false);
        if (mounted) {
          ScaffoldMessenger.of(context).hideCurrentSnackBar();
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(res['message'] ?? 'Auto Clicker stopped.'),
              behavior: SnackBarBehavior.floating,
            ),
          );
        }
      } else {
        final repeat = int.tryParse(_repeatCountCtrl.text) ?? 0;
        final res = await widget.backend.startAutoClicker(
          mode: _mode,
          action: _action,
          intervalMs: _intervalMs,
          jitterEnabled: _jitterEnabled,
          jitterPercent: _jitterPercent,
          pixelJitterPx: _pixelJitterPx,
          repeatCount: repeat,
          targets: _mode == 'coordinates' ? _targets : null,
        );

        if (res['ok'] == true) {
          setState(() {
            _isActive = true;
            _clicksCount = 0;
            _elapsedSeconds = 0.0;
          });
          _startPolling();
          if (mounted) {
            ScaffoldMessenger.of(context).hideCurrentSnackBar();
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(res['message'] ?? 'Auto Clicker started! (Press F4 to stop)'),
                backgroundColor: AppColors.success,
                behavior: SnackBarBehavior.floating,
              ),
            );
          }
        } else {
          if (mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(res['message'] ?? 'Could not start Auto Clicker.'),
                backgroundColor: AppColors.danger,
              ),
            );
          }
        }
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error: $e'), backgroundColor: AppColors.danger),
        );
      }
    }
  }

  void _startCoordinatePicker() {
    setState(() {
      _isPickingCoordinate = true;
      _pickCountdown = 3;
    });

    _countdownTimer?.cancel();
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) async {
      if (!mounted) return;
      if (_pickCountdown > 1) {
        setState(() => _pickCountdown--);
      } else {
        timer.cancel();
        try {
          final res = await widget.backend.getCursorPos();
          final x = (res['x'] as num?)?.toInt() ?? 0;
          final y = (res['y'] as num?)?.toInt() ?? 0;
          if (mounted) {
            setState(() {
              _targets.add({
                'x': x,
                'y': y,
                'delay_ms': _intervalMs,
                'action': _action,
              });
              _isPickingCoordinate = false;
            });
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text('Target captured at ($x, $y)!'),
                backgroundColor: AppColors.success,
                behavior: SnackBarBehavior.floating,
              ),
            );
          }
        } catch (e) {
          if (mounted) {
            setState(() => _isPickingCoordinate = false);
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Could not capture position: $e'), backgroundColor: AppColors.danger),
            );
          }
        }
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textSecondary = isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header Card
          GlassCard(
            child: Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: _isActive ? AppColors.danger : OmniSellerBrand.orange,
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: Icon(
                    _isActive ? Icons.mouse_rounded : Icons.ads_click_rounded,
                    color: Colors.white,
                    size: 28,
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
                            'Precision Auto Clicker Studio',
                            style: TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.bold,
                              color: textColor,
                            ),
                          ),
                          const SizedBox(width: 12),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                            decoration: BoxDecoration(
                              color: _isActive
                                  ? AppColors.success.withValues(alpha: 0.15)
                                  : surfaceInsetColor,
                              border: Border.all(
                                color: _isActive ? AppColors.success : borderColor,
                              ),
                              borderRadius: BorderRadius.circular(12),
                            ),
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Container(
                                  width: 8,
                                  height: 8,
                                  decoration: BoxDecoration(
                                    color: _isActive ? AppColors.success : textMuted,
                                    shape: BoxShape.circle,
                                  ),
                                ),
                                const SizedBox(width: 6),
                                Text(
                                  _isActive ? 'RUNNING' : 'IDLE',
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontWeight: FontWeight.bold,
                                    color: _isActive ? AppColors.success : textMuted,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Ultra-low latency ctypes native clicker. Emulates natural human jitter & coordinate sequences. Press F4 to toggle anytime.',
                        style: TextStyle(fontSize: 13, color: textSecondary),
                      ),
                    ],
                  ),
                ),
                // Clicks & Timer Stats
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                  decoration: BoxDecoration(
                    color: surfaceInsetColor,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: borderColor),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(
                        '$_clicksCount Clicks',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                          color: textColor,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        '${_elapsedSeconds.toStringAsFixed(1)}s elapsed',
                        style: TextStyle(fontSize: 12, color: textMuted),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          // Master Toggle Button
          SizedBox(
            width: double.infinity,
            height: 52,
            child: ElevatedButton.icon(
              style: ElevatedButton.styleFrom(
                backgroundColor: _isActive ? AppColors.danger : AppColors.success,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                elevation: _isActive ? 8 : 4,
              ),
              icon: Icon(_isActive ? Icons.stop_circle_rounded : Icons.play_arrow_rounded, size: 26),
              label: Text(
                _isActive ? 'STOP AUTO CLICKER (F4)' : 'START AUTO CLICKER (F4)',
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold, letterSpacing: 0.5),
              ),
              onPressed: _toggleClicker,
            ),
          ),
          const SizedBox(height: 24),

          // Configuration Columns
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Column 1: Mode & Mouse Action
              Expanded(
                flex: 5,
                child: Column(
                  children: [
                    GlassCard(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Click Behavior & Mode',
                            style: TextStyle(
                              fontSize: 15,
                              fontWeight: FontWeight.bold,
                              color: textColor,
                            ),
                          ),
                          const SizedBox(height: 16),
                          // Mode toggle
                          Row(
                            children: [
                              Expanded(
                                child: ChoiceChip(
                                  label: const Center(child: Text('Click at Cursor')),
                                  selected: _mode == 'cursor',
                                  selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                  onSelected: (val) {
                                    if (val) setState(() => _mode = 'cursor');
                                  },
                                ),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: ChoiceChip(
                                  label: const Center(child: Text('Target Sequence')),
                                  selected: _mode == 'coordinates',
                                  selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                  onSelected: (val) {
                                    if (val) setState(() => _mode = 'coordinates');
                                  },
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 16),

                          // Mouse Button Selector
                          Text(
                            'Mouse Button Action',
                            style: TextStyle(fontSize: 13, color: textSecondary),
                          ),
                          const SizedBox(height: 8),
                          Wrap(
                            spacing: 8,
                            runSpacing: 8,
                            children: [
                              ChoiceChip(
                                label: const Text('Left Click'),
                                selected: _action == 'left',
                                selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                onSelected: (val) => setState(() => _action = 'left'),
                              ),
                              ChoiceChip(
                                label: const Text('Double Click'),
                                selected: _action == 'double',
                                selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                onSelected: (val) => setState(() => _action = 'double'),
                              ),
                              ChoiceChip(
                                label: const Text('Right Click'),
                                selected: _action == 'right',
                                selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                onSelected: (val) => setState(() => _action = 'right'),
                              ),
                              ChoiceChip(
                                label: const Text('Middle Click'),
                                selected: _action == 'middle',
                                selectedColor: OmniSellerBrand.orange.withValues(alpha: 0.2),
                                onSelected: (val) => setState(() => _action = 'middle'),
                              ),
                            ],
                          ),
                          const SizedBox(height: 20),

                          // Interval Speed Slider
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Text(
                                'Click Interval (ms)',
                                style: TextStyle(fontSize: 13, color: textSecondary),
                              ),
                              Text(
                                '$_intervalMs ms (${(1000 / _intervalMs).toStringAsFixed(1)} clicks/s)',
                                style: const TextStyle(
                                  fontSize: 13,
                                  fontWeight: FontWeight.bold,
                                  color: OmniSellerBrand.orange,
                                ),
                              ),
                            ],
                          ),
                          Slider(
                            value: _intervalMs.toDouble(),
                            min: 10,
                            max: 1000,
                            divisions: 99,
                            activeColor: OmniSellerBrand.orange,
                            onChanged: (val) => setState(() => _intervalMs = val.round()),
                          ),
                          // Preset buttons
                          Wrap(
                            spacing: 8,
                            children: [
                              ActionChip(
                                label: const Text('20ms (Max)'),
                                onPressed: () => setState(() => _intervalMs = 20),
                              ),
                              ActionChip(
                                label: const Text('50ms (Turbo)'),
                                onPressed: () => setState(() => _intervalMs = 50),
                              ),
                              ActionChip(
                                label: const Text('100ms (Fast)'),
                                onPressed: () => setState(() => _intervalMs = 100),
                              ),
                              ActionChip(
                                label: const Text('250ms (Normal)'),
                                onPressed: () => setState(() => _intervalMs = 250),
                              ),
                              ActionChip(
                                label: const Text('1000ms (1s)'),
                                onPressed: () => setState(() => _intervalMs = 1000),
                              ),
                            ],
                          ),
                          const SizedBox(height: 16),

                          // Repeat Count
                          Row(
                            children: [
                              Expanded(
                                child: Text(
                                  'Repeat Count (0 = Infinite):',
                                  style: TextStyle(fontSize: 13, color: textSecondary),
                                ),
                              ),
                              SizedBox(
                                width: 100,
                                height: 38,
                                child: TextField(
                                  controller: _repeatCountCtrl,
                                  keyboardType: TextInputType.number,
                                  style: TextStyle(color: textColor),
                                  decoration: InputDecoration(
                                    isDense: true,
                                    contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 16),

                    // Anti-Detection Card
                    GlassCard(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              const Icon(Icons.shield_outlined, color: AppColors.success, size: 20),
                              const SizedBox(width: 8),
                              Text(
                                'Human Anti-Detection Jitter',
                                style: TextStyle(
                                  fontSize: 15,
                                  fontWeight: FontWeight.bold,
                                  color: textColor,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 12),
                          SwitchListTile(
                            contentPadding: EdgeInsets.zero,
                            activeThumbColor: OmniSellerBrand.orange,
                            title: const Text('Random Delay Jitter (±15%)', style: TextStyle(fontSize: 13)),
                            subtitle: Text(
                              'Varies millisecond intervals between clicks naturally',
                              style: TextStyle(fontSize: 11, color: textMuted),
                            ),
                            value: _jitterEnabled,
                            onChanged: (val) => setState(() => _jitterEnabled = val),
                          ),
                          SwitchListTile(
                            contentPadding: EdgeInsets.zero,
                            activeThumbColor: OmniSellerBrand.orange,
                            title: const Text('Micro Pixel Jitter (±2px)', style: TextStyle(fontSize: 13)),
                            subtitle: Text(
                              'Shifts coordinates slightly to emulate realistic human mouse tremors',
                              style: TextStyle(fontSize: 11, color: textMuted),
                            ),
                            value: _pixelJitterPx > 0,
                            onChanged: (val) => setState(() => _pixelJitterPx = val ? 2 : 0),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 20),

              // Column 2: Coordinate Targets (or Cursor Mode Help)
              Expanded(
                flex: 5,
                child: _mode == 'coordinates'
                    ? GlassCard(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Text(
                                  'Target Coordinates Table',
                                  style: TextStyle(
                                    fontSize: 15,
                                    fontWeight: FontWeight.bold,
                                    color: textColor,
                                  ),
                                ),
                                ElevatedButton.icon(
                                  style: ElevatedButton.styleFrom(
                                    backgroundColor: _isPickingCoordinate ? AppColors.warning : OmniSellerBrand.orange,
                                    foregroundColor: Colors.white,
                                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                                  ),
                                  icon: const Icon(Icons.pin_drop_rounded, size: 16),
                                  label: Text(_isPickingCoordinate ? 'Capturing ($_pickCountdown s)...' : 'Pick Position (F3)'),
                                  onPressed: _isPickingCoordinate ? null : _startCoordinatePicker,
                                ),
                              ],
                            ),
                            const SizedBox(height: 12),
                            if (_targets.isEmpty)
                              Container(
                                padding: const EdgeInsets.all(24),
                                decoration: BoxDecoration(
                                  color: surfaceInsetColor,
                                  borderRadius: BorderRadius.circular(12),
                                  border: Border.all(color: borderColor),
                                ),
                                child: Center(
                                  child: Text(
                                    'No coordinates added yet.\nClick "Pick Position" or press F3 to record target points.',
                                    textAlign: TextAlign.center,
                                    style: TextStyle(color: textMuted, fontSize: 13),
                                  ),
                                ),
                              )
                            else
                              ListView.separated(
                                shrinkWrap: true,
                                physics: const NeverScrollableScrollPhysics(),
                                itemCount: _targets.length,
                                separatorBuilder: (context, index) => Divider(height: 1, color: borderColor),
                                itemBuilder: (context, idx) {
                                  final item = _targets[idx];
                                  return ListTile(
                                    dense: true,
                                    contentPadding: EdgeInsets.zero,
                                    leading: CircleAvatar(
                                      radius: 12,
                                      backgroundColor: surfaceInsetColor,
                                      child: Text('${idx + 1}', style: TextStyle(fontSize: 11, color: textColor)),
                                    ),
                                    title: Text('X: ${item['x']}  |  Y: ${item['y']}', style: TextStyle(color: textColor)),
                                    subtitle: Text('Action: ${item['action']} • Delay: ${item['delay_ms']}ms', style: TextStyle(color: textSecondary)),
                                    trailing: IconButton(
                                      icon: const Icon(Icons.delete_outline, size: 18, color: AppColors.danger),
                                      onPressed: () => setState(() => _targets.removeAt(idx)),
                                    ),
                                  );
                                },
                              ),
                            if (_targets.isNotEmpty) ...[
                              const SizedBox(height: 12),
                              TextButton.icon(
                                style: TextButton.styleFrom(foregroundColor: AppColors.danger),
                                icon: const Icon(Icons.clear_all, size: 16),
                                label: const Text('Clear All Targets'),
                                onPressed: () => setState(() => _targets.clear()),
                              ),
                            ],
                          ],
                        ),
                      )
                    : GlassCard(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Cursor Mode Guidance',
                              style: TextStyle(
                                fontSize: 15,
                                fontWeight: FontWeight.bold,
                                color: textColor,
                              ),
                            ),
                            const SizedBox(height: 14),
                            Text(
                              'In "Click at Cursor" mode, the clicker automatically fires at whatever screen location you move your mouse to.',
                              style: TextStyle(fontSize: 13, color: textSecondary),
                            ),
                            const SizedBox(height: 12),
                            Container(
                              padding: const EdgeInsets.all(14),
                              decoration: BoxDecoration(
                                color: isLight ? OmniSellerBrand.orangeTint : const Color(0x28FC5C20),
                                borderRadius: BorderRadius.circular(10),
                                border: Border.all(color: OmniSellerBrand.orange.withValues(alpha: 0.35)),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  const Text(
                                    'Pro-Tips for FB Marketplace Power Sellers:',
                                    style: TextStyle(fontWeight: FontWeight.bold, color: OmniSellerBrand.orange, fontSize: 13),
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    '• Use F4 to toggle clicking without switching windows.\n'
                                    '• Set interval to 100ms for rapid listing refreshes.\n'
                                    '• Switch to "Target Sequence" if you need to automate multi-point clicks across FB dialogs.',
                                    style: TextStyle(fontSize: 12, color: textColor),
                                  ),
                                ],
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
