int _asInt(Object? value) =>
    value is num ? value.toInt() : int.tryParse('$value') ?? 0;
double _asDouble(Object? value) =>
    value is num ? value.toDouble() : double.tryParse('$value') ?? 0.0;
String _asStr(Object? value) => value == null ? '' : '$value';

class SystemMetrics {
  const SystemMetrics({
    required this.cpuPercent,
    required this.cpuTemp,
    required this.cpuName,
    required this.logicalProcessors,
    required this.ramPercent,
    required this.ramUsedBytes,
    required this.ramTotalBytes,
    required this.diskPercent,
    required this.diskUsedBytes,
    required this.diskTotalBytes,
    required this.availableStorageBytes,
    required this.processMemoryBytes,
    required this.gpuAvailable,
    required this.gpuPercent,
    required this.gpuTemp,
    required this.gpuName,
    required this.gpuMemoryBytes,
    required this.fanAvailable,
    required this.fanRpm,
    required this.fanStatus,
    required this.backendStatus,
    required this.browserRuntimeStatus,
    required this.schedulerStatus,
  });

  factory SystemMetrics.fromJson(Map<String, dynamic> json) => SystemMetrics(
    cpuPercent: _asDouble(json['cpuPercent']),
    cpuTemp: json['cpuTemp'] == null ? null : _asDouble(json['cpuTemp']),
    cpuName: _asStr(json['cpuName']),
    logicalProcessors: _asInt(json['logicalProcessors']),
    ramPercent: _asDouble(json['ramPercent']),
    ramUsedBytes: _asInt(json['ramUsedBytes']),
    ramTotalBytes: _asInt(json['ramTotalBytes']),
    diskPercent: _asDouble(json['diskPercent']),
    diskUsedBytes: _asInt(json['diskUsedBytes']),
    diskTotalBytes: _asInt(json['diskTotalBytes']),
    availableStorageBytes: _asInt(json['availableStorageBytes']),
    processMemoryBytes: _asInt(json['processMemoryBytes']),
    gpuAvailable: json['gpuAvailable'] == true,
    gpuPercent: json['gpuPercent'] == null
        ? null
        : _asDouble(json['gpuPercent']),
    gpuTemp: json['gpuTemp'] == null ? null : _asDouble(json['gpuTemp']),
    gpuName: _asStr(json['gpuName']),
    gpuMemoryBytes: _asInt(json['gpuMemoryBytes']),
    fanAvailable: json['fanAvailable'] == true,
    fanRpm: json['fanRpm'] == null ? null : _asInt(json['fanRpm']),
    fanStatus: _asStr(json['fanStatus']),
    backendStatus: _asStr(json['backendStatus']),
    browserRuntimeStatus: _asStr(json['browserRuntimeStatus']),
    schedulerStatus: _asStr(json['schedulerStatus']),
  );

  static const empty = SystemMetrics(
    cpuPercent: 0,
    cpuTemp: null,
    cpuName: 'Windows processor',
    logicalProcessors: 0,
    ramPercent: 0,
    ramUsedBytes: 0,
    ramTotalBytes: 0,
    diskPercent: 0,
    diskUsedBytes: 0,
    diskTotalBytes: 0,
    availableStorageBytes: 0,
    processMemoryBytes: 0,
    gpuAvailable: false,
    gpuPercent: null,
    gpuTemp: null,
    gpuName: 'Graphics adapter',
    gpuMemoryBytes: 0,
    fanAvailable: false,
    fanRpm: null,
    fanStatus: 'Hardware sensor access is not available',
    backendStatus: 'Connected',
    browserRuntimeStatus: 'Playwright Ready',
    schedulerStatus: 'Active',
  );

  final double cpuPercent, ramPercent, diskPercent;
  final double? cpuTemp, gpuTemp, gpuPercent;
  final String cpuName,
      gpuName,
      fanStatus,
      backendStatus,
      browserRuntimeStatus,
      schedulerStatus;
  final int logicalProcessors,
      ramUsedBytes,
      ramTotalBytes,
      diskUsedBytes,
      diskTotalBytes,
      availableStorageBytes,
      processMemoryBytes,
      gpuMemoryBytes;
  final bool gpuAvailable, fanAvailable;
  final int? fanRpm;

