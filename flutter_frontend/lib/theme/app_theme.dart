import 'package:flutter/material.dart';
import 'theme_tokens.dart';

export 'theme_tokens.dart';

enum AppThemeMode {
  system('system', 'System Auto', Icons.brightness_auto_rounded),
  light('light', 'Clean Light Mode', Icons.light_mode_rounded),
  dark('dark', 'Obsidian Dark Mode', Icons.dark_mode_rounded);

  const AppThemeMode(this.key, this.label, this.icon);
  final String key;
  final String label;
  final IconData icon;

  static AppThemeMode fromKey(String? key) {
    if (key == null) return AppThemeMode.system;
    final normalized = key.toLowerCase().trim();
    if (normalized == 'azuro') return AppThemeMode.dark;
    for (final mode in AppThemeMode.values) {
      if (mode.key == normalized) return mode;
    }
    return AppThemeMode.system;
  }
}

/// Compatibility Facade mapping older AppColors calls to the official Logo-Derived Palette
abstract final class AppColors {
  // Brand Orange Accent (Directly sampled from the 3D Listing-Cards Logo)
  static const brandOrange = OmniSellerBrand.orange;
  static const brandOrangeHover = OmniSellerBrand.orangeHover;
  static const brandOrangeTint = OmniSellerBrand.orangeTint;
  static const brandIvory = OmniSellerBrand.ivory;
  static const brandGraphite = OmniSellerBrand.graphite;

  // Dark Mode Palette
  static const background = OmniSellerDarkTokens.background;
  static const surface = OmniSellerDarkTokens.surface;
  static const surfaceStrong = OmniSellerDarkTokens.surfaceInset;
  static const border = OmniSellerDarkTokens.border;
  static const borderStrong = OmniSellerDarkTokens.controlBorder;
  static const primary = OmniSellerDarkTokens.primary;
  static const accent = OmniSellerBrand.orange;
  static const mint = OmniSellerDarkTokens.success;
  static const cyan = Color(0xFF0EA5E9);
  static const violet = Color(0xFF4F46E5);
  static const indigo = Color(0xFF2563EB);
  static const card = OmniSellerDarkTokens.surface;
  static const success = OmniSellerDarkTokens.success;
  static const warning = OmniSellerDarkTokens.warning;
  static const danger = OmniSellerDarkTokens.danger;
  static const error = OmniSellerDarkTokens.danger;
  static const textPrimary = OmniSellerDarkTokens.text;
  static const textSecondary = OmniSellerDarkTokens.textSecondary;
  static const textMuted = OmniSellerDarkTokens.textMuted;

  // Solid Hero Pill Tokens
  static const heroPillBackground = OmniSellerBrand.orange;
  static const heroPillForeground = Colors.white;

  // Deprecated Aliases
  static const azuroBackground = OmniSellerDarkTokens.background;
  static const azuroSurface = OmniSellerDarkTokens.surface;
  static const azuroBorder = OmniSellerDarkTokens.border;
  static const azuroPrimary = OmniSellerDarkTokens.primary;

  // Light Mode Palette (Normalized Software White & Logo Orange)
  static const lightBackground = OmniSellerLightTokens.background;
  static const lightSurface = OmniSellerLightTokens.surface;
  static const lightSurfaceLayer = OmniSellerLightTokens.surfaceInset;
  static const lightBorder = OmniSellerLightTokens.border;
  static const lightBorderStrong = OmniSellerLightTokens.controlBorder;
  static const lightPrimary = OmniSellerLightTokens.primary;
  static const lightTextPrimary = OmniSellerLightTokens.text;
  static const lightTextSecondary = OmniSellerLightTokens.textSecondary;
  static const lightTextMuted = OmniSellerLightTokens.textMuted;
}

@immutable
class OmniSellerThemeExtension extends ThemeExtension<OmniSellerThemeExtension> {
  const OmniSellerThemeExtension({
    required this.brandOrange,
    required this.brandOrangeTint,
    required this.surfaceInset,
    required this.controlBorder,
    required this.selectedFill,
    required this.selectedText,
    required this.successBackground,
    required this.warningBackground,
    required this.dangerBackground,
    required this.infoBackground,
  });

  final Color brandOrange;
  final Color brandOrangeTint;
  final Color surfaceInset;
  final Color controlBorder;
  final Color selectedFill;
  final Color selectedText;
  final Color successBackground;
  final Color warningBackground;
  final Color dangerBackground;
  final Color infoBackground;

