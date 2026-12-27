part of 'accounts_page.dart';

class _AccountCardRow extends StatelessWidget {
  const _AccountCardRow({
    required this.index,
    required this.account,
    required this.trust,
    required this.onShowHealth,
    required this.isSelected,
    required this.isOpening,
    required this.isSyncing,
    this.proxyStatus,
    this.isTestingProxy = false,
    this.onTestProxy,
    required this.onToggleSelect,
    required this.onOpen,
    required this.onSyncSession,
    this.onWarmup,
    required this.onEdit,
    required this.onDelete,
  });

  final int index;
  final AccountSummary account;
  final AccountTrustInfo trust;
  final VoidCallback onShowHealth;
  final bool isSelected, isOpening, isSyncing;
  final Map<String, dynamic>? proxyStatus;
  final bool isTestingProxy;
  final VoidCallback? onTestProxy;
  final ValueChanged<bool?> onToggleSelect;
  final VoidCallback onOpen, onSyncSession;
  final VoidCallback? onWarmup;
  final VoidCallback? onEdit, onDelete;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final borderColor = isLight
        ? OmniSellerLightTokens.border
        : OmniSellerDarkTokens.border;
    final surfaceColor = isLight
        ? OmniSellerLightTokens.surface
        : OmniSellerDarkTokens.surface;

    final idLabel = account.cUser.isNotEmpty
        ? account.cUser
        : (account.id.length > 12 ? account.id.substring(0, 12) : account.id);

    final lastAct = account.lastActivity.isNotEmpty
        ? account.lastActivity.replaceAll('T', ' ').split('+').first
        : 'Never';

    final loginMethodLabel = account.loginMethod.isNotEmpty
        ? (account.loginMethod.toLowerCase() == 'cookies'
              ? 'Cookies'
              : account.loginMethod)
        : 'Cookies';

    return Container(
      margin: const EdgeInsets.symmetric(vertical: 3),
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
      decoration: BoxDecoration(
        color: surfaceColor,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: isSelected
              ? OmniSellerBrand.orange.withValues(alpha: 0.5)
              : borderColor,
          width: 1.0,
        ),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          // Checkbox
          Checkbox(
            value: isSelected,
            onChanged: onToggleSelect,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(4),
            ),
          ),
          const SizedBox(width: 4),