  String get cpuTempText =>
      cpuTemp != null ? '${cpuTemp!.toStringAsFixed(0)}°C' : 'N/A';
  String get gpuTempText =>
      gpuTemp != null ? '${gpuTemp!.toStringAsFixed(0)}°C' : 'N/A';
  int get cpuCores => logicalProcessors > 0 ? logicalProcessors : 4;
  String get ramUsedFormatted => _formatBytes(ramUsedBytes);
  String get ramTotalFormatted => _formatBytes(ramTotalBytes);
  String get ramAvailableFormatted => _formatBytes(
    ramTotalBytes > ramUsedBytes
        ? ramTotalBytes - ramUsedBytes
        : availableStorageBytes,
  );
  String get diskUsedFormatted => _formatBytes(diskUsedBytes);
  String get diskTotalFormatted => _formatBytes(diskTotalBytes);
  String get availableStorageFormatted => _formatBytes(availableStorageBytes);
  String get appMemoryFormatted => _formatBytes(processMemoryBytes);
  String get gpuMemoryFormatted => _formatBytes(gpuMemoryBytes);
}

String _formatBytes(int bytes) {
  if (bytes <= 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  var value = bytes.toDouble();
  var unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit++;
  }
  return '${value.toStringAsFixed(1)} ${units[unit]}';
}

class DashboardMetrics {
  const DashboardMetrics({
    required this.accountsReady,
    required this.listingsToday,
    required this.publishedTotal,
    required this.needsAttention,
    required this.runningTasks,
    required this.successRate,
  });
  factory DashboardMetrics.fromJson(Map<String, dynamic> json) =>
      DashboardMetrics(
        accountsReady: _asInt(json['accountsReady']),
        listingsToday: _asInt(json['listingsToday']),
        publishedTotal: _asInt(json['publishedTotal']),
        needsAttention: _asInt(json['needsAttention']),
        runningTasks: _asInt(json['runningTasks']),
        successRate: _asInt(json['successRate']),
      );
  final int accountsReady,
      listingsToday,
      publishedTotal,
      needsAttention,
      runningTasks,
      successRate;

  int get readyAccounts => accountsReady;
  int get todayJobs => listingsToday;
  int get attentionNeeded => needsAttention;
}

class AutomationSummary {
  const AutomationSummary({
    required this.running,
    required this.stage,
    required this.action,
    required this.current,
    required this.total,
    required this.draftsSaved,
    required this.published,
    required this.waiting,
    required this.paused,
    required this.failed,
    required this.needsAttention,
    required this.runId,
    required this.currentAccount,
  });
  factory AutomationSummary.fromJson(Map<String, dynamic> json) =>
      AutomationSummary(
        running: json['running'] == true,
        stage: _asStr(json['stage'] ?? json['phase']),
        action: _asStr(json['action'] ?? json['task']),
        current: _asInt(json['current'] ?? json['progress']),
        total: _asInt(json['total'] ?? 100),
        draftsSaved: _asInt(json['draftsSaved']),
        published: _asInt(json['published']),
        waiting: _asInt(json['waiting']),
        paused: json['paused'] == true,
        failed: _asInt(json['failed']),
        needsAttention: _asInt(json['needsAttention']),
        runId: _asStr(json['runId']),
        currentAccount: _asStr(json['currentAccount'] ?? json['account']),
      );
  final bool running, paused;
  final String stage, action, runId, currentAccount;
  final int current,
      total,
      draftsSaved,
      published,
      waiting,
      failed,
      needsAttention;
}

class AutomationOption {
  const AutomationOption({
    required this.key,
    required this.name,
    required this.description,
  });
  factory AutomationOption.fromJson(Map<String, dynamic> json) =>
      AutomationOption(
        key: _asStr(json['key']),
        name: _asStr(json['name']),
        description: _asStr(json['description']),
      );
  final String key, name, description;
}

