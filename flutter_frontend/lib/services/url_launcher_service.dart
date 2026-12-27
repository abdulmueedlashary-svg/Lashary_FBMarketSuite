import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';

abstract final class UrlLauncherService {
  static Future<bool> openUrl(String url) async {
    final cleanUrl = url.trim();
    if (cleanUrl.isEmpty) return false;
    try {
      if (Platform.isWindows) {
        final result = await Process.run('rundll32.exe', [
          'url.dll,FileProtocolHandler',
          cleanUrl,
        ]);
        if (result.exitCode == 0) return true;
        final explorerResult = await Process.run('explorer.exe', [cleanUrl]);
        return explorerResult.exitCode == 0;
      }
    } catch (e) {
      debugPrint('[UrlLauncherService] Failed to launch: $e');
    }
    return false;
  }

  static Future<bool> openBrowser(String url) => openUrl(url);

  static Future<bool> openEmail(
    String email, {
    String subject = '',
    String body = '',
  }) async {
    final uri = Uri(
      scheme: 'mailto',
      path: email,
      queryParameters: {
        if (subject.isNotEmpty) 'subject': subject,
        if (body.isNotEmpty) 'body': body,
      },
    );
    return openUrl(uri.toString());
  }

  static Future<bool> openWhatsApp(
    String phoneNumber, {
    String text = '',
  }) async {
    final cleanNumber = phoneNumber.replaceAll(RegExp(r'[^0-9]'), '');
    final query = text.isNotEmpty ? '?text=${Uri.encodeComponent(text)}' : '';
    return openUrl('https://wa.me/$cleanNumber$query');
  }

  static Future<void> copyToClipboard(String text) async {
    await Clipboard.setData(ClipboardData(text: text));
  }

  static Future<String?> pickFile({
    List<String> allowedExtensions = const [],
    String dialogTitle = 'Select File',
  }) async {
    if (Platform.isWindows) {
      try {
        final filter = allowedExtensions.isNotEmpty
            ? allowedExtensions.map((e) => '*.$e').join(';')
            : '*.*';
        final script = '''
[System.Reflection.Assembly]::LoadWithPartialName("System.windows.forms") | Out-Null
\$dlg = New-Object System.Windows.Forms.OpenFileDialog
\$dlg.Title = "$dialogTitle"
\$dlg.Filter = "Supported Files ($filter)|$filter|All Files (*.*)|*.*"
if (\$dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
  Write-Output \$dlg.FileName
}
''';
        final res = await Process.run('powershell', ['-NoProfile', '-NonInteractive', '-Command', script]);
        if (res.exitCode == 0) {
          final filePath = res.stdout.toString().trim();
          if (filePath.isNotEmpty && File(filePath).existsSync()) {
            return await File(filePath).readAsString();
          }
        }
      } catch (_) {}
    }
    return null;
  }

  static String buildWhatsAppActivationMessage({
    required String displayName,
    required String email,
    required String accountId,
    String requestedPlan = 'Solo',
    int seatCount = 1,
    String billingCycle = 'monthly',
    String deviceId = '',
    String osVersion = '',
    String appVersion = '1.5.0-rc.3',
  }) {
    final cycleText = billingCycle.toLowerCase() == 'annual' ? 'Annual (20% Savings)' : 'Monthly';
    return 'Hello, I would like to activate my OmniSeller account.\n\n'
        'Name: $displayName\n'
        'Email: $email\n'
        'Account ID: $accountId\n'
        'Requested Plan: $requestedPlan ($cycleText)\n'
        'Requested Seats: $seatCount\n'
        'Device ID: $deviceId\n'
        'Operating System: $osVersion\n'
        'App Version: $appVersion\n\n'
        'Please send me the account number and bank name.';
  }

  static String buildWhatsAppDeviceSupportMessage({
    required String displayName,
    required String email,
    required String accountId,
    required String planName,
    required int seatLimit,
    required int approvedCount,
    required String newDeviceId,
    String appVersion = '1.5.0-rc.3',
  }) {
    final issue = (seatLimit > 0 && approvedCount >= seatLimit)
        ? 'The plan seat limit is full. Please replace/reset an approved device.'
        : 'Please approve this computer for my account.';
    return 'Hello, I need OmniSeller device support.\n\n'
        'Name: $displayName\n'
        'Email: $email\n'
        'Account ID: $accountId\n'
        'Plan: $planName\n'
        'Approved Devices: $approvedCount / $seatLimit\n'
        'New Device ID: $newDeviceId\n'
        'App Version: $appVersion\n\n'
        '$issue';
  }

  static Future<bool> openLogsFolder() async {
    final appData = Platform.environment['APPDATA'] ?? '';
    final logDir = appData.isNotEmpty
        ? '$appData\\LasharyFBMarketSuite\\logs'
        : 'logs';
    try {
      if (Platform.isWindows) {
        final result = await Process.run('explorer.exe', [logDir]);
        return result.exitCode == 0;
      }
    } catch (e) {
      debugPrint('[UrlLauncherService] Failed to open logs folder: $e');
    }
    return false;
  }

  static Future<bool> openTestReportFolder() async {
    final userProfile = Platform.environment['USERPROFILE'] ?? '';
    final reportsDir = userProfile.isNotEmpty
        ? '$userProfile\\Desktop\\Lashary Test Reports'
        : 'Lashary Test Reports';
    try {
      if (Platform.isWindows) {
        final result = await Process.run('explorer.exe', [reportsDir]);
        return result.exitCode == 0;
      }
    } catch (_) {}
    return false;
  }
}
