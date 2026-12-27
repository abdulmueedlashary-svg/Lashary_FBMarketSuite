import 'package:flutter/material.dart';

import '../theme/app_theme.dart';
import '../widgets/glass_card.dart';

class MaintenancePage extends StatelessWidget {
  const MaintenancePage({
    super.key,
    required this.busy,
    required this.commandMessage,
    this.onCleanFiles,
    this.onSelfHeal,
    this.onValidateStorage,
  });

  final bool busy;
  final String commandMessage;
  final Future<bool> Function()? onCleanFiles;
  final Future<Map<String, dynamic>?> Function()? onSelfHeal;
  final Future<bool> Function()? onValidateStorage;

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Storage Maintenance & System Health',
                      style: TextStyle(
                        fontSize: 22,
                        fontWeight: FontWeight.w900,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Self-heal orphaned browser processes, clear stale profile locks, vacuum local database, and inspect storage health.',
                      style: TextStyle(
                        color: AppColors.textMuted,
                        fontSize: 13,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 20),

          // One-Click System Self-Healing Hero Card
          GlassCard(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: AppColors.primary.withValues(alpha: 0.16),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Icon(
                        Icons.auto_fix_high_rounded,
                        color: AppColors.primary,
                        size: 26,
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'One-Click System Self-Healing & Diagnostic Repair',
                            style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            'Instantly terminates hung browser background workers, clears stale Chrome lockfiles (SingletonLock), optimizes and vacuums local SQLite databases, sweeps scratch caches, and verifies marketplace endpoint latency.',
                            style: TextStyle(
                              color: AppColors.textMuted,
                              fontSize: 12,
                              height: 1.4,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                Align(
                  alignment: Alignment.centerRight,
                  child: FilledButton.icon(
                    onPressed: busy ? null : () => _executeSelfHeal(context),
                    icon: busy
                        ? const SizedBox(
                            width: 14,
                            height: 14,
                            child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                          )
                        : const Icon(Icons.bolt_rounded, size: 18),
                    label: const Text(
                      'Run Self-Healing Now',
                      style: TextStyle(fontWeight: FontWeight.w800),
                    ),
                    style: FilledButton.styleFrom(
                      backgroundColor: AppColors.primary,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          // Safe storage items
          GlassCard(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Local Storage Footprint',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 14),
                _storageRow(
                  'Application Storage',
                  'storage/ directory',
                  'Active',
                  AppColors.cyan,
                ),
                const Divider(height: 24, color: AppColors.border),
                _storageRow(
                  'Diagnostic Logs',
                  'logs/ directory',
                  'Active',
                  AppColors.success,
                ),
                const Divider(height: 24, color: AppColors.border),
                _storageRow(
                  'Browser Profile Cache',
                  'profiles/ directory',
                  'Preserved',
                  AppColors.violet,
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          GlassCard(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Safe Maintenance Actions',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 6),
                const Text(
                  'All actions are scoped to temporary scratch caches only. Saved accounts, credentials, campaigns, and jobs are strictly protected.',
                  style: TextStyle(color: AppColors.textMuted, fontSize: 12),
                ),
                const SizedBox(height: 16),
                Wrap(
                  spacing: 12,
                  runSpacing: 10,
                  children: [
                    OutlinedButton.icon(
                      onPressed: busy ? null : () => _confirmClean(context),
                      icon: const Icon(
                        Icons.cleaning_services_rounded,
                        size: 18,
                      ),
                      label: const Text('Clean Temporary Scratch Files'),
                    ),
                    OutlinedButton.icon(
                      onPressed: busy ? null : () => _validate(context),
                      icon: const Icon(Icons.folder_outlined, size: 18),
                      label: const Text('Validate Storage Integrity'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  void _executeSelfHeal(BuildContext context) async {
    if (onSelfHeal == null) return;
    final scaffoldMessenger = ScaffoldMessenger.of(context);
    final report = await onSelfHeal!();
    if (!context.mounted) return;

    if (report == null || report['ok'] != true) {
      scaffoldMessenger.showSnackBar(
        const SnackBar(
          content: Text('Self-healing failed or encountered an unexpected issue.'),
          backgroundColor: AppColors.danger,
        ),
      );
      return;
    }

    final checks = (report['checks'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();
    final summary = report['summary'] as String? ?? 'System successfully healed.';

    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Row(
          children: [
            const Icon(Icons.verified_rounded, color: AppColors.success, size: 24),
            const SizedBox(width: 10),
            const Text(
              'System Self-Healing Report',
              style: TextStyle(fontSize: 17, fontWeight: FontWeight.w900),
            ),
          ],
        ),
        content: SizedBox(
          width: 520,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                summary,
                style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
              ),
              const SizedBox(height: 16),
              const Divider(height: 1, color: AppColors.border),
              const SizedBox(height: 12),
              for (final check in checks) ...[
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 4),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(
                        check['status'] == 'passed'
                            ? Icons.check_circle_rounded
                            : Icons.warning_rounded,
                        size: 16,
                        color: check['status'] == 'passed'
                            ? AppColors.success
                            : AppColors.warning,
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              check['name'] as String? ?? 'Diagnostic Check',
                              style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12),
                            ),
                            Text(
                              check['message'] as String? ?? '',
                              style: TextStyle(color: AppColors.textMuted, fontSize: 11),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ],
          ),
        ),
        actions: [
          FilledButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Done'),
          ),
        ],
      ),
    );
  }

  void _confirmClean(BuildContext context) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Clean Temporary Files?'),
        content: const Text(
          'This will remove temporary scratch files and cache remnants. '
          'Your saved accounts, campaigns, listings, and jobs will NOT be affected.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () async {
              Navigator.of(ctx).pop();
              if (onCleanFiles != null) {
                final ok = await onCleanFiles!();
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(
                      content: Text(
                        ok
                            ? 'Temporary scratch caches cleaned successfully.'
                            : 'Failed to clean temporary files.',
                      ),
                      backgroundColor: ok
                          ? AppColors.success
                          : AppColors.danger,
                    ),
                  );
                }
              }
            },
            child: const Text('Clean Files'),
          ),
        ],
      ),
    );
  }

  void _validate(BuildContext context) async {
    if (onValidateStorage != null) {
      final ok = await onValidateStorage!();
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              ok
                  ? 'All storage directories are valid, writable, and accessible.'
                  : 'Storage directory validation failed.',
            ),
            backgroundColor: ok ? AppColors.success : AppColors.danger,
          ),
        );
      }
    }
  }

  Widget _storageRow(String name, String path, String status, Color color) {
    return Row(
      children: [
        Icon(Icons.folder_rounded, color: color, size: 20),
        const SizedBox(width: 12),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              name,
              style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13),
            ),
            Text(
              path,
              style: const TextStyle(color: AppColors.textMuted, fontSize: 11),
            ),
          ],
        ),
        const Spacer(),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
          decoration: BoxDecoration(
            color: color.withValues(alpha: 0.15),
            borderRadius: BorderRadius.circular(6),
          ),
          child: Text(
            status,
            style: TextStyle(
              color: color,
              fontWeight: FontWeight.w700,
              fontSize: 11,
            ),
          ),
        ),
      ],
    );
  }
}
