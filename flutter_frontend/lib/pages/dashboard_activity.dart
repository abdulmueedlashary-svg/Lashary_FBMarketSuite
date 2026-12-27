part of 'dashboard_page.dart';

class _LiveAutomationCard extends StatelessWidget {
  const _LiveAutomationCard({required this.automation});

  final AutomationSummary automation;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;

    final progress = automation.total <= 0
        ? 0.0
        : (automation.current / automation.total).clamp(0.0, 1.0);

    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,

        children: [
          Row(
            children: [
              Container(
                width: 36,

                height: 36,

                decoration: BoxDecoration(
                  color:
                      (automation.running ? AppColors.cyan : AppColors.primary)
                          .withValues(alpha: 0.12),

                  borderRadius: BorderRadius.circular(10),
                ),

                child: Icon(
                  automation.running
                      ? Icons.play_arrow_rounded
                      : Icons.pause_circle_outline_rounded,

                  color: automation.running
                      ? AppColors.cyan
                      : AppColors.primary,

                  size: 20,
                ),
              ),

              const SizedBox(width: 12),

              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,

                  children: [
                    Text(
                      automation.running
                          ? 'Active Runner: ${automation.currentAccount}'
                          : 'Automation Engine',

                      style: const TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w700,
                      ),
                    ),

                    Text(
                      automation.running
                          ? automation.action
                          : 'Idle — ready for new campaigns',

                      maxLines: 1,

                      overflow: TextOverflow.ellipsis,

                      style: TextStyle(
                        color: isLight
                            ? AppColors.lightTextMuted
                            : AppColors.textMuted,

                        fontSize: 11,
                      ),
                    ),
                  ],
                ),
              ),

              StatusPill(
                label: automation.paused
                    ? 'PAUSED'
                    : (automation.running ? 'RUNNING' : 'STANDBY'),

                color: automation.paused
                    ? AppColors.warning
                    : (automation.running ? AppColors.cyan : AppColors.success),
              ),
            ],
          ),

          const SizedBox(height: 14),

          ClipRRect(
            borderRadius: BorderRadius.circular(8),

            child: LinearProgressIndicator(
              value: automation.running ? progress : 0,

              minHeight: 7,

              backgroundColor: isLight
                  ? const Color(0xFFE2E8F0)
                  : AppColors.surfaceStrong,

              valueColor: const AlwaysStoppedAnimation<Color>(AppColors.cyan),
            ),
          ),

          const SizedBox(height: 10),

          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,

            children: [
              Text(
                '${automation.published} published • ${automation.draftsSaved} drafts • ${automation.waiting} waiting',

                style: TextStyle(
                  color: isLight
                      ? AppColors.lightTextMuted
                      : AppColors.textMuted,

                  fontSize: 11,
                ),
              ),

              Text(
                '${(progress * 100).toStringAsFixed(0)}%',

                style: const TextStyle(
                  color: AppColors.cyan,

                  fontWeight: FontWeight.w900,

                  fontSize: 12,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _RecentActivityCard extends StatelessWidget {
  const _RecentActivityCard({required this.jobs, this.onNavigate});

  final List<JobSummary> jobs;

  final ValueChanged<int>? onNavigate;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final mutedColor = isLight ? AppColors.lightTextMuted : AppColors.textMuted;
    final recent = jobs.take(5).toList();

    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,

        children: [
          Row(
            children: [
              const Expanded(
                child: Text(
                  'Recent Automation Activity',

                  overflow: TextOverflow.ellipsis,

                  style: TextStyle(fontSize: 15, fontWeight: FontWeight.w900),
                ),
              ),

              if (onNavigate != null)
                TextButton.icon(
                  onPressed: () => onNavigate!(AppNavRoutes.jobHistory),

                  icon: const Icon(Icons.history_rounded, size: 14),

                  label: const Text('View All', style: TextStyle(fontSize: 11)),
                ),
            ],
          ),

          const SizedBox(height: 10),

          if (recent.isEmpty)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 18),

              child: Center(
                child: Text(
                  'No recent automation execution jobs recorded yet.',

                  style: TextStyle(color: mutedColor, fontSize: 12),
                ),
              ),
            )
          else
            ListView.separated(
              shrinkWrap: true,

              physics: const NeverScrollableScrollPhysics(),

              itemCount: recent.length,

              separatorBuilder: (ctx, _) => Divider(
                color: Theme.of(ctx).brightness == Brightness.light
                    ? const Color(0xFFE2E8F0)
                    : AppColors.border,
                height: 1,
              ),

              itemBuilder: (context, index) {
                final job = recent[index];

                final isWarning = job.attention > 0;

                return Padding(
                  padding: const EdgeInsets.symmetric(vertical: 8),

                  child: Row(
                    children: [
                      Container(
                        width: 28,

                        height: 28,

                        decoration: BoxDecoration(
                          color:
                              (isWarning
                                      ? AppColors.warning
                                      : AppColors.success)
                                  .withValues(alpha: 0.12),

                          borderRadius: BorderRadius.circular(8),
                        ),

                        child: Icon(
                          isWarning
                              ? Icons.warning_amber_rounded
                              : Icons.check_circle_outline_rounded,

                          color: isWarning
                              ? AppColors.warning
                              : AppColors.success,

                          size: 16,
                        ),
                      ),

                      const SizedBox(width: 10),

                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,

                          children: [
                            Text(
                              job.type,

                              style: const TextStyle(
                                fontWeight: FontWeight.w800,

                                fontSize: 12,
                              ),
                            ),

                            Text(
                              job.message,

                              maxLines: 1,

                              overflow: TextOverflow.ellipsis,

                              style: TextStyle(
                                color: mutedColor,

                                fontSize: 10,
                              ),
                            ),
                          ],
                        ),
                      ),

                      const SizedBox(width: 8),

                      Text(
                        '${job.published}/${job.requested}',

                        style: const TextStyle(
                          color: AppColors.cyan,

                          fontWeight: FontWeight.w900,

                          fontSize: 11,
                        ),
                      ),
                    ],
                  ),
                );
              },
            ),
        ],
      ),
    );
  }
}

