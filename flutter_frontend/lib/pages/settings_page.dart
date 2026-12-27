import 'package:file_picker/file_picker.dart';

import 'package:flutter/material.dart';



import '../theme/app_theme.dart';

import '../widgets/app_dropdown.dart';

import '../widgets/glass_card.dart';



part 'settings_sections.dart';

typedef SaveSettings =

    Future<bool> Function(Map<String, dynamic> settings, {String? aiApiKey});






class SettingsPage extends StatefulWidget {

  const SettingsPage({

    super.key,

    required this.settings,

    required this.busy,

    required this.message,

    required this.onSave,

    required this.onTestAi,

    required this.onTestTts,

    this.onTestWebhooks,

    this.onGetFingerprint,

    this.onRotateFingerprint,

    this.onThemeModeChanged,

    this.onSelfHeal,

  });



  final ValueChanged<AppThemeMode>? onThemeModeChanged;



  final Map<String, dynamic> settings;

  final bool busy;

  final String message;

  final SaveSettings onSave;

  final Future<bool> Function() onTestAi;

  final Future<bool> Function([int? volume]) onTestTts;

  final Future<Map<String, dynamic>> Function({

    required String telegramToken,

    required String telegramChatId,

    required String discordUrl,

  })? onTestWebhooks;

  final Future<Map<String, dynamic>> Function()? onGetFingerprint;

  final Future<Map<String, dynamic>> Function([String accountId])? onRotateFingerprint;

  final Future<Map<String, dynamic>?> Function()? onSelfHeal;



  @override

  State<SettingsPage> createState() => _SettingsPageState();

}



class _SettingsPageState extends State<SettingsPage> {

  late TextEditingController chrome;

  late TextEditingController edge;

  late TextEditingController customBrowser;

  late TextEditingController maxActions;

  late TextEditingController aiModel;

  late TextEditingController aiKey;

  late TextEditingController telegramToken;

  late TextEditingController telegramChatId;

  late TextEditingController discordWebhook;



  late double publishDelay;

  late double voiceVolume;

  late bool resourceAware;

  late bool evidence;

  late bool voice;

  late bool voiceErrors;

  late bool voiceWarnings;

  late bool voiceCompletion;

  late bool aiEnabled;

  late bool rotateFingerprint;

  late String executionMode;

  late String publishStrategy;

  late String aiProvider;

  late String themeMode;

  bool testingAi = false;

  bool runningSelfHeal = false;

  bool testingTts = false;



  @override

  void initState() {

    super.initState();

    chrome = TextEditingController(

      text: _text('custom_chrome_path', _text('chrome_path')),

    );

    edge = TextEditingController(

      text: _text('custom_edge_path', _text('edge_path')),

    );

    customBrowser = TextEditingController(

      text: _text('custom_chromium_path', _text('custom_ixbrowser_path')),

    );

    maxActions = TextEditingController(

      text: '${_number('automation_max_actions', 20).round()}',

    );

    telegramToken = TextEditingController(

      text: _text('telegram_bot_token'),

    );

    telegramChatId = TextEditingController(

      text: _text('telegram_chat_id'),

    );

    discordWebhook = TextEditingController(

      text: _text('discord_webhook_url'),

    );

    aiProvider = _text('ai_provider', 'gemini');

    aiModel = TextEditingController(

      text: _text(

        'ai_model',

        aiProvider == 'gemini' ? 'gemini-flash-latest' : 'gpt-4o-mini',

      ),

    );

    aiKey = TextEditingController();

    publishDelay = _number('batch_delay_seconds', 0.0).clamp(0.0, 2.0);

    voiceVolume = _number('voice_volume', 80).clamp(0, 100);

    resourceAware = _bool('resource_aware_parallelism', true);

    evidence = _bool('capture_automation_evidence', true);

    voice = _bool('voice_alerts', true);

    voiceErrors = _bool('voice_errors', true);

    voiceWarnings = _bool('voice_warnings', true);

    voiceCompletion = _bool('voice_completion', true);

    aiEnabled = _bool('ai_enabled', false);

    rotateFingerprint = _bool('rotate_fingerprint_per_run', false);

    executionMode = _text('automation_execution_mode', 'DRAFT_PUBLISH');

    publishStrategy = _text('publish_strategy', 'batch');

    themeMode = _text('theme_mode', 'system');

    _loadActiveFingerprint();

  }

  @override
  void didUpdateWidget(covariant SettingsPage oldWidget) {
    super.didUpdateWidget(oldWidget);
    final incomingTheme = _text('theme_mode', '');
    if (incomingTheme.isNotEmpty && incomingTheme != themeMode) {
      themeMode = incomingTheme;
    }
  }



