# OmniSeller Enterprise Design System Specification

**Version:** 2.0.0  
**Design Philosophy:** Disciplined, technical, and calm commercial desktop design inspired by Linear, Raycast, and Figma.

---

## 1. Core Color Palette Tokens

The design system maintains strict dual-theme compatibility (Linear-Grade Dark Mode + Clean Apple-Grade Light Mode) with semantic mapping.

### Dark Mode Tokens (Linear/Raycast Spec)
```dart
abstract final class OmniSellerDarkTokens {
  // Canvases & Surfaces
  static const background      = Color(0xFF101216); // Deep canvas
  static const sidebar         = Color(0xFF16191F); // Docked technical sidebar
  static const surface         = Color(0xFF20242B); // Elevated card/container
  static const surfaceInset    = Color(0xFF292E36); // Inset field & control background
  static const surfaceHover    = Color(0xFF2C323C); // Hover state on cards

  // Borders & Dividers
  static const border          = Color(0xFF363B45); // 1px structural hairline
  static const controlBorder   = Color(0xFF454B57); // Input/button boundary
  static const divider         = Color(0xFF2B303A); // Subtle separator

  // Brand Accents
  static const primary         = Color(0xFFFF682F); // Official Flame Orange
  static const primaryHover    = Color(0xFFFF8552); // Hover tangerine
  static const onPrimary       = Color(0xFFFFFFFF); // High-contrast text on primary
  static const selected        = Color(0x28FF682F); // 16% tinted selection fill
  static const selectedText    = Color(0xFFFF9566); // Light orange active text
  static const focus           = Color(0xFFFF682F); // Focus ring highlight

  // High-Contrast Neutral Typography
  static const text            = Color(0xFFF5F6F8); // Primary headings & values
  static const textSecondary   = Color(0xFFAAB2BF); // Subheadings & labels
  static const textMuted       = Color(0xFF7A8392); // Metadata, placeholders, icons

  // Semantic Status Accents
  static const success         = Color(0xFF32C48D); // Emerald active status
  static const successBg       = Color(0xFF0F3B2B);
  static const warning         = Color(0xFFE5B65A); // Amber warning
  static const warningBg       = Color(0xFF423314);
  static const danger          = Color(0xFFEC6A76); // Crimson error
  static const dangerBg        = Color(0xFF421A1E);
  static const info            = Color(0xFF76A9EA); // Soft sky blue
  static const infoBg          = Color(0xFF192A45);
}
```

### Light Mode Tokens (Apple/macOS Spec)
```dart
abstract final class OmniSellerLightTokens {
  // Canvases & Surfaces
  static const background      = Color(0xFFF8F9FA); // Off-white clean canvas
  static const sidebar         = Color(0xFFF3F4F6); // Neutral docked sidebar
  static const surface         = Color(0xFFFFFFFF); // Pure software white
  static const surfaceInset    = Color(0xFFF1F3F5); // Inset field & control background
  static const surfaceHover    = Color(0xFFE5E7EB); // Hover state on cards

  // Borders & Dividers
  static const border          = Color(0xFFE5E7EB); // Hairline border
  static const controlBorder   = Color(0xFFD1D5DB); // Input control border
  static const divider         = Color(0xFFE5E7EB); // Subtle separator

  // Brand Accents
  static const primary         = Color(0xFFFF682F); // Official Flame Orange
  static const primaryHover    = Color(0xFFE04E15); // Hover tangerine
  static const onPrimary       = Color(0xFFFFFFFF); // High-contrast text on primary
  static const selected        = Color(0xFFFFF4ED); // Warm 8% apricot tint
  static const selectedText    = Color(0xFFC2410C); // High-contrast deep orange
  static const focus           = Color(0xFFFF682F); // Focus ring highlight

  // High-Contrast Neutral Typography
  static const text            = Color(0xFF111827); // Deep slate headings
  static const textSecondary   = Color(0xFF4B5563); // Clean slate body
  static const textMuted       = Color(0xFF6B7280); // Inactive icons & placeholders

  // Semantic Status Accents
  static const success         = Color(0xFF10B981); // Emerald green
  static const successBg       = Color(0xFFECFDF5);
  static const warning         = Color(0xFFF59E0B); // Amber
  static const warningBg       = Color(0xFFFFFBEB);
  static const danger          = Color(0xFFEF4444); // Crimson red
  static const dangerBg        = Color(0xFFFEF2F2);
  static const info            = Color(0xFF0284C7); // Sky blue
  static const infoBg          = Color(0xFFF0F9FF);
}
```

