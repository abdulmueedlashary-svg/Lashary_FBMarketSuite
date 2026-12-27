part of 'settings_page.dart';

extension _SettingsSections on _SettingsPageState {
  Widget _automationCard() => GlassCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,

      children: [
        const _Heading(icon: Icons.speed_rounded, title: 'Automation & Pacing'),

        const SizedBox(height: 14),

        AppDropdown<String>(
          label: 'Default Execution Mode',

          value: executionMode,

          items: const [
            DropdownItem(
              value: 'DRAFT_PUBLISH',

              label: 'Full Automatic Draft Publish',
            ),

            DropdownItem(value: 'AUTOMATIC', label: 'Direct Automatic Publish'),

            DropdownItem(value: 'DRAFTS', label: 'Drafts Only (No Publish)'),

            DropdownItem(
              value: 'REVIEW',

              label: 'Interactive Review & Manual Publish',
            ),

            DropdownItem(
              value: 'DRY_RUN',

              label: 'Dry Run Diagnostic Simulation',
            ),
          ],

          onChanged: (v) {
            _update(() => executionMode = v ?? executionMode);

            _triggerAutoSave();
          },
        ),

        const SizedBox(height: 12),

        AppDropdown<String>(
          label: 'Publish Strategy',

          value: publishStrategy,

          items: const [
            DropdownItem(
              value: 'batch',

              label: 'Fast Batch Publication (Parallel)',
            ),

            DropdownItem(
              value: 'sequential',

              label: 'Sequential High-Safety Publication',
            ),
          ],

          onChanged: (v) {
            _update(() => publishStrategy = v ?? publishStrategy);
            _triggerAutoSave();
          },
        ),

        const SizedBox(height: 12),

        TextField(
          controller: maxActions,

          keyboardType: TextInputType.number,

          decoration: const InputDecoration(
            labelText: 'Maximum listings per run',
          ),
        ),

        const SizedBox(height: 14),

        Text(
          'Publish delay: ${publishDelay == 0.0 ? "0.0s (Instant - No Delay)" : "${publishDelay.toStringAsFixed(1)} seconds"}',

          style: const TextStyle(fontWeight: FontWeight.w800),
        ),

        Slider(
          value: publishDelay,

          min: 0.0,

          max: 2.0,

          divisions: 20,

          onChanged: (value) => _update(() => publishDelay = value),
        ),

        SwitchListTile(
          contentPadding: EdgeInsets.zero,

          title: const Text('Adjust work to available RAM'),

          value: resourceAware,

          onChanged: (value) {
            _update(() => resourceAware = value);
            _triggerAutoSave();
          },
        ),

        SwitchListTile(
          contentPadding: EdgeInsets.zero,

          title: const Text('Save automation evidence'),

          value: evidence,

          onChanged: (value) {
            _update(() => evidence = value);
            _triggerAutoSave();
          },
        ),

        SwitchListTile(
          contentPadding: EdgeInsets.zero,

          title: const Text('Rotate Hardware Fingerprint per Run'),

          subtitle: const Text(
            'Dynamic GPU, Canvas, & AudioContext noise to prevent browser correlation',
          ),

          value: rotateFingerprint,

          onChanged: (value) {
            _update(() => rotateFingerprint = value);
            _triggerAutoSave();
          },
        ),
      ],
    ),
  );

  Widget _webhookCard() => GlassCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,

      children: [
        const _Heading(
          icon: Icons.notifications_active_rounded,

          title: 'Mobile Push Alerts (Telegram & Discord)',
        ),

        const SizedBox(height: 8),

        Text(
          'Receive instant real-time alerts on your phone whenever a 2FA checkpoint, Facebook rate limit, restriction, or batch completion occurs.',

          style: TextStyle(
            fontSize: 12,
            color: Theme.of(context).brightness == Brightness.light
                ? OmniSellerLightTokens.textSecondary
                : AppColors.textSecondary,
          ),
        ),

        const SizedBox(height: 14),

        TextField(
          controller: telegramToken,

          decoration: const InputDecoration(
            labelText: 'Telegram Bot Token',

            hintText: '123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ',
          ),

          onChanged: (_) => _triggerAutoSave(),
        ),

        const SizedBox(height: 10),

        TextField(
          controller: telegramChatId,

          decoration: const InputDecoration(
            labelText: 'Telegram Chat ID',

            hintText: '987654321',
          ),

          onChanged: (_) => _triggerAutoSave(),
        ),

        const SizedBox(height: 10),

        TextField(
          controller: discordWebhook,

          decoration: const InputDecoration(
            labelText: 'Discord Webhook URL',

            hintText: 'https://discord.com/api/webhooks/...',
          ),

          onChanged: (_) => _triggerAutoSave(),
        ),

        const SizedBox(height: 14),

        Row(
          children: [
            OutlinedButton.icon(
              onPressed: testingWebhooks ? null : _handleTestWebhooks,

              icon: testingWebhooks
                  ? const SizedBox(
                      width: 14,

                      height: 14,

                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: AppColors.cyan,
                      ),
                    )
                  : const Icon(
                      Icons.send_rounded,
                      size: 14,
                      color: AppColors.cyan,
                    ),

              label: Text(
                testingWebhooks ? 'Sending Test…' : 'Send Test Alert to Phone',

                style: const TextStyle(
                  fontWeight: FontWeight.w700,
                  fontSize: 12,
                ),
              ),
            ),

            if (webhookTestStatus.isNotEmpty) ...[
              const SizedBox(width: 12),

              Expanded(
                child: Text(
                  webhookTestStatus,

                  style: TextStyle(
                    fontSize: 11,

                    fontWeight: FontWeight.w600,

                    color: webhookTestStatus.contains('Sent')
                        ? AppColors.success
                        : (webhookTestStatus.contains('Failed')
                              ? AppColors.danger
                              : AppColors.textMuted),
                  ),

                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ],
          ],
        ),
      ],
    ),
  );

  Widget _fingerprintStudioCard() {
    final fp = activeFingerprint;

    final gpu =
        fp?['webgl_renderer']?.toString() ??
        'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11)';

    final vendor = fp?['webgl_vendor']?.toString() ?? 'Google Inc. (NVIDIA)';

    final screenRes =
        '${fp?['viewport_width'] ?? 1366} x ${fp?['viewport_height'] ?? 768}';

    final concurrency =
        '${fp?['hardware_concurrency'] ?? 8} Cores / ${fp?['device_memory'] ?? 8}GB RAM';

    final canvasSeed = fp?['canvas_noise_seed'] != null
        ? '${((fp!['canvas_noise_seed'] as num) * 100000).round()}'
        : '0x4F89A';

    final audioSeed = fp?['audio_noise_seed'] != null
        ? '${((fp!['audio_noise_seed'] as num) * 100000).round()}'
        : '0x1C72E';

    final isLight = Theme.of(context).brightness == Brightness.light;
    return GlassCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,

        children: [
          Row(
            children: [
              const Expanded(
                child: _Heading(
                  icon: Icons.fingerprint_rounded,

                  title: 'Anti-Detect & Hardware Fingerprint Studio',
                ),
              ),

              IconButton(
                tooltip: 'Refresh Active Fingerprint',

                icon: const Icon(
                  Icons.refresh_rounded,
                  size: 16,
                  color: AppColors.cyan,
                ),

                onPressed: _loadActiveFingerprint,
              ),
            ],
          ),

          const SizedBox(height: 8),

          Text(
            'Active synthetic hardware parameters injected via CDP stealth layer to defeat Facebook browser correlation and device linking.',

            style: TextStyle(
              fontSize: 12,
              color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary,
            ),
          ),

          const SizedBox(height: 14),

          Container(
            padding: const EdgeInsets.all(12),

            decoration: BoxDecoration(
              color: isLight
                  ? Colors.black.withValues(alpha: 0.03)
                  : Colors.white.withValues(alpha: 0.03),

              borderRadius: BorderRadius.circular(10),

              border: Border.all(
                color: isLight ? OmniSellerLightTokens.border : AppColors.border,
              ),
            ),

            child: Column(
              children: [
                _fingerprintRow('GPU Renderer', gpu),

                const Divider(color: AppColors.border, height: 12),

                _fingerprintRow('WebGL Vendor', vendor),

                const Divider(color: AppColors.border, height: 12),

                _fingerprintRow('Synthetic Viewport', screenRes),

                const Divider(color: AppColors.border, height: 12),

                _fingerprintRow('Hardware Specs', concurrency),

                const Divider(color: AppColors.border, height: 12),

                _fingerprintRow('Canvas Noise Seed', canvasSeed),

                const Divider(color: AppColors.border, height: 12),

                _fingerprintRow('AudioContext Noise', audioSeed),
              ],
            ),
          ),

          const SizedBox(height: 14),

          Wrap(
            spacing: 10,

            runSpacing: 8,

            crossAxisAlignment: WrapCrossAlignment.center,

            children: [
              FilledButton.icon(
                onPressed: loadingFingerprint ? null : _handleRotateFingerprint,

                icon: loadingFingerprint
                    ? const SizedBox(
                        width: 14,

                        height: 14,

                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : const Icon(Icons.casino_rounded, size: 16),

                label: const Text(
                  'Generate Rotated Fingerprint',

                  style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12),
                ),
              ),

              Text(
                rotateFingerprint
                    ? 'Auto-rotates each run'
                    : 'Persistent profile',

                style: TextStyle(
                  color: Theme.of(context).brightness == Brightness.light
                      ? OmniSellerLightTokens.textMuted
                      : AppColors.textMuted,
                  fontSize: 11,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _fingerprintRow(String label, String value) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(
          width: 130,
          child: Text(
            label,
            style: TextStyle(
              fontWeight: FontWeight.w600,
              fontSize: 11,
              color: isLight
                  ? OmniSellerLightTokens.textMuted
                  : OmniSellerDarkTokens.textMuted,
            ),
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: TextStyle(
              fontSize: 11,
              color: isLight
                  ? OmniSellerLightTokens.text
                  : OmniSellerDarkTokens.text,
              fontFamily: 'monospace',
            ),
            overflow: TextOverflow.ellipsis,
          ),
        ),
      ],
    );
  }

  Widget _browserCard() => GlassCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,

      children: [
        const _Heading(icon: Icons.language_rounded, title: 'Browser paths'),

        const SizedBox(height: 14),

        TextField(
          controller: chrome,

          decoration: InputDecoration(
            labelText: 'Chrome path (optional)',

            hintText:
                'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',

            suffixIcon: IconButton(
              tooltip: 'Browse for chrome.exe',

              icon: const Icon(
                Icons.folder_open_rounded,
                color: AppColors.cyan,
              ),

              onPressed: () => _pickBrowserExecutable(chrome),
            ),
          ),
        ),

        const SizedBox(height: 10),

        TextField(
          controller: edge,

          decoration: InputDecoration(
            labelText: 'Edge path (optional)',

            hintText:
                'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',

            suffixIcon: IconButton(
              tooltip: 'Browse for msedge.exe',

              icon: const Icon(
                Icons.folder_open_rounded,
                color: AppColors.cyan,
              ),

              onPressed: () => _pickBrowserExecutable(edge),
            ),
          ),
        ),

        const SizedBox(height: 10),

        TextField(
          controller: customBrowser,

          decoration: InputDecoration(
            labelText: 'Custom Chromium path (optional)',

            hintText: 'C:\\Path\\To\\Custom\\Chromium.exe',

            suffixIcon: IconButton(
              tooltip: 'Browse for custom browser executable',

              icon: const Icon(
                Icons.folder_open_rounded,
                color: AppColors.cyan,
              ),

              onPressed: () => _pickBrowserExecutable(customBrowser),
            ),
          ),
        ),
      ],
    ),
  );

  Widget _themeCard() => Builder(
    builder: (context) {
      final isLight = Theme.of(context).brightness == Brightness.light;
      final activeText = isLight
          ? OmniSellerLightTokens.selectedText
          : OmniSellerDarkTokens.text;
      final inactiveText = isLight
          ? OmniSellerLightTokens.textSecondary
          : OmniSellerDarkTokens.textSecondary;
      final inactiveBg = isLight
          ? OmniSellerLightTokens.surfaceInset
          : OmniSellerDarkTokens.surfaceInset;
      final inactiveBorder = isLight
          ? OmniSellerLightTokens.controlBorder
          : OmniSellerDarkTokens.controlBorder;

      return GlassCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const _Heading(
              icon: Icons.palette_rounded,
              title: 'App Theme & Appearance',
            ),
            const SizedBox(height: 14),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                for (final mode in AppThemeMode.values)
                  InkWell(
                    onTap: widget.busy
                        ? null
                        : () {
                            _update(() => themeMode = mode.key);
                            widget.onThemeModeChanged?.call(mode);
                            _triggerAutoSave();
                          },
                    borderRadius: BorderRadius.circular(10),
                    child: AnimatedContainer(
                      duration: const Duration(milliseconds: 160),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 10,
                      ),
                      decoration: BoxDecoration(
                        color: themeMode == mode.key
                            ? (isLight
                                  ? OmniSellerBrand.orangeTint
                                  : OmniSellerDarkTokens.selected)
                            : inactiveBg,
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(
                          color: themeMode == mode.key
                              ? OmniSellerBrand.orange
                              : inactiveBorder,
                          width: themeMode == mode.key ? 1.5 : 1.0,
                        ),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            mode.icon,
                            size: 16,
                            color: themeMode == mode.key
                                ? OmniSellerBrand.orange
                                : inactiveText,
                          ),
                          const SizedBox(width: 8),
                          Text(
                            mode.label,
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: themeMode == mode.key
                                  ? FontWeight.w800
                                  : FontWeight.w600,
                              color: themeMode == mode.key
                                  ? activeText
                                  : inactiveText,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
          ],
        ),
      );
    },
  );

  Widget _voiceCard() => GlassCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,

      children: [
        const _Heading(icon: Icons.volume_up_rounded, title: 'Voice alerts'),

        SwitchListTile(
          contentPadding: EdgeInsets.zero,

          title: const Text('Use voice alerts'),

          value: voice,

          onChanged: (value) {
            _update(() => voice = value);
            _triggerAutoSave();
          },
        ),

        SwitchListTile(
          contentPadding: EdgeInsets.zero,

          title: const Text('Speak errors'),

          value: voiceErrors,

          onChanged: voice
              ? (value) => _update(() => voiceErrors = value)
              : null,
        ),

        SwitchListTile(
          contentPadding: EdgeInsets.zero,

          title: const Text('Speak warnings'),

          value: voiceWarnings,

          onChanged: voice
              ? (value) => _update(() => voiceWarnings = value)
              : null,
        ),

        SwitchListTile(
          contentPadding: EdgeInsets.zero,

          title: const Text('Speak when work finishes'),

          value: voiceCompletion,

          onChanged: voice
              ? (value) => _update(() => voiceCompletion = value)
              : null,
        ),

        Text(
          'Volume: ${voiceVolume.round()}%',

          style: const TextStyle(fontWeight: FontWeight.w800),
        ),

        Slider(
          value: voiceVolume,

          min: 0,

          max: 100,

          divisions: 20,

          onChanged: voice
              ? (value) => _update(() => voiceVolume = value)
              : null,
        ),

        const SizedBox(height: 8),

        Align(
          alignment: Alignment.centerRight,

          child: OutlinedButton.icon(
            onPressed: widget.busy || testingTts ? null : _handleTestTts,

            icon: const Icon(Icons.record_voice_over_rounded, size: 16),

            label: const Text('Test TTS'),
          ),
        ),
      ],
    ),
  );

  Widget _aiCard() {
    final configured = widget.settings['ai_key_configured'] == true;

    final isGemini = aiProvider == 'gemini';

    return GlassCard(
      borderColor: aiEnabled ? AppColors.violet : AppColors.border,

      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,

        children: [
          _Heading(
            icon: Icons.auto_awesome_rounded,

            title:
                'AI Engine (${isGemini ? "Google Gemini" : "OpenAI ChatGPT"})',
          ),

          const SizedBox(height: 8),

          SwitchListTile(
            contentPadding: EdgeInsets.zero,

            title: const Text('Enable AI optimization in listings & comments'),

            value: aiEnabled,

            onChanged: (value) {
              _update(() => aiEnabled = value);
              _triggerAutoSave();
            },
          ),

          const SizedBox(height: 8),

          AppDropdown<String>(
            label: 'AI Provider',

            value: aiProvider,

            items: const [
              DropdownItem(
                value: 'gemini',

                label: 'Google Gemini & Imagen 3 (Default & Recommended)',
              ),

              DropdownItem(value: 'openai', label: 'OpenAI ChatGPT & DALL-E 3'),
            ],

            onChanged: (v) {
              if (v != null) {
                _update(() {
                  aiProvider = v;

                  aiModel.text = v == 'gemini'
                      ? 'gemini-flash-latest'
                      : 'gpt-4o-mini';
                });
              }
            },
          ),

          const SizedBox(height: 12),

          TextField(
            controller: aiModel,

            decoration: InputDecoration(
              labelText: isGemini ? 'Preferred Gemini Model' : 'OpenAI Model',

              hintText: isGemini ? 'gemini-flash-latest' : 'gpt-4o-mini',

              helperText: isGemini
                  ? 'Dynamic failover will automatically rotate if a model is unavailable.'
                  : 'OpenAI model: gpt-4o-mini, gpt-4o, gpt-3.5-turbo.',
            ),
          ),

          const SizedBox(height: 6),

          if (isGemini)
            Wrap(
              spacing: 6,

              runSpacing: 4,

              children: [
                _modelChip('gemini-flash-latest'),

                _modelChip('gemini-3.8-flash'),

                _modelChip('gemini-3.6-flash'),

                _modelChip('gemini-flash-lite-latest'),

                _modelChip('gemini-3.5-flash-lite'),

                _modelChip('gemini-3.1-flash-lite'),

                _modelChip('gemini-omni-1.1-flash'),

                _modelChip('gemini-pro-latest'),
              ],
            ),

          const SizedBox(height: 12),

          TextField(
            controller: aiKey,

            obscureText: true,

            decoration: InputDecoration(
              labelText: configured
                  ? 'API Key (Configured - enter new key to overwrite)'
                  : 'API Key (Required for AI optimization & images)',

              hintText: configured
                  ? '••••••••••••••••••••••••'
                  : (isGemini ? 'AIzaSy...' : 'sk-...'),

              helperText: isGemini
                  ? 'Get your free key at https://aistudio.google.com'
                  : 'Get your key at https://platform.openai.com',

              suffixIcon: configured
                  ? const Tooltip(
                      message: 'Key is securely saved in Windows DPAPI vault',

                      child: Icon(
                        Icons.check_circle_rounded,
                        color: AppColors.success,
                        size: 20,
                      ),
                    )
                  : null,
            ),
          ),

          const SizedBox(height: 14),

          Wrap(
            spacing: 10,

            runSpacing: 10,

            crossAxisAlignment: WrapCrossAlignment.center,

            alignment: WrapAlignment.spaceBetween,

            children: [
              if (configured)
                const Chip(
                  avatar: Icon(
                    Icons.verified_rounded,
                    size: 14,
                    color: AppColors.success,
                  ),

                  label: Text(
                    'Key Active',
                    style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700),
                  ),

                  backgroundColor: Color(0x1522C55E),

                  side: BorderSide(color: Color(0x4022C55E)),
                ),

              FilledButton.tonalIcon(
                onPressed: widget.busy || testingAi ? null : _handleTestAi,

                icon: testingAi
                    ? const SizedBox(
                        width: 14,
                        height: 14,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.network_check_rounded, size: 16),

                label: Text(
                  testingAi ? 'Benchmarking...' : 'Test AI Connection',

                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _modelChip(String name) {
    final isSelected = aiModel.text == name;

    return ChoiceChip(
      selected: isSelected,

      label: Text(name, style: const TextStyle(fontSize: 10)),

      padding: const EdgeInsets.symmetric(horizontal: 4),

      onSelected: (sel) {
        if (sel) _update(() => aiModel.text = name);
      },
    );
  }

  Widget _selfHealingCard() {
    final isLight = Theme.of(context).brightness == Brightness.light;
    return GlassCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,

      children: [
        const _Heading(
          icon: Icons.auto_fix_high_rounded,

          title: 'System Self-Healing & Diagnostic Repair',
        ),

        const SizedBox(height: 10),

        Text(
          'Quickly resolve automation friction: terminate orphaned browser workers, clear stale Chrome profile locks, vacuum/optimize local SQLite database, and test cloud endpoint latency.',

          style: TextStyle(
            color: isLight ? OmniSellerLightTokens.textMuted : AppColors.textMuted,
            fontSize: 12,
            height: 1.4,
          ),
        ),

        const SizedBox(height: 16),

        FilledButton.icon(
          onPressed: widget.busy || runningSelfHeal ? null : _handleSelfHeal,

          icon: runningSelfHeal
              ? const SizedBox(
                  width: 14,

                  height: 14,

                  child: CircularProgressIndicator(
                    strokeWidth: 2,
                    color: Colors.white,
                  ),
                )
              : const Icon(Icons.bolt_rounded, size: 16),

          label: const Text(
            'Run Self-Healing Now',
            style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12),
          ),

          style: FilledButton.styleFrom(
            backgroundColor: AppColors.primary,

            foregroundColor: Colors.white,

            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          ),
        ),
      ],
    ),
  );
  }
}

class _Heading extends StatelessWidget {
  const _Heading({required this.icon, required this.title});

  final IconData icon;

  final String title;

  @override
  Widget build(BuildContext context) => Row(
    children: [
      Icon(icon, size: 18, color: AppColors.cyan),

      const SizedBox(width: 8),

      Expanded(
        child: Text(
          title,

          maxLines: 1,

          overflow: TextOverflow.ellipsis,

          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900),
        ),
      ),
    ],
  );
}
