import 'package:flutter/material.dart';
import '../theme/app_theme.dart';

/// Calm, high-performance solid canvas background.
/// Completely eliminates continuous repaint thrashing from infinite gradient tickers.
class AmbientBackground extends StatelessWidget {
  const AmbientBackground({
    super.key,
    required this.child,
    this.themeMode = AppThemeMode.system,
  });

  final Widget child;
  final AppThemeMode themeMode;

  @override
  Widget build(BuildContext context) {
    final systemBrightness = MediaQuery.maybeOf(context)?.platformBrightness ?? Brightness.dark;
    final isLight = themeMode == AppThemeMode.light ||
        (themeMode == AppThemeMode.system && systemBrightness == Brightness.light);

    final bgColor = isLight ? OmniSellerLightTokens.background : OmniSellerDarkTokens.background;

    return ColoredBox(
      color: bgColor,
      child: child,
    );
  }
}
