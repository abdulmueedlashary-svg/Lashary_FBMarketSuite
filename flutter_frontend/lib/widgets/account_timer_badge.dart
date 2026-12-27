import 'dart:async';
import 'package:flutter/material.dart';
import '../theme/app_theme.dart';

class AccountTimer {
  /// Computes remaining duration between an authoritative ISO expiry timestamp and current UTC time.
  static Duration getRemaining(String? expiresAt, [DateTime? now]) {
    if (expiresAt == null || expiresAt.trim().isEmpty) {
      return Duration.zero;
    }
    final parsed = DateTime.tryParse(expiresAt.trim());
    if (parsed == null) {
      return Duration.zero;
    }
    final expiryUtc = parsed.toUtc();
    final currentUtc = (now ?? DateTime.now()).toUtc();
    final diff = expiryUtc.difference(currentUtc);
    if (diff.isNegative) {
      return Duration.zero;
    }
    return diff;
  }

  /// Formats duration into anti-drift HH:MM:SS or DDd HH:MM:SS string.
  static String formatRemaining(Duration duration) {
    if (duration <= Duration.zero) {
      return '00:00:00';
    }
    final days = duration.inDays;
    final hours = duration.inHours % 24;
    final minutes = duration.inMinutes % 60;
    final seconds = duration.inSeconds % 60;

    String two(int n) => n.toString().padLeft(2, '0');

    if (days > 0) {
      return '${days}d ${two(hours)}:${two(minutes)}:${two(seconds)}';
    } else {
      final totalHours = duration.inHours;
      return '${two(totalHours)}:${two(minutes)}:${two(seconds)}';
    }
  }

  /// Determines status label matching existing application terminology.
  static String getStatusLabel(String status, Duration duration) {
    final cleanStatus = status.trim().toUpperCase();
    if (cleanStatus == 'EXPIRED' || duration <= Duration.zero) {
      return 'EXPIRED';
    }
    if (duration.inMinutes < 60) {
      return 'EXPIRING SOON';
    }
    return cleanStatus.isNotEmpty ? cleanStatus : 'ACTIVE';
  }

  /// Selects theme accent color based on urgency.
  static Color getStatusColor(String status, Duration duration) {
    final cleanStatus = status.trim().toUpperCase();
    if (cleanStatus == 'EXPIRED' || duration <= Duration.zero) {
      return AppColors.danger;
    }
    if (duration.inMinutes < 60) {
      return AppColors.warning;
    }
    return AppColors.cyan;
  }
}

class AccountTimerBadge extends StatefulWidget {
  const AccountTimerBadge({
    super.key,
    required this.expiresAt,
    this.status = 'active',
    this.onTap,
    this.onExpired,
  });

  final String expiresAt;
  final String status;
  final VoidCallback? onTap;
  final VoidCallback? onExpired;

  @override
  State<AccountTimerBadge> createState() => _AccountTimerBadgeState();
}

class _AccountTimerBadgeState extends State<AccountTimerBadge> {
  Timer? _ticker;
  late Duration _remaining;

  @override
  void initState() {
    super.initState();
    _remaining = AccountTimer.getRemaining(widget.expiresAt);
    if (_remaining <= Duration.zero) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        widget.onExpired?.call();
      });
    }
    _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
      final next = AccountTimer.getRemaining(widget.expiresAt);
      if (next <= Duration.zero && _remaining > Duration.zero) {
        widget.onExpired?.call();
      }
      if (mounted && (next.inSeconds != _remaining.inSeconds || next == Duration.zero)) {
        setState(() {
          _remaining = next;
        });
      }
    });
  }

  @override
  void didUpdateWidget(covariant AccountTimerBadge oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.expiresAt != widget.expiresAt || oldWidget.status != widget.status) {
      _remaining = AccountTimer.getRemaining(widget.expiresAt);
    }
  }

  @override
  void dispose() {
    _ticker?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final color = AccountTimer.getStatusColor(widget.status, _remaining);
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final statusLabel = AccountTimer.getStatusLabel(widget.status, _remaining);
    final formattedTime = AccountTimer.formatRemaining(_remaining);

    return InkWell(
      onTap: widget.onTap,
      borderRadius: BorderRadius.circular(20),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
        decoration: BoxDecoration(
          color: isLight ? color.withValues(alpha: 0.10) : Colors.white.withValues(alpha: 0.05),
          borderRadius: BorderRadius.circular(20),
          border: Border.all(
            color: isLight ? color.withValues(alpha: 0.45) : color.withValues(alpha: 0.35),
          ),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              _remaining <= Duration.zero
                  ? Icons.lock_clock_rounded
                  : Icons.timer_outlined,
              size: 13,
              color: color,
            ),
            const SizedBox(width: 5),
            Text(
              formattedTime,
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w700,
                color: isLight ? AppColors.lightTextPrimary : AppColors.textPrimary,
                fontFamily: 'monospace',
                letterSpacing: 0.3,
              ),
            ),
            const SizedBox(width: 5),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1.5),
              decoration: BoxDecoration(
                color: color.withValues(alpha: isLight ? 0.22 : 0.15),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Text(
                statusLabel,
                style: TextStyle(
                  fontSize: 8.5,
                  fontWeight: FontWeight.w800,
                  color: isLight ? color.withValues(alpha: 0.95) : color,
                  letterSpacing: 0.4,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
