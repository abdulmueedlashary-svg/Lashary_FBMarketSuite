import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../services/backend_service.dart';
import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../widgets/app_dropdown.dart';
import '../widgets/auto_create_account_dialog.dart';
import '../widgets/empty_state_view.dart';
import '../widgets/glass_card.dart';
import '../widgets/lashary_context_menu.dart';
import '../constants/app_nav_routes.dart';

part 'account_card.dart';
part 'account_editor.dart';


class AccountsPage extends StatefulWidget {
  const AccountsPage({
    super.key,
    required this.accounts,
    required this.groups,
    required this.busy,
    required this.message,
    this.backend,
    this.onRefresh,
    required this.onSave,
    required this.onDelete,
    this.onOpenAccount,
    this.onApplySession,
    this.onDuplicateAccount,
    this.onTestProxy,
    required this.onCreateGroup,
    this.onNavigate,
  });

  final List<AccountSummary> accounts;
  final List<String> groups;
  final bool busy;
  final String message;
  final BackendClient? backend;
  final Future<void> Function()? onRefresh;
  final Future<bool> Function(Map<String, dynamic>) onSave;
  final Future<bool> Function(String) onDelete, onCreateGroup;
  final Future<bool> Function(String)? onOpenAccount;
  final Future<bool> Function(String)? onApplySession;
  final Future<bool> Function(String)? onDuplicateAccount;
  final Future<Map<String, dynamic>> Function(String accountId)? onTestProxy;
  final ValueChanged<int>? onNavigate;

  @override
  State<AccountsPage> createState() => _AccountsPageState();
}

class _AccountsPageState extends State<AccountsPage> with AutomaticKeepAliveClientMixin {
  @override
  bool get wantKeepAlive => true;

  final TextEditingController _searchCtrl = TextEditingController();
  String _searchQuery = '';
  String _statusFilter = 'All';
  final Map<String, Map<String, dynamic>> _proxyStatuses = {};
  final Set<String> _testingProxyIds = {};
  bool _isPingingAll = false;
  int _pingedCount = 0;
  int _totalProxiesToPing = 0;
  String _groupFilter = 'All';
  final Set<String> _selectedAccountIds = {};
  String? _syncingAccountId;
  String? _openingAccountId;

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _edit(BuildContext context, [AccountSummary? account]) async {
    final saved = await showDialog<bool>(
      context: context,
      builder: (_) => _AccountDialog(
        account: account,
        groups: widget.groups,
        onSave: widget.onSave,
        serverMessage: widget.message,
      ),
    );
    if (context.mounted && saved == true) {
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            account == null
                ? 'Account added to encrypted local storage.'
                : 'Account updated successfully.',
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
  }

  Future<void> _showAutoCreateAccountDialog(BuildContext context) async {
    if (widget.onNavigate != null) {
      widget.onNavigate!(AppNavRoutes.fbIdCreator);
      return;
    }
    if (widget.backend == null) return;
    final created = await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (_) => AutoCreateAccountDialog(backend: widget.backend!),
    );
    if (created == true && mounted) {
      widget.onRefresh?.call();
    }
  }

