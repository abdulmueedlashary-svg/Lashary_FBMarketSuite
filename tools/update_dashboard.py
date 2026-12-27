import re

file_path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\pages\dashboard_page.dart'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Clean unused imports
content = content.replace("import '../widgets/quick_actions_bar.dart';\n", "")

# Fix _HardwareTelemetryCard
old_hw = '''class _HardwareTelemetryCard extends StatelessWidget {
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
        percent: system.cpuPercent ?? 0.0,
        color: AppColors.cyan,
        detail: '${system.cpuCores} Cores • ${system.cpuPercent?.toStringAsFixed(0) ?? 0}%',
      ),
      (
        label: 'Memory (RAM)',
        percent: system.ramPercent ?? 0.0,
        color: AppColors.violet,
        detail: '${system.ramUsedFormatted} / ${system.ramTotalFormatted}',
      ),
      (
        label: 'Local Storage',
        percent: system.diskPercent ?? 0.0,
        color: AppColors.primary,
        detail: '${system.availableStorageFormatted} Free',
      ),
      (
        label: 'GPU Engine',
        percent: system.gpuPercent ?? 0.0,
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
              PhosphorIcon(PhosphorIcons.cpu, size: 16, color: OmniIconColors.cyan),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Hardware & Subsystem Telemetry',
                  style: TextStyle(
                    fontSize: 13.5,
                    fontWeight: FontWeight.w700,
                    color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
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
                          color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                        ),
                      ),
                      Text(
                        res.detail,
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(2),
                    child: LinearProgressIndicator(
                      value: (res.percent / 100.0).clamp(0.0, 1.0),
                      minHeight: 4,
                      backgroundColor: isLight ? const Color(0xFFE2E8F0) : OmniSellerDarkTokens.surfaceInset,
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
  const _SensorChip({required this.label, this.icon});

  final String label;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
      decoration: BoxDecoration(
        color: isLight ? const Color(0xFFF1F5F9) : OmniSellerDarkTokens.surfaceInset,
        borderRadius: BorderRadius.circular(4),
        border: Border.all(
          color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
          width: 0.8,
        ),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.w500,
          color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
        ),
      ),
    );
  }
}'''

new_hw = '''class _HardwareTelemetryCard extends StatelessWidget {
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
        detail: '${system.cpuCores} Cores • ${system.cpuPercent.toStringAsFixed(0)}%',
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
                    color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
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
                          color: isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary,
                        ),
                      ),
                      Text(
                        res.detail,
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(2),
                    child: LinearProgressIndicator(
                      value: (res.percent / 100.0).clamp(0.0, 1.0),
                      minHeight: 4,
                      backgroundColor: isLight ? const Color(0xFFE2E8F0) : OmniSellerDarkTokens.surfaceInset,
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
        color: isLight ? const Color(0xFFF1F5F9) : OmniSellerDarkTokens.surfaceInset,
        borderRadius: BorderRadius.circular(4),
        border: Border.all(
          color: isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border,
          width: 0.8,
        ),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.w500,
          color: isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted,
        ),
      ),
    );
  }
}'''

content = content.replace(old_hw, new_hw)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print('Updated dashboard!')
