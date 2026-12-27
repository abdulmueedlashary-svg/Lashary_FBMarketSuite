import 'dart:ui';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../theme/app_theme.dart';

class DropdownItem<T> {
  const DropdownItem({
    required this.value,
    required this.label,
    this.subtitle,
    this.icon,
    this.badge,
    this.badgeColor,
  });
  final T value;
  final String label;
  final String? subtitle;
  final IconData? icon;
  final String? badge;
  final Color? badgeColor;
}

class AppDropdown<T> extends StatefulWidget {
  const AppDropdown({
    super.key,
    required this.value,
    required this.items,
    required this.onChanged,
    this.label,
    this.hint = 'Select an option',
    this.searchable = false,
    this.searchHint = 'Search...',
    this.prefixIcon,
    this.width,
    this.maxMenuHeight = 320,
    this.enabled = true,
  });

  final T? value;
  final List<DropdownItem<T>> items;
  final ValueChanged<T?> onChanged;
  final String? label;
  final String hint;
  final bool searchable;
  final String searchHint;
  final IconData? prefixIcon;
  final double? width;
  final double maxMenuHeight;
  final bool enabled;

  @override
  State<AppDropdown<T>> createState() => _AppDropdownState<T>();
}

class _AppDropdownState<T> extends State<AppDropdown<T>> {
  final LayerLink _layerLink = LayerLink();
  final GlobalKey _triggerKey = GlobalKey();
  OverlayEntry? _overlayEntry;
  bool _isOpen = false;
  String _searchQuery = '';
  final TextEditingController _searchCtrl = TextEditingController();

  DropdownItem<T>? get _selectedItem {
    try {
      return widget.items.firstWhere((item) => item.value == widget.value);
    } catch (_) {
      return null;
    }
  }

  void _toggleDropdown() {
    if (!widget.enabled) return;
    if (_isOpen) {
      _closeDropdown();
    } else {
      _openDropdown();
    }
  }

  void _openDropdown() {
    _searchQuery = '';
    _searchCtrl.clear();
    _overlayEntry = _createOverlayEntry();
    Overlay.of(context).insert(_overlayEntry!);
    setState(() => _isOpen = true);
  }

  void _closeDropdown() {
    _overlayEntry?.remove();
    _overlayEntry = null;
    if (mounted) {
      setState(() => _isOpen = false);
    }
  }

  @override
  void dispose() {
    _overlayEntry?.remove();
    _searchCtrl.dispose();
    super.dispose();
  }