class _ExecutionAndFleetOverviewCard extends StatelessWidget {
  const _ExecutionAndFleetOverviewCard({
    required this.snapshot,
    this.onNavigate,
  });

  final AppSnapshot snapshot;
  final ValueChanged<int>? onNavigate;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final automation = snapshot.dashboard.automation;
    final metrics = snapshot.dashboard.metrics;
    final totalAccounts = snapshot.accounts.length;
    final readyAccounts = metrics.readyAccounts;
    final blockedAccounts = snapshot.accounts.where((a) => a.blocked).length;
    final proxyActiveCount = snapshot.accounts
        .where((a) => a.proxyEnabled && a.proxy.isNotEmpty)
        .length;
    final isRunning = automation.running;

    final containerBg = isLight
        ? OmniSellerLightTokens.surface
        : OmniSellerDarkTokens.surface;
    final borderColor = isLight
        ? OmniSellerLightTokens.border
        : OmniSellerDarkTokens.border;
    final surfaceInset = isLight
        ? OmniSellerLightTokens.surfaceInset
        : OmniSellerDarkTokens.surfaceInset;

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: containerBg,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: borderColor, width: 1.0),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  color: OmniSellerBrand.orange.withValues(
                    alpha: isLight ? 0.12 : 0.18,
                  ),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                    color: OmniSellerBrand.orange.withValues(
                      alpha: isLight ? 0.25 : 0.35,
                    ),
                  ),
                ),
                child: const Icon(
                  Icons.hub_rounded,
                  color: OmniSellerBrand.orange,
                  size: 20,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Fleet Integrity & Automation Queue',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 15,
                        color: isLight
                            ? OmniSellerLightTokens.text
                            : OmniSellerDarkTokens.text,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      'Live automation queue state, account readiness health, and active inventory groups.',
                      style: TextStyle(
                        color: isLight
                            ? OmniSellerLightTokens.textSecondary
                            : OmniSellerDarkTokens.textSecondary,
                        fontSize: 12,
                      ),
                    ),
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 5,
                ),
                decoration: BoxDecoration(
                  color: isRunning
                      ? OmniSellerBrand.orange.withValues(alpha: 0.15)
                      : OmniSellerDarkTokens.success.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(
                    color: isRunning
                        ? OmniSellerBrand.orange.withValues(alpha: 0.4)
                        : OmniSellerDarkTokens.success.withValues(alpha: 0.4),
                  ),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(
                      isRunning
                          ? Icons.play_arrow_rounded
                          : Icons.check_circle_rounded,
                      color: isRunning
                          ? OmniSellerBrand.orange
                          : OmniSellerDarkTokens.success,
                      size: 14,
                    ),
                    const SizedBox(width: 4),
                    Text(
                      isRunning ? 'AUTOMATION ACTIVE' : 'DISPATCH READY',
                      style: TextStyle(
                        color: isRunning
                            ? OmniSellerBrand.orange
                            : OmniSellerDarkTokens.success,
                        fontWeight: FontWeight.w800,
                        fontSize: 11,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          LayoutBuilder(
            builder: (context, constraints) {
              final isCompact = constraints.maxWidth < 640;
              final colWidth = isCompact
                  ? (constraints.maxWidth - 12) / 2
                  : (constraints.maxWidth - 36) / 4;

              return Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  _statusBox(
                    label: 'Active Queue Stage',
                    value: isRunning ? automation.stage : 'Standing By',
                    subtitle: isRunning
                        ? (automation.currentAccount.isNotEmpty
                              ? 'Account: ${automation.currentAccount}'
                              : 'Processing...')
                        : 'No active job in queue',
                    icon: Icons.linear_scale_rounded,
                    color: OmniSellerBrand.orange,
                    width: colWidth,
                    isLight: isLight,
                  ),
                  _statusBox(
                    label: 'Fleet Health',
                    value: '$readyAccounts / $totalAccounts Ready',
                    subtitle:
                        '$blockedAccounts Restricted • $proxyActiveCount Proxied',
                    icon: Icons.shield_rounded,
                    color: OmniSellerDarkTokens.success,
                    width: colWidth,
                    isLight: isLight,
                  ),
                  _statusBox(
                    label: 'Batch Progress',
                    value: isRunning
                        ? '${automation.current} / ${automation.total}'
                        : '${metrics.publishedTotal} Total',
                    subtitle: isRunning
                        ? '${automation.draftsSaved} Drafts • ${automation.published} Posted'
                        : 'Lifetime items published',
                    icon: Icons.task_alt_rounded,
                    color: OmniSellerDarkTokens.info,
                    width: colWidth,
                    isLight: isLight,
                  ),
                  _statusBox(
                    label: 'Active Inventory',
                    value: '${snapshot.listingWorkspace.groups.length} Groups',
                    subtitle: '${snapshot.campaigns.length} Active Campaigns',
                    icon: Icons.inventory_2_rounded,
                    color: const Color(0xFFA78BFA),
                    width: colWidth,
                    isLight: isLight,
                  ),
                ],
              );
            },
          ),
          if (isRunning) ...[
            const SizedBox(height: 14),
            ClipRRect(
              borderRadius: BorderRadius.circular(4),
              child: LinearProgressIndicator(
                value: automation.total > 0
                    ? (automation.current / automation.total).clamp(0.0, 1.0)
                    : null,
                minHeight: 6,
                backgroundColor: surfaceInset,
                valueColor: const AlwaysStoppedAnimation<Color>(
                  OmniSellerBrand.orange,
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _statusBox({
    required String label,
    required String value,
    required String subtitle,
    required IconData icon,
    required Color color,
    required double width,
    required bool isLight,
  }) {
    final bgColor = isLight
        ? OmniSellerLightTokens.surfaceInset
        : OmniSellerDarkTokens.surfaceInset;
    final borderColor = isLight
        ? OmniSellerLightTokens.border
        : OmniSellerDarkTokens.border;

    return Container(
      width: width,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: bgColor,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: borderColor, width: 1.0),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, color: color, size: 16),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    color: isLight
                        ? OmniSellerLightTokens.textMuted
                        : OmniSellerDarkTokens.textMuted,
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            value,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w700,
              color: isLight
                  ? OmniSellerLightTokens.text
                  : OmniSellerDarkTokens.text,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            subtitle,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              color: isLight
                  ? OmniSellerLightTokens.textSecondary
                  : OmniSellerDarkTokens.textSecondary,
              fontSize: 11,
            ),
          ),
        ],
      ),
    );
  }
}
