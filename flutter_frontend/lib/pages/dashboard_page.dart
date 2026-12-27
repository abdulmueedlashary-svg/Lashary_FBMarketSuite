import 'package:flutter/foundation.dart' show ValueListenable;
import 'package:flutter/material.dart';



import '../models/app_snapshot.dart';

import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';

import '../widgets/glass_card.dart';


import '../constants/app_nav_routes.dart';



part 'dashboard_copilot.dart';
part 'dashboard_metrics.dart';
part 'dashboard_activity.dart';


class DashboardPage extends StatelessWidget {
  const DashboardPage({
    super.key,
    required this.snapshot,
    this.onNavigate,
    this.automationListenable,
  });

  final AppSnapshot snapshot;
  final ValueChanged<int>? onNavigate;
  final ValueListenable<AutomationSummary>? automationListenable;

  @override
  Widget build(BuildContext context) {
    final dashboard = snapshot.dashboard,
        metrics = dashboard.metrics,
        automation = dashboard.automation;

    final cards = [
      (
        label: 'Accounts Ready',
        value: '${metrics.readyAccounts} / ${snapshot.accounts.length}',
        icon: PhosphorIcons.users,
        color: AppColors.primary,
        navIndex: AppNavRoutes.accounts,
      ),
      (
        label: 'Listings Today',
        value: '${metrics.todayJobs}',
        icon: PhosphorIcons.calendarPlus,
        color: OmniSellerBrand.orange,
        navIndex: AppNavRoutes.itemListings,
      ),
      (
        label: 'Published Total',
        value: '${metrics.publishedTotal}',
        icon: PhosphorIcons.bag,
        color: AppColors.success,
        navIndex: AppNavRoutes.jobHistory,
      ),
      (
        label: 'Needs Attention',
        value: '${metrics.attentionNeeded}',
        icon: PhosphorIcons.warningCircle,
        color: AppColors.warning,
        navIndex: AppNavRoutes.jobHistory,
      ),
      (
        label: 'Running Tasks',
        value: '${automation.running ? 1 : 0}',
        icon: PhosphorIcons.lightning,
        color: OmniSellerBrand.orange,
        navIndex: AppNavRoutes.jobHistory,
      ),
      (
        label: 'Success Rate',
        value: '${metrics.successRate.toStringAsFixed(0)}%',
        icon: PhosphorIcons.checkCircle,
        color: AppColors.success,
        navIndex: AppNavRoutes.analytics,
      ),
    ];

    final isLight = Theme.of(context).brightness == Brightness.light;

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Command Center',
                      style: Theme.of(context).textTheme.headlineLarge,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Real-time account, listing, scheduler, and system telemetry activity.',
                      style: TextStyle(
                        fontSize: 12.5,
                        color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                      ),
                    ),
                  ],
                ),
              ),
              Wrap(
                spacing: 8,
                children: [
                  const StatusPill(
                    label: 'Backend Connected',
                    color: AppColors.success,
                    icon: Icons.check_circle_rounded,
                  ),
                  StatusPill(
                    label: 'Data Saved ${snapshot.dashboard.bandwidthSavedFormatted}',
                    color: AppColors.mint,
                    icon: Icons.shield_outlined,
                  ),
                  StatusPill(
                    label: 'Storage ${snapshot.dashboard.system.availableStorageFormatted}',
                    color: AppColors.primary,
                    icon: Icons.storage_rounded,
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 18),

          // 6 KPI Metric Cards
          LayoutBuilder(
            builder: (context, constraints) {
              final columns = constraints.maxWidth >= 1120
                  ? 6
                  : (constraints.maxWidth >= 740 ? 3 : 2);
              final width = (constraints.maxWidth - (columns - 1) * 12) / columns;

              return Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  for (final card in cards)
                    SizedBox(
                      width: width,
                      child: _MetricCard(
                        label: card.label,
                        value: card.value,
                        icon: card.icon,
                        color: card.color,
                        onTap: onNavigate != null ? () => onNavigate!(card.navIndex) : null,
                      ),
                    ),
                ],
              );
            },
          ),
          const SizedBox(height: 18),

          // AI API Key Notice Banner (only if needed)
          if (snapshot.settings['ai_key_configured'] != true) ...[
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              decoration: BoxDecoration(
                color: AppColors.warning.withValues(alpha: 0.10),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: AppColors.warning.withValues(alpha: 0.35)),
              ),
              child: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(6),
                    decoration: BoxDecoration(
                      color: AppColors.warning.withValues(alpha: 0.18),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: PhosphorIcon(PhosphorIcons.sparkle, color: AppColors.warning, size: 16),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'AI Features Awaiting API Key Configuration',
                          style: TextStyle(
                            fontWeight: FontWeight.w700,
                            fontSize: 12.5,
                            color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                          ),
                        ),
                        Text(
                          'Add your Google Gemini or OpenAI API Key to unlock AI auto-tag generation and photo creator.',
                          style: TextStyle(
                            fontSize: 11,
                            color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 12),
                  FilledButton(
                    onPressed: () => onNavigate?.call(AppNavRoutes.settings),
                    style: FilledButton.styleFrom(
                      backgroundColor: AppColors.warning,
                      foregroundColor: Colors.black,
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                    ),
                    child: const Text('Add Key in Settings', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 11.5)),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 18),
          ],

          // 2-Column Desktop Architecture
          LayoutBuilder(
            builder: (context, constraints) {
              final stacked = constraints.maxWidth < 1000;

              final leftCol = Column(
                children: [
                  if (automationListenable != null)
                    ValueListenableBuilder<AutomationSummary>(
                      valueListenable: automationListenable!,
                      builder: (context, liveAuto, _) =>
                          _LiveAutomationCard(automation: liveAuto),
                    )
                  else
                    _LiveAutomationCard(automation: automation),
                  const SizedBox(height: 16),
                  _HardwareTelemetryCard(
                    system: snapshot.dashboard.system,
                  ),
                  const SizedBox(height: 16),
                  _RecentActivityCard(
                    jobs: snapshot.jobs,
                    onNavigate: onNavigate,
                  ),
                ],
              );

              final rightCol = Column(
                children: [
                  _ExecutionAndFleetOverviewCard(
                    snapshot: snapshot,
                    onNavigate: onNavigate,
                  ),
                  const SizedBox(height: 16),
                  _AiCopilotCard(
                    settings: snapshot.settings,
                    onNavigate: onNavigate,
                  ),
                ],
              );

              return stacked
                  ? Column(
                      children: [leftCol, const SizedBox(height: 16), rightCol],
                    )
                  : Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(flex: 6, child: leftCol),
                        const SizedBox(width: 16),
                        Expanded(flex: 5, child: rightCol),
                      ],
                    );
            },
          ),
        ],
      ),
    );
  }
}