class ListingGroupSummary {
  const ListingGroupSummary({
    required this.name,
    required this.mode,
    required this.listingCount,
    required this.data,
  });
  factory ListingGroupSummary.fromJson(Map<String, dynamic> json) =>
      ListingGroupSummary(
        name: _asStr(json['name']),
        mode: _asStr(json['mode']),
        listingCount: _asInt(json['listingCount']),
        data: Map<String, dynamic>.from(json['data'] as Map? ?? const {}),
      );
  final String name, mode;
  final int listingCount;
  final Map<String, dynamic> data;
}

class ListingWorkspace {
  const ListingWorkspace({
    required this.groups,
    required this.automations,
    required this.executionModes,
    required this.publishStrategies,
  });
  factory ListingWorkspace.fromJson(Map<String, dynamic> json) =>
      ListingWorkspace(
        groups: (json['groups'] as List? ?? const [])
            .whereType<Map>()
            .map(
              (item) =>
                  ListingGroupSummary.fromJson(Map<String, dynamic>.from(item)),
            )
            .toList(growable: false),
        automations: (json['automations'] as List? ?? const [])
            .whereType<Map>()
            .map(
              (item) =>
                  AutomationOption.fromJson(Map<String, dynamic>.from(item)),
            )
            .toList(growable: false),
        executionModes: (json['executionModes'] as List? ?? const [])
            .map((item) => _asStr(item))
            .toList(growable: false),
        publishStrategies: (json['publishStrategies'] as List? ?? const [])
            .map((item) => _asStr(item))
            .toList(growable: false),
      );
  static const empty = ListingWorkspace(
    groups: [],
    automations: [],
    executionModes: [],
    publishStrategies: [],
  );
  final List<ListingGroupSummary> groups;
  final List<AutomationOption> automations;
  final List<String> executionModes, publishStrategies;
}

class DashboardSnapshot {
  const DashboardSnapshot({
    required this.appName,
    required this.version,
    required this.metrics,
    required this.automation,
    required this.storageSummary,
    required this.system,
    required this.updatedAt,
    this.bandwidthSavedFormatted = '0 B',
    this.bandwidthSavedBytes = 0,
  });
  factory DashboardSnapshot.fromJson(Map<String, dynamic> json) {
    final bw = json['bandwidth'] is Map
        ? Map<String, dynamic>.from(json['bandwidth'] as Map)
        : const <String, dynamic>{};
    return DashboardSnapshot(
      appName: _asStr(json['appName'] ?? 'OmniSeller'),
      version: _asStr(json['version'] ?? '1.0'),
      metrics: DashboardMetrics.fromJson(
        Map<String, dynamic>.from(json['metrics'] as Map? ?? const {}),
      ),
      automation: AutomationSummary.fromJson(
        Map<String, dynamic>.from(json['automation'] as Map? ?? const {}),
      ),
      storageSummary: _asStr(
        (json['storage'] is Map
                ? (json['storage'] as Map)['summary']
                : null) ??
            json['storageSummary'],
      ),
      system: SystemMetrics.fromJson(
        Map<String, dynamic>.from(json['system'] as Map? ?? const {}),
      ),
      updatedAt: DateTime.tryParse(_asStr(json['updatedAt'])),
      bandwidthSavedFormatted: _asStr(bw['savedFormatted']).isNotEmpty
          ? _asStr(bw['savedFormatted'])
          : '0 B',
      bandwidthSavedBytes: _asInt(bw['savedBytes']),
    );
  }
  final String appName, version, storageSummary, bandwidthSavedFormatted;
  final int bandwidthSavedBytes;
  final DashboardMetrics metrics;
  final AutomationSummary automation;
  final SystemMetrics system;
  final DateTime? updatedAt;

  DashboardSnapshot copyWith({AutomationSummary? automation}) =>
      DashboardSnapshot(
        appName: appName,
        version: version,
        metrics: metrics,
        automation: automation ?? this.automation,
        storageSummary: storageSummary,
        system: system,
        updatedAt: updatedAt,
        bandwidthSavedFormatted: bandwidthSavedFormatted,
        bandwidthSavedBytes: bandwidthSavedBytes,
      );
}