---

## 2. Spacing & Sizing Scale (8px Grid Architecture)

All components, padding, margins, and elevations follow an 8px grid with 4px intermediate steps:

| Step | Pixel Size | Primary Application |
| :---: | :---: | :--- |
| **`space2`** | `2px` | Hairline gaps, micro-badges |
| **`space4`** | `4px` | Compact tag padding, icon-text gap |
| **`space8`** | `8px` | Standard element gap, chip padding, input vertical padding |
| **`space12`** | `12px` | Card internal gap, toolbar element spacing |
| **`space16`** | `16px` | Standard card padding, modal internal section gap |
| **`space20`** | `20px` | Major section gap, header bottom margin |
| **`space24`** | `24px` | Workspace horizontal margin, page header spacing |
| **`space32`** | `32px` | Large container padding, hero section margin |

### Key Component Dimensions
- **Sidebar Width (Expanded):** `240px`
- **Sidebar Width (Collapsed):** `64px`
- **Sidebar Item Height:** `40px` (with `6px` corner radius)
- **Standard Input Height:** `40px` (Compact: `34px`, Radius: `8px`)
- **Primary Button Height:** `38px` (Compact: `32px`, Radius: `8px`)
- **Card Corner Radius:** `12px` (Outer container: `16px`, Modal: `20px`)

---

## 3. Typography Scale

| Token | Size | Weight | Line Height | Tracking | Application |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`displayHeading`** | `24px` | `w700` | `1.25` | `-0.5px` | Primary page title |
| **`sectionHeading`** | `18px` | `w600` | `1.30` | `-0.3px` | Section titles, modal headers |
| **`cardHeading`** | `15px` | `w600` | `1.35` | `-0.2px` | Card headers, table headings |
| **`bodyPrimary`** | `14px` | `w400` / `w500` | `1.45` | `0px` | Standard content, table cells |
| **`bodySecondary`** | `13px` | `w400` / `w500` | `1.40` | `0px` | Secondary text, helper notes |
| **`label`** | `12px` | `w600` | `1.30` | `0.1px` | Input labels, table column headers |
| **`microcopy`** | `11px` | `w500` / `w700` | `1.20` | `0.2px` | Timestamps, status pills, counts |

---

## 4. Accessibility & Contrast Verification (WCAG 2.2 AA)

1. **Text Contrast Ratios:**
   - Dark Mode: `#F5F6F8` on `#101216` canvas provides a **16.5:1** contrast ratio (Exceeds WCAG AAA requirement of 7:1).
   - Light Mode: `#111827` on `#FFFFFF` surface provides a **16.1:1** contrast ratio.
   - Secondary text `#AAB2BF` on `#20242B` provides **5.6:1** (Exceeds WCAG AA 4.5:1).
2. **Interactive Affordances:**
   - Active routes feature a dual indicator: an elevated filled pill background (`OmniSellerDarkTokens.selected`) + high-contrast text (`#FF9566` / `#FC5C20`), avoiding color-only status representation.
   - Focus rings: 2px solid `#FF682F` outline with 2px offset on all keyboard-navigable controls.
   - Reduced Motion: Micro-interactions default to `120ms` ease-out transitions and respect Windows system `prefers-reduced-motion` settings.
