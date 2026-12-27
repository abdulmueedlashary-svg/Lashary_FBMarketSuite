import 'package:flutter/material.dart';

/// Centralized solid accent colors for OmniSeller's enterprise SaaS icon system.
/// STRICT RULE: ABSOLUTELY NO GRADIENTS OR PASTEL CARTOON COLORS ANYWHERE.
abstract final class OmniIconColors {
  static const Color brandOrange = Color(0xFFFF5A1F);
  static const Color skyBlue = Color(0xFF1877F2);
  static const Color teal = Color(0xFF0EA5E9);
  static const Color mintGreen = Color(0xFF10B981);
  static const Color purple = Color(0xFF4F46E5);
  static const Color amber = Color(0xFFF59E0B);
  static const Color pink = Color(0xFF2563EB);
  static const Color coral = Color(0xFFFF5A1F);
  static const Color neutralGray = Color(0xFF94A3B8);
  static const Color dangerRed = Color(0xFFEF4444);
  static const Color successGreen = Color(0xFF10B981);
  static const Color warningAmber = Color(0xFFF59E0B);
  static const Color indigo = Color(0xFF4F46E5);
}

/// Standardized icon sizing hierarchy.
abstract final class OmniIconSize {
  /// 16px - Dense toolbar, breadcrumbs, table cells, metadata pills
  static const double dense = 16.0;

  /// 18px - Sidebar navigation rail, primary menus
  static const double nav = 18.0;

  /// 20px - Command palette, quick actions, dropdowns
  static const double palette = 20.0;

  /// 24px - Section headers, card titles, prominent utility bars
  static const double header = 24.0;

  /// 30px - Special feature cards, KPI highlight blocks
  static const double feature = 30.0;

  /// 44px - Empty states, diagnostic indicators, hero confirmation states
  static const double hero = 44.0;
}

/// Types of subtle micro-animations for interactive icons.
enum OmniIconAnimationType {
  none,
  scale,
  horizontalNudge,
  verticalLift,
  gearRotate,
  tilt,
  pulse,
}

/// Permissively licensed, bundled offline Phosphor Icon font definitions.
/// ZERO external runtime CDN dependencies. Compatible with Flutter 3.29+ final class IconData.
abstract final class PhosphorIcons {
  static const String _fontFamily = 'Phosphor';

  static const IconData squaresFour = IconData(0xe464, fontFamily: _fontFamily);
  static const IconData chartLineUp = IconData(0xe156, fontFamily: _fontFamily);
  static const IconData users = IconData(0xe4d6, fontFamily: _fontFamily);
  static const IconData userPlus = IconData(0xe4d0, fontFamily: _fontFamily);
  static const IconData bag = IconData(0xe0b0, fontFamily: _fontFamily);
  static const IconData carProfile = IconData(0xe8cc, fontFamily: _fontFamily);
  static const IconData buildings = IconData(0xe102, fontFamily: _fontFamily);
  static const IconData package = IconData(0xe390, fontFamily: _fontFamily);
  static const IconData megaphoneSimple = IconData(0xe642, fontFamily: _fontFamily);
  static const IconData userCirclePlus = IconData(0xe4ca, fontFamily: _fontFamily);
  static const IconData cursorClick = IconData(0xe7c8, fontFamily: _fontFamily);
  static const IconData shieldCheck = IconData(0xe40c, fontFamily: _fontFamily);
  static const IconData thumbsUp = IconData(0xe48e, fontFamily: _fontFamily);
  static const IconData database = IconData(0xe1de, fontFamily: _fontFamily);
  static const IconData fire = IconData(0xe242, fontFamily: _fontFamily);
  static const IconData robot = IconData(0xe762, fontFamily: _fontFamily);
  static const IconData sparkle = IconData(0xe6a2, fontFamily: _fontFamily);
  static const IconData clockCounterClockwise = IconData(0xe1a0, fontFamily: _fontFamily);
  static const IconData terminal = IconData(0xe47e, fontFamily: _fontFamily);
  static const IconData firstAidKit = IconData(0xe570, fontFamily: _fontFamily);
  static const IconData broom = IconData(0xec54, fontFamily: _fontFamily);
  static const IconData headset = IconData(0xe584, fontFamily: _fontFamily);
  static const IconData gear = IconData(0xe270, fontFamily: _fontFamily);
  static const IconData phoneCall = IconData(0xe3ba, fontFamily: _fontFamily);
  static const IconData downloadSimple = IconData(0xe20c, fontFamily: _fontFamily);
  static const IconData uploadSimple = IconData(0xe4c0, fontFamily: _fontFamily);
  static const IconData lightning = IconData(0xe2de, fontFamily: _fontFamily);
  static const IconData playCircle = IconData(0xe3d2, fontFamily: _fontFamily);
  static const IconData pauseCircle = IconData(0xe3a0, fontFamily: _fontFamily);
  static const IconData stopCircle = IconData(0xe46e, fontFamily: _fontFamily);
  static const IconData checkCircle = IconData(0xe184, fontFamily: _fontFamily);
  static const IconData warningCircle = IconData(0xe4e2, fontFamily: _fontFamily);
  static const IconData xCircle = IconData(0xe4f8, fontFamily: _fontFamily);
  static const IconData calendarPlus = IconData(0xe714, fontFamily: _fontFamily);
  static const IconData palette = IconData(0xe6c8, fontFamily: _fontFamily);
  static const IconData magnifyingGlass = IconData(0xe30c, fontFamily: _fontFamily);
  static const IconData bell = IconData(0xe0ce, fontFamily: _fontFamily);
  static const IconData arrowsClockwise = IconData(0xe094, fontFamily: _fontFamily);
  static const IconData plus = IconData(0xe3d4, fontFamily: _fontFamily);
  static const IconData x = IconData(0xe4f6, fontFamily: _fontFamily);
  static const IconData keyboard = IconData(0xe2d8, fontFamily: _fontFamily);
  static const IconData userCircle = IconData(0xe4c4, fontFamily: _fontFamily);
  static const IconData globe = IconData(0xe288, fontFamily: _fontFamily);
}