class AccountSummary {
  const AccountSummary({
    required this.id,
    required this.name,
    required this.group,
    required this.loginMethod,
    required this.status,
    required this.lastActivity,
    required this.ready,
    required this.blocked,
    required this.restriction,
    this.portOpen = false,
    this.cUser = '',
    this.proxy = '',
    this.proxyType = 'SOCKS5',
    this.proxyEnabled = true,
    this.cookies = '',
    this.profileDir = '',
    this.username = '',
  });
  factory AccountSummary.fromJson(Map<String, dynamic> json) {
    final p = _asStr(json['proxy']);
    final rawEnabled = json['proxyEnabled'] ?? json['proxy_enabled'];
    final enabled = rawEnabled is bool ? rawEnabled : p.isNotEmpty;
    final pType = _asStr(json['proxyType'] ?? json['proxy_type']);
    return AccountSummary(
      id: _asStr(json['id']),
      name: _asStr(json['name']),
      group: _asStr(json['group']),
      loginMethod: _asStr(json['loginMethod']),
      status: _asStr(json['status']),
      lastActivity: _asStr(json['lastActivity']),
      ready: json['ready'] == true,
      blocked: json['blocked'] == true,
      restriction: _asStr(json['restriction']),
      portOpen: json['portOpen'] == true,
      cUser: _asStr(json['cUser'] ?? json['c_user']),
      proxy: p,
      proxyType: pType.isNotEmpty ? pType.toUpperCase() : 'SOCKS5',
      proxyEnabled: enabled,
      cookies: _asStr(json['cookies'] ?? json['cookies_json']),
      profileDir: _asStr(json['profileDir']),
      username: _asStr(json['username']),
    );
  }
  final String id, name, group, loginMethod, status, lastActivity, restriction, cUser, proxy, proxyType, cookies, profileDir, username;
  final bool ready, blocked, proxyEnabled, portOpen;
}

class JobSummary {
  const JobSummary({
    required this.id,
    required this.account,
    required this.type,
    required this.status,
    required this.message,
    required this.createdAt,
    required this.requested,
    required this.published,
    required this.attention,
  });
  factory JobSummary.fromJson(Map<String, dynamic> json) => JobSummary(
    id: _asStr(json['id']),
    account: _asStr(json['account']),
    type: _asStr(json['type']),
    status: _asStr(json['status']),
    message: _asStr(json['message']),
    createdAt: _asStr(json['createdAt']),
    requested: _asInt(json['requested']),
    published: _asInt(json['published']),
    attention: _asInt(json['attention']),
  );
  final String id, account, type, status, message, createdAt;
  final int requested, published, attention;
}

class CampaignRecord {
  const CampaignRecord({
    required this.id,
    required this.name,
    required this.mode,
    required this.accountIds,
    required this.groupName,
    required this.locations,
    required this.enabled,
    required this.status,
    required this.lastRun,
    required this.nextRun,
    required this.successCount,
    required this.failureCount,
    required this.attentionCount,
  });

  factory CampaignRecord.fromJson(Map<String, dynamic> json) => CampaignRecord(
    id: _asStr(json['id']),
    name: _asStr(json['name']),
    mode: _asStr(json['mode']),
    accountIds:
        (json['account_ids'] as List? ??
                json['accountIds'] as List? ??
                const [])
            .map((e) => _asStr(e))
            .toList(growable: false),
    groupName: _asStr(json['group_name'] ?? json['groupName']),
    locations: (json['locations'] as List? ?? const [])
        .map((e) => _asStr(e))
        .toList(growable: false),
    enabled: json['enabled'] != false,
    status: _asStr(json['status']),
    lastRun: _asStr(json['last_run'] ?? json['lastRun']),
    nextRun: _asStr(json['next_run'] ?? json['nextRun']),
    successCount: _asInt(json['success_count'] ?? json['successCount']),
    failureCount: _asInt(json['failure_count'] ?? json['failureCount']),
    attentionCount: _asInt(json['attention_count'] ?? json['attentionCount']),
  );

