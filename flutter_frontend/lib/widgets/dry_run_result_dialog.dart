import 'package:flutter/material.dart';
import '../theme/app_theme.dart';

class DryRunResultDialog extends StatelessWidget {
  const DryRunResultDialog({super.key, required this.report, this.onStartReal});

  final Map<String, dynamic> report;
  final VoidCallback? onStartReal;

  static Future<void> show(
    BuildContext context, {
    required Map<String, dynamic> report,
    VoidCallback? onStartReal,
  }) {
    return showDialog(
      context: context,
      builder: (ctx) =>
          DryRunResultDialog(report: report, onStartReal: onStartReal),
    );
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textSecondary = isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;

    final bool valid = report['valid'] == true;
    final int passed = (report['passedChecks'] as num?)?.toInt() ?? 0;
    final int warnings = (report['warningChecks'] as num?)?.toInt() ?? 0;
    final int errors = (report['errorChecks'] as num?)?.toInt() ?? 0;
    final String summary =
        report['summary']?.toString() ?? 'Validation completed';
    final rawItems = report['items'] as List? ?? const [];

    final statusColor = errors > 0
        ? AppColors.danger
        : warnings > 0
        ? AppColors.warning
        : AppColors.success;

    final statusLabel = errors > 0
        ? 'ERROR — ACTION REQUIRED'
        : warnings > 0
        ? 'READY WITH WARNINGS'
        : 'READY — ALL CHECKS PASSED';

    final statusIcon = errors > 0
        ? Icons.error_outline_rounded
        : warnings > 0
        ? Icons.warning_amber_rounded
        : Icons.check_circle_outline_rounded;

    return AlertDialog(
      backgroundColor: surfaceColor,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: borderColor),
      ),
      title: Row(
        children: [
          Icon(statusIcon, color: statusColor, size: 26),
          const SizedBox(width: 10),
          Text(
            'Dry Run & Pre-Flight Validation',
            style: TextStyle(fontWeight: FontWeight.w900, fontSize: 18, color: textColor),
          ),
        ],
      ),
      content: SizedBox(
        width: 620,
        height: 480,
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Summary Banner
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: statusColor.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: statusColor.withValues(alpha: 0.3)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            statusLabel,
                            style: TextStyle(
                              color: statusColor,
                              fontWeight: FontWeight.w900,
                              fontSize: 14,
                              letterSpacing: 0.5,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 8,
                            vertical: 3,
                          ),
                          decoration: BoxDecoration(
                            color: surfaceInsetColor,
                            borderRadius: BorderRadius.circular(6),
                            border: Border.all(color: borderColor),
                          ),
                          child: Text(
                            '$passed Passed • $warnings Warnings • $errors Errors',
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.bold,
                              color: textColor,
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      summary,
                      style: TextStyle(
                        fontSize: 13,
                        color: textColor,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        const Icon(
                          Icons.shield_outlined,
                          size: 14,
                          color: OmniSellerBrand.orange,
                        ),
                        const SizedBox(width: 6),
                        Expanded(
                          child: Text(
                            'Zero external Facebook mutations performed during Dry Run.',
                            style: TextStyle(
                              color: textSecondary,
                              fontSize: 11,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 16),

              Text(
                'Subsystem & Item Checks',
                style: TextStyle(fontSize: 14, fontWeight: FontWeight.w800, color: textColor),
              ),
              const SizedBox(height: 8),

              if (rawItems.isEmpty)
                Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Text('No individual check items reported.', style: TextStyle(color: textMuted)),
                  ),
                )
              else
                for (final raw in rawItems) ...[
                  if (raw is Map) _buildCheckRow(raw, isLight),
                ],
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Close'),
        ),
        if (valid && onStartReal != null)
          FilledButton.icon(
            onPressed: () {
              Navigator.of(context).pop();
              onStartReal!();
            },
            style: FilledButton.styleFrom(
              backgroundColor: OmniSellerBrand.orange,
              foregroundColor: Colors.white,
            ),
            icon: const Icon(Icons.play_arrow_rounded),
            label: const Text('Start Automation'),
          ),
      ],
    );
  }

  Widget _buildCheckRow(Map item, bool isLight) {
    final surfaceInsetColor = isLight ? OmniSellerLightTokens.surfaceInset : OmniSellerDarkTokens.surfaceInset;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final textColor = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;

    final status = item['status']?.toString() ?? 'passed';
    final category = item['category']?.toString() ?? 'General';
    final name = item['name']?.toString() ?? 'Check';
    final message = item['message']?.toString() ?? '';

    final Color badgeColor;
    final IconData icon;

    switch (status) {
      case 'error':
        badgeColor = AppColors.danger;
        icon = Icons.cancel_outlined;
        break;
      case 'warning':
        badgeColor = AppColors.warning;
        icon = Icons.warning_amber_rounded;
        break;
      default:
        badgeColor = AppColors.success;
        icon = Icons.check_circle_outline_rounded;
        break;
    }

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        decoration: BoxDecoration(
          color: surfaceInsetColor,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: borderColor),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: badgeColor, size: 18),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 6,
                          vertical: 2,
                        ),
                        decoration: BoxDecoration(
                          color: badgeColor.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          category.toUpperCase(),
                          style: TextStyle(
                            color: badgeColor,
                            fontSize: 10,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        name,
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.bold,
                          color: textColor,
                        ),
                      ),
                    ],
                  ),
                  if (message.isNotEmpty) ...[
                    const SizedBox(height: 4),
                    Text(
                      message,
                      style: TextStyle(
                        fontSize: 12,
                        color: status == 'error'
                            ? AppColors.danger
                            : textMuted,
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