typedef PhosphorIconsRegular = PhosphorIcons;
typedef PhosphorIconData = IconData;

/// Standard offline Phosphor Icon rendering widget.
class PhosphorIcon extends StatelessWidget {
  const PhosphorIcon(
    this.icon, {
    super.key,
    this.size,
    this.color,
  });

  final IconData icon;
  final double? size;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    return Icon(icon, size: size, color: color);
  }
}

/// A high-performance, accessible micro-animated icon component.
///
/// Triggers subtle 180ms easing motions upon pointer hover or keyboard focus,
/// resting completely static otherwise (0% idle CPU). Honors reduced-motion.
class OmniAnimatedIcon extends StatefulWidget {
  const OmniAnimatedIcon({
    super.key,
    required this.icon,
    required this.color,
    this.size = OmniIconSize.nav,
    this.animationType = OmniIconAnimationType.scale,
    this.isHovered,
    this.isSelected = false,
    this.useDuotone = false,
    this.badge,
    this.onTap,
  });

  final IconData icon;
  final Color color;
  final double size;
  final OmniIconAnimationType animationType;
  final bool? isHovered;
  final bool isSelected;
  final bool useDuotone;
  final Widget? badge;
  final VoidCallback? onTap;

  @override
  State<OmniAnimatedIcon> createState() => _OmniAnimatedIconState();
}

class _OmniAnimatedIconState extends State<OmniAnimatedIcon> {
  bool _localHovered = false;

  bool get _effectiveHovered => widget.isHovered ?? _localHovered;

  @override
  Widget build(BuildContext context) {
    final disableAnimations = MediaQuery.of(context).disableAnimations;
    final isHovered = _effectiveHovered;

    Widget iconWidget = Icon(
      widget.icon,
      size: widget.size,
      color: widget.color,
    );

    if (!disableAnimations && widget.animationType != OmniIconAnimationType.none) {
      iconWidget = _applyAnimation(iconWidget, isHovered);
    }

    if (widget.badge != null) {
      iconWidget = Stack(
        clipBehavior: Clip.none,
        alignment: Alignment.center,
        children: [
          iconWidget,
          Positioned(
            top: -3,
            right: -3,
            child: widget.badge!,
          ),
        ],
      );
    }

    if (widget.isHovered == null) {
      iconWidget = MouseRegion(
        onEnter: (_) => setState(() => _localHovered = true),
        onExit: (_) => setState(() => _localHovered = false),
        child: iconWidget,
      );
    }

    if (widget.onTap != null) {
      iconWidget = GestureDetector(
        onTap: widget.onTap,
        child: iconWidget,
      );
    }

    return SizedBox(
      width: widget.size,
      height: widget.size,
      child: Center(child: iconWidget),
    );
  }

