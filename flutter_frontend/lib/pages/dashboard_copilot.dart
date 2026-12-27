part of 'dashboard_page.dart';

class _AiCopilotCard extends StatelessWidget {
  const _AiCopilotCard({required this.settings, this.onNavigate});

  final Map<String, dynamic> settings;

  final ValueChanged<int>? onNavigate;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    final isLight = theme.brightness == Brightness.light;

    final bool isConfigured = settings['ai_key_configured'] == true;

    final String provider = (settings['ai_provider']?.toString() ?? 'gemini')
        .toUpperCase();

    final String model =
        settings['ai_model']?.toString() ?? 'gemini-flash-latest';

    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,

        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),

                decoration: BoxDecoration(
                  color: AppColors.violet,
                  borderRadius: BorderRadius.circular(10),
                ),

                child: const Icon(
                  Icons.auto_awesome_rounded,
                  color: Colors.white,
                  size: 18,
                ),
              ),

              const SizedBox(width: 12),

              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,

                  children: [
                    Text(
                      'AI Intelligence Copilot',

                      style: TextStyle(
                        fontWeight: FontWeight.w900,

                        fontSize: 14,

                        color: isLight
                            ? AppColors.lightTextPrimary
                            : AppColors.textPrimary,
                      ),
                    ),

                    Text(
                      'Automated high-CTR titles, bulleted copy, SEO tags & 20-listing variation generator',

                      style: TextStyle(
                        fontSize: 11,

                        color: isLight
                            ? AppColors.lightTextMuted
                            : AppColors.textMuted,
                      ),
                    ),
                  ],
                ),
              ),

              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 4,
                ),

                decoration: BoxDecoration(
                  color: isConfigured
                      ? AppColors.success.withValues(alpha: 0.15)
                      : AppColors.warning.withValues(alpha: 0.15),

                  borderRadius: BorderRadius.circular(16),

                  border: Border.all(
                    color: isConfigured
                        ? AppColors.success.withValues(alpha: 0.4)
                        : AppColors.warning.withValues(alpha: 0.4),
                  ),
                ),

                child: Row(
                  mainAxisSize: MainAxisSize.min,

                  children: [
                    Icon(
                      isConfigured
                          ? Icons.check_circle_rounded
                          : Icons.info_outline_rounded,

                      size: 13,

                      color: isConfigured
                          ? AppColors.success
                          : AppColors.warning,
                    ),

                    const SizedBox(width: 5),

                    Text(
                      isConfigured ? '$provider ACTIVE' : 'API KEY NEEDED',

                      style: TextStyle(
                        fontSize: 10,

                        fontWeight: FontWeight.w800,

                        color: isConfigured
                            ? AppColors.success
                            : AppColors.warning,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),

          const SizedBox(height: 14),

          Container(
            padding: const EdgeInsets.all(12),

            decoration: BoxDecoration(
              color: isLight
                  ? const Color(0xFFF8FAFC)
                  : const Color(0x600B1324),

              borderRadius: BorderRadius.circular(12),

              border: Border.all(
                color: isLight ? const Color(0xFFE2E8F0) : AppColors.border,
              ),
            ),

            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,

              children: [
                Text(
                  'Active Engine: $model',

                  style: TextStyle(
                    fontWeight: FontWeight.w700,

                    fontSize: 12,

                    color: isLight ? AppColors.primary : AppColors.cyan,
                  ),
                ),

                const SizedBox(height: 3),

                Text(
                  '20-listing rotation engine with dynamic USA metro assignment & clean bullet formatting.',

                  style: TextStyle(
                    fontSize: 11,

                    color: isLight
                        ? AppColors.lightTextSecondary
                        : AppColors.textSecondary,
                  ),
                ),

                const SizedBox(height: 10),

                Wrap(
                  spacing: 8,

                  runSpacing: 8,

                  children: [
                    FilledButton.icon(
                      onPressed: () =>
                          onNavigate?.call(AppNavRoutes.itemListings),

                      style: FilledButton.styleFrom(
                        backgroundColor: AppColors.violet,

                        padding: const EdgeInsets.symmetric(
                          horizontal: 12,
                          vertical: 8,
                        ),
                      ),

                      icon: const Icon(Icons.auto_fix_high_rounded, size: 14),

                      label: const Text(
                        'Launch 20 Generator',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),

                    OutlinedButton.icon(
                      onPressed: () => onNavigate?.call(AppNavRoutes.settings),

                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 10,
                          vertical: 8,
                        ),

                        side: isLight
                            ? const BorderSide(color: Color(0xFFCBD5E1))
                            : null,
                      ),

                      icon: Icon(
                        Icons.tune_rounded,

                        size: 14,

                        color: isLight ? const Color(0xFF1E293B) : null,
                      ),

                      label: Text(
                        'Configure Keys',

                        style: TextStyle(
                          fontSize: 11,

                          fontWeight: FontWeight.w700,

                          color: isLight ? const Color(0xFF1E293B) : null,
                        ),
                      ),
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
}
