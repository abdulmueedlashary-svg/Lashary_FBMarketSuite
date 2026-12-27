pragma Singleton
import QtQuick 2.15

QtObject {
    property string mode: "DARK"
    property bool light: mode === "LIGHT"
    property bool azure: mode === "AZURE"
    property bool reducedMotion: false
    property string visualQuality: "AUTO"

    readonly property bool performanceQuality: visualQuality === "PERFORMANCE"
    readonly property bool highestQuality: visualQuality === "HIGHEST"
    readonly property real qualityGlowOpacity: performanceQuality ? .15 : highestQuality ? .65 : .40
    readonly property real qualityShadowOpacity: performanceQuality ? .30 : highestQuality ? .85 : .60
    readonly property real qualityAccentOpacity: performanceQuality ? .05 : highestQuality ? .15 : .09
    readonly property real qualityAnimationScale: performanceQuality ? .72 : 1.0

    // Background & surface palettes
    readonly property color background: light ? "#F1F5F9" : (azure ? "#050C18" : "#0A0D14")
    readonly property color backgroundSecondary: light ? "#E2E8F0" : (azure ? "#091322" : "#0F141F")
    readonly property color surface: light ? "#FFFFFF" : (azure ? "#B80E1C30" : "#B8141A26")
    readonly property color surfaceSecondary: light ? "#F8FAFC" : (azure ? "#B413243C" : "#B41A2232")
    readonly property color surfaceElevated: light ? "#FFFFFF" : (azure ? "#ED162B48" : "#ED1F293D")
    readonly property color surfaceHover: light ? "#E2E8F0" : (azure ? "#1B3354" : "#243046")
    readonly property color surfacePressed: light ? "#CBD5E1" : (azure ? "#142742" : "#1B2436")

    // Brand & Primary Accents
    readonly property color primary: azure ? "#0EA5E9" : "#3B82F6"
    readonly property color primaryHover: azure ? "#38BDF8" : "#60A5FA"
    readonly property color primaryPressed: azure ? "#0284C7" : "#2563EB"
    readonly property color accent: azure ? "#0284C7" : "#6366F1"
    readonly property color accentSecondary: azure ? "#38BDF8" : "#818CF8"
    readonly property color cyan: "#38BDF8"

    // High-contrast Typography
    readonly property color textPrimary: light ? "#0F172A" : "#F8FAFC"
    readonly property color textSecondary: light ? "#475569" : "#94A3B8"
    readonly property color textMuted: light ? "#64748B" : "#64748B"
    readonly property color textOnBrand: "#FFFFFF"

    // Refined Borders & Dividers
    readonly property color border: light ? "#CBD5E1" : (azure ? "#263E5E" : "#1E293B")
    readonly property color borderStrong: light ? "#94A3B8" : (azure ? "#385984" : "#334155")
    readonly property color divider: light ? "#E2E8F0" : (azure ? "#1A2C44" : "#1E293B")
    readonly property color focus: azure ? "#38BDF8" : "#60A5FA"
    readonly property color textShadow: "#80000000"

    // Input Fields & Controls
    readonly property color inputBackground: light ? "#FFFFFF" : (azure ? "#0C182B" : "#111622")
    readonly property color inputBackgroundHover: light ? "#F8FAFC" : (azure ? "#102038" : "#161D2B")
    readonly property color inputBackgroundFocus: light ? "#FFFFFF" : (azure ? "#0E1D33" : "#131926")
    readonly property color inputBorder: light ? "#CBD5E1" : (azure ? "#263E5E" : "#1E293B")
    readonly property color inputBorderHover: light ? "#94A3B8" : (azure ? "#385984" : "#334155")
    readonly property color inputBorderFocus: azure ? "#38BDF8" : "#60A5FA"
    readonly property color inputText: light ? "#0F172A" : "#F8FAFC"
    readonly property color inputPlaceholder: light ? "#94A3B8" : "#64748B"
    readonly property color inputSelection: azure ? "#2038BDF8" : "#203B82F6"

    // Semantic Status Colors
    readonly property color success: "#10B981"
    readonly property color warning: "#F59E0B"
    readonly property color danger: "#EF4444"
    readonly property color info: "#0EA5E9"
    readonly property color restriction: "#F59E0B"
    readonly property color warningSurface: light ? "#FEF3C7" : "#372305"
    readonly property color operationalSurface: light ? "#EFF6FF" : (azure ? "#0C233C" : "#111C30")

    // Cohesive Glass Panels & Popups
    readonly property color glassWorkspace: light ? "#FAFBFD" : (azure ? "#D8091424" : "#D40C101B")
    readonly property color glassNavigation: light ? "#F1F5F9" : (azure ? "#C00B1728" : "#BC0F1420")
    readonly property color glassCard: light ? "#FFFFFF" : (azure ? "#C8102036" : "#BF151C2B")
    readonly property color glassInteractive: light ? "#FFFFFF" : (azure ? "#D0152945" : "#CB1B2436")
    readonly property color glassPopup: light ? "#FFFFFF" : (azure ? "#F013233A" : "#EB161E2E")
    readonly property color glassDialog: light ? "#FFFFFF" : (azure ? "#FA101E32" : "#F5121826")
    readonly property color glassHighlight: light ? "#40FFFFFF" : (azure ? "#1F38BDF8" : "#18FFFFFF")
    readonly property color glassShadow: light ? "#1A0F172A" : (azure ? "#8002060C" : "#90000000")
    readonly property color scrim: light ? "#800F172A" : "#B0000000"
    readonly property color overlay: scrim

    // Spacing & Radii
    readonly property int radiusSmall: 8
    readonly property int radius: 12
    readonly property int buttonRadius: 10
    readonly property int radiusLarge: 16
    readonly property int radiusPanel: 18
    readonly property int radiusWorkspace: 20
    readonly property int fast: reducedMotion ? 0 : Math.round(110 * qualityAnimationScale)
    readonly property int normal: reducedMotion ? 0 : Math.round(190 * qualityAnimationScale)
    readonly property int slow: reducedMotion ? 0 : Math.round(240 * qualityAnimationScale)
}