  Future<void> _handleOpen(AccountSummary account) async {
    if (widget.onOpenAccount == null) return;
    setState(() => _openingAccountId = account.id);
    final ok = await widget.onOpenAccount!(account.id);
    if (mounted) {
      setState(() => _openingAccountId = null);
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            ok
                ? 'Opening browser for "${account.name}"...'
                : (widget.message.isNotEmpty
                    ? widget.message
                    : 'Could not start browser for "${account.name}".'),
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
  }

  Future<void> _handleSyncSession(AccountSummary account) async {
    if (widget.onApplySession == null) return;
    setState(() => _syncingAccountId = account.id);
    final ok = await widget.onApplySession!(account.id);
    if (mounted) {
      setState(() => _syncingAccountId = null);
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Row(
            children: [
              Icon(
                ok ? Icons.check_circle_rounded : Icons.error_outline_rounded,
                color: ok ? Colors.greenAccent : Colors.redAccent,
                size: 20,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  ok
                      ? 'Session synchronized and cookies applied for "${account.name}".'
                      : (widget.message.isNotEmpty
                          ? widget.message
                          : 'Session synchronization failed.'),
                ),
              ),
            ],
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
  }

  Future<void> _duplicate(AccountSummary account) async {
    final newName = '${account.name} (Copy)';
    bool ok = false;
    if (widget.onDuplicateAccount != null) {
      ok = await widget.onDuplicateAccount!(account.id);
    } else {
      ok = await widget.onSave({
        'name': newName,
        'group': account.group,
        'loginMethod': account.loginMethod,
      });
    }
    if (mounted) {
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            ok
                ? 'Account "${account.name}" duplicated as "$newName".'
                : (widget.message.isNotEmpty
                    ? widget.message
                    : 'Could not duplicate account.'),
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
  }

  Future<void> _delete(AccountSummary account) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: const Text('Remove saved account?'),
        content: Text(
          'Remove "${account.name}" from this app? Its browser folder remains on disk.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialog, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppColors.danger),
            onPressed: () => Navigator.pop(dialog, true),
            child: const Text('Remove'),
          ),
        ],
      ),
    );
    if (ok == true && mounted) {
      final deleted = await widget.onDelete(account.id);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              deleted
                  ? 'Account "${account.name}" removed.'
                  : (widget.message.isNotEmpty
                      ? widget.message
                      : 'Could not remove account.'),
            ),
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    }
  }

  Future<void> _handleTestProxy(AccountSummary account) async {
    if (widget.onTestProxy == null) return;
    setState(() => _testingProxyIds.add(account.id));
    try {
      final res = await widget.onTestProxy!(account.id);
      if (mounted) {
        setState(() {
          _proxyStatuses[account.id] = res;
        });
        final msg = res['message'] ?? (res['ok'] == true ? 'Connected (${res['latency_ms']}ms)' : 'Proxy failed');
        final isOk = res['ok'] == true;
        ScaffoldMessenger.of(context).hideCurrentSnackBar();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('${account.name}: $msg'),
            behavior: SnackBarBehavior.floating,
            backgroundColor: isOk ? AppColors.success : AppColors.danger,
            duration: Duration(seconds: isOk ? 3 : 5),
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _proxyStatuses[account.id] = {'ok': false, 'message': '$e'};
        });
      }
    } finally {
      if (mounted) {
        setState(() => _testingProxyIds.remove(account.id));
      }
    }
  }

  Future<void> _handlePingAllProxies() async {
    final eligibleAccounts = widget.accounts
        .where((a) => a.proxyEnabled && a.proxy.trim().isNotEmpty)
        .toList();

    if (eligibleAccounts.isEmpty) {
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('No accounts have active proxies configured to ping.'),
          behavior: SnackBarBehavior.floating,
        ),
      );
      return;
    }

    if (widget.onTestProxy == null) {
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Proxy testing service is not available.'),
          behavior: SnackBarBehavior.floating,
        ),
      );
      return;
    }

    setState(() {
      _isPingingAll = true;
      _totalProxiesToPing = eligibleAccounts.length;
      _pingedCount = 0;
      _testingProxyIds.addAll(eligibleAccounts.map((a) => a.id));
    });

    int onlineCount = 0;
    int failedCount = 0;

    await Future.wait(
      eligibleAccounts.map((account) async {
        try {
          final res = await widget.onTestProxy!(account.id);
          if (mounted) {
            setState(() {
              _proxyStatuses[account.id] = res;
              _testingProxyIds.remove(account.id);
              _pingedCount++;
              if (res['ok'] == true) {
                onlineCount++;
              } else {
                failedCount++;
              }
            });
          }
        } catch (e) {
          if (mounted) {
            setState(() {
              _proxyStatuses[account.id] = {'ok': false, 'message': '$e'};
              _testingProxyIds.remove(account.id);
              _pingedCount++;
              failedCount++;
            });
          }
        }
      }),
    );

    if (mounted) {
      setState(() {
        _isPingingAll = false;
        _testingProxyIds.clear();
      });
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Row(
            children: [
              Icon(
                failedCount == 0 ? Icons.check_circle_rounded : Icons.info_outline_rounded,
                color: failedCount == 0 ? Colors.greenAccent : Colors.amberAccent,
                size: 20,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  'Fleet Proxy Diagnostic: $onlineCount online, $failedCount unreachable (tested ${eligibleAccounts.length} proxies).',
                ),
              ),
            ],
          ),
          backgroundColor: failedCount == 0 ? AppColors.success : const Color(0xFF334155),
          behavior: SnackBarBehavior.floating,
          duration: const Duration(seconds: 4),
        ),
      );
    }
  }

  void _showAccountHealth(AccountSummary account) {
    final trust = AccountTrustInfo.compute(account);
    _showAccountHealthSheet(
      context,
      account,
      trust,
      onSyncSession: () => _handleSyncSession(account),
      onNavigate: widget.onNavigate,
    );
  }

  Future<void> _showBulkImportDialog(BuildContext context) async {
    final messenger = ScaffoldMessenger.of(context);
    String importFormat = 'CSV';
    List<Map<String, dynamic>> parsedAccounts = [];
    String parseError = '';

    await showDialog<void>(
      context: context,
      builder: (dialogCtx) => OwnedTextControllerDialog(
        builder: (textCtrl) => StatefulBuilder(
          builder: (ctx, setDialogState) {
            final isLight = Theme.of(ctx).brightness == Brightness.light;

            void doParse() {
              setDialogState(() {
                parseError = '';
                parsedAccounts = [];
                final raw = textCtrl.text.trim();
                if (raw.isEmpty) {
                  parseError = 'Please paste account data in the box below.';
                  return;
                }
                try {
                  if (importFormat == 'JSON' || raw.startsWith('[')) {
                    final decoded = jsonDecode(raw);
                    if (decoded is List) {
                      for (final item in decoded) {
                        if (item is Map) {
                          parsedAccounts.add({
                            'name': item['name']?.toString() ?? 'Imported Account',
                            'group': item['group']?.toString() ?? 'Default Group',
                            'proxy': item['proxy']?.toString() ?? '',
                            'proxyType': item['proxyType']?.toString() ?? 'SOCKS5',
                            'cookies': item['cookies']?.toString() ?? '',
                            'loginMethod': item['cookies'] != null ? 'cookies' : 'credentials',
                          });
                        }
                      }
                    }
                  } else {
                    final lines = raw.split('\n');
                    for (var line in lines) {
                      line = line.trim();
                      if (line.isEmpty) continue;
                      if (line.toLowerCase().startsWith('name,') || line.toLowerCase().startsWith('account,')) {
                        continue;
                      }
                      final parts = line.split(',');
                      if (parts.isNotEmpty) {
                        final name = parts[0].trim();
                        final group = parts.length > 1 && parts[1].trim().isNotEmpty ? parts[1].trim() : 'Default Group';
                        final proxy = parts.length > 2 ? parts[2].trim() : '';
                        final cookies = parts.length > 3 ? parts.sublist(3).join(',').trim() : '';
                        parsedAccounts.add({
                          'name': name.isNotEmpty ? name : 'Imported Account',
                          'group': group,
                          'proxy': proxy,
                          'proxyType': 'SOCKS5',
                          'cookies': cookies,
                          'loginMethod': cookies.isNotEmpty ? 'cookies' : 'credentials',
                        });
                      }
                    }
                  }
                  if (parsedAccounts.isEmpty) {
                    parseError = 'No valid accounts could be parsed. Check the format.';
                  }
                } catch (e) {
                  parseError = 'Parse failed: $e';
                }
              });
            }

            return AlertDialog(
              title: const Text('Bulk Import Facebook Accounts', style: TextStyle(fontWeight: FontWeight.w800)),
              content: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 580),
                child: SingleChildScrollView(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Paste multiple accounts below in CSV or JSON format.',
                        style: TextStyle(fontSize: 12, color: isLight ? AppColors.lightTextSecondary : AppColors.textSecondary),
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          ChoiceChip(
                            label: const Text('CSV Format'),
                            selected: importFormat == 'CSV',
                            onSelected: (val) {
                              if (val) setDialogState(() => importFormat = 'CSV');
                            },
                          ),
                          const SizedBox(width: 8),
                          ChoiceChip(
                            label: const Text('JSON Array'),
                            selected: importFormat == 'JSON',
                            onSelected: (val) {
                              if (val) setDialogState(() => importFormat = 'JSON');
                            },
                          ),
                        ],
                      ),
                      const SizedBox(height: 10),
                      Container(
                        padding: const EdgeInsets.all(8),
                        decoration: BoxDecoration(
                          color: isLight ? const Color(0xFFF1F5F9) : Colors.black26,
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          importFormat == 'CSV'
                              ? 'Format: name,group,proxy,cookies\nExample:\nProfile 1,Main,socks5://1.2.3.4:1080,c_user=10001; xs=abc\nProfile 2,Main,http://5.6.7.8:8080,c_user=10002; xs=def'
                              : 'Format: [{"name": "Profile 1", "group": "Main", "proxy": "...", "cookies": "..."}]',
                          style: const TextStyle(fontSize: 10.5, fontFamily: 'monospace'),
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: textCtrl,
                        maxLines: 7,
                        style: const TextStyle(fontFamily: 'monospace', fontSize: 11),
                        decoration: const InputDecoration(
                          hintText: 'Paste accounts here…',
                          border: OutlineInputBorder(),
                        ),
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          FilledButton.tonalIcon(
                            onPressed: doParse,
                            icon: const Icon(Icons.rule_rounded, size: 16),
                            label: const Text('Parse & Preview'),
                          ),
                          if (parsedAccounts.isNotEmpty) ...[
                            const SizedBox(width: 12),
                            Expanded(
                              child: Text(
                                'Parsed ${parsedAccounts.length} accounts ready to import',
                                style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, color: Color(0xFF10B981)),
                              ),
                            ),
                          ],
                        ],
                      ),
                      if (parseError.isNotEmpty) ...[
                        const SizedBox(height: 8),
                        Text(parseError, style: const TextStyle(fontSize: 11, color: AppColors.danger)),
                      ],
                    ],
                  ),
                ),
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(dialogCtx),
                  child: const Text('Cancel'),
                ),
                FilledButton(
                  onPressed: parsedAccounts.isEmpty
                      ? null
                      : () async {
                          Navigator.pop(dialogCtx);
                          int imported = 0;
                          for (final acc in parsedAccounts) {
                            final ok = await widget.onSave(acc);
                            if (ok) imported++;
                          }
                          if (mounted) {
                            messenger.showSnackBar(
                              SnackBar(
                                content: Text('Successfully imported $imported account(s).'),
                                behavior: SnackBarBehavior.floating,
                                backgroundColor: AppColors.success,
                              ),
                            );
                          }
                        },
                  child: Text('Import (${parsedAccounts.length})'),
                ),
              ],
            );
          },
        ),
      ),
    );
  }

  Future<void> _showCookieGrabberDialog(BuildContext context) async {
    final isLight = Theme.of(context).brightness == Brightness.light;
    await showDialog<void>(
      context: context,
      builder: (dialogCtx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: const Row(
          children: [
            Icon(Icons.extension_rounded, color: OmniSellerBrand.orange, size: 24),
            SizedBox(width: 10),
            Text('OmniSeller Chrome Cookie Grabber'),
          ],
        ),
        content: SizedBox(
          width: 500,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Extract active Facebook sessions directly from your everyday browser (Chrome, Edge, Brave, Opera) and import them into OmniSeller with 1 click.',
                style: TextStyle(fontSize: 13, color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary),
              ),
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: isLight ? OmniSellerLightTokens.surfaceInset : Colors.white.withValues(alpha: 0.04),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: isLight ? OmniSellerLightTokens.border : Colors.white12),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('How to install in 30 seconds:', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 12, color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary)),
                    const SizedBox(height: 8),
                    Text('1. Click "Open Extension Folder" below.', style: TextStyle(fontSize: 11.5, color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary)),
                    const SizedBox(height: 4),
                    Text('2. In your browser, open chrome://extensions and enable Developer mode (top right).', style: TextStyle(fontSize: 11.5, color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary)),
                    const SizedBox(height: 4),
                    Text('3. Click "Load unpacked" and select the opened folder.', style: TextStyle(fontSize: 11.5, color: isLight ? OmniSellerLightTokens.textSecondary : AppColors.textSecondary)),
                    const SizedBox(height: 4),
                    const Text('4. Log into facebook.com, click the OmniSeller icon, and click "1-Click Send to OmniSeller App"!', style: TextStyle(fontSize: 11.5, color: OmniSellerBrand.orange, fontWeight: FontWeight.w700)),
                  ],
                ),
              ),
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                decoration: BoxDecoration(
                  color: const Color(0xFF10B981).withValues(alpha: 0.1),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: const Color(0xFF10B981).withValues(alpha: 0.3)),
                ),
                child: const Row(
                  children: [
                    Icon(Icons.check_circle_rounded, color: Color(0xFF10B981), size: 16),
                    SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Local IPC listener active on port 8765 • Ready to receive sessions',
                        style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: Color(0xFF10B981)),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogCtx),
            child: const Text('Close'),
          ),
          FilledButton.icon(
            onPressed: () async {
              if (widget.backend != null) {
                final res = await widget.backend!.openCookieExtensionFolder();
                if (dialogCtx.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(
                      content: Text(res['ok'] == true
                          ? 'Opened extension directory in Explorer.'
                          : 'Could not open folder: ${res['message']}'),
                      behavior: SnackBarBehavior.floating,
                    ),
                  );
                }
              }
            },
            icon: const Icon(Icons.folder_open_rounded, size: 16),
            label: const Text('Open Extension Folder'),
          ),
        ],
      ),
    );
  }

  Future<void> _showBulkExportDialog(BuildContext context) async {
    String exportFormat = 'CSV';
    bool includeCookies = false;
    bool onlySelected = _selectedAccountIds.isNotEmpty;

    await showDialog<void>(
      context: context,
      builder: (dialogCtx) => StatefulBuilder(
        builder: (ctx, setDialogState) {
          final isLight = Theme.of(ctx).brightness == Brightness.light;
          final accountsToExport = onlySelected
              ? widget.accounts.where((a) => _selectedAccountIds.contains(a.id)).toList()
              : widget.accounts;

          String generateOutput() {
            if (exportFormat == 'JSON') {
              final list = accountsToExport.map((a) => {
                'id': a.id,
                'name': a.name,
                'group': a.group,
                'proxy': a.proxy,
                'proxyType': a.proxyType,
                if (includeCookies) 'cookies': a.cookies,
                'status': a.status,
              }).toList();
              return const JsonEncoder.withIndent('  ').convert(list);
            } else {
              final sb = StringBuffer();
              sb.writeln('name,group,proxy,status${includeCookies ? ",cookies" : ""}');
              for (final a in accountsToExport) {
                final c = includeCookies ? ',"${a.cookies.replaceAll('"', '""')}"' : '';
                sb.writeln('"${a.name}","${a.group}","${a.proxy}","${a.status}"$c');
              }
              return sb.toString();
            }
          }

          final outputText = generateOutput();

          return AlertDialog(
            title: const Text('Export Accounts Fleet', style: TextStyle(fontWeight: FontWeight.w800)),
            content: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 580),
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        ChoiceChip(
                          label: const Text('CSV Format'),
                          selected: exportFormat == 'CSV',
                          onSelected: (val) {
                            if (val) setDialogState(() => exportFormat = 'CSV');
                          },
                        ),
                        const SizedBox(width: 8),
                        ChoiceChip(
                          label: const Text('JSON Format'),
                          selected: exportFormat == 'JSON',
                          onSelected: (val) {
                            if (val) setDialogState(() => exportFormat = 'JSON');
                          },
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    CheckboxListTile(
                      value: includeCookies,
                      onChanged: (val) => setDialogState(() => includeCookies = val ?? false),
                      title: const Text('Include Session Cookies', style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700)),
                      subtitle: const Text('Warning: Cookies contain active session access. Do not share publicly.', style: TextStyle(fontSize: 10.5, color: AppColors.warning)),
                      contentPadding: EdgeInsets.zero,
                      dense: true,
                    ),
                    if (_selectedAccountIds.isNotEmpty) ...[
                      CheckboxListTile(
                        value: onlySelected,
                        onChanged: (val) => setDialogState(() => onlySelected = val ?? false),
                        title: Text('Export Only Selected (${_selectedAccountIds.length} accounts)', style: const TextStyle(fontSize: 12.5)),
                        contentPadding: EdgeInsets.zero,
                        dense: true,
                      ),
                    ],
                    const SizedBox(height: 8),
                    Container(
                      height: 160,
                      width: double.infinity,
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: isLight ? const Color(0xFFF1F5F9) : Colors.black26,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: isLight ? const Color(0xFFCBD5E1) : Colors.white12),
                      ),
                      child: SingleChildScrollView(
                        child: SelectableText(
                          outputText,
                          style: const TextStyle(fontFamily: 'monospace', fontSize: 10),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(dialogCtx),
                child: const Text('Close'),
              ),
              FilledButton.icon(
                onPressed: () {
                  UrlLauncherService.copyToClipboard(outputText);
                  Navigator.pop(dialogCtx);
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text('Account fleet copied to clipboard!'),
                      behavior: SnackBarBehavior.floating,
                    ),
                  );
                },
                icon: const Icon(Icons.copy_rounded, size: 16),
                label: const Text('Copy to Clipboard'),
              ),
            ],
          );
        },
      ),
    );
  }

  Future<void> _group(BuildContext context) async {
    final name = await showDialog<String>(
      context: context,
      builder: (dialog) => OwnedTextControllerDialog(
        builder: (input) => AlertDialog(
          title: const Text('Create account group'),
          content: TextField(
            controller: input,
            autofocus: true,
            maxLength: 80,
            decoration: const InputDecoration(
              hintText: 'For example: High Activity Profiles',
              labelText: 'Group Name',
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialog),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () {
                final val = input.text.trim();
                if (val.isNotEmpty) {
                  Navigator.pop(dialog, val);
                }
              },
              child: const Text('Create'),
            ),
          ],
        ),
      ),
    );
    if (name != null && name.trim().isNotEmpty) {
      await widget.onCreateGroup(name.trim());
    }
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;

    final filteredAccounts = widget.accounts.where((account) {
      if (_searchQuery.isNotEmpty) {
        final q = _searchQuery.toLowerCase();
        if (!account.name.toLowerCase().contains(q) &&
            !account.group.toLowerCase().contains(q) &&
            !account.id.toLowerCase().contains(q)) {
          return false;
        }
      }
      if (_statusFilter == 'Ready' && !account.ready) {
        return false;
      }
      if (_statusFilter == 'Blocked' && !account.blocked) {
        return false;
      }
      if (_statusFilter == 'Pending' && (account.ready || account.blocked)) {
        return false;
      }
      if (_groupFilter != 'All' && account.group != _groupFilter) {
        return false;
      }
      return true;
    }).toList();

    return CustomScrollView(
      slivers: [
        SliverPadding(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 0),
          sliver: SliverToBoxAdapter(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(
            spacing: 16,
            runSpacing: 12,
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              ConstrainedBox(
                constraints: const BoxConstraints(minWidth: 240),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Facebook Accounts',
                      style: Theme.of(context).textTheme.headlineLarge,
                    ),
                    const SizedBox(height: 7),
                    Text(
                      'Each Facebook profile operates in its own isolated browser profile container.',
                      style: TextStyle(
                        color: isLight ? AppColors.lightTextSecondary : AppColors.textSecondary,
                        fontSize: 13,
                      ),
                    ),
                  ],
                ),
              ),
              Wrap(
                spacing: 10,
                runSpacing: 10,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  OutlinedButton.icon(
                    onPressed: (_isPingingAll || widget.busy) ? null : _handlePingAllProxies,
                    icon: _isPingingAll
                        ? const SizedBox(
                            width: 14,
                            height: 14,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.bolt_rounded, size: 16, color: AppColors.accent),
                    label: Text(
                      _isPingingAll
                          ? 'Pinging ($_pingedCount/$_totalProxiesToPing)...'
                          : 'Ping All Proxies',
                    ),
                  ),
                  OutlinedButton.icon(
                    onPressed: widget.busy ? null : () => _showBulkImportDialog(context),
                    icon: const Icon(Icons.file_upload_outlined, size: 16),
                    label: const Text('Import'),
                  ),
                  OutlinedButton.icon(
                    onPressed: widget.busy ? null : () => _showBulkExportDialog(context),
                    icon: const Icon(Icons.file_download_outlined, size: 16),
                    label: const Text('Export'),
                  ),
                  OutlinedButton.icon(
                    onPressed: widget.busy ? null : () => _showCookieGrabberDialog(context),
                    icon: const Icon(Icons.extension_rounded, size: 16, color: OmniSellerBrand.orange),
                    label: const Text('Cookie Grabber'),
                  ),
                  OutlinedButton.icon(
                    onPressed: () => _showAntiBanSafetyGuideDialog(context),
                    icon: const Icon(Icons.shield_outlined, size: 16, color: OmniSellerBrand.orange),
                    label: const Text('Anti-Ban & Safety Rules'),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: OmniSellerBrand.orange,
                      side: BorderSide(color: OmniSellerBrand.orange.withValues(alpha: 0.5)),
                    ),
                  ),
                  OutlinedButton.icon(
                    onPressed: widget.busy ? null : () => _group(context),
                    icon: const Icon(Icons.group_add_rounded, size: 16),
                    label: const Text('New Group'),
                  ),
                  if (widget.backend != null)
                    FilledButton.icon(
                      style: FilledButton.styleFrom(
                        backgroundColor: OmniSellerBrand.orange,
                        foregroundColor: Colors.white,
                      ),
                      onPressed: widget.busy ? null : () => _showAutoCreateAccountDialog(context),
                      icon: const Icon(Icons.auto_awesome, size: 16),
                      label: const Text('Auto-Create Account'),
                    ),
                  FilledButton.icon(
                    onPressed: widget.busy ? null : () => _edit(context),
                    icon: const Icon(Icons.add_rounded, size: 16),
                    label: const Text('Add Account'),
                  ),
                ],
              ),
            ],
          ),
          if (widget.message.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 14),
              child: Text(
                widget.message,
                style: const TextStyle(
                  color: AppColors.warning,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          const SizedBox(height: 20),

          GlassCard(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            child: Row(
              children: [
                Expanded(
                  flex: 3,
                  child: TextField(
                    controller: _searchCtrl,
                    style: TextStyle(
                      color: isLight ? AppColors.lightTextPrimary : AppColors.textPrimary,
                    ),
                    decoration: InputDecoration(
                      hintText: 'Search by account name, group, or ID…',
                      prefixIcon: const Icon(Icons.search_rounded, size: 18),
                      suffixIcon: _searchQuery.isNotEmpty
                          ? IconButton(
                              icon: const Icon(Icons.clear_rounded, size: 16),
                              onPressed: () {
                                _searchCtrl.clear();
                                setState(() => _searchQuery = '');
                              },
                            )
                          : null,
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 10,
                      ),
                    ),
                    onChanged: (v) => setState(() => _searchQuery = v.trim()),
                  ),
                ),
                const SizedBox(width: 14),
                SizedBox(
                  width: 160,
                  child: AppDropdown<String>(
                    value: _statusFilter,
                    items: const [
                      DropdownItem(value: 'All', label: 'All Statuses'),
                      DropdownItem(
                        value: 'Ready',
                        label: 'Ready',
                        badge: 'Active',
                        badgeColor: AppColors.success,
                      ),
                      DropdownItem(
                        value: 'Blocked',
                        label: 'Blocked',
                        badge: 'Alert',
                        badgeColor: AppColors.danger,
                      ),
                      DropdownItem(
                        value: 'Pending',
                        label: 'Pending',
                        badge: 'Action',
                        badgeColor: AppColors.warning,
                      ),
                    ],
                    onChanged: (val) {
                      if (val != null) setState(() => _statusFilter = val);
                    },
                  ),
                ),
                if (widget.groups.isNotEmpty) ...[
                  const SizedBox(width: 12),
                  SizedBox(
                    width: 180,
                    child: AppDropdown<String>(
                      value: _groupFilter,
                      items: [
                        const DropdownItem(value: 'All', label: 'All Groups'),
                        ...widget.groups.map(
                          (g) => DropdownItem(value: g, label: g),
                        ),
                      ],
                      onChanged: (val) {
                        if (val != null) setState(() => _groupFilter = val);
                      },
                    ),
                  ),
                ],
              ],
            ),
          ),
          const SizedBox(height: 20),
              ],
            ),
          ),
        ),
        if (filteredAccounts.isEmpty)
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
            sliver: SliverToBoxAdapter(
              child: EmptyStateView(
                icon: PhosphorIconsRegular.users,
                iconColor: OmniIconColors.skyBlue,
                title: _searchQuery.isNotEmpty || _statusFilter != 'All'
                    ? 'No matching accounts'
                    : 'No saved accounts yet',
                message: _searchQuery.isNotEmpty || _statusFilter != 'All'
                    ? 'Try clearing the search query or status filter.'
                    : 'Add your first Facebook account to get started with marketplace automation.',
                actionLabel: _searchQuery.isNotEmpty || _statusFilter != 'All'
                    ? null
                    : 'Add Account',
                onAction: _searchQuery.isNotEmpty || _statusFilter != 'All'
                    ? null
                    : () => _edit(context),
              ),
            ),
          )
        else
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
            sliver: SliverList.separated(
              itemCount: filteredAccounts.length,
              separatorBuilder: (_, _) => const SizedBox(height: 12),
              itemBuilder: (context, index) {
                final account = filteredAccounts[index];
                final isSelected = _selectedAccountIds.contains(account.id);
                final isOpening = _openingAccountId == account.id;
                final isSyncing = _syncingAccountId == account.id;
                final trust = AccountTrustInfo.compute(account);

                return LasharyContextMenuRegion(
                  items: [
                    ContextMenuItem(
                      label: 'Account Health & Safety Meter',
                      icon: Icons.health_and_safety_rounded,
                      onTap: () => _showAccountHealth(account),
                    ),
                    ContextMenuItem(
                      label: 'Open Browser Profile',
                      icon: Icons.launch_rounded,
                      onTap: () => _handleOpen(account),
                    ),
                    ContextMenuItem(
                      label: 'Sync Session & Cookies',
                      icon: Icons.sync_rounded,
                      onTap: () => _handleSyncSession(account),
                    ),
                    ContextMenuItem(
                      label: 'Edit Account',
                      icon: Icons.edit_rounded,
                      onTap: () => _edit(context, account),
                    ),
                    ContextMenuItem(
                      label: 'Duplicate Account',
                      icon: Icons.copy_rounded,
                      onTap: () => _duplicate(account),
                    ),
                    ContextMenuItem(
                      label: 'Copy Account ID',
                      icon: Icons.fingerprint_rounded,
                      onTap: () => UrlLauncherService.copyToClipboard(account.id),
                    ),
                    ContextMenuItem(
                      label: 'Copy Name',
                      icon: Icons.text_fields_rounded,
                      onTap: () => UrlLauncherService.copyToClipboard(account.name),
                    ),
                    if (account.proxy.isNotEmpty)
                      ContextMenuItem(
                        label: 'Ping Proxy Connection',
                        icon: Icons.network_check_rounded,
                        onTap: () => _handleTestProxy(account),
                      ),
                    ContextMenuItem(
                      label: 'Delete Account',
                      icon: Icons.delete_forever_rounded,
                      isDestructive: true,
                      dividerBefore: true,
                      onTap: () => _delete(account),
                    ),
                  ],
                  child: _AccountCardRow(
                    index: index + 1,
                    account: account,
                    trust: trust,
                    onShowHealth: () => _showAccountHealth(account),
                    isSelected: isSelected,
                    isOpening: isOpening,
                    isSyncing: isSyncing,
                    proxyStatus: _proxyStatuses[account.id],
                    isTestingProxy: _testingProxyIds.contains(account.id),
                    onTestProxy: () => _handleTestProxy(account),
                    onToggleSelect: (val) {
                      setState(() {
                        if (val == true) {
                          _selectedAccountIds.add(account.id);
                        } else {
                          _selectedAccountIds.remove(account.id);
                        }
                      });
                    },
                    onOpen: () => _handleOpen(account),
                    onSyncSession: () => _handleSyncSession(account),
                    onWarmup: () => _handleWarmupAccount(account),
                    onEdit: widget.busy ? null : () => _edit(context, account),
                    onDelete: widget.busy ? null : () => _delete(account),
                  ),
                );
              },
            ),
          ),
      ],
    );
  }


  Future<void> _handleWarmupAccount(AccountSummary account) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Row(
          children: [
            const Icon(Icons.whatshot_rounded, color: OmniSellerBrand.orange),
            const SizedBox(width: 8),
            Text('48h Organic Warmup: ${account.name}'),
          ],
        ),
        content: const Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'This routine runs natural human social simulation on Facebook:',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            SizedBox(height: 8),
            Text('• Smooth bezier-eased mouse scrolling through the home feed'),
            Text('• Natural dwell pauses (4–12s) simulating reading and viewing'),
            Text('• Organic Marketplace exploration to build local trust reputation'),
            Text('• Automatic live session cookie sync upon completion'),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          FilledButton.icon(
            onPressed: () => Navigator.pop(ctx, true),
            style: FilledButton.styleFrom(backgroundColor: OmniSellerBrand.orange),
            icon: const Icon(Icons.play_arrow_rounded, size: 16),
            label: const Text('Start Warmup Session'),
          ),
        ],
      ),
    );

    if (confirmed == true && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Starting organic warmup session for ${account.name}...'),
          backgroundColor: OmniSellerBrand.orange,
        ),
      );
      try {
        if (widget.backend != null) {
          final res = await widget.backend!.postTask('/v1/accounts/warmup-organic-live', {
            'account_id': account.id,
            'duration_minutes': 3,
          });
          if (mounted) {
            final ok = res['ok'] != false;
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(
                  res['message']?.toString() ??
                      res['error']?.toString() ??
                      (ok ? 'Warmup session completed successfully!' : 'Warmup failed.'),
                ),
                backgroundColor: ok ? AppColors.success : AppColors.danger,
              ),
            );
          }
        }
      } catch (e) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('Warmup notice: $e'), backgroundColor: AppColors.danger),
          );
        }
      }
    }
  }

  void _showAntiBanSafetyGuideDialog(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: OmniSellerBrand.orange.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Icon(Icons.shield_rounded, color: OmniSellerBrand.orange, size: 20),
            ),
            const SizedBox(width: 10),
            const Text(
              'Account Safety & Anti-Ban Protocol',
              style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16),
            ),
          ],
        ),
        content: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 580),
          child: SingleChildScrollView(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'Follow these 4 Golden Rules to run multiple Facebook accounts indefinitely without checkpoint flags or shadowbans.',
                  style: TextStyle(
                    fontSize: 12.5,
                    color: isLight ? AppColors.lightTextSecondary : AppColors.textSecondary,
                  ),
                ),
                const SizedBox(height: 16),
                _buildSafetyRuleItem(
                  icon: Icons.wifi_lock_rounded,
                  color: OmniSellerBrand.orange,
                  title: '1. Residential or 4G Mobile Proxies (Mandatory)',
                  description:
                      'Never run more than 2 accounts on your home Wi-Fi IP address. Assign each account a dedicated SOCKS5 or HTTP residential/mobile proxy in the account proxy tab.',
                ),
                const SizedBox(height: 12),
                _buildSafetyRuleItem(
                  icon: Icons.timer_outlined,
                  color: const Color(0xFF10B981),
                  title: '2. The 48-Hour Organic Warmup Period',
                  description:
                      'For freshly purchased, cold, or aged accounts, run the built-in Warmup tool (news browsing, video watching, organic marketplace browsing) for 48 hours before running batch listing automation.',
                ),
                const SizedBox(height: 12),
                _buildSafetyRuleItem(
                  icon: Icons.speed_rounded,
                  color: const Color(0xFFA855F7),
                  title: '3. Gradual Daily Velocity Ramp-Up',
                  description:
                      'Start conservative: Day 1–3 post 5–10 drafts/day. Day 4–7 post 15–20 drafts/day. After 1 week, you can safely unleash full 25–50 drafts/day with Thunder Blast.',
                ),
                const SizedBox(height: 12),
                _buildSafetyRuleItem(
                  icon: Icons.tab_unselected_rounded,
                  color: const Color(0xFF3B82F6),
                  title: '4. Zero Dual-Browser Collisions',
                  description:
                      'Never log into the same Facebook account on your regular personal Chrome/Edge browser or mobile app while OmniSeller’s isolated browser session is actively running.',
                ),
              ],
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Close'),
          ),
          FilledButton.icon(
            style: FilledButton.styleFrom(
              backgroundColor: OmniSellerBrand.orange,
              foregroundColor: Colors.white,
            ),
            onPressed: () {
              Navigator.pop(ctx);
              if (widget.onNavigate != null) {
                widget.onNavigate!(AppNavRoutes.idWarmup);
              }
            },
            icon: const Icon(Icons.fitness_center_rounded, size: 16),
            label: const Text('Open Warmup Engine'),
          ),
        ],
      ),
    );
  }

  Widget _buildSafetyRuleItem({
    required IconData icon,
    required Color color,
    required String title,
    required String description,
  }) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: color.withValues(alpha: 0.25)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: color, size: 20),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: color),
                ),
                const SizedBox(height: 3),
                Text(
                  description,
                  style: const TextStyle(fontSize: 12, height: 1.4),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class AccountTrustInfo {
  const AccountTrustInfo({
    required this.score,
    required this.stage,
    required this.stageLabel,
    required this.color,
    required this.dailyCap,
    required this.summary,
    required this.checks,
  });

  final int score;
  final String stage;
  final String stageLabel;
  final Color color;
  final int dailyCap;
  final String summary;
  final List<Map<String, dynamic>> checks;

  static AccountTrustInfo compute(AccountSummary account) {
    if (account.blocked) {
      return const AccountTrustInfo(
        score: 12,
        stage: 'restricted',
        stageLabel: 'Restricted',
        color: Color(0xFFEF4444),
        dailyCap: 0,
        summary: 'Account has a Facebook security restriction or checkpoint.',
        checks: [
          {'title': 'Account Status', 'pass': false, 'desc': 'Flagged or blocked by security checkpoint'},
          {'title': 'Session Cookies', 'pass': false, 'desc': 'Session authorization invalidated'},
          {'title': 'Proxy Isolation', 'pass': false, 'desc': 'IP reputation needs reset'},
        ],
      );
    }

    int score = 0;
    final checks = <Map<String, dynamic>>[];

    // Factor 1: Account Ready & Authorized (+30)
    if (account.ready) {
      score += 30;
      checks.add({'title': 'Account Status', 'pass': true, 'desc': 'Active & ready for automation tasks'});
    } else {
      score += 10;
      checks.add({'title': 'Account Status', 'pass': false, 'desc': 'Pending session authorization'});
    }

    // Factor 2: Session Cookies & c_user (+25)
    final hasCookies = account.cookies.isNotEmpty || account.cUser.isNotEmpty;
    if (hasCookies) {
      score += 25;
      checks.add({'title': 'Session Persistence', 'pass': true, 'desc': 'Encrypted c_user & session cookies loaded'});
    } else {
      score += 5;
      checks.add({'title': 'Session Persistence', 'pass': false, 'desc': 'Missing cookies; requires full login flow'});
    }

    // Factor 3: Dedicated Proxy Isolation (+25)
    if (account.proxyEnabled && account.proxy.trim().isNotEmpty) {
      score += 25;
      checks.add({'title': 'Dedicated Proxy', 'pass': true, 'desc': 'Dedicated ${account.proxyType} attached to isolate IP footprint'});
    } else {
      score += 5;
      checks.add({'title': 'Dedicated Proxy', 'pass': false, 'desc': 'Direct connection; shared IP subnet risk'});
    }

    // Factor 4: Activity History & Incubation (+20)
    final hasActivity = account.lastActivity.isNotEmpty && account.lastActivity != 'Never';
    if (hasActivity) {
      score += 20;
      checks.add({'title': 'Activity Record', 'pass': true, 'desc': 'Established automation history registered'});
    } else {
      score += 5;
      checks.add({'title': 'Activity Record', 'pass': false, 'desc': 'Fresh profile; incubation warmup recommended'});
    }

    score = score.clamp(10, 100);

    if (score < 40) {
      return AccountTrustInfo(
        score: score,
        stage: 'warmup',
        stageLabel: 'Warmup',
        color: const Color(0xFFF59E0B),
        dailyCap: 5,
        summary: 'New or unverified account. Recommended safe limit is 3–5 listings/day.',
        checks: checks,
      );
    } else if (score < 80) {
      return AccountTrustInfo(
        score: score,
        stage: 'warming',
        stageLabel: 'Warming',
        color: OmniSellerBrand.orange,
        dailyCap: 15,
        summary: 'Account has healthy trust momentum. Recommended safe limit is 8–15 listings/day.',
        checks: checks,
      );
    } else {
      return AccountTrustInfo(
        score: score,
        stage: 'mature',
        stageLabel: 'Mature',
        color: const Color(0xFF10B981),
        dailyCap: 25,
        summary: 'Mature high-trust profile. Safe for high-frequency listing (20–25+/day).',
        checks: checks,
      );
    }
  }
}

Widget _buildProxyBadge({
  required BuildContext context,
  required AccountSummary account,
  required Map<String, dynamic>? proxyStatus,
  required bool isTesting,
  required VoidCallback? onTest,
  required bool isLight,
}) {
  Color badgeColor;
  Color borderColor;
  Color textColor;
  String text;
  IconData icon;

  if (isTesting) {
    badgeColor = isLight ? const Color(0xFFF1F5F9) : Colors.white.withValues(alpha: 0.06);
    borderColor = isLight ? const Color(0xFFCBD5E1) : Colors.white.withValues(alpha: 0.14);
    textColor = isLight ? AppColors.lightTextSecondary : AppColors.textSecondary;
    text = 'Testing ${account.proxyType}...';
    icon = Icons.sync_rounded;
  } else if (proxyStatus == null) {
    badgeColor = isLight ? const Color(0xFFF1F5F9) : Colors.white.withValues(alpha: 0.06);
    borderColor = isLight ? const Color(0xFFCBD5E1) : Colors.white.withValues(alpha: 0.14);
    textColor = isLight ? AppColors.lightTextSecondary : AppColors.textSecondary;
    text = '[${account.proxyType}] Configured • Tap to Ping';
    icon = Icons.shield_rounded;
  } else if (proxyStatus['ok'] == true) {
    final latency = (proxyStatus['latency_ms'] as num?)?.toInt() ?? 0;
    final ip = proxyStatus['ip']?.toString() ?? '';
    final country = proxyStatus['country']?.toString() ?? '';
    final ipSnippet = ip.isNotEmpty ? ' • $ip' : '';
    final countrySnippet = country.isNotEmpty ? ' ($country)' : '';

    if (latency < 180) {
      badgeColor = const Color(0xFF10B981).withValues(alpha: 0.12);
      borderColor = const Color(0xFF10B981).withValues(alpha: 0.45);
      textColor = const Color(0xFF10B981);
      text = '[${account.proxyType}] ${latency}ms Optimal$ipSnippet$countrySnippet';
      icon = Icons.bolt_rounded;
    } else if (latency <= 450) {
      badgeColor = const Color(0xFFF59E0B).withValues(alpha: 0.12);
      borderColor = const Color(0xFFF59E0B).withValues(alpha: 0.45);
      textColor = const Color(0xFFF59E0B);
      text = '[${account.proxyType}] ${latency}ms Moderate$ipSnippet$countrySnippet';
      icon = Icons.speed_rounded;
    } else {
      badgeColor = const Color(0xFFEF4444).withValues(alpha: 0.12);
      borderColor = const Color(0xFFEF4444).withValues(alpha: 0.45);
      textColor = const Color(0xFFEF4444);
      text = '[${account.proxyType}] ${latency}ms High Latency$ipSnippet$countrySnippet';
      icon = Icons.warning_amber_rounded;
    }
  } else {
    badgeColor = const Color(0xFFEF4444).withValues(alpha: 0.12);
    borderColor = const Color(0xFFEF4444).withValues(alpha: 0.45);
    textColor = const Color(0xFFEF4444);
    final msg = proxyStatus['message']?.toString() ?? 'Offline';
    final shortMsg = msg.contains('Cannot reach') ? 'Port Offline' : 'Offline';
    text = '[${account.proxyType}] $shortMsg • Tap to retry';
    icon = Icons.error_outline_rounded;
  }

  return InkWell(
    onTap: onTest,
    borderRadius: BorderRadius.circular(6),
    child: Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
      decoration: BoxDecoration(
        color: badgeColor,
        borderRadius: BorderRadius.circular(6),
        border: Border.all(color: borderColor, width: 0.8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (isTesting)
            const SizedBox(
              width: 9,
              height: 9,
              child: CircularProgressIndicator(strokeWidth: 1.5),
            )
          else
            Icon(icon, size: 11, color: textColor),
          const SizedBox(width: 4),
          Text(
            text,
            style: TextStyle(
              fontSize: 10,
              fontWeight: FontWeight.w700,
              color: textColor,
            ),
          ),
        ],
      ),
    ),
  );
}