  final String id, name, mode, groupName, status, lastRun, nextRun;
  final List<String> accountIds, locations;
  final bool enabled;
  final int successCount, failureCount, attentionCount;
}

class ScheduleRecord {
  const ScheduleRecord({
    required this.id,
    required this.name,
    required this.campaignId,
    required this.scheduleType,
    required this.targetDate,
    required this.targetTime,
    required this.weekdays,
    required this.timezone,
    required this.enabled,
    required this.lastRun,
    required this.nextRun,
    required this.lastResult,
  });

  factory ScheduleRecord.fromJson(Map<String, dynamic> json) => ScheduleRecord(
    id: _asStr(json['id']),
    name: _asStr(json['name']),
    campaignId: _asStr(json['campaign_id'] ?? json['campaignId']),
    scheduleType: _asStr(json['schedule_type'] ?? json['scheduleType']),
    targetDate: _asStr(json['target_date'] ?? json['targetDate']),
    targetTime: _asStr(json['target_time'] ?? json['targetTime']),
    weekdays: (json['weekdays'] as List? ?? const [])
        .map((e) => _asInt(e))
        .toList(growable: false),
    timezone: _asStr(json['timezone'] ?? 'UTC'),
    enabled: json['enabled'] != false,
    lastRun: _asStr(json['last_run'] ?? json['lastRun']),
    nextRun: _asStr(json['next_run'] ?? json['nextRun']),
    lastResult: _asStr(json['last_result'] ?? json['lastResult']),
  );

  final String id,
      name,
      campaignId,
      scheduleType,
      targetDate,
      targetTime,
      timezone,
      lastRun,
      nextRun,
      lastResult;
  final List<int> weekdays;
  final bool enabled;
}

class UserProfileData {
  const UserProfileData({
    required this.uid,
    required this.email,
    required this.displayName,
    required this.emailVerified,
    required this.status,
    required this.planName,
    required this.planId,
    required this.billingCycle,
    required this.seatLimit,
    required this.expiresAt,
    required this.deviceId,
    required this.shortDeviceId,
    required this.osVersion,
    required this.accountId,
    required this.authorizedDeviceIds,
    required this.validAuthorizedDeviceIds,
    required this.approvedDevicesCount,
    required this.isDeviceAuthorized,
    this.suspensionReason = '',
  });

  factory UserProfileData.fromJson(Map<String, dynamic> json) {
    final authDevs = (json['authorizedDeviceIds'] as List? ?? const [])
        .map((e) => _asStr(e))
        .where((e) => e.isNotEmpty)
        .toList(growable: false);
    final validDevs = (json['validAuthorizedDeviceIds'] as List? ?? const [])
        .map((e) => _asStr(e))
        .where((e) => e.isNotEmpty)
        .toList(growable: false);

    return UserProfileData(
      uid: _asStr(json['uid']),
      email: _asStr(json['email']),
      displayName: _asStr(json['displayName'] ?? json['display_name']),
      emailVerified: json['emailVerified'] == true,
      status: _asStr(json['status']).toLowerCase(),
      planName: _asStr(json['planName'] ?? json['plan_name'] ?? json['plan'] ?? 'Solo'),
      planId: _asStr(json['planId'] ?? json['plan_id'] ?? 'solo'),
      billingCycle: _asStr(json['billingCycle'] ?? json['billing_cycle'] ?? 'monthly'),
      seatLimit: _asInt(json['seatLimit'] ?? json['seat_limit'] ?? 0),
      expiresAt: _asStr(json['expiresAt'] ?? json['expires_at']),
      deviceId: _asStr(json['deviceId'] ?? json['device_id']),
      shortDeviceId: _asStr(json['shortDeviceId'] ?? json['short_device_id']),
      osVersion: _asStr(json['osVersion'] ?? json['os_version']),
      accountId: _asStr(json['accountId'] ?? json['account_id']),
      authorizedDeviceIds: authDevs,
      validAuthorizedDeviceIds: validDevs,
      approvedDevicesCount: _asInt(json['approvedDevicesCount'] ?? validDevs.length),
      isDeviceAuthorized: json['isDeviceAuthorized'] == true,
      suspensionReason: _asStr(
        json['suspensionReason'] ??
            json['suspension_reason'] ??
            json['reason'] ??
            json['cause'],
      ),
    );
  }

