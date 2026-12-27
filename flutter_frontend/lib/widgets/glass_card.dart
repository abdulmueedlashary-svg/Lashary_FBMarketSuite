import 'package:flutter/material.dart';
import '../theme/app_theme.dart';

/// High-performance, crisp solid card surface (Linear/Apple/Emil Kowalski style).
/// Incorporates tactile press compression and subtle desktop hover border illumination
/// with zero layout thrash and zero heavy Gaussian blur.
class SurfaceCard extends StatefulWidget {
  const SurfaceCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(20),
    this.borderColor,
    this.backgroundColor,
    this.borderRadius = 12,
    this.onTap,
  });

  final Widget child;
  final EdgeInsets padding;
  final Color? borderColor;
  final Color? backgroundColor;
  final double borderRadius;
  final VoidCallback? onTap;

  @override
  State<SurfaceCard> createState() => _SurfaceCardState();
}

class _SurfaceCardState extends State<SurfaceCard> {
  bool _isHovered = false;
  bool _isPressed = false;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;

    final resolvedBg = widget.backgroundColor ??
        (isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface);
    final defaultBorder = widget.borderColor ??
        (isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border);

    // Subtle Emil Kowalski border highlight on hover
    final activeBorder = _isHovered
        ? (widget.borderColor ?? OmniSellerBrand.orange.withValues(alpha: 0.45))
        : defaultBorder;

    final scale = _isPressed ? 0.985 : 1.0;

    final content = AnimatedScale(
      scale: scale,
      duration: const Duration(milliseconds: 120),
      curve: Curves.easeOutCubic,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 180),
        curve: Curves.easeOutCubic,
        padding: widget.padding,
        decoration: BoxDecoration(
          color: resolvedBg,
          borderRadius: BorderRadius.circular(widget.borderRadius),
          border: Border.all(color: activeBorder, width: 1.0),
        ),
        child: Material(type: MaterialType.transparency, child: widget.child),
      ),
    );

    if (widget.onTap == null) {
      return MouseRegion(
        onEnter: (_) => setState(() => _isHovered = true),
        onExit: (_) => setState(() => _isHovered = false),
        child: content,
      );
    }

    return MouseRegion(
      onEnter: (_) => setState(() => _isHovered = true),
      onExit: (_) => setState(() => _isHovered = false),
      child: GestureDetector(
        onTapDown: (_) => setState(() => _isPressed = true),
        onTapUp: (_) => setState(() => _isPressed = false),
        onTapCancel: () => setState(() => _isPressed = false),
        onTap: widget.onTap,
        behavior: HitTestBehavior.opaque,
        child: content,
      ),
    );
  }
}

/// Backwards compatibility alias for existing code referencing GlassCard
typedef GlassCard = SurfaceCard;

class StatusPill extends StatelessWidget {
  const StatusPill({
    super.key,
    required this.label,
    required this.color,
    this.icon,
  });

  final String label;
  final Color color;
  final IconData? icon;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
    decoration: BoxDecoration(
      color: color.withValues(alpha: 0.12),
      borderRadius: BorderRadius.circular(6),
      border: Border.all(color: color.withValues(alpha: 0.28)),
    ),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        if (icon != null) ...[
          Icon(icon, size: 13, color: color),
          const SizedBox(width: 5),
        ],
        Text(
          label,
          style: TextStyle(
            color: color,
            fontSize: 11,
            fontWeight: FontWeight.w600,
          ),
        ),
      ],
    ),
  );
}

/// Owns a [TextEditingController] inside a [StatefulWidget] so it is disposed
/// only after a [DialogRoute] finishes its exit animation and unmounts.
class OwnedTextControllerDialog extends StatefulWidget {
  const OwnedTextControllerDialog({
    super.key,
    this.initialText = '',
    required this.builder,
  });

  final String initialText;
  final Widget Function(TextEditingController controller) builder;

  @override
  State<OwnedTextControllerDialog> createState() =>
      _OwnedTextControllerDialogState();
}

class _OwnedTextControllerDialogState extends State<OwnedTextControllerDialog> {
  late final TextEditingController _controller =
      TextEditingController(text: widget.initialText);

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => widget.builder(_controller);
}