  Widget _applyAnimation(Widget child, bool active) {
    const duration = Duration(milliseconds: 180);
    const curve = Curves.easeOutCubic;

    switch (widget.animationType) {
      case OmniIconAnimationType.scale:
        return AnimatedScale(
          scale: active ? 1.12 : 1.0,
          duration: duration,
          curve: curve,
          child: child,
        );

      case OmniIconAnimationType.horizontalNudge:
        return AnimatedSlide(
          offset: active ? const Offset(0.08, 0) : Offset.zero,
          duration: duration,
          curve: curve,
          child: child,
        );

      case OmniIconAnimationType.verticalLift:
        return AnimatedSlide(
          offset: active ? const Offset(0, -0.08) : Offset.zero,
          duration: duration,
          curve: curve,
          child: child,
        );

      case OmniIconAnimationType.gearRotate:
        return AnimatedRotation(
          turns: active ? 0.08 : 0.0, // ~30 degrees rotation
          duration: duration,
          curve: curve,
          child: child,
        );

      case OmniIconAnimationType.tilt:
        return AnimatedRotation(
          turns: active ? -0.04 : 0.0, // ~-15 degrees tilt
          duration: duration,
          curve: curve,
          child: child,
        );

      case OmniIconAnimationType.pulse:
        return AnimatedScale(
          scale: active ? 1.08 : 1.0,
          duration: duration,
          curve: Curves.easeInOut,
          child: child,
        );

      case OmniIconAnimationType.none:
        return child;
    }
  }
}

/// A standardized, premium, solid empty-state illustration component.
/// Strictly flat, zero gradients, crisp typography, and actionable controls.
class OmniEmptyState extends StatelessWidget {
  const OmniEmptyState({
    super.key,
    required this.icon,
    required this.iconColor,
    required this.title,
    required this.subtitle,
    this.actionLabel,
    this.onAction,
    this.animationType = OmniIconAnimationType.scale,
    this.maxContentWidth = 420,
  });

  final IconData icon;
  final Color iconColor;
  final String title;
  final String subtitle;
  final String? actionLabel;
  final VoidCallback? onAction;
  final OmniIconAnimationType animationType;
  final double maxContentWidth;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;

    final titleColor = isLight ? const Color(0xFF0F172A) : const Color(0xFFF5F6F8);
    final subtitleColor = isLight ? const Color(0xFF64748B) : const Color(0xFFAAB2BF);
    final containerBg = iconColor.withValues(alpha: 0.10);
    final containerBorder = iconColor.withValues(alpha: 0.28);