  @override
  OmniSellerThemeExtension copyWith({
    Color? brandOrange,
    Color? brandOrangeTint,
    Color? surfaceInset,
    Color? controlBorder,
    Color? selectedFill,
    Color? selectedText,
    Color? successBackground,
    Color? warningBackground,
    Color? dangerBackground,
    Color? infoBackground,
  }) {
    return OmniSellerThemeExtension(
      brandOrange: brandOrange ?? this.brandOrange,
      brandOrangeTint: brandOrangeTint ?? this.brandOrangeTint,
      surfaceInset: surfaceInset ?? this.surfaceInset,
      controlBorder: controlBorder ?? this.controlBorder,
      selectedFill: selectedFill ?? this.selectedFill,
      selectedText: selectedText ?? this.selectedText,
      successBackground: successBackground ?? this.successBackground,
      warningBackground: warningBackground ?? this.warningBackground,
      dangerBackground: dangerBackground ?? this.dangerBackground,
      infoBackground: infoBackground ?? this.infoBackground,
    );
  }

  @override
  OmniSellerThemeExtension lerp(ThemeExtension<OmniSellerThemeExtension>? other, double t) {
    if (other is! OmniSellerThemeExtension) return this;
    return OmniSellerThemeExtension(
      brandOrange: Color.lerp(brandOrange, other.brandOrange, t)!,
      brandOrangeTint: Color.lerp(brandOrangeTint, other.brandOrangeTint, t)!,
      surfaceInset: Color.lerp(surfaceInset, other.surfaceInset, t)!,
      controlBorder: Color.lerp(controlBorder, other.controlBorder, t)!,
      selectedFill: Color.lerp(selectedFill, other.selectedFill, t)!,
      selectedText: Color.lerp(selectedText, other.selectedText, t)!,
      successBackground: Color.lerp(successBackground, other.successBackground, t)!,
      warningBackground: Color.lerp(warningBackground, other.warningBackground, t)!,
      dangerBackground: Color.lerp(dangerBackground, other.dangerBackground, t)!,
      infoBackground: Color.lerp(infoBackground, other.infoBackground, t)!,
    );
  }

  static const light = OmniSellerThemeExtension(
    brandOrange: OmniSellerBrand.orange,
    brandOrangeTint: OmniSellerBrand.orangeTint,
    surfaceInset: OmniSellerLightTokens.surfaceInset,
    controlBorder: OmniSellerLightTokens.controlBorder,
    selectedFill: OmniSellerLightTokens.selected,
    selectedText: OmniSellerLightTokens.selectedText,
    successBackground: OmniSellerLightTokens.successBackground,
    warningBackground: OmniSellerLightTokens.warningBackground,
    dangerBackground: OmniSellerLightTokens.dangerBackground,
    infoBackground: OmniSellerLightTokens.infoBackground,
  );

  static const dark = OmniSellerThemeExtension(
    brandOrange: OmniSellerBrand.orange,
    brandOrangeTint: OmniSellerBrand.orangeTint,
    surfaceInset: OmniSellerDarkTokens.surfaceInset,
    controlBorder: OmniSellerDarkTokens.controlBorder,
    selectedFill: OmniSellerDarkTokens.selected,
    selectedText: OmniSellerDarkTokens.selectedText,
    successBackground: OmniSellerDarkTokens.successBackground,
    warningBackground: OmniSellerDarkTokens.warningBackground,
    dangerBackground: OmniSellerDarkTokens.dangerBackground,
    infoBackground: OmniSellerDarkTokens.infoBackground,
  );
}

