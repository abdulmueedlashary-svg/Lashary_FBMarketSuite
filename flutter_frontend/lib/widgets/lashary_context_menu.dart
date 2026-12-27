import 'package:flutter/material.dart';
import '../theme/app_theme.dart';

class ContextMenuItem {
  const ContextMenuItem({
    required this.label,
    required this.icon,
    required this.onTap,
    this.shortcut,
    this.isDestructive = false,
    this.dividerBefore = false,
  });

  final String label;
  final IconData icon;
  final VoidCallback onTap;
  final String? shortcut;
  final bool isDestructive;
  final bool dividerBefore;
}

class LasharyContextMenuRegion extends StatelessWidget {
  const LasharyContextMenuRegion({
    super.key,
    required this.child,
    required this.items,
  });

  final Widget child;
  final List<ContextMenuItem> items;

  void _showMenu(BuildContext context, Offset globalPosition) {
    if (items.isEmpty) return;

    final mediaQuery = MediaQuery.of(context);
    final screenSize = mediaQuery.size;
    final isLight = Theme.of(context).brightness == Brightness.light;

    const menuWidth = 210.0;
    final estimatedHeight = items.length * 40.0 + 16.0;

    double left = globalPosition.dx;
    double top = globalPosition.dy;

    if (left + menuWidth > screenSize.width - 12) {
      left = screenSize.width - menuWidth - 12;
    }
    if (top + estimatedHeight > screenSize.height - 12) {
      top = screenSize.height - estimatedHeight - 12;
    }

    final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
    final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
    final dividerColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;

    showGeneralDialog(
      context: context,
      barrierDismissible: true,
      barrierLabel: 'Dismiss Context Menu',
      barrierColor: Colors.transparent,
      transitionDuration: const Duration(milliseconds: 140),
      pageBuilder: (ctx, anim1, anim2) => Stack(
        children: [
          Positioned.fill(
            child: GestureDetector(
              behavior: HitTestBehavior.opaque,
              onTap: () => Navigator.of(ctx).pop(),
              onSecondaryTap: () => Navigator.of(ctx).pop(),
              child: const SizedBox.expand(),
            ),
          ),
          Positioned(
            left: left,
            top: top,
            width: menuWidth,
            child: FadeTransition(
              opacity: anim1,
              child: ScaleTransition(
                scale: Tween<double>(begin: 0.96, end: 1.0).animate(
                  CurvedAnimation(parent: anim1, curve: Curves.easeOutCubic),
                ),
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    vertical: 6,
                    horizontal: 6,
                  ),
                  decoration: BoxDecoration(
                    color: surfaceColor,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: borderColor,
                      width: 1,
                    ),
                    boxShadow: [
                      BoxShadow(
                        color: isLight ? const Color(0x18000000) : const Color(0x80000000),
                        blurRadius: isLight ? 20 : 28,
                        offset: const Offset(0, 8),
                      ),
                    ],
                  ),
                  child: Material(
                    type: MaterialType.transparency,
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        for (int i = 0; i < items.length; i++) ...[
                          if (items[i].dividerBefore)
                            Padding(
                              padding: const EdgeInsets.symmetric(
                                vertical: 4,
                              ),
                              child: Divider(
                                height: 1,
                                color: dividerColor,
                              ),
                            ),
                          _ContextMenuItemTile(
                            item: items[i],
                            isLight: isLight,
                            onSelected: () {
                              Navigator.of(ctx).pop();
                              items[i].onTap();
                            },
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onSecondaryTapDown: (details) =>
          _showMenu(context, details.globalPosition),
      child: child,
    );
  }
}

class _ContextMenuItemTile extends StatefulWidget {
  const _ContextMenuItemTile({
    required this.item,
    required this.isLight,
    required this.onSelected,
  });

  final ContextMenuItem item;
  final bool isLight;
  final VoidCallback onSelected;

  @override
  State<_ContextMenuItemTile> createState() => _ContextMenuItemTileState();
}

class _ContextMenuItemTileState extends State<_ContextMenuItemTile> {
  bool _isHovered = false;

  @override
  Widget build(BuildContext context) {
    final item = widget.item;
    final isLight = widget.isLight;

    final textColor = item.isDestructive
        ? (isLight ? OmniSellerLightTokens.danger : OmniSellerDarkTokens.danger)
        : (isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text);

    final iconColor = item.isDestructive
        ? (isLight ? OmniSellerLightTokens.danger : OmniSellerDarkTokens.danger)
        : (_isHovered
            ? OmniSellerBrand.orange
            : (isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary));

    final hoverBg = item.isDestructive
        ? (isLight ? OmniSellerLightTokens.dangerBackground : OmniSellerDarkTokens.dangerBackground)
        : (isLight ? OmniSellerBrand.orangeTint : const Color(0x28FC5C20));

    final textMuted = isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;

    return MouseRegion(
      onEnter: (_) => setState(() => _isHovered = true),
      onExit: (_) => setState(() => _isHovered = false),
      child: InkWell(
        onTap: widget.onSelected,
        borderRadius: BorderRadius.circular(8),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 120),
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
          decoration: BoxDecoration(
            color: _isHovered ? hoverBg : Colors.transparent,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Row(
            children: [
              Icon(
                item.icon,
                size: 15,
                color: iconColor,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  item.label,
                  style: TextStyle(
                    color: _isHovered && !item.isDestructive ? OmniSellerBrand.orange : textColor,
                    fontSize: 12.5,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
              if (item.shortcut != null) ...[
                const SizedBox(width: 8),
                Text(
                  item.shortcut!,
                  style: TextStyle(
                    color: textMuted,
                    fontSize: 11,
                    fontFamily: 'monospace',
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
