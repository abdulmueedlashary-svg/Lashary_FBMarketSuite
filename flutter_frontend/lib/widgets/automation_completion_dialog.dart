import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../theme/app_theme.dart';
import 'glass_card.dart';

class AutomationCompletionDialog extends StatelessWidget {
  const AutomationCompletionDialog({
    super.key,
    required this.automation,
    this.onViewJobs,
  });

  final AutomationSummary automation;
  final VoidCallback? onViewJobs;

  static Future<void> show(
    BuildContext context, {
    required AutomationSummary automation,
    VoidCallback? onViewJobs,
  }) {
    return showDialog(
      context: context,
      barrierDismissible: true,
      builder: (ctx) => AutomationCompletionDialog(
        automation: automation,
        onViewJobs: onViewJobs,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final hasFailed = automation.failed > 0 || automation.needsAttention > 0;
    final isSuccess = automation.published > 0 && !hasFailed;
    final isPartial = automation.published > 0 && hasFailed;

    final title = isSuccess
        ? 'Automation Completed Successfully!'
        : (isPartial
            ? 'Automation Completed with Warnings'
            : (hasFailed ? 'Automation Finished — Items Need Attention' : 'Automation Finished'));

    final primaryColor = isSuccess
        ? AppColors.success
        : (isPartial ? AppColors.warning : (hasFailed ? AppColors.danger : OmniSellerBrand.orange));

    final icon = isSuccess
        ? Icons.check_circle_rounded
        : (isPartial
            ? Icons.warning_amber_rounded
            : (hasFailed ? Icons.error_outline_rounded : Icons.info_outline_rounded));

    return Dialog(
      backgroundColor: Colors.transparent,
      insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 520),
        child: GlassCard(
          borderColor: primaryColor.withValues(alpha: 0.5),
          child: Padding(
            padding: const EdgeInsets.all(28),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      width: 44,
                      height: 44,
                      decoration: BoxDecoration(
                        color: primaryColor.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: primaryColor.withValues(alpha: 0.3)),
                      ),
                      child: Icon(icon, color: primaryColor, size: 24),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            title,
                            style: TextStyle(
                              fontSize: 17,
                              fontWeight: FontWeight.w900,
                              color: isLight ? OmniSellerLightTokens.text : Colors.white,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            automation.currentAccount.isNotEmpty
                                ? 'Account: ${automation.currentAccount}'
                                : 'OmniSeller Marketplace Engine',
                            style: TextStyle(
                              color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                              fontSize: 12,
                            ),
                          ),
                        ],
                      ),
                    ),
                    IconButton(
                      icon: Icon(
                        Icons.close_rounded,
                        color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                        size: 20,
                      ),
                      onPressed: () => Navigator.of(context).pop(),
                      tooltip: 'Close',
                    ),
                  ],
                ),
                const SizedBox(height: 20),

                // Outcome Metrics Grid
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: isLight
                        ? OmniSellerLightTokens.surfaceInset
                        : Colors.white.withValues(alpha: 0.03),
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(
                      color: isLight
                          ? OmniSellerLightTokens.border
                          : AppColors.border.withValues(alpha: 0.3),
                    ),
                  ),
                  child: Row(
                    children: [
                      _metricCell(
                        'Total Processed',
                        '${automation.total}',
                        isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                        isLight,
                      ),
                      _metricDivider(isLight),
                      _metricCell(
                        'Published',
                        '${automation.published}',
                        AppColors.success,
                        isLight,
                      ),
                      _metricDivider(isLight),
                      _metricCell(
                        'Drafts Saved',
                        '${automation.draftsSaved}',
                        OmniSellerBrand.orange,
                        isLight,
                      ),
                      if (automation.needsAttention > 0 || automation.failed > 0) ...[
                        _metricDivider(isLight),
                        _metricCell(
                          'Needs Attention',
                          '${automation.needsAttention + automation.failed}',
                          AppColors.danger,
                          isLight,
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: 16),

                if (automation.action.isNotEmpty)
                  Text(
                    automation.action,
                    style: TextStyle(
                      color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
                      fontSize: 13,
                      height: 1.4,
                    ),
                  ),
                const SizedBox(height: 24),

                // Action Buttons
                Row(
                  mainAxisAlignment: MainAxisAlignment.end,
                  children: [
                    if (onViewJobs != null) ...[
                      OutlinedButton.icon(
                        onPressed: () {
                          Navigator.of(context).pop();
                          onViewJobs?.call();
                        },
                        icon: const Icon(Icons.history_rounded, size: 16),
                        label: const Text('View in Jobs History'),
                      ),
                      const SizedBox(width: 12),
                    ],
                    FilledButton(
                      onPressed: () => Navigator.of(context).pop(),
                      style: FilledButton.styleFrom(
                        backgroundColor: primaryColor,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                      ),
                      child: const Text('Done', style: TextStyle(fontWeight: FontWeight.w700)),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _metricCell(String label, String value, Color color, bool isLight) {
    return Expanded(
      child: Column(
        children: [
          Text(
            value,
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900, color: color),
          ),
          const SizedBox(height: 4),
          Text(
            label,
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 11,
              color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
            ),
          ),
        ],
      ),
    );
  }

  Widget _metricDivider(bool isLight) {
    return Container(
      width: 1,
      height: 32,
      color: isLight
          ? OmniSellerLightTokens.border
          : AppColors.border.withValues(alpha: 0.3),
      margin: const EdgeInsets.symmetric(horizontal: 8),
    );
  }
}
