import 'dart:async';

import 'package:flutter/material.dart';

import 'package:flutter/services.dart';

import '../models/app_snapshot.dart';

import '../services/backend_service.dart';

import '../pages/accounts_page.dart';

import '../pages/analytics_page.dart';

import '../pages/campaigns_page.dart';

import '../pages/dashboard_page.dart';

import '../pages/diagnostics_page.dart';

import '../pages/inventory_page.dart';

import '../pages/item_listings_page.dart';

import '../pages/jobs_page.dart';

import '../pages/maintenance_page.dart';

import '../pages/settings_page.dart';

import '../pages/sign_in_page.dart';

import '../pages/activation_pending_page.dart';

import '../pages/device_approval_page.dart';

import '../pages/account_status_pages.dart';

import '../pages/specialized_listings_page.dart';

import '../pages/support_pages.dart';

import '../pages/scrape_data_page.dart';

import '../pages/engagement_page.dart';

import '../pages/warmup_page.dart';

import '../pages/auto_reply_page.dart';

import '../pages/seller_tools_page.dart';
import '../widgets/legal_eula_modal.dart';
import '../services/telemetry_service.dart';

import '../pages/fb_id_creation_page.dart';

import '../pages/auto_clicker_page.dart';

import '../pages/sms_verification_page.dart';
import '../pages/pay_per_call_page.dart';

import '../pages/group_suite_page.dart';

import '../pages/ai_video_studio_page.dart';

import '../constants/app_nav_routes.dart';
import '../constants/app_strings.dart';

import '../services/url_launcher_service.dart';

import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';

import '../widgets/ambient_background.dart';

import '../widgets/account_timer_badge.dart';

import '../widgets/contact_support_dialog.dart';

import '../widgets/diagnostic_error_dialog.dart';

import '../widgets/automation_completion_dialog.dart';

import '../widgets/command_palette_dialog.dart';

import '../widgets/glass_card.dart';

import '../widgets/sms_verification_settings_dialog.dart';

import '../widgets/user_profile_dialog.dart';

part 'app_controller.dart';
part 'app_shell.dart';
part 'sidebar_nav.dart';
part 'top_bar.dart';
part 'page_router.dart';

class LasharyApp extends StatefulWidget {
  const LasharyApp({
    super.key,

    this.backend,

    this.refreshInterval = const Duration(seconds: 5),
  });

  final BackendClient? backend;

  final Duration? refreshInterval;

  @override
  State<LasharyApp> createState() => _LasharyAppState();
}

class _LasharyAppState extends State<LasharyApp> with WidgetsBindingObserver {
  late final AppController controller;