  final String uid, email, displayName, status, planName, planId, billingCycle, expiresAt;
  final String deviceId, shortDeviceId, osVersion, accountId, suspensionReason;
  final bool emailVerified, isDeviceAuthorized;
  final int seatLimit, approvedDevicesCount;
  final List<String> authorizedDeviceIds;
  final List<String> validAuthorizedDeviceIds;

  String get plan => planName.isNotEmpty
      ? planName
      : (status.isNotEmpty ? status.toUpperCase() : 'Free');

  String get friendlyAccountId => accountId.isNotEmpty
      ? accountId
      : 'ACC-${uid.length >= 8 ? uid.substring(0, 8).toUpperCase() : uid.toUpperCase()}';

  bool get isExpired {
    final cleanStatus = status.trim().toLowerCase();
    if (cleanStatus == 'expired') return true;
    if (expiresAt.trim().isNotEmpty) {
      final parsed = DateTime.tryParse(expiresAt.trim());
      if (parsed != null) {
        final diff = parsed.toUtc().difference(DateTime.now().toUtc());
        if (diff.isNegative || diff == Duration.zero) {
          return true;
        }
      }
    }
    return false;
  }

  bool get isPending {
    final s = status.trim().toLowerCase();
    return const {'pending', 'waiting', 'unapproved', 'inactive', 'new'}.contains(s) && !isExpired;
  }

  bool get isActive {
    final s = status.trim().toLowerCase();
    return const {'active', 'enabled', 'approved', 'trial', 'activated', 'verified', 'live', 'valid'}.contains(s) && !isExpired;
  }

  bool get isSuspended {
    final s = status.trim().toLowerCase();
    return const {'suspended', 'banned', 'blocked', 'revoked', 'disabled'}.contains(s);
  }

  bool get requiresActivation => isPending && !isExpired;
  bool get requiresDeviceApproval => isActive && !isDeviceAuthorized && !isExpired;
  bool get isAccessAllowed => isActive && isDeviceAuthorized && !isExpired;
}

class PlanTierData {
  const PlanTierData({
    required this.id,
    required this.name,
    required this.seats,
    required this.monthlyPricePkr,
    required this.annualPricePkr,
    required this.annualSavingsPkr,
    required this.description,
    required this.isCustom,
    this.concurrentThreads = 1,
    this.monthlyPriceUsd = 5,
    this.annualPriceUsd = 48,
    this.annualSavingsUsd = 12,
    this.unlimitedAccounts = true,
  });

  factory PlanTierData.fromJson(Map<String, dynamic> json) => PlanTierData(
    id: _asStr(json['id']),
    name: _asStr(json['name']),
    seats: _asInt(json['seats']),
    monthlyPricePkr: _asInt(json['monthlyPricePkr'] ?? json['monthly_price_pkr']),
    annualPricePkr: _asInt(json['annualPricePkr'] ?? json['annual_price_pkr']),
    annualSavingsPkr: _asInt(json['annualSavingsPkr'] ?? json['annual_savings_pkr']),
    description: _asStr(json['description']),
    isCustom: json['isCustom'] == true || json['is_custom'] == true,
    concurrentThreads: _asInt(json['concurrentThreads'] ?? json['concurrent_threads'] ?? 1),
    monthlyPriceUsd: _asInt(json['monthlyPriceUsd'] ?? json['monthly_price_usd'] ?? 5),
    annualPriceUsd: _asInt(json['annualPriceUsd'] ?? json['annual_price_usd'] ?? 48),
    annualSavingsUsd: _asInt(json['annualSavingsUsd'] ?? json['annual_savings_usd'] ?? 12),
    unlimitedAccounts: json['unlimitedAccounts'] != false,
  );