          // Index tag
          Text(
            '#$index',
            style: TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w700,
              color: isLight
                  ? OmniSellerLightTokens.textMuted
                  : OmniSellerDarkTokens.textMuted,
            ),
          ),
          const SizedBox(width: 10),

          // Account Identity
          Expanded(
            flex: 3,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Flexible(
                      child: Text(
                        account.name.isNotEmpty && account.name != 'Default'
                            ? account.name
                            : (account.group.isNotEmpty
                                  ? account.group
                                  : 'Account #$index'),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                          color: isLight
                              ? OmniSellerLightTokens.text
                              : OmniSellerDarkTokens.text,
                        ),
                      ),
                    ),
                    const SizedBox(width: 6),
                    Flexible(
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 5,
                          vertical: 1,
                        ),
                        decoration: BoxDecoration(
                          color: isLight
                              ? const Color(0xFFE2E8F0)
                              : OmniSellerDarkTokens.surfaceInset,
                          borderRadius: BorderRadius.circular(4),
                          border: Border.all(color: borderColor, width: 0.8),
                        ),
                        child: Text(
                          account.group.isNotEmpty
                              ? account.group
                              : 'Default Group',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w600,
                            color: isLight
                                ? OmniSellerLightTokens.textSecondary
                                : OmniSellerDarkTokens.textSecondary,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  '$loginMethodLabel • $idLabel • Last: $lastAct',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: 11,
                    color: isLight
                        ? OmniSellerLightTokens.textMuted
                        : OmniSellerDarkTokens.textMuted,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 10),

          // Trust & Health Meter Pill
          InkWell(
            onTap: onShowHealth,
            borderRadius: BorderRadius.circular(6),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
              decoration: BoxDecoration(
                color: trust.color.withValues(alpha: 0.10),
                borderRadius: BorderRadius.circular(6),
                border: Border.all(
                  color: trust.color.withValues(alpha: 0.35),
                  width: 0.8,
                ),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    '${trust.stageLabel} • ${trust.score}%',
                    style: TextStyle(
                      fontSize: 10,
                      fontWeight: FontWeight.w700,
                      color: trust.color,
                    ),
                  ),
                  const SizedBox(width: 5),
                  SizedBox(
                    width: 28,
                    height: 3.5,
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(2),
                      child: LinearProgressIndicator(
                        value: trust.score / 100.0,
                        backgroundColor: isLight
                            ? Colors.black12
                            : Colors.white12,
                        valueColor: AlwaysStoppedAnimation<Color>(trust.color),
                      ),
                    ),
                  ),
                  const SizedBox(width: 4),
                  Text(
                    'Cap: ${trust.dailyCap}/d',
                    style: TextStyle(
                      fontSize: 9.5,
                      fontWeight: FontWeight.w600,
                      color: isLight
                          ? OmniSellerLightTokens.textSecondary
                          : OmniSellerDarkTokens.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(width: 10),

          // Proxy Status Badge
          if (account.proxyEnabled && account.proxy.isNotEmpty) ...[
            _buildProxyBadge(
              context: context,
              account: account,
              proxyStatus: proxyStatus,
              isTesting: isTestingProxy,
              onTest: onTestProxy,
              isLight: isLight,
            ),
            const SizedBox(width: 10),
          ],

          // Port Warm Badge (0ms CDP Instant Attach)
          if (account.portOpen) ...[
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
              decoration: BoxDecoration(
                color: AppColors.success.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(6),
                border: Border.all(
                  color: AppColors.success.withValues(alpha: 0.35),
                ),
              ),
              child: const Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(Icons.bolt_rounded, size: 11, color: Color(0xFF10B981)),
                  SizedBox(width: 2),
                  Text(
                    'Port Warm',
                    style: TextStyle(
                      fontSize: 10.0,
                      fontWeight: FontWeight.w700,
                      color: Color(0xFF10B981),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
          ],

          // Status Badge
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
            decoration: BoxDecoration(
              color:
                  (account.ready
                          ? AppColors.success
                          : (account.blocked
                                ? AppColors.danger
                                : AppColors.warning))
                      .withValues(alpha: 0.12),
              borderRadius: BorderRadius.circular(6),
              border: Border.all(
                color:
                    (account.ready
                            ? AppColors.success
                            : (account.blocked
                                  ? AppColors.danger
                                  : AppColors.warning))
                        .withValues(alpha: 0.3),
              ),
            ),
            child: Text(
              account.ready
                  ? 'Ready'
                  : (account.blocked ? 'Blocked' : 'Pending'),
              style: TextStyle(
                fontSize: 10.5,
                fontWeight: FontWeight.w700,
                color: account.ready
                    ? const Color(0xFF10B981)
                    : (account.blocked
                          ? const Color(0xFFEF4444)
                          : const Color(0xFFF59E0B)),
              ),
            ),
          ),
          const SizedBox(width: 10),

          // Action Buttons: Open, Sync, Edit, Remove
          FilledButton(
            onPressed: isOpening ? null : onOpen,
            style: FilledButton.styleFrom(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              backgroundColor: OmniSellerBrand.orange,
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(7),
              ),
            ),
            child: isOpening
                ? const SizedBox(
                    width: 12,
                    height: 12,
                    child: CircularProgressIndicator(
                      strokeWidth: 2,
                      color: Colors.white,
                    ),
                  )
                : const Text(
                    'Open',
                    style: TextStyle(
                      fontWeight: FontWeight.w700,
                      fontSize: 11.5,
                    ),
                  ),
          ),
          const SizedBox(width: 6),

          OutlinedButton(
            onPressed: isSyncing ? null : onSyncSession,
            style: OutlinedButton.styleFrom(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
              side: BorderSide(color: borderColor),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(7),
              ),
            ),
            child: isSyncing
                ? const SizedBox(
                    width: 12,
                    height: 12,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : Text(
                    'Sync Session',
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 11,
                      color: isLight
                          ? OmniSellerLightTokens.text
                          : OmniSellerDarkTokens.text,
                    ),
                  ),
          ),
          const SizedBox(width: 4),

          IconButton(
            tooltip: 'Run 48h Organic Warmup',
            constraints: const BoxConstraints(minWidth: 26, minHeight: 26),
            padding: EdgeInsets.zero,
            icon: const Icon(
              Icons.whatshot_rounded,
              size: 15,
              color: OmniSellerBrand.orange,
            ),
            onPressed: onWarmup,
          ),
          const SizedBox(width: 2),
          IconButton(
            tooltip: 'Edit account',
            constraints: const BoxConstraints(minWidth: 26, minHeight: 26),
            padding: EdgeInsets.zero,
            icon: const Icon(Icons.edit_rounded, size: 15),
            onPressed: onEdit,
          ),
          const SizedBox(width: 2),
          IconButton(
            tooltip: 'Remove account',
            constraints: const BoxConstraints(minWidth: 26, minHeight: 26),
            padding: EdgeInsets.zero,
            icon: const Icon(
              Icons.delete_forever_rounded,
              size: 15,
              color: AppColors.danger,
            ),
            onPressed: onDelete,
          ),
        ],
      ),
    );
  }
}