  bool testingWebhooks = false;

  String webhookTestStatus = '';

  Map<String, dynamic>? activeFingerprint;

  bool loadingFingerprint = false;



  Future<void> _loadActiveFingerprint() async {

    if (widget.onGetFingerprint == null) return;

    try {

      final res = await widget.onGetFingerprint!();

      if (res['ok'] == true && res['fingerprint'] is Map && mounted) {

        setState(() {

          activeFingerprint = Map<String, dynamic>.from(res['fingerprint'] as Map);

        });

      }

    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Could not load browser fingerprint: $e'),
            backgroundColor: AppColors.danger,
          ),
        );
      }
    }

  }



  Future<void> _handleRotateFingerprint() async {

    if (widget.onRotateFingerprint == null) return;

    setState(() => loadingFingerprint = true);

    try {

      final res = await widget.onRotateFingerprint!();

      if (res['ok'] == true && res['fingerprint'] is Map && mounted) {

        setState(() {

          activeFingerprint = Map<String, dynamic>.from(res['fingerprint'] as Map);

        });

        ScaffoldMessenger.of(context).showSnackBar(

          const SnackBar(

            content: Text('Synthetic Hardware Fingerprint rotated and saved! (New WebGL, Canvas & Audio Noise)'),

            backgroundColor: AppColors.success,

          ),

        );

      }

    } catch (e) {

      if (mounted) {

        ScaffoldMessenger.of(context).showSnackBar(

          SnackBar(

            content: Text('Failed to rotate fingerprint: $e'),

            backgroundColor: AppColors.danger,

          ),

        );

      }

    } finally {

      if (mounted) setState(() => loadingFingerprint = false);

    }

  }



  Future<void> _handleTestWebhooks() async {

    final tg = telegramToken.text.trim();

    final chat = telegramChatId.text.trim();

    final dc = discordWebhook.text.trim();

    if (tg.isEmpty && dc.isEmpty) {

      ScaffoldMessenger.of(context).showSnackBar(

        const SnackBar(

          content: Text('Please enter Telegram Bot credentials or a Discord Webhook URL first.'),

          backgroundColor: AppColors.warning,

        ),

      );

      return;

    }

    setState(() {

      testingWebhooks = true;

      webhookTestStatus = 'Dispatching test alerts…';

    });

    try {

      if (widget.onTestWebhooks != null) {

        final res = await widget.onTestWebhooks!(

          telegramToken: tg,

          telegramChatId: chat,

          discordUrl: dc,

        );

        final tgOk = res['telegram']?['ok'] == true;

        final dcOk = res['discord']?['ok'] == true;

        final parts = <String>[];

        if (tg.isNotEmpty) parts.add(tgOk ? 'Telegram: Sent' : 'Telegram: Failed');

        if (dc.isNotEmpty) parts.add(dcOk ? 'Discord: Sent' : 'Discord: Failed');

        final summary = parts.join(' | ');

        if (mounted) {

          setState(() => webhookTestStatus = summary);

          ScaffoldMessenger.of(context).showSnackBar(

            SnackBar(

              content: Text(res['ok'] == true ? 'Alerts dispatched successfully! $summary' : 'Webhook alert failed: $summary'),

              backgroundColor: res['ok'] == true ? AppColors.success : AppColors.danger,

            ),

          );

        }

      }

    } catch (e) {

      if (mounted) {

        setState(() => webhookTestStatus = 'Error: $e');

        ScaffoldMessenger.of(context).showSnackBar(

          SnackBar(content: Text('Webhook test failed: $e'), backgroundColor: AppColors.danger),

        );

      }

    } finally {

      if (mounted) setState(() => testingWebhooks = false);

    }

  }



  @override

  void dispose() {

    for (final controller in [

      chrome,

      edge,

      customBrowser,

      maxActions,

      aiModel,

      aiKey,

      telegramToken,

      telegramChatId,

      discordWebhook,

    ]) {

      controller.dispose();

    }

    super.dispose();

  }





  void _triggerAutoSave() {

    widget.onSave({

      'custom_chrome_path': chrome.text.trim(),

      'custom_edge_path': edge.text.trim(),

      'custom_chromium_path': customBrowser.text.trim(),

      'batch_delay_seconds': publishDelay,

      'automation_max_actions': int.tryParse(maxActions.text) ?? 20,

      'automation_execution_mode': executionMode,

      'publish_strategy': publishStrategy,

      'theme_mode': themeMode,

      'resource_aware_parallelism': resourceAware,

      'capture_automation_evidence': evidence,

      'voice_alerts': voice,

      'voice_errors': voiceErrors,

      'voice_warnings': voiceWarnings,

      'voice_completion': voiceCompletion,

      'voice_volume': voiceVolume.round(),

      'ai_enabled': aiEnabled,

      'ai_provider': aiProvider,

      'ai_model': aiModel.text.trim(),

      'rotate_fingerprint_per_run': rotateFingerprint,

      'telegram_bot_token': telegramToken.text.trim(),

      'telegram_chat_id': telegramChatId.text.trim(),

      'discord_webhook_url': discordWebhook.text.trim(),

    }, aiApiKey: aiKey.text.trim().isNotEmpty ? aiKey.text.trim() : null);

  }



  Future<void> _save() async {

    final ok = await widget.onSave({

      'custom_chrome_path': chrome.text.trim(),

      'custom_edge_path': edge.text.trim(),

      'custom_chromium_path': customBrowser.text.trim(),

      'batch_delay_seconds': publishDelay,

      'automation_max_actions': int.tryParse(maxActions.text) ?? 20,

      'automation_execution_mode': executionMode,

      'publish_strategy': publishStrategy,

      'theme_mode': themeMode,

      'resource_aware_parallelism': resourceAware,

      'capture_automation_evidence': evidence,

      'voice_alerts': voice,

      'voice_errors': voiceErrors,

      'voice_warnings': voiceWarnings,

      'voice_completion': voiceCompletion,

      'voice_volume': voiceVolume.round(),

      'ai_enabled': aiEnabled,

      'ai_provider': aiProvider,

      'ai_model': aiModel.text.trim(),

      'rotate_fingerprint_per_run': rotateFingerprint,

      'telegram_bot_token': telegramToken.text.trim(),

      'telegram_chat_id': telegramChatId.text.trim(),

      'discord_webhook_url': discordWebhook.text.trim(),

    }, aiApiKey: aiKey.text.trim().isNotEmpty ? aiKey.text.trim() : null);

    if (mounted) {

      ScaffoldMessenger.of(context).showSnackBar(

        SnackBar(

          content: Text(ok ? 'Settings saved.' : widget.message),

          backgroundColor: ok ? AppColors.success : AppColors.danger,

        ),

      );

    }

  }



  Future<void> _handleTestAi() async {

    final enteredKey = aiKey.text.trim();

    if (enteredKey.isNotEmpty || aiModel.text.trim().isNotEmpty) {

      await widget.onSave({

        'ai_provider': aiProvider,

        'ai_model': aiModel.text.trim(),

      }, aiApiKey: enteredKey.isNotEmpty ? enteredKey : null);

    }

    setState(() => testingAi = true);

    try {

      final ok = await widget.onTestAi();

      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(

        SnackBar(

          content: Text(widget.message),

          backgroundColor: ok ? AppColors.success : AppColors.danger,

        ),

      );

    } finally {

      if (mounted) setState(() => testingAi = false);

    }

  }



  Future<void> _handleTestTts() async {

    setState(() => testingTts = true);

    try {

      final ok = await widget.onTestTts(voiceVolume.round());

      if (!mounted) return;

      ScaffoldMessenger.of(

        context,

      ).showSnackBar(

        SnackBar(

          content: Text(widget.message),

          backgroundColor: ok ? AppColors.success : AppColors.danger,

        ),

      );

    } finally {

      if (mounted) setState(() => testingTts = false);

    }

  }



  Future<void> _pickBrowserExecutable(TextEditingController controller) async {

    final result = await FilePicker.pickFiles(

      type: FileType.custom,

      allowedExtensions: const ['exe', 'bat', 'cmd'],

      dialogTitle: 'Select Browser Executable (chrome.exe / msedge.exe)',

    );

    if (result.isNotEmpty && result.first.path != null) {

      setState(() {

        controller.text = result.first.path!;

      });

    }

  }



  String _text(String key, [String fallback = '']) =>

      (widget.settings[key] ?? fallback).toString();



  double _number(String key, [double fallback = 0]) =>

      (widget.settings[key] as num?)?.toDouble() ?? fallback;



  bool _bool(String key, [bool fallback = false]) =>

      widget.settings[key] == true || (widget.settings[key] == null && fallback);



  @override

  Widget build(BuildContext context) {

    return SingleChildScrollView(

      padding: const EdgeInsets.all(26),

      child: Column(

        crossAxisAlignment: CrossAxisAlignment.start,

        children: [

          Wrap(

            spacing: 16,

            runSpacing: 12,

            crossAxisAlignment: WrapCrossAlignment.center,

            alignment: WrapAlignment.spaceBetween,

            children: [

              Column(

                crossAxisAlignment: CrossAxisAlignment.start,

                children: [

                  Text(

                    'Settings & Configuration',

                    style: Theme.of(context).textTheme.headlineLarge,

                  ),

                  const SizedBox(height: 7),

                  const Text(

                    'Configure runtime performance, voice alerts, AI API keys, and browser paths.',

                  ),

                ],

              ),

              FilledButton.icon(

                onPressed: widget.busy ? null : _save,

                icon: const Icon(Icons.save_rounded, size: 18),

                label: const Text('Save settings'),

              ),

            ],

          ),

          const SizedBox(height: 20),

          LayoutBuilder(

            builder: (context, constraints) {

              final twoCol = constraints.maxWidth >= 920;

              if (twoCol) {

                return Row(

                  crossAxisAlignment: CrossAxisAlignment.start,

                  children: [

                    Expanded(

                      child: Column(

                        children: [

                          _themeCard(),

                          const SizedBox(height: 16),

                          _browserCard(),

                          const SizedBox(height: 16),

                          _fingerprintStudioCard(),

                          const SizedBox(height: 16),

                          _voiceCard(),

                        ],

                      ),

                    ),

                    const SizedBox(width: 16),

                    Expanded(

                      child: Column(

                        children: [

                          _aiCard(),

                          const SizedBox(height: 16),

                          _automationCard(),

                          const SizedBox(height: 16),

                          _webhookCard(),

                          const SizedBox(height: 16),

                          _selfHealingCard(),

                        ],

                      ),

                    ),

                  ],

                );

              }



              return Column(

                children: [

                  _themeCard(),

                  const SizedBox(height: 16),

                  _browserCard(),

                  const SizedBox(height: 16),

                  _fingerprintStudioCard(),

                  const SizedBox(height: 16),

                  _aiCard(),

                  const SizedBox(height: 16),

                  _automationCard(),

                  const SizedBox(height: 16),

                  _webhookCard(),

                  const SizedBox(height: 16),

                  _selfHealingCard(),

                  const SizedBox(height: 16),

                  _voiceCard(),

                ],

              );

            },

          ),

        ],

      ),

    );

  }



  void _update(VoidCallback change) => setState(change);

  void _handleSelfHeal() async {

    if (widget.onSelfHeal == null) return;

    setState(() => runningSelfHeal = true);

    final scaffoldMessenger = ScaffoldMessenger.of(context);

    try {

      final report = await widget.onSelfHeal!();

      if (!mounted) return;

      if (report == null || report['ok'] != true) {

        scaffoldMessenger.showSnackBar(

          const SnackBar(

            content: Text('Self-healing failed or encountered an issue.'),

            backgroundColor: AppColors.danger,

          ),

        );

        return;

      }



      final checks = (report['checks'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();

      final summary = report['summary'] as String? ?? 'System successfully healed.';



      showDialog(

        context: context,

        builder: (ctx) => AlertDialog(
          title: Row(

            children: [

              const Icon(Icons.verified_rounded, color: AppColors.success, size: 24),

              const SizedBox(width: 10),

              const Text(

                'System Self-Healing Report',

                style: TextStyle(fontSize: 17, fontWeight: FontWeight.w900),

              ),

            ],

          ),

          content: SizedBox(

            width: 520,

            child: Column(

              mainAxisSize: MainAxisSize.min,

              crossAxisAlignment: CrossAxisAlignment.start,

              children: [

                Text(

                  summary,

                  style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),

                ),

                const SizedBox(height: 16),

                const Divider(height: 1, color: AppColors.border),

                const SizedBox(height: 12),

                for (final check in checks) ...[

                  Padding(

                    padding: const EdgeInsets.symmetric(vertical: 4),

                    child: Row(

                      crossAxisAlignment: CrossAxisAlignment.start,

                      children: [

                        Icon(

                          check['status'] == 'passed'

                              ? Icons.check_circle_rounded

                              : Icons.warning_rounded,

                          size: 16,

                          color: check['status'] == 'passed'

                              ? AppColors.success

                              : AppColors.warning,

                        ),

                        const SizedBox(width: 8),

                        Expanded(

                          child: Column(

                            crossAxisAlignment: CrossAxisAlignment.start,

                            children: [

                              Text(

                                check['name'] as String? ?? 'Diagnostic Check',

                                style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12),

                              ),

                              Text(

                                check['message'] as String? ?? '',

                                style: TextStyle(color: AppColors.textMuted, fontSize: 11),

                              ),

                            ],

                          ),

                        ),

                      ],

                    ),

                  ),

                ],

              ],

            ),

          ),

          actions: [

            FilledButton(

              onPressed: () => Navigator.of(ctx).pop(),

              child: const Text('Done'),

            ),

          ],

        ),

      );

    } finally {

      if (mounted) setState(() => runningSelfHeal = false);

    }

  }


}