ThemeData buildAppTheme({
  AppThemeMode mode = AppThemeMode.system,
  Brightness systemBrightness = Brightness.dark,
}) {
  final isLight = mode == AppThemeMode.light || (mode == AppThemeMode.system && systemBrightness == Brightness.light);

  final canvasColor = isLight ? OmniSellerLightTokens.background : OmniSellerDarkTokens.background;
  final surfaceColor = isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surface;
  final primaryColor = isLight ? OmniSellerLightTokens.primary : OmniSellerDarkTokens.primary;
  final textPrimary = isLight ? OmniSellerLightTokens.text : OmniSellerDarkTokens.text;
  final textSecondary = isLight ? OmniSellerLightTokens.textSecondary : OmniSellerDarkTokens.textSecondary;
  final borderColor = isLight ? OmniSellerLightTokens.border : OmniSellerDarkTokens.border;
  final errorColor = isLight ? OmniSellerLightTokens.danger : OmniSellerDarkTokens.danger;

  return ThemeData(
    brightness: isLight ? Brightness.light : Brightness.dark,
    useMaterial3: true,
    scaffoldBackgroundColor: canvasColor,
    colorScheme: isLight
        ? ColorScheme.light(
            primary: primaryColor,
            secondary: OmniSellerBrand.orange,
            surface: surfaceColor,
            error: errorColor,
            onPrimary: OmniSellerLightTokens.onPrimary,
            onSurface: textPrimary,
          )
        : ColorScheme.dark(
            primary: primaryColor,
            secondary: OmniSellerBrand.orange,
            surface: surfaceColor,
            error: errorColor,
            onPrimary: OmniSellerDarkTokens.onPrimary,
            onSurface: textPrimary,
          ),
    extensions: [
      isLight ? OmniSellerThemeExtension.light : OmniSellerThemeExtension.dark,
    ],
    textTheme: TextTheme(
      headlineLarge: TextStyle(
        color: textPrimary,
        fontSize: 22,
        fontWeight: FontWeight.w700,
        letterSpacing: -0.4,
      ),
      headlineSmall: TextStyle(
        color: textPrimary,
        fontSize: 16,
        fontWeight: FontWeight.w600,
        letterSpacing: -0.2,
      ),
      titleMedium: TextStyle(
        color: textPrimary,
        fontSize: 13.5,
        fontWeight: FontWeight.w600,
      ),
      bodyMedium: TextStyle(
        color: textSecondary,
        fontSize: 12.5,
        height: 1.45,
      ),
      labelLarge: TextStyle(
        color: textPrimary,
        fontSize: 12.5,
        fontWeight: FontWeight.w600,
      ),
    ),
    scrollbarTheme: ScrollbarThemeData(
      thumbColor: WidgetStateProperty.all(
        primaryColor.withValues(alpha: 0.3),
      ),
      radius: const Radius.circular(6),
    ),
    iconButtonTheme: IconButtonThemeData(
      style: ButtonStyle(
        foregroundColor: WidgetStateProperty.all(textSecondary),
        backgroundColor: WidgetStateProperty.resolveWith(
          (states) => states.contains(WidgetState.hovered)
              ? (isLight ? const Color(0xFFF1F3F5) : const Color(0xFF292C33))
              : Colors.transparent,
        ),
        shape: WidgetStateProperty.all(
          RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: ButtonStyle(
        foregroundColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.disabled)) {
            return isLight ? OmniSellerLightTokens.textMuted : OmniSellerDarkTokens.textMuted;
          }
          return textPrimary;
        }),
        backgroundColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.hovered)) {
            return isLight ? const Color(0xFFF8F9FA) : const Color(0xFF2A2E35);
          }
          return surfaceColor;
        }),
        side: WidgetStateProperty.all(
          BorderSide(color: borderColor, width: 1.0),
        ),
        textStyle: WidgetStateProperty.all(
          const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
        ),
        shape: WidgetStateProperty.all(
          RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: ButtonStyle(
        foregroundColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.disabled)) return Colors.white54;
          return Colors.white;
        }),
        backgroundColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.disabled)) return primaryColor.withValues(alpha: 0.4);
          if (states.contains(WidgetState.hovered)) {
            return isLight ? OmniSellerLightTokens.primaryHover : OmniSellerBrand.orangeHover;
          }
          return primaryColor;
        }),
        textStyle: WidgetStateProperty.all(
          const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
        ),
        elevation: WidgetStateProperty.all(0.0),
        shape: WidgetStateProperty.all(
          RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: isLight ? OmniSellerLightTokens.surface : OmniSellerDarkTokens.surfaceInset,
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: BorderSide(color: borderColor),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: BorderSide(color: borderColor),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: BorderSide(
          color: primaryColor,
          width: 1.5,
        ),
      ),
    ),
    cardTheme: CardThemeData(
      color: surfaceColor,
      surfaceTintColor: Colors.transparent,
      elevation: 0.0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(8),
        side: BorderSide(color: borderColor, width: 1.0),
      ),
    ),
    popupMenuTheme: PopupMenuThemeData(
      color: surfaceColor,
      surfaceTintColor: Colors.transparent,
      elevation: 3.0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(8),
        side: BorderSide(color: borderColor),
      ),
      textStyle: TextStyle(
        color: textPrimary,
        fontSize: 13,
        fontWeight: FontWeight.w500,
      ),
    ),
    tabBarTheme: TabBarThemeData(
      labelColor: primaryColor,
      unselectedLabelColor: textSecondary,
      indicatorColor: OmniSellerBrand.orange,
      dividerColor: borderColor,
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: surfaceColor,
      surfaceTintColor: Colors.transparent,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: borderColor),
      ),
      titleTextStyle: TextStyle(
        color: textPrimary,
        fontSize: 17,
        fontWeight: FontWeight.w700,
      ),
      contentTextStyle: TextStyle(
        color: textSecondary,
        fontSize: 13,
        height: 1.45,
      ),
    ),
  );
}
