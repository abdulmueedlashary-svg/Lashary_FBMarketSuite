part of 'accounts_page.dart';

class _AccountDialog extends StatefulWidget {
  const _AccountDialog({
    this.account,
    required this.groups,
    required this.onSave,
    this.serverMessage = '',
  });
  final AccountSummary? account;
  final List<String> groups;
  final Future<bool> Function(Map<String, dynamic>) onSave;
  final String serverMessage;
  @override
  State<_AccountDialog> createState() => _AccountDialogState();
}

class _AccountDialogState extends State<_AccountDialog> {
  late final name = TextEditingController(text: widget.account?.name ?? '');
  late final subName = TextEditingController(text: 'Default');
  late final username = TextEditingController(
    text: widget.account?.username ?? '',
  );
  final password = TextEditingController();
  late final cookies = TextEditingController(
    text: widget.account?.cookies ?? '',
  );
  late final proxy = TextEditingController(text: widget.account?.proxy ?? '');
  late bool proxyEnabled =
      widget.account?.proxyEnabled ??
      ((widget.account?.proxy ?? '').trim().isNotEmpty);
  late String proxyType = (widget.account?.proxyType.isNotEmpty ?? false)
      ? widget.account!.proxyType
      : 'SOCKS5';
  late List<String> effectiveGroups = () {
    final list = List<String>.from(widget.groups);
    if (!list.contains('Default Group')) list.insert(0, 'Default Group');
    if (widget.account != null &&
        widget.account!.group.isNotEmpty &&
        !list.contains(widget.account!.group)) {
      list.add(widget.account!.group);
    }
    return list;
  }();
  late String group =
      (widget.account != null &&
          effectiveGroups.contains(widget.account!.group))
      ? widget.account!.group
      : effectiveGroups.first;
  late String login =
      (widget.account != null && widget.account!.loginMethod.isNotEmpty)
      ? widget.account!.loginMethod.toLowerCase()
      : 'cookies';
  String browser = 'auto';
  bool saving = false;
  String? errorMessage;
  String? cookieValidationMsg;
  bool cookieValid = false;

  @override
  void initState() {
    super.initState();
    _validateCookies();
    cookies.addListener(_validateCookies);
    proxy.addListener(_onProxyChanged);
  }

  void _onProxyChanged() {
    setState(() {});
  }

  bool _isLocalForwardProxy(String raw) {
    final s = raw.trim().toLowerCase();
    if (s.isEmpty) return false;
    return s.contains('192.168.') ||
        s.contains('127.0.0.1') ||
        s.contains('10.') ||
        s.contains('localhost') ||
        s.startsWith('172.');
  }

  void _validateCookies() {
    final raw = cookies.text.trim();
    if (raw.isEmpty) {
      setState(() {
        cookieValidationMsg = null;
        cookieValid = false;
      });
      return;
    }
    final hasCUser =
        raw.contains('c_user=') ||
        raw.contains('"c_user"') ||
        raw.contains('c_user');
    final hasXs =
        raw.contains('xs=') || raw.contains('"xs"') || raw.contains('xs');
    if (hasCUser && hasXs) {
      final match = RegExp(r'c_user[=:"\s]+(\d+)').firstMatch(raw);
      final id = match != null ? match.group(1) : '';
      setState(() {
        cookieValid = true;
        cookieValidationMsg =
            'Ready: Valid session cookies found for Facebook account ID ${id != null && id.isNotEmpty ? id : "detected"}.';
      });
    } else {
      setState(() {
        cookieValid = false;
        cookieValidationMsg =
            'Incomplete cookies. Must include c_user and xs cookies.';
      });
    }
  }

  @override
  void dispose() {
    cookies.removeListener(_validateCookies);
    proxy.removeListener(_onProxyChanged);
    name.dispose();
    subName.dispose();
    username.dispose();
    password.dispose();
    cookies.dispose();
    proxy.dispose();
    super.dispose();
  }

