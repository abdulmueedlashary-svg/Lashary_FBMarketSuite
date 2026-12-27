import 'dart:async';
import 'dart:math' as math;
import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

/// A sleek, animated audio waveform player widget simulating high-fidelity
/// voice note playback (Telegram/WhatsApp style) for Gemini TTS voice notes.
class AudioWaveformPlayer extends StatefulWidget {
  const AudioWaveformPlayer({
    super.key,
    required this.voiceName,
    required this.deliveryMode,
    required this.isPlaying,
    required this.onPlayToggle,
    this.statusText = '',
    this.sampleDurationSeconds = 4,
  });

  final String voiceName;
  final String deliveryMode;
  final bool isPlaying;
  final VoidCallback onPlayToggle;
  final String statusText;
  final int sampleDurationSeconds;

  @override
  State<AudioWaveformPlayer> createState() => _AudioWaveformPlayerState();
}

class _AudioWaveformPlayerState extends State<AudioWaveformPlayer>
    with SingleTickerProviderStateMixin {
  late AnimationController _animController;
  Timer? _progressTimer;
  int _elapsedSeconds = 0;

  // Fixed static amplitude profile for the audio wave representation
  static const List<double> _baseAmplitudes = [
    0.25, 0.45, 0.70, 0.35, 0.85, 1.00, 0.65, 0.90, 0.40, 0.75,
    0.50, 0.95, 0.80, 0.30, 0.60, 0.90, 0.45, 0.70, 0.55, 0.85,
    0.40, 0.65, 0.30, 0.75, 0.90, 0.50, 0.35, 0.80, 0.60, 0.25,
  ];

  @override
  void initState() {
    super.initState();
    _animController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 900),
    );

    if (widget.isPlaying) {
      _startPlayback();
    }
  }

  @override
  void didUpdateWidget(covariant AudioWaveformPlayer oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.isPlaying && !oldWidget.isPlaying) {
      _startPlayback();
    } else if (!widget.isPlaying && oldWidget.isPlaying) {
      _stopPlayback();
    }
  }

  void _startPlayback() {
    _elapsedSeconds = 0;
    _animController.repeat(reverse: true);
    _progressTimer?.cancel();
    _progressTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (!mounted) return;
      setState(() {
        if (_elapsedSeconds < widget.sampleDurationSeconds) {
          _elapsedSeconds++;
        } else {
          _stopPlayback();
        }
      });
    });
  }

  void _stopPlayback() {
    _animController.stop();
    _animController.reset();
    _progressTimer?.cancel();
    _progressTimer = null;
    if (mounted) {
      setState(() {
        _elapsedSeconds = 0;
      });
    }
  }

  @override
  void dispose() {
    _animController.dispose();
    _progressTimer?.cancel();
    super.dispose();
  }

  String _formatDuration(int sec) {
    final m = (sec ~/ 60).toString().padLeft(2, '0');
    final s = (sec % 60).toString().padLeft(2, '0');
    return '$m:$s';
  }

  IconData _getVoiceIcon(String voice) {
    switch (voice.toLowerCase()) {
      case 'puck':
        return Icons.record_voice_over_rounded;
      case 'aoede':
        return Icons.spatial_audio_off_rounded;
      case 'charon':
        return Icons.mic_external_on_rounded;
      case 'kore':
        return Icons.graphic_eq_rounded;
      case 'fenrir':
        return Icons.bolt_rounded;
      default:
        return Icons.mic_rounded;
    }
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final primary = isLight ? AppColors.lightPrimary : AppColors.primary;
    final surfaceColor = isLight ? const Color(0xFFF1F5F9) : const Color(0xFF161924);
    final borderColor = isLight ? const Color(0xFFE2E8F0) : const Color(0x2AFFFFFF);
    final textPrimary = isLight ? AppColors.lightTextPrimary : AppColors.textPrimary;
    final textSecondary = isLight ? AppColors.lightTextSecondary : AppColors.textSecondary;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      decoration: BoxDecoration(
        color: surfaceColor,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: borderColor, width: 1.2),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              // Play/Pause Action Button
              GestureDetector(
                onTap: widget.onPlayToggle,
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 200),
                  width: 44,
                  height: 44,
                  decoration: BoxDecoration(
                    color: widget.isPlaying ? AppColors.success : primary,
                    shape: BoxShape.circle,
                    boxShadow: [
                      BoxShadow(
                        color: (widget.isPlaying ? AppColors.success : primary).withValues(alpha: 0.35),
                        blurRadius: 10,
                        offset: const Offset(0, 3),
                      ),
                    ],
                  ),
                  child: Center(
                    child: widget.isPlaying
                        ? const Icon(Icons.stop_rounded, color: Colors.white, size: 22)
                        : const Icon(Icons.play_arrow_rounded, color: Colors.white, size: 24),
                  ),
                ),
              ),
              const SizedBox(width: 14),

              // Waveform Display
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Row(
                          children: [
                            Icon(_getVoiceIcon(widget.voiceName), size: 14, color: primary),
                            const SizedBox(width: 6),
                            Text(
                              'Voice Note Preview (${widget.voiceName})',
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w700,
                                color: textPrimary,
                              ),
                            ),
                          ],
                        ),
                        Text(
                          widget.isPlaying
                              ? '${_formatDuration(_elapsedSeconds)} / ${_formatDuration(widget.sampleDurationSeconds)}'
                              : _formatDuration(widget.sampleDurationSeconds),
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                            fontFamily: 'monospace',
                            color: widget.isPlaying ? primary : textSecondary,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),

                    // Animated Equalizer Amplitude Bars
                    AnimatedBuilder(
                      animation: _animController,
                      builder: (context, child) {
                        return SizedBox(
                          height: 24,
                          child: Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            crossAxisAlignment: CrossAxisAlignment.center,
                            children: List.generate(_baseAmplitudes.length, (index) {
                              final baseAmp = _baseAmplitudes[index];
                              double currentHeight = 24.0 * baseAmp;

                              if (widget.isPlaying) {
                                // Add dynamic phase oscillation
                                final phase = (index / _baseAmplitudes.length) * 2 * math.pi;
                                final osc = math.sin(_animController.value * 2 * math.pi + phase);
                                currentHeight = math.max(4.0, math.min(24.0, currentHeight + (osc * 6.0)));
                              } else {
                                currentHeight = math.max(4.0, currentHeight * 0.7);
                              }

                              final isPlayed = widget.isPlaying &&
                                  (index / _baseAmplitudes.length) <=
                                      (_elapsedSeconds / widget.sampleDurationSeconds);

                              return AnimatedContainer(
                                duration: const Duration(milliseconds: 90),
                                width: 3.0,
                                height: currentHeight,
                                decoration: BoxDecoration(
                                  color: isPlayed
                                      ? primary
                                      : (widget.isPlaying
                                          ? primary.withValues(alpha: 0.45)
                                          : textSecondary.withValues(alpha: 0.35)),
                                  borderRadius: BorderRadius.circular(2),
                                ),
                              );
                            }),
                          ),
                        );
                      },
                    ),
                  ],
                ),
              ),
            ],
          ),

          // Footer Status & Quality Specs
          if (widget.statusText.isNotEmpty) ...[
            const SizedBox(height: 10),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Text(
                    widget.statusText,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      color: widget.statusText.toLowerCase().contains('error') ||
                              widget.statusText.toLowerCase().contains('failed')
                          ? AppColors.danger
                          : AppColors.success,
                    ),
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                  decoration: BoxDecoration(
                    color: primary.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: primary.withValues(alpha: 0.3), width: 0.8),
                  ),
                  child: Text(
                    '24kHz Mono WAV • Gemini TTS',
                    style: TextStyle(
                      fontSize: 9.5,
                      fontWeight: FontWeight.w700,
                      color: primary,
                    ),
                  ),
                ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}