  final String id, name, description;
  final int seats, monthlyPricePkr, annualPricePkr, annualSavingsPkr;
  final int concurrentThreads, monthlyPriceUsd, annualPriceUsd, annualSavingsUsd;
  final bool isCustom, unlimitedAccounts;
}


class ContactInfoData {
  const ContactInfoData({
    required this.productName,
    required this.version,
    required this.developers,
    required this.supportEmail,
    required this.primarySupportName,
    required this.supportWhatsappDisplay,
    required this.supportWhatsappNumber,
    required this.supportWhatsappUrl,
    required this.secondarySupportName,
    required this.secondarySupportWhatsappDisplay,
    required this.secondarySupportWhatsappNumber,
    required this.secondarySupportWhatsappUrl,
    required this.facebookUrl,
    required this.instagramUrl,
    required this.tiktokUrl,
    required this.youtubeUrl,
    required this.websiteUrl,
  });

  factory ContactInfoData.fromJson(Map<String, dynamic> json) =>
      ContactInfoData(
        productName: _asStr(json['productName'] ?? json['product_name']),
        version: _asStr(json['version']),
        developers: _asStr(json['developers']),
        supportEmail: _asStr(json['supportEmail'] ?? json['support_email']),
        primarySupportName: _asStr(
          json['primarySupportName'] ?? json['primary_support_name'],
        ),
        supportWhatsappDisplay: _asStr(
          json['supportWhatsappDisplay'] ?? json['support_whatsapp_display'],
        ),
        supportWhatsappNumber: _asStr(
          json['supportWhatsappNumber'] ?? json['support_whatsapp_number'],
        ),
        supportWhatsappUrl: _asStr(
          json['supportWhatsappUrl'] ?? json['support_whatsapp_url'],
        ),
        secondarySupportName: _asStr(
          json['secondarySupportName'] ?? json['secondary_support_name'],
        ),
        secondarySupportWhatsappDisplay: _asStr(
          json['secondarySupportWhatsappDisplay'] ??
              json['secondary_support_whatsapp_display'],
        ),
        secondarySupportWhatsappNumber: _asStr(
          json['secondarySupportWhatsappNumber'] ??
              json['secondary_support_whatsapp_number'],
        ),
        secondarySupportWhatsappUrl: _asStr(
          json['secondarySupportWhatsappUrl'] ??
              json['secondary_support_whatsapp_url'],
        ),
        facebookUrl: _asStr(json['facebookUrl'] ?? json['facebook_url']),
        instagramUrl: _asStr(json['instagramUrl'] ?? json['instagram_url']),
        tiktokUrl: _asStr(json['tiktokUrl'] ?? json['tiktok_url']),
        youtubeUrl: _asStr(json['youtubeUrl'] ?? json['youtube_url']),
        websiteUrl: _asStr(json['websiteUrl'] ?? json['website_url']),
      );

  final String productName,
      version,
      developers,
      supportEmail,
      primarySupportName,
      supportWhatsappDisplay,
      supportWhatsappNumber,
      supportWhatsappUrl,
      secondarySupportName,
      secondarySupportWhatsappDisplay,
      secondarySupportWhatsappNumber,
      secondarySupportWhatsappUrl,
      facebookUrl,
      instagramUrl,
      tiktokUrl,
      youtubeUrl,
      websiteUrl;
}

class BroadcastData {
  const BroadcastData({
    required this.title,
    required this.message,
    required this.type,
    required this.targetVersion,
    required this.downloadUrl,
    required this.mandatory,
    required this.active,
    this.updatedAt,
  });

  factory BroadcastData.fromJson(Map<String, dynamic> json) => BroadcastData(
    title: _asStr(json['title']),
    message: _asStr(json['message']),
    type: _asStr(json['type']).isEmpty ? 'update' : _asStr(json['type']),
    targetVersion: _asStr(json['targetVersion']),
    downloadUrl: _asStr(json['downloadUrl']),
    mandatory: json['mandatory'] == true,
    active: json['active'] == true,
    updatedAt: json['updatedAt'] != null ? _asStr(json['updatedAt']) : null,
  );

