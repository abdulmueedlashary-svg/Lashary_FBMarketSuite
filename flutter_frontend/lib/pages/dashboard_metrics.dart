part of 'dashboard_page.dart';

class _MetricCard extends StatefulWidget {
  const _MetricCard({
    required this.label,

    required this.value,

    required this.icon,

    required this.color,

    this.onTap,
  });

  final String label, value;

  final IconData icon;

  final Color color;

  final VoidCallback? onTap;

  @override
  State<_MetricCard> createState() => _MetricCardState();
}

class _MetricCardState extends State<_MetricCard> {
  bool hovering = false;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;

    final bgColor = isLight
        ? (hovering ? const Color(0xFFF1F5F9) : OmniSellerLightTokens.surface)
        : (hovering
              ? OmniSellerDarkTokens.surfaceHover
              : OmniSellerDarkTokens.surface);

    final borderColor = hovering
        ? widget.color.withValues(alpha: 0.45)
        : (isLight
              ? OmniSellerLightTokens.border
              : OmniSellerDarkTokens.border);

    return MouseRegion(
      onEnter: (_) => setState(() => hovering = true),
      onExit: (_) => setState(() => hovering = false),
      child: InkWell(
        onTap: widget.onTap,
        borderRadius: BorderRadius.circular(10),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 140),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
          decoration: BoxDecoration(
            color: bgColor,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: borderColor, width: 1.0),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    width: 26,
                    height: 26,
                    decoration: BoxDecoration(
                      color: widget.color.withValues(
                        alpha: isLight ? 0.12 : 0.16,
                      ),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Center(
                      child: PhosphorIcon(
                        widget.icon,
                        color: widget.color,
                        size: 14,
                      ),
                    ),
                  ),
                  const Spacer(),
                  if (widget.onTap != null && hovering)
                    Icon(
                      Icons.arrow_forward_rounded,
                      size: 13,
                      color: widget.color,
                    ),
                ],
              ),
              const SizedBox(height: 10),
              Text(
                widget.value,
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w700,
                  letterSpacing: -0.3,
                  color: isLight
                      ? OmniSellerLightTokens.text
                      : OmniSellerDarkTokens.text,
                ),
              ),
              const SizedBox(height: 2),
              Text(
                widget.label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  fontSize: 11,
                  fontWeight: FontWeight.w500,
                  color: isLight
                      ? OmniSellerLightTokens.textSecondary
                      : OmniSellerDarkTokens.textSecondary,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _HardwareTelemetryCard extends StatelessWidget {
  const _HardwareTelemetryCard({required this.system});

  final SystemMetrics system;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final gpuName = system.gpuName.isNotEmpty ? system.gpuName : 'DirectX GPU';

    final resources = [
      (
        label: 'CPU Usage',
        percent: system.cpuPercent,
        color: AppColors.cyan,
        detail:
            '${system.cpuCores} Cores • ${system.cpuPercent.toStringAsFixed(0)}%',
      ),
      (
        label: 'Memory (RAM)',
        percent: system.ramPercent,
        color: AppColors.violet,
        detail: '${system.ramUsedFormatted} / ${system.ramTotalFormatted}',
      ),
      (
        label: 'Local Storage',
        percent: system.diskPercent,
        color: AppColors.primary,
        detail: '${system.availableStorageFormatted} Free',
      ),
      (
        label: 'GPU Engine',
        percent: system.gpuPercent,
        color: AppColors.success,
        detail: gpuName,
      ),
    ];

    return SurfaceCard(
      padding: const EdgeInsets.all(16),
      borderRadius: 12,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.memory_rounded, size: 16, color: AppColors.cyan),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Hardware & Subsystem Telemetry',
                  style: TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: isLight
                        ? OmniSellerLightTokens.text
                        : OmniSellerDarkTokens.text,
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: OmniSellerDarkTokens.success.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: const Text(
                  'Nominal',
                  style: TextStyle(
                    fontSize: 10,
                    fontWeight: FontWeight.w600,
                    color: OmniSellerDarkTokens.success,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          for (final res in resources) ...[
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        res.label,
                        style: TextStyle(
                          fontSize: 11.5,
                          fontWeight: FontWeight.w500,
                          color: isLight
                              ? OmniSellerLightTokens.textSecondary
                              : OmniSellerDarkTokens.textSecondary,
                        ),
                      ),
                      Text(
                        res.detail,
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: isLight
                              ? OmniSellerLightTokens.text
                              : OmniSellerDarkTokens.text,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(2),
                    child: LinearProgressIndicator(
                      value: (((res.percent ?? 0.0)) / 100.0).clamp(0.0, 1.0),
                      minHeight: 4,
                      backgroundColor: isLight
                          ? const Color(0xFFE2E8F0)
                          : OmniSellerDarkTokens.surfaceInset,
                      valueColor: AlwaysStoppedAnimation<Color>(res.color),
                    ),
                  ),
                ],
              ),
            ),
          ],
          const SizedBox(height: 4),
          Wrap(
            spacing: 6,
            runSpacing: 4,
            children: [
              _SensorChip(label: 'Process: ${system.appMemoryFormatted}'),
              _SensorChip(label: 'Scheduler: ${system.schedulerStatus}'),
              _SensorChip(label: 'Runtime: ${system.backendStatus}'),
            ],
          ),
        ],
      ),
    );
  }
}

class _SensorChip extends StatelessWidget {
  const _SensorChip({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
      decoration: BoxDecoration(
        color: isLight
            ? const Color(0xFFF1F5F9)
            : OmniSellerDarkTokens.surfaceInset,
        borderRadius: BorderRadius.circular(4),
        border: Border.all(
          color: isLight
              ? OmniSellerLightTokens.border
              : OmniSellerDarkTokens.border,
          width: 0.8,
        ),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.w500,
          color: isLight
              ? OmniSellerLightTokens.textMuted
              : OmniSellerDarkTokens.textMuted,
        ),
      ),
    );
  }
}