  OverlayEntry _createOverlayEntry() {
    final renderBox =
        (_triggerKey.currentContext?.findRenderObject() as RenderBox?) ??
        (context.findRenderObject() as RenderBox);
    final size = renderBox.size;
    final offset = renderBox.localToGlobal(Offset.zero);
    final mediaQuery = MediaQuery.of(context);
    final spaceBelow = mediaQuery.size.height - offset.dy - size.height - 16;
    final showAbove = spaceBelow < 220 && offset.dy > spaceBelow;

    return OverlayEntry(
      builder: (ctx) => CallbackShortcuts(
        bindings: {
          const SingleActivator(LogicalKeyboardKey.escape): _closeDropdown,
        },
        child: Stack(
          children: [
            // Dismiss barrier
            Positioned.fill(
              child: GestureDetector(
                behavior: HitTestBehavior.opaque,
                onTap: _closeDropdown,
                child: const SizedBox.expand(),
              ),
            ),
            Positioned.fill(
              child: Align(
                alignment: Alignment.topLeft,
                child: CompositedTransformFollower(
                  link: _layerLink,
                  showWhenUnlinked: false,
                  targetAnchor:
                      showAbove ? Alignment.topLeft : Alignment.bottomLeft,
                  followerAnchor:
                      showAbove ? Alignment.bottomLeft : Alignment.topLeft,
                  offset: Offset(0, showAbove ? -6 : 6),
                child: SizedBox(
                  width: widget.width ?? size.width,
                  child: StatefulBuilder(
                    builder: (context, setMenuState) {
                      final filteredItems = widget.items.where((item) {
                        if (_searchQuery.isEmpty) return true;
                        return item.label.toLowerCase().contains(
                              _searchQuery.toLowerCase(),
                            ) ||
                            (item.subtitle?.toLowerCase().contains(
                                  _searchQuery.toLowerCase(),
                                ) ??
                                false);
                      }).toList();

                      final isLight = Theme.of(context).brightness == Brightness.light;

                      return Material(
                        type: MaterialType.transparency,
                        child: ClipRRect(
                          borderRadius: BorderRadius.circular(16),
                          child: BackdropFilter(
                            filter: ImageFilter.blur(sigmaX: 20, sigmaY: 20),
                            child: Container(
                              constraints: BoxConstraints(
                                maxHeight: widget.maxMenuHeight,
                              ),
                              decoration: BoxDecoration(
                                color: isLight
                                    ? OmniSellerLightTokens.surface
                                    : const Color(0xF0181B20),
                                borderRadius: BorderRadius.circular(16),
                                border: Border.all(
                                  color: isLight
                                      ? OmniSellerLightTokens.border
                                      : AppColors.borderStrong.withValues(
                                          alpha: 0.6,
                                        ),
                                ),
                                boxShadow: [
                                  BoxShadow(
                                    color: Colors.black.withValues(
                                      alpha: isLight ? 0.08 : 0.45,
                                    ),
                                    blurRadius: 28,
                                    offset: const Offset(0, 12),
                                  ),
                                ],
                              ),
                              child: Column(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  if (widget.searchable &&
                                      widget.items.length > 5) ...[
                                    Padding(
                                      padding: const EdgeInsets.all(10),
                                      child: TextField(
                                        controller: _searchCtrl,
                                        autofocus: true,
                                        style: TextStyle(
                                          color: isLight
                                              ? OmniSellerLightTokens.text
                                              : AppColors.textPrimary,
                                          fontSize: 13,
                                        ),
                                        decoration: InputDecoration(
                                          hintText: widget.searchHint,
                                          hintStyle: TextStyle(
                                            color: isLight
                                                ? OmniSellerLightTokens.textMuted
                                                : AppColors.textMuted,
                                            fontSize: 12,
                                          ),
                                          prefixIcon: const Icon(
                                            Icons.search_rounded,
                                            size: 16,
                                            color: OmniSellerBrand.orange,
                                          ),
                                          isDense: true,
                                          contentPadding:
                                              const EdgeInsets.symmetric(
                                                horizontal: 12,
                                                vertical: 10,
                                              ),
                                          fillColor: isLight
                                              ? OmniSellerLightTokens.surfaceInset
                                              : Colors.white.withValues(
                                                  alpha: 0.05,
                                                ),
                                          border: OutlineInputBorder(
                                            borderRadius: BorderRadius.circular(
                                              10,
                                            ),
                                            borderSide: BorderSide(
                                              color: isLight
                                                  ? OmniSellerLightTokens.border
                                                  : AppColors.border
                                                      .withValues(alpha: 0.5),
                                            ),
                                          ),
                                          enabledBorder: OutlineInputBorder(
                                            borderRadius: BorderRadius.circular(
                                              10,
                                            ),
                                            borderSide: BorderSide(
                                              color: isLight
                                                  ? OmniSellerLightTokens.border
                                                  : AppColors.border
                                                      .withValues(alpha: 0.5),
                                            ),
                                          ),
                                          focusedBorder: OutlineInputBorder(
                                            borderRadius: BorderRadius.circular(
                                              10,
                                            ),
                                            borderSide: const BorderSide(
                                              color: OmniSellerBrand.orange,
                                              width: 1.4,
                                            ),
                                          ),
                                        ),
                                        onChanged: (val) {
                                          setMenuState(
                                            () => _searchQuery = val,
                                          );
                                        },
                                      ),
                                    ),
                                    Divider(
                                      height: 1,
                                      color: isLight
                                          ? OmniSellerLightTokens.border
                                          : AppColors.border,
                                    ),
                                  ],
                                  Flexible(
                                    child: filteredItems.isEmpty
                                        ? Padding(
                                            padding: const EdgeInsets.symmetric(
                                              vertical: 24,
                                              horizontal: 16,
                                            ),
                                            child: Center(
                                              child: Text(
                                                'No matching options',
                                                style: TextStyle(
                                                  color: isLight
                                                      ? OmniSellerLightTokens.textMuted
                                                      : AppColors.textMuted,
                                                  fontSize: 12,
                                                ),
                                              ),
                                            ),
                                          )
                                        : ListView.builder(
                                            padding: const EdgeInsets.symmetric(
                                              vertical: 6,
                                              horizontal: 6,
                                            ),
                                            shrinkWrap: true,
                                            itemCount: filteredItems.length,
                                            itemBuilder: (context, index) {
                                              final item = filteredItems[index];
                                              final isSelected =
                                                  item.value == widget.value;

                                              return _DropdownItemTile<T>(
                                                item: item,
                                                isSelected: isSelected,
                                                onTap: () {
                                                  widget.onChanged(item.value);
                                                  _closeDropdown();
                                                },
                                              );
                                            },
                                          ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                      );
                    },
                  ),
                ),
              ),
            ),
          ),
        ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final selected = _selectedItem;
    final isLightLabel = Theme.of(context).brightness == Brightness.light;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        if (widget.label != null) ...[
          Text(
            widget.label!,
            style: TextStyle(
              color: isLightLabel
                  ? OmniSellerLightTokens.textSecondary
                  : AppColors.textSecondary,
              fontSize: 12,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 6),
        ],
        CompositedTransformTarget(
          key: _triggerKey,
          link: _layerLink,
          child: Builder(
            builder: (context) {
              final isLight = Theme.of(context).brightness == Brightness.light;
              final surfaceColor = isLight ? OmniSellerLightTokens.surface : AppColors.surface.withValues(alpha: 0.6);
              final activeSurface = isLight ? OmniSellerLightTokens.surfaceInset : AppColors.surfaceStrong;
              final borderColor = isLight ? OmniSellerLightTokens.border : AppColors.border;
              final textPrimary = isLight ? OmniSellerLightTokens.text : AppColors.textPrimary;
              final textMuted = isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted;

              return InkWell(
                onTap: widget.enabled ? _toggleDropdown : null,
                borderRadius: BorderRadius.circular(14),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 180),
                  width: widget.width,
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                  decoration: BoxDecoration(
                    color: _isOpen
                        ? activeSurface
                        : (widget.enabled
                              ? surfaceColor
                              : (isLight ? const Color(0xFFF1F5F9) : Colors.white.withValues(alpha: 0.02))),
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(
                      color: _isOpen
                          ? OmniSellerBrand.orange
                          : (widget.enabled
                                ? borderColor
                                : borderColor.withValues(alpha: isLight ? 0.5 : 0.2)),
                      width: _isOpen ? 1.4 : 1.0,
                    ),
                    boxShadow: _isOpen
                        ? [
                            BoxShadow(
                              color: OmniSellerBrand.orange.withValues(alpha: isLight ? 0.12 : 0.18),
                              blurRadius: 16,
                            ),
                          ]
                        : null,
                  ),
                  child: Row(
                    children: [
                      if (widget.prefixIcon != null) ...[
                        Icon(
                          widget.prefixIcon,
                          size: 16,
                          color: _isOpen
                              ? OmniSellerBrand.orange
                              : (isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary),
                        ),
                        const SizedBox(width: 10),
                      ],
                      if (selected?.icon != null) ...[
                        Icon(selected!.icon, size: 16, color: OmniSellerBrand.orange),
                        const SizedBox(width: 10),
                      ],
                      Expanded(
                        child: Text(
                          selected?.label ?? widget.hint,
                          style: TextStyle(
                            color: selected != null
                                ? textPrimary
                                : textMuted,
                            fontSize: 13,
                            fontWeight: selected != null
                                ? FontWeight.w600
                                : FontWeight.w400,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      if (selected?.badge != null) ...[
                        const SizedBox(width: 6),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 6,
                            vertical: 2,
                          ),
                          decoration: BoxDecoration(
                            color: (selected?.badgeColor ?? OmniSellerBrand.orange)
                                .withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(6),
                          ),
                          child: Text(
                            selected!.badge!,
                            style: TextStyle(
                              color: selected.badgeColor ?? OmniSellerBrand.orange,
                              fontSize: 10,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                        ),
                        const SizedBox(width: 6),
                      ],
                      AnimatedRotation(
                        turns: _isOpen ? 0.5 : 0.0,
                        duration: const Duration(milliseconds: 180),
                        child: Icon(
                          Icons.keyboard_arrow_down_rounded,
                          size: 18,
                          color: _isOpen
                              ? OmniSellerBrand.orange
                              : (isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted),
                        ),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}

class _DropdownItemTile<T> extends StatefulWidget {
  const _DropdownItemTile({
    required this.item,
    required this.isSelected,
    required this.onTap,
  });

  final DropdownItem<T> item;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  State<_DropdownItemTile<T>> createState() => _DropdownItemTileState<T>();
}

class _DropdownItemTileState<T> extends State<_DropdownItemTile<T>> {
  bool _isHovered = false;

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    final item = widget.item;
    final isSelected = widget.isSelected;

    return MouseRegion(
      onEnter: (_) => setState(() => _isHovered = true),
      onExit: (_) => setState(() => _isHovered = false),
      child: InkWell(
        onTap: widget.onTap,
        borderRadius: BorderRadius.circular(10),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          decoration: BoxDecoration(
            color: isSelected
                ? (isLight ? OmniSellerBrand.orangeTint : AppColors.primary.withValues(alpha: 0.18))
                : (_isHovered
                      ? (isLight ? const Color(0xFFF1F3F5) : Colors.white.withValues(alpha: 0.06))
                      : Colors.transparent),
            borderRadius: BorderRadius.circular(10),
            border: isSelected
                ? Border.all(
                    color: isLight ? OmniSellerBrand.orangeBorder : AppColors.primary.withValues(alpha: 0.45),
                    width: 1,
                  )
                : null,
          ),
          child: Row(
            children: [
              if (item.icon != null) ...[
                Icon(
                  item.icon,
                  size: 16,
                  color: isSelected ? OmniSellerBrand.orange : (isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary),
                ),
                const SizedBox(width: 10),
              ],
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      item.label,
                      style: TextStyle(
                        color: isSelected
                            ? (isLight ? OmniSellerLightTokens.selectedText : Colors.white)
                            : (isLight ? OmniSellerLightTokens.text : AppColors.textPrimary),
                        fontSize: 13,
                        fontWeight: isSelected
                            ? FontWeight.w800
                            : FontWeight.w500,
                      ),
                    ),
                    if (item.subtitle != null) ...[
                      const SizedBox(height: 2),
                      Text(
                        item.subtitle!,
                        style: TextStyle(
                          color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
                          fontSize: 11,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
              if (item.badge != null) ...[
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 6,
                    vertical: 2,
                  ),
                  decoration: BoxDecoration(
                    color: (item.badgeColor ?? OmniSellerBrand.orange).withValues(
                      alpha: 0.15,
                    ),
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    item.badge!,
                    style: TextStyle(
                      color: item.badgeColor ?? OmniSellerBrand.orange,
                      fontSize: 10,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
              ],
              if (isSelected)
                const Icon(
                  Icons.check_rounded,
                  size: 16,
                  color: OmniSellerBrand.orange,
                ),
            ],
          ),
        ),
      ),
    );
  }
}
