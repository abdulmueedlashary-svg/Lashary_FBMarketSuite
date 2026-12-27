import 'package:flutter/material.dart';

/// The True OmniSeller Design System Tokens
/// Harmonized with Linear / Raycast / Figma Enterprise Standards and the Logo Palette.
abstract final class OmniSellerBrand {
  static const orange = Color(0xFFFF5A1F);       // High-Saturation Enterprise Flame Orange (#FF5A1F)
  static const orangeHover = Color(0xFFFF7038);  // Vivid interactive hover orange (#FF7038)
  static const orangeTint = Color(0xFFFFF1EB);   // Crisp apricot tint for active light nav items & badge fills
  static const orangeBorder = Color(0xFFFFBFA3); // High-saturation border for active light badges
  static const metaBlue = Color(0xFF1877F2);     // Authentic Facebook / Meta Electric Blue (#1877F2)
  static const ivory = Color(0xFFF7F2E9);        // Measured ivory listing cards surface from 3D logo
  static const graphite = Color(0xFF181C24);     // Deep carbon graphite line from 3D logo
}

abstract final class OmniSellerLightTokens {
  // Canvases & Surfaces
  static const background = Color(0xFFF4F6F9);   // Crisp high-contrast daylight slate canvas
  static const sidebar = Color(0xFFEEF2F6);      // Precision docked command rail surface
  static const surface = Color(0xFFFFFFFF);      // Pure high-contrast white card surface
  static const surfaceInset = Color(0xFFF1F5F9); // Recessed control & input well
  static const surfaceHover = Color(0xFFE2E8F0); // Interactive row & card hover state

  // Borders & Dividers
  static const border = Color(0xFFE2E8F0);       // Razor-sharp 1px structural border
  static const controlBorder = Color(0xFFCBD5E1);// Crisp input control border
  static const divider = Color(0xFFE2E8F0);      // Structural separator

  // Typography
  static const text = Color(0xFF0F172A);         // Deep authoritative carbon-slate
  static const textSecondary = Color(0xFF334155);// High-contrast readable slate
  static const textMuted = Color(0xFF64748B);    // Clean muted metadata slate

  // Brand Accents
  static const primary = Color(0xFFAF350E);
  static const onPrimary = Color(0xFFFFFFFF);    // White text on primary
  static const primaryHover = Color(0xFF8E2A0C);
  static const selected = Color(0xFFFFF1EB);     // Crisp active tint
  static const selectedText = Color(0xFFC23A08); // High-saturation deep orange active text
  static const focus = Color(0xFFFF5A1F);        // Focus ring

  // High-Saturation Semantic Status Accents
  static const success = Color(0xFF047653);
  static const successBackground = Color(0xFFECFDF5);
  static const warning = Color(0xFF994810);
  static const warningBackground = Color(0xFFFFFBEB);
  static const danger = Color(0xFFDC2626);       // Vivid Crimson Red
  static const dangerBackground = Color(0xFFFEF2F2);
  static const info = Color(0xFF164BA2);
  static const infoBackground = Color(0xFFEFF6FF);
}

abstract final class OmniSellerDarkTokens {
  // Canvases & Surfaces (Enterprise Carbon Midnight Spec)
  static const background = Color(0xFF090C12);   // Deep Carbon Midnight canvas (#090C12)
  static const sidebar = Color(0xFF06080D);      // Ultra-deep docked command rail (#06080D)
  static const surface = Color(0xFF111621);      // Crisp elevated gunmetal card surface (#111621)
  static const surfaceInset = Color(0xFF171E2C); // Recessed field & control well (#171E2C)
  static const surfaceHover = Color(0xFF1E2738); // Interactive hover state on cards & rows (#1E2738)

  // Borders & Dividers
  static const border = Color(0xFF242E42);       // Defined metallic slate 1px border (#242E42)
  static const controlBorder = Color(0xFF33415C);// High-contrast input control border (#33415C)
  static const divider = Color(0xFF1D2536);      // Structural separator (#1D2536)

  // Typography
  static const text = Color(0xFFF8FAFC);         // Pure high-contrast white text (#F8FAFC)
  static const textSecondary = Color(0xFF94A3B8);// Crisp cool steel text (#94A3B8)
  static const textMuted = Color(0xFFA4B1C5);

  // Brand Accents
  static const primary = Color(0xFFFF5A1F);      // High-saturation Flame Orange (#FF5A1F)
  static const onPrimary = Color(0xFF17100C);
  static const primaryHover = Color(0xFFFF7038); // Vivid hover orange (#FF7038)
  static const selected = Color(0x29FF5A1F);     // 16% saturated flame orange active fill
  static const selectedText = Color(0xFFFF7A45); // Vivid orange active text
  static const focus = Color(0xFFFF5A1F);        // Focus ring

  // High-Saturation Enterprise Semantic Status Accents
  static const success = Color(0xFF10B981);      // High-Saturation Emerald (#10B981)
  static const successBackground = Color(0xFF062E22);
  static const warning = Color(0xFFF59E0B);      // High-Saturation Amber (#F59E0B)
  static const warningBackground = Color(0xFF332106);
  static const danger = Color(0xFFEF4444);       // High-Saturation Crimson (#EF4444)
  static const dangerBackground = Color(0xFF361115);
  static const info = Color(0xFF1877F2);         // Facebook Electric Blue (#1877F2)
  static const infoBackground = Color(0xFF0F2347);
}

/// 8px-based spacing system with 4px intermediate steps
abstract final class OmniSellerSpacing {
  static const double space2 = 2.0;
  static const double space4 = 4.0;
  static const double space8 = 8.0;
  static const double space12 = 12.0;
  static const double space16 = 16.0;
  static const double space20 = 20.0;
  static const double space24 = 24.0;
  static const double space32 = 32.0;
  static const double space40 = 40.0;

  // Component sizing standards
  static const double sidebarItemHeight = 40.0;
  static const double inputHeight = 40.0;
  static const double inputHeightCompact = 34.0;
  static const double buttonHeight = 38.0;
  static const double buttonHeightCompact = 32.0;
  static const double cardRadius = 12.0;
  static const double inputRadius = 8.0;
  static const double modalRadius = 16.0;
}