  Future<void> _importCookieFile() async {
    final res = await UrlLauncherService.pickFile(
      allowedExtensions: ['json', 'txt', 'cookie'],
      dialogTitle: 'Select Facebook Cookies File',
    );
    if (res != null && res.isNotEmpty) {
      cookies.text = res;
    }
  }

  Future<void> _save() async {
    final accName = name.text.trim();
    if (accName.isEmpty) {
      setState(() => errorMessage = 'Please enter an account name.');
      return;
    }
    setState(() {
      saving = true;
      errorMessage = null;
    });
    final effectiveGroup = group.trim().isNotEmpty
        ? group.trim()
        : 'Default Group';
    final ok = await widget.onSave({
      'id': widget.account?.id ?? '',
      'name': accName,
      'sub_name': subName.text.trim().isNotEmpty
          ? subName.text.trim()
          : 'Default',
      'group': effectiveGroup,
      'group_name': effectiveGroup,
      'loginMethod': login,
      'preferredBrowser': browser,
      'username': username.text.trim(),
      'password': password.text,
      'cookies': cookies.text.trim(),
      'proxy': proxyEnabled ? proxy.text.trim() : '',
      'proxy_enabled': proxyEnabled,
      'proxy_type': proxyType,
    });
    if (!mounted) return;
    setState(() => saving = false);
    if (ok) {
      Navigator.pop(context, true);
    } else {
      setState(() {
        errorMessage = widget.serverMessage.isNotEmpty
            ? widget.serverMessage
            : 'Could not save account. Check input details.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;

    return AlertDialog(
      title: Text(
        widget.account == null ? 'Add account' : 'Edit Marketplace Profile',
        style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18),
      ),
      content: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: math.min(540, MediaQuery.of(context).size.width * 0.9),
        ),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (errorMessage != null) ...[
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 14,
                    vertical: 10,
                  ),
                  decoration: BoxDecoration(
                    color: AppColors.danger.withValues(alpha: 0.15),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(
                      color: AppColors.danger.withValues(alpha: 0.4),
                    ),
                  ),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.error_outline_rounded,
                        color: AppColors.danger,
                        size: 18,
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          errorMessage!,
                          style: const TextStyle(
                            color: AppColors.danger,
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
              ],

              // Row 1: Profile name | Short label
              Row(
                children: [
                  Expanded(
                    flex: 3,
                    child: TextField(
                      controller: name,
                      maxLength: 80,
                      decoration: const InputDecoration(
                        labelText: 'Account name',
                        hintText: 'e.g. Main Store',
                        counterText: '',
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    flex: 2,
                    child: TextField(
                      controller: subName,
                      maxLength: 40,
                      decoration: const InputDecoration(
                        labelText: 'Short label',
                        hintText: 'Default',
                        counterText: '',
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),

              // Row 2: Login method | Account group
              Row(
                children: [
                  Expanded(
                    child: AppDropdown<String>(
                      label: 'Login method',
                      value: login,
                      items: const [
                        DropdownItem(
                          value: 'cookies',
                          label: 'Cookies (Recommended)',
                        ),
                        DropdownItem(
                          value: 'browser',
                          label: 'Saved Browser Sign-in',
                        ),
                        DropdownItem(
                          value: 'credentials',
                          label: 'Login Details (User/Pass)',
                        ),
                        DropdownItem(
                          value: 'auto',
                          label: 'Automatic (Auto-detect)',
                        ),
                      ],
                      onChanged: saving
                          ? (_) {}
                          : (e) => setState(() => login = e ?? 'cookies'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: AppDropdown<String>(
                      label: 'Account group',
                      value: group,
                      items: effectiveGroups
                          .map((e) => DropdownItem(value: e, label: e))
                          .toList(),
                      onChanged: saving
                          ? (_) {}
                          : (e) => setState(() => group = e ?? group),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),

              // Row 3: Preferred browser
              AppDropdown<String>(
                label: 'Preferred browser',
                value: browser == 'ixbrowser' ? 'auto' : browser,
                items: const [
                  DropdownItem(
                    value: 'auto',
                    label: 'Automatic (Chrome or Edge)',
                  ),
                  DropdownItem(value: 'chrome', label: 'Google Chrome'),
                  DropdownItem(value: 'edge', label: 'Microsoft Edge'),
                  DropdownItem(value: 'manual', label: 'Manual Executable'),
                ],
                onChanged: saving
                    ? (_) {}
                    : (e) => setState(() => browser = e ?? 'auto'),
              ),
              const SizedBox(height: 12),

              // Row 4: Dedicated Proxy ON/OFF & Settings Panel
              Container(
                decoration: BoxDecoration(
                  color: isLight
                      ? const Color(0xFFF8FAFC)
                      : Colors.white.withValues(alpha: 0.03),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: proxyEnabled
                        ? AppColors.cyan.withValues(alpha: 0.4)
                        : (isLight
                              ? const Color(0xFFE2E8F0)
                              : Colors.white.withValues(alpha: 0.08)),
                  ),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Proxy Toggle Header
                    Padding(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 8,
                      ),
                      child: Row(
                        children: [
                          Icon(
                            Icons.security_rounded,
                            size: 20,
                            color: proxyEnabled
                                ? AppColors.cyan
                                : AppColors.textMuted,
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'Dedicated Account Proxy',
                                  style: TextStyle(
                                    fontSize: 13,
                                    fontWeight: FontWeight.w800,
                                    color: isLight
                                        ? AppColors.lightTextPrimary
                                        : AppColors.textPrimary,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  proxyEnabled
                                      ? 'Active: Profile routes through custom proxy'
                                      : 'Disabled: Uses Direct / Global Settings / Windows Proxy',
                                  style: TextStyle(
                                    fontSize: 11,
                                    color: proxyEnabled
                                        ? AppColors.cyan
                                        : AppColors.textMuted,
                                    fontWeight: proxyEnabled
                                        ? FontWeight.w600
                                        : FontWeight.normal,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          Switch(
                            value: proxyEnabled,
                            activeThumbColor: AppColors.cyan,
                            onChanged: (val) {
                              setState(() {
                                proxyEnabled = val;
                              });
                            },
                          ),
                        ],
                      ),
                    ),

                    // Expandable Configuration Section (Only shown when proxyEnabled == true)
                    if (proxyEnabled) ...[
                      const Divider(height: 1, thickness: 1),
                      Padding(
                        padding: const EdgeInsets.all(14),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            // Proxy Type Selector
                            AppDropdown<String>(
                              label: 'Proxy Protocol / Type',
                              value: proxyType,
                              items: const [
                                DropdownItem(
                                  value: 'SOCKS5',
                                  label:
                                      'SOCKS5 (711 S5 / 922 S5 / Pia S5 / Residential)',
                                ),
                                DropdownItem(
                                  value: 'HTTP',
                                  label:
                                      'HTTP / HTTPS (Webshare / BrightData / Standard)',
                                ),
                                DropdownItem(
                                  value: 'AUTO',
                                  label: 'Automatic (Auto-detect from format)',
                                ),
                              ],
                              onChanged: saving
                                  ? (_) {}
                                  : (val) => setState(
                                      () => proxyType = val ?? 'SOCKS5',
                                    ),
                            ),
                            const SizedBox(height: 12),

                            // Proxy Address Field
                            TextField(
                              controller: proxy,
                              maxLength: 300,
                              decoration: InputDecoration(
                                labelText: 'Proxy Address',
                                hintText: proxyType == 'SOCKS5'
                                    ? '192.168.1.2:10000 or host:port:user:pass'
                                    : 'host:port:user:pass or http://user:pass@host:port',
                                helperText:
                                    'Paste proxy URL or port forward (e.g. 192.168.1.2:10000)',
                                counterText: '',
                                prefixIcon: const Icon(
                                  Icons.lan_rounded,
                                  size: 18,
                                ),
                                suffixIcon: proxy.text.isNotEmpty
                                    ? IconButton(
                                        icon: const Icon(Icons.clear, size: 16),
                                        onPressed: () => proxy.clear(),
                                      )
                                    : null,
                              ),
                            ),

                            if (_isLocalForwardProxy(proxy.text)) ...[
                              const SizedBox(height: 8),
                              Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 10,
                                  vertical: 6,
                                ),
                                decoration: BoxDecoration(
                                  color: const Color(
                                    0xFF10B981,
                                  ).withValues(alpha: 0.12),
                                  borderRadius: BorderRadius.circular(8),
                                  border: Border.all(
                                    color: const Color(
                                      0xFF10B981,
                                    ).withValues(alpha: 0.3),
                                  ),
                                ),
                                child: const Row(
                                  children: [
                                    Icon(
                                      Icons.hub_rounded,
                                      size: 14,
                                      color: Color(0xFF10B981),
                                    ),
                                    SizedBox(width: 6),
                                    Expanded(
                                      child: Text(
                                        'Local SOCKS5 Port Forward Detected (711 S5 / 922 S5 / Pia S5 / ABC S5)',
                                        style: TextStyle(
                                          fontSize: 11,
                                          fontWeight: FontWeight.w700,
                                          color: Color(0xFF10B981),
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ],
                          ],
                        ),
                      ),
                    ],
                  ],
                ),
              ),
              const SizedBox(height: 12),

              // Dynamic login section
              if (login == 'cookies' || login == 'auto') ...[
                TextField(
                  controller: cookies,
                  minLines: 3,
                  maxLines: 4,
                  style: const TextStyle(fontSize: 12, fontFamily: 'monospace'),
                  decoration: const InputDecoration(
                    labelText: 'Facebook cookies',
                    hintText:
                        'Paste Facebook cookies here (JSON, Netscape, Header, or Base64 format)',
                  ),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    OutlinedButton.icon(
                      onPressed: _importCookieFile,
                      icon: const Icon(Icons.file_upload_outlined, size: 16),
                      label: const Text(
                        'Import Cookie File',
                        style: TextStyle(fontSize: 12),
                      ),
                    ),
                    const SizedBox(width: 10),
                    if (cookieValidationMsg != null)
                      Expanded(
                        child: Text(
                          cookieValidationMsg!,
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                            color: cookieValid
                                ? const Color(0xFF10B981)
                                : AppColors.danger,
                          ),
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                  ],
                ),
              ] else if (login == 'browser') ...[
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: isLight
                        ? const Color(0xFFF1F5F9)
                        : Colors.white.withValues(alpha: 0.04),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: isLight
                          ? const Color(0xFFCBD5E1)
                          : Colors.white.withValues(alpha: 0.08),
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Saved Browser Sign-in',
                        style: TextStyle(
                          fontWeight: FontWeight.w800,
                          fontSize: 13,
                          color: isLight
                              ? AppColors.lightTextPrimary
                              : AppColors.textPrimary,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Click "Save Profile", then click "Open" to sign in on Facebook. The browser keeps your session permanently.',
                        style: TextStyle(
                          fontSize: 12,
                          color: isLight
                              ? AppColors.lightTextSecondary
                              : AppColors.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
              ] else if (login == 'credentials') ...[
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: username,
                        maxLength: 200,
                        decoration: const InputDecoration(
                          labelText: 'Email or phone',
                          counterText: '',
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: TextField(
                        controller: password,
                        obscureText: true,
                        decoration: const InputDecoration(
                          labelText: 'Password',
                        ),
                      ),
                    ),
                  ],
                ),
              ],
              const SizedBox(height: 14),

              Text(
                'Credentials and cookies are encrypted securely with Windows DPAPI on this computer.',
                style: TextStyle(
                  color: isLight
                      ? AppColors.lightTextMuted
                      : AppColors.textMuted,
                  fontSize: 11,
                ),
              ),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: saving ? null : () => Navigator.pop(context),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed: saving ? null : _save,
          child: Text(
            saving
                ? 'Saving…'
                : (widget.account == null ? 'Save account' : 'Save Profile'),
          ),
        ),
      ],
    );
  }
}