  final String title;
  final String message;
  final String type;
  final String targetVersion;
  final String downloadUrl;
  final bool mandatory;
  final bool active;
  final String? updatedAt;
}

class AppSnapshot {
  const AppSnapshot({
    required this.dashboard,
    required this.accounts,
    required this.accountGroups,
    required this.jobs,
    required this.listingWorkspace,
    required this.campaigns,
    required this.schedules,
    required this.settings,
    this.contact,
    this.auth,
    this.backups = const [],
    this.broadcast,
  });

  factory AppSnapshot.fromJson(Map<String, dynamic> json) => AppSnapshot(
    dashboard: DashboardSnapshot.fromJson(
      Map<String, dynamic>.from(json['dashboard'] as Map? ?? const {}),
    ),
    accounts: (json['accounts'] as List? ?? const [])
        .whereType<Map>()
        .map((item) => AccountSummary.fromJson(Map<String, dynamic>.from(item)))
        .toList(growable: false),
    accountGroups: (json['accountGroups'] as List? ?? const [])
        .map((item) => _asStr(item))
        .where((item) => item.trim().isNotEmpty)
        .toList(growable: false),
    jobs: (json['jobs'] as List? ?? const [])
        .whereType<Map>()
        .map((item) => JobSummary.fromJson(Map<String, dynamic>.from(item)))
        .toList(growable: false),
    listingWorkspace: ListingWorkspace.fromJson(
      Map<String, dynamic>.from(json['listingWorkspace'] as Map? ?? const {}),
    ),
    campaigns: (json['campaigns'] as List? ?? const [])
        .whereType<Map>()
        .map((item) => CampaignRecord.fromJson(Map<String, dynamic>.from(item)))
        .toList(growable: false),
    schedules: (json['schedules'] as List? ?? const [])
        .whereType<Map>()
        .map((item) => ScheduleRecord.fromJson(Map<String, dynamic>.from(item)))
        .toList(growable: false),
    settings: Map<String, dynamic>.from(json['settings'] as Map? ?? const {}),
    contact: json['contact'] is Map
        ? ContactInfoData.fromJson(
            Map<String, dynamic>.from(json['contact'] as Map),
          )
        : null,
    auth: (json['auth'] as Map?)?['user'] is Map
        ? UserProfileData.fromJson(
            Map<String, dynamic>.from((json['auth'] as Map)['user'] as Map),
          )
        : null,
    backups: (json['backups'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList(growable: false),
    broadcast: json['broadcast'] is Map && (json['broadcast'] as Map).isNotEmpty
        ? BroadcastData.fromJson(
            Map<String, dynamic>.from(json['broadcast'] as Map),
          )
        : null,
  );

  final DashboardSnapshot dashboard;
  final List<AccountSummary> accounts;
  final List<String> accountGroups;
  final List<JobSummary> jobs;
  final ListingWorkspace listingWorkspace;
  final List<CampaignRecord> campaigns;
  final List<ScheduleRecord> schedules;
  final Map<String, dynamic> settings;
  final ContactInfoData? contact;
  final UserProfileData? auth;
  final List<Map<String, dynamic>> backups;
  final BroadcastData? broadcast;

  AppSnapshot copyWith({DashboardSnapshot? dashboard}) => AppSnapshot(
    dashboard: dashboard ?? this.dashboard,
    accounts: accounts,
    accountGroups: accountGroups,
    jobs: jobs,
    listingWorkspace: listingWorkspace,
    campaigns: campaigns,
    schedules: schedules,
    settings: settings,
    contact: contact,
    auth: auth,
    backups: backups,
    broadcast: broadcast,
  );

  AppSnapshot copyWithNoAuth() => AppSnapshot(
    dashboard: dashboard,
    accounts: accounts,
    accountGroups: accountGroups,
    jobs: jobs,
    listingWorkspace: listingWorkspace,
    campaigns: campaigns,
    schedules: schedules,
    settings: settings,
    contact: contact,
    auth: null,
    backups: backups,
    broadcast: broadcast,
  );
}