    return Center(
      child: ConstrainedBox(
        constraints: BoxConstraints(maxWidth: maxContentWidth),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              // Flat solid container for icon - STRICT ZERO GRADIENTS
              Container(
                width: 76,
                height: 76,
                decoration: BoxDecoration(
                  color: containerBg,
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: containerBorder, width: 1.5),
                ),
                child: Center(
                  child: OmniAnimatedIcon(
                    icon: icon,
                    color: iconColor,
                    size: OmniIconSize.hero,
                    animationType: animationType,
                  ),
                ),
              ),
              const SizedBox(height: 18),
              Text(
                title,
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: titleColor,
                  letterSpacing: -0.2,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                subtitle,
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w400,
                  color: subtitleColor,
                  height: 1.45,
                ),
              ),
              if (actionLabel != null && onAction != null) ...[
                const SizedBox(height: 20),
                FilledButton.icon(
                  onPressed: onAction,
                  icon: PhosphorIcon(
                    PhosphorIcons.plus,
                    size: 16,
                    color: Colors.white,
                  ),
                  label: Text(
                    actionLabel!,
                    style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                  ),
                  style: FilledButton.styleFrom(
                    backgroundColor: OmniIconColors.brandOrange,
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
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

/// Centralized registry of primary application route and action icons.
abstract final class OmniIconRegistry {
  // Navigation / Workspace Mappings
  static const IconData dashboard = PhosphorIcons.squaresFour;
  static const Color dashboardColor = OmniIconColors.brandOrange;

  static const IconData accounts = PhosphorIcons.users;
  static const Color accountsColor = OmniIconColors.skyBlue;

  static const IconData itemListings = PhosphorIcons.bag;
  static const Color itemListingsColor = OmniIconColors.amber;

  static const IconData vehicleListings = PhosphorIcons.carProfile;
  static const Color vehicleListingsColor = OmniIconColors.teal;

  static const IconData propertyListings = PhosphorIcons.buildings;
  static const Color propertyListingsColor = OmniIconColors.purple;

  static const IconData inventory = PhosphorIcons.package;
  static const Color inventoryColor = OmniIconColors.mintGreen;

  static const IconData campaigns = PhosphorIcons.megaphoneSimple;
  static const Color campaignsColor = OmniIconColors.coral;

  static const IconData fbIdCreator = PhosphorIcons.userCirclePlus;
  static const Color fbIdCreatorColor = OmniIconColors.skyBlue;

  static const IconData autoClicker = PhosphorIcons.cursorClick;
  static const Color autoClickerColor = OmniIconColors.amber;

  static const IconData smsVerification = PhosphorIcons.shieldCheck;
  static const Color smsVerificationColor = OmniIconColors.mintGreen;

  static const IconData likeAndComment = PhosphorIcons.thumbsUp;
  static const Color likeAndCommentColor = OmniIconColors.pink;

  static const IconData scrapeData = PhosphorIcons.database;
  static const Color scrapeDataColor = OmniIconColors.skyBlue;

  static const IconData idWarmup = PhosphorIcons.fire;
  static const Color idWarmupColor = OmniIconColors.amber;

  static const IconData autoReply = PhosphorIcons.robot;
  static const Color autoReplyColor = OmniIconColors.purple;

  static const IconData ultraAiTools = PhosphorIcons.sparkle;
  static const Color ultraAiToolsColor = OmniIconColors.purple;

  static const IconData jobHistory = PhosphorIcons.clockCounterClockwise;
  static const Color jobHistoryColor = OmniIconColors.skyBlue;

  static const IconData analytics = PhosphorIcons.chartLineUp;
  static const Color analyticsColor = OmniIconColors.skyBlue;

  static const IconData logs = PhosphorIcons.terminal;
  static const Color logsColor = OmniIconColors.teal;

  static const IconData diagnostics = PhosphorIcons.firstAidKit;
  static const Color diagnosticsColor = OmniIconColors.mintGreen;

  static const IconData maintenance = PhosphorIcons.broom;
  static const Color maintenanceColor = OmniIconColors.coral;

  static const IconData help = PhosphorIcons.headset;
  static const Color helpColor = OmniIconColors.skyBlue;

  static const IconData settings = PhosphorIcons.gear;
  static const Color settingsColor = OmniIconColors.neutralGray;

  static const IconData payPerCall = PhosphorIcons.phoneCall;
  static const Color payPerCallColor = OmniIconColors.mintGreen;

  static const IconData groupSuite = PhosphorIcons.users;
  static const Color groupSuiteColor = OmniIconColors.purple;

  static const IconData aiVideoStudio = PhosphorIcons.playCircle;
  static const Color aiVideoStudioColor = OmniIconColors.coral;

  // Key Actions & State Mappings
  static const IconData add = PhosphorIcons.plus;
  static const IconData userPlus = PhosphorIcons.userPlus;
  static const IconData importAction = PhosphorIcons.downloadSimple;
  static const IconData exportAction = PhosphorIcons.uploadSimple;
  static const IconData pingProxy = PhosphorIcons.lightning;
  static const IconData startListing = PhosphorIcons.playCircle;
  static const IconData pause = PhosphorIcons.pauseCircle;
  static const IconData stop = PhosphorIcons.stopCircle;
  static const IconData success = PhosphorIcons.checkCircle;
  static const IconData warning = PhosphorIcons.warningCircle;
  static const IconData error = PhosphorIcons.xCircle;
  static const IconData schedule = PhosphorIcons.calendarPlus;
  static const IconData appearance = PhosphorIcons.palette;
  static const IconData search = PhosphorIcons.magnifyingGlass;
  static const IconData notifications = PhosphorIcons.bell;
  static const IconData refresh = PhosphorIcons.arrowsClockwise;
}