  @override
  void initState() {
    super.initState();

    WidgetsBinding.instance.addObserver(this);
    TelemetryClient.instance.initialize(widget.backend ?? BackendService());

    controller = AppController(
      widget.backend ?? BackendService(),

      refreshInterval: widget.refreshInterval,
    )..initialize();

    if (kDiagnosticTester) {
      controller.onHandledDiagnosticError = () {
        if (!mounted) return;

        DiagnosticErrorDialog.show(
          context,

          onOpenWhatsApp: () => UrlLauncherService.openWhatsApp(
            DiagnosticErrorDialog.supportWhatsAppNumber,

            text: DiagnosticErrorDialog.supportMessage,
          ),

          onOpenFolder: () => controller.openTestReportFolder(),
        );
      };

      final originalOnError = FlutterError.onError;

      FlutterError.onError = (details) {
        try {
          controller.backend.logSemanticAction(
            'Uncaught Framework Error',

            category: 'flutter_error',

            details: {
              'exception': details.exception.runtimeType.toString(),

              'summary': details.exceptionAsString().split('\n').first,
            },
          );
        } catch (_) {}

        originalOnError?.call(details);
      };
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.detached) {
      controller.backend.close();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);

    controller.backend.close();

    controller.dispose();

    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: controller,

    builder: (context, _) {
      Widget body;

      String pageKey = 'loading';

      final auth = controller.snapshot?.auth;

      final contact = controller.snapshot?.contact;

      if (controller.snapshot == null) {
        body = _StartupLoadingScreen(
          error: controller.error,

          onRetry: () => controller.refresh(),
        );

        pageKey = 'loading';
      } else if (!controller.isAuthenticated || auth == null) {
        body = SignInPage(
          onSignIn: controller.signIn,

          onSignUp: controller.signUp,

          onSignInWithGoogle: controller.signInWithGoogle,

          busy: controller.commandBusy,

          initialErrorMessage: controller.commandMessage,
        );

        pageKey = 'sign_in';
      } else if (auth.isSuspended) {
        body = AccountSuspendedPage(
          user: auth,

          contact: contact,

          onSignOut: controller.signOut,

          onRefresh: controller.refreshAccountStatus,
        );

        pageKey = 'suspended';
      } else if (auth.isExpired) {
        body = AccountExpiredPage(
          user: auth,

          contact: contact,

          onSignOut: controller.signOut,

          onRefresh: controller.refreshAccountStatus,
        );

        pageKey = 'expired';
      } else if (auth.requiresActivation) {
        body = ActivationPendingPage(
          user: auth,

          contact: contact,

          onRefresh: controller.refreshAccountStatus,

          onSignOut: controller.signOut,

          onSelectPlan: controller.selectPlan,

          onActivateDemo: controller.activateDemo,

          busy: controller.commandBusy,
        );

        pageKey = 'pending_activation';
      } else if (auth.requiresDeviceApproval) {
        body = DeviceApprovalPage(
          user: auth,

          contact: contact,

          onRefresh: controller.refreshAccountStatus,

          onSignOut: controller.signOut,

          busy: controller.commandBusy,
        );

        pageKey = 'device_approval';
      } else if (auth.isAccessAllowed) {
        body = AppShell(controller: controller);

        pageKey = 'app_shell';
      } else {
        body = AccountExpiredPage(
          user: auth,

          contact: contact,

          onSignOut: controller.signOut,

          onRefresh: controller.refresh,
        );

        pageKey = 'expired';
      }

      return MaterialApp(
        title: 'OmniSeller — by Lashary Softwares',

        debugShowCheckedModeBanner: false,

        theme: buildAppTheme(
          mode: controller.themeMode,
          systemBrightness: MediaQuery.platformBrightnessOf(context),
        ),

        home: AnimatedSwitcher(
          duration: const Duration(milliseconds: 220),
          layoutBuilder: (Widget? currentChild, List<Widget> previousChildren) {
            return Stack(
              alignment: Alignment.topLeft,
              children: <Widget>[...previousChildren, ?currentChild],
            );
          },
          child: KeyedSubtree(
            key: ValueKey(pageKey),
            child: SizedBox.expand(child: body),
          ),
        ),
      );
    },
  );
}

class _StartupLoadingScreen extends StatelessWidget {
  const _StartupLoadingScreen({this.error = '', this.onRetry});

  final String error;

  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: AmbientBackground(
        child: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,

            children: [
              Image.asset(
                'assets/brand/app_icon.png',
                width: 84,
                height: 84,
                fit: BoxFit.contain,
              ),
              const SizedBox(height: 24),
              const SizedBox(
                width: 24,
                height: 24,
                child: CircularProgressIndicator(
                  strokeWidth: 2.5,
                  color: OmniSellerBrand.orange,
                ),
              ),
              const SizedBox(height: 16),
              Text(
                error.isNotEmpty
                    ? 'Connecting to OmniSeller Backend... (Retrying)'
                    : 'Connecting to OmniSeller Backend...',
                style: const TextStyle(
                  color: AppColors.textMuted,
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                ),
              ),

              if (error.isNotEmpty && onRetry != null) ...[
                const SizedBox(height: 16),
                FilledButton.icon(
                  onPressed: onRetry,
                  style: FilledButton.styleFrom(
                    backgroundColor: OmniSellerBrand.orange,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 18,
                      vertical: 10,
                    ),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  icon: const Icon(Icons.refresh_rounded, size: 16),
                  label: const Text(
                    'Restart & Reconnect',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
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