void _showAccountHealthSheet(
  BuildContext context,
  AccountSummary account,
  AccountTrustInfo trust, {
  required VoidCallback onSyncSession,
  ValueChanged<int>? onNavigate,
}) {
  final isLight = Theme.of(context).brightness == Brightness.light;
  showDialog<void>(
    context: context,
    builder: (dialogCtx) => AlertDialog(
      backgroundColor: isLight ? Colors.white : const Color(0xFF1E293B),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      titlePadding: const EdgeInsets.fromLTRB(24, 20, 24, 12),
      contentPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 8),
      actionsPadding: const EdgeInsets.fromLTRB(24, 12, 24, 20),
      title: Row(
        children: [
          Icon(Icons.health_and_safety_rounded, color: trust.color, size: 24),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Account Health & Trust Meter',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w800,
                    color: isLight ? AppColors.lightTextPrimary : AppColors.textPrimary,
                  ),
                ),
                Text(
                  account.name.isNotEmpty ? account.name : account.id,
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w500,
                    color: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
                  ),
                ),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: trust.color.withValues(alpha: 0.15),
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: trust.color.withValues(alpha: 0.4)),
            ),
            child: Text(
              '${trust.score}% Trust',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w800,
                color: trust.color,
              ),
            ),
          ),
        ],
      ),
      content: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 480),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Trust Progress Bar
            ClipRRect(
              borderRadius: BorderRadius.circular(4),
              child: LinearProgressIndicator(
                value: trust.score / 100.0,
                minHeight: 8,
                backgroundColor: isLight ? Colors.black12 : Colors.white12,
                valueColor: AlwaysStoppedAnimation<Color>(trust.color),
              ),
            ),
            const SizedBox(height: 12),

            // Stage & Safe Daily Cap
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: isLight ? const Color(0xFFF8FAFC) : const Color(0xFF0F172A),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(
                  color: isLight ? const Color(0xFFE2E8F0) : const Color(0xFF334155),
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Text(
                        trust.stageLabel,
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w800,
                          color: trust.color,
                        ),
                      ),
                      const Spacer(),
                      Text(
                        'Safe Limit: ${trust.dailyCap} listings / day',
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                          color: isLight ? AppColors.lightTextPrimary : AppColors.textPrimary,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(
                    trust.summary,
                    style: TextStyle(
                      fontSize: 11.5,
                      color: isLight ? AppColors.lightTextSecondary : AppColors.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),

            // Diagnostics Checklist
            Text(
              'HEALTH FACTORS & SAFETY CHECKS',
              style: TextStyle(
                fontSize: 10,
                letterSpacing: 0.6,
                fontWeight: FontWeight.w800,
                color: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
              ),
            ),
            const SizedBox(height: 8),
            ...trust.checks.map(
              (chk) => Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(
                      chk['pass'] == true ? Icons.check_circle_rounded : Icons.warning_amber_rounded,
                      size: 16,
                      color: chk['pass'] == true ? const Color(0xFF10B981) : const Color(0xFFF59E0B),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            chk['title'] as String,
                            style: TextStyle(
                              fontSize: 11.5,
                              fontWeight: FontWeight.w700,
                              color: isLight ? AppColors.lightTextPrimary : AppColors.textPrimary,
                            ),
                          ),
                          Text(
                            chk['desc'] as String,
                            style: TextStyle(
                              fontSize: 10.5,
                              color: isLight ? AppColors.lightTextMuted : AppColors.textMuted,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
      actions: [
        if (onNavigate != null)
          FilledButton.icon(
            onPressed: () {
              Navigator.pop(dialogCtx);
              onNavigate(AppNavRoutes.idWarmup);
            },
            icon: const Icon(Icons.fitness_center_rounded, size: 15),
            label: const Text('Start Warm-Up Routine', style: TextStyle(fontSize: 12)),
            style: FilledButton.styleFrom(
              backgroundColor: AppColors.primary,
            ),
          ),
        OutlinedButton.icon(
          onPressed: () {
            Navigator.pop(dialogCtx);
            onSyncSession();
          },
          icon: const Icon(Icons.sync_rounded, size: 15),
          label: const Text('Sync Session', style: TextStyle(fontSize: 12)),
        ),
        TextButton(
          onPressed: () => Navigator.pop(dialogCtx),
          child: const Text('Close'),
        ),
      ],
    ),
  );
}
