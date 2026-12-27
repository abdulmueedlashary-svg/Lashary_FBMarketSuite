import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../widgets/app_dropdown.dart';
import '../widgets/empty_state_view.dart';
import '../widgets/glass_card.dart';
import '../widgets/lashary_context_menu.dart';

class JobsPage extends StatefulWidget {
  const JobsPage({super.key, required this.jobs});
  final List<JobSummary> jobs;

  @override
  State<JobsPage> createState() => _JobsPageState();
}

class _JobsPageState extends State<JobsPage> {
  final TextEditingController _searchCtrl = TextEditingController();
  String searchQuery = '';
  String filterStatus = 'all';

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  List<JobSummary> get _filteredJobs {
    var result = widget.jobs;
    if (filterStatus == 'attention') {
      result = result.where((j) => j.attention > 0).toList();
    } else if (filterStatus == 'success') {
      result = result.where((j) => j.attention == 0).toList();
    }

    if (searchQuery.isNotEmpty) {
      final q = searchQuery.toLowerCase();
      result = result
          .where(
            (j) =>
                j.type.toLowerCase().contains(q) ||
                j.message.toLowerCase().contains(q) ||
                j.account.toLowerCase().contains(q) ||
                j.status.toLowerCase().contains(q),
          )
          .toList();
    }
    return result;
  }

  @override
  Widget build(BuildContext context) {
    final displayed = _filteredJobs;

    return Padding(
      padding: const EdgeInsets.all(26),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 16,
            runSpacing: 10,
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              ConstrainedBox(
                constraints: const BoxConstraints(minWidth: 240),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Job History',
                      style: Theme.of(context).textTheme.headlineLarge,
                    ),
                    const SizedBox(height: 7),
                    const Text(
                      'Real local automation execution log and listing results.',
                    ),
                  ],
                ),
              ),
              StatusPill(
                label: '${widget.jobs.length} Total Jobs',
                color: AppColors.cyan,
                icon: Icons.history_rounded,
              ),
            ],
          ),
          const SizedBox(height: 20),

          // Search and Filter Bar
          GlassCard(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _searchCtrl,
                    style: TextStyle(
                      color: Theme.of(context).brightness == Brightness.light
                          ? AppColors.lightTextPrimary
                          : AppColors.textPrimary,
                      fontSize: 13,
                    ),
                    decoration: InputDecoration(
                      hintText: 'Search jobs by type, account, or message...',
                      hintStyle: const TextStyle(
                        color: AppColors.textMuted,
                        fontSize: 13,
                      ),
                      prefixIcon: const Icon(
                        Icons.search_rounded,
                        size: 18,
                        color: AppColors.primary,
                      ),
                      suffixIcon: searchQuery.isNotEmpty
                          ? IconButton(
                              icon: const Icon(Icons.clear_rounded, size: 16),
                              onPressed: () {
                                _searchCtrl.clear();
                                setState(() => searchQuery = '');
                              },
                            )
                          : null,
                      isDense: true,
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 10,
                      ),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: BorderSide(
                          color: AppColors.border.withValues(alpha: 0.5),
                        ),
                      ),
                    ),
                    onChanged: (v) => setState(() => searchQuery = v.trim()),
                  ),
                ),
                const SizedBox(width: 14),
                SizedBox(
                  width: 180,
                  child: AppDropdown<String>(
                    value: filterStatus,
                    items: const [
                      DropdownItem(value: 'all', label: 'All Jobs'),
                      DropdownItem(
                        value: 'success',
                        label: 'Completed',
                        badge: 'OK',
                        badgeColor: AppColors.success,
                      ),
                      DropdownItem(
                        value: 'attention',
                        label: 'Needs Attention',
                        badge: 'Alert',
                        badgeColor: AppColors.warning,
                      ),
                    ],
                    onChanged: (v) {
                      if (v != null) setState(() => filterStatus = v);
                    },
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          Expanded(
            child: displayed.isEmpty
                ? EmptyStateView(
                    icon: PhosphorIconsRegular.clockCounterClockwise,
                    iconColor: OmniIconColors.skyBlue,
                    title: searchQuery.isNotEmpty || filterStatus != 'all'
                        ? 'No matching jobs'
                        : 'No automation jobs yet',
                    message: searchQuery.isNotEmpty || filterStatus != 'all'
                        ? 'Try clearing the search query or status filter.'
                        : 'Run a listing campaign or automation workflow to see execution history.',
                  )
                : GlassCard(
                    padding: const EdgeInsets.all(10),
                    child: ListView.separated(
                      itemCount: displayed.length,
                      separatorBuilder: (_, _) => Divider(
                        color: AppColors.border.withValues(alpha: 0.45),
                        height: 1,
                      ),
                      itemBuilder: (context, index) {
                        final job = displayed[index];
                        return LasharyContextMenuRegion(
                          items: [
                            ContextMenuItem(
                              label: 'Inspect Details',
                              icon: Icons.visibility_rounded,
                              onTap: () => _showDetailDialog(context, job),
                            ),
                            ContextMenuItem(
                              label: 'Copy Account Name',
                              icon: Icons.person_rounded,
                              onTap: () => UrlLauncherService.copyToClipboard(
                                job.account,
                              ),
                            ),
                            ContextMenuItem(
                              label: 'Copy Message',
                              icon: Icons.text_snippet_rounded,
                              onTap: () => UrlLauncherService.copyToClipboard(
                                job.message,
                              ),
                            ),
                          ],
                          child: InkWell(
                            onTap: () => _showDetailDialog(context, job),
                            borderRadius: BorderRadius.circular(10),
                            child: _JobRow(job: job),
                          ),
                        );
                      },
                    ),
                  ),
          ),
        ],
      ),
    );
  }

  void _showDetailDialog(BuildContext context, JobSummary job) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(
          job.type,
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
        content: SizedBox(
          width: 480,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _detailRow(
                'Status',
                job.status,
                color: job.attention > 0
                    ? AppColors.warning
                    : AppColors.success,
              ),
              _detailRow('Target Account', job.account),
              _detailRow(
                'Progress',
                '${job.published} published of ${job.requested} requested',
              ),
              const SizedBox(height: 10),
              const Text(
                'Message / Outcome:',
                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12),
              ),
              const SizedBox(height: 4),
              Text(
                job.message.isEmpty ? 'No message recorded.' : job.message,
                style: const TextStyle(
                  color: AppColors.textMuted,
                  fontSize: 13,
                ),
              ),
            ],
          ),
        ),
        actions: [
          FilledButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  Widget _detailRow(String label, String value, {Color? color}) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Text(
            '$label: ',
            style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12),
          ),
          Text(
            value,
            style: TextStyle(
              color: color ?? AppColors.cyan,
              fontWeight: FontWeight.bold,
              fontSize: 13,
            ),
          ),
        ],
      ),
    );
  }
}

class _JobRow extends StatelessWidget {
  const _JobRow({required this.job});
  final JobSummary job;
  @override
  Widget build(BuildContext context) {
    final attention = job.attention > 0;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 13),
      child: Row(
        children: [
          Container(
            width: 38,
            height: 38,
            decoration: BoxDecoration(
              color: (attention ? AppColors.warning : AppColors.success)
                  .withValues(alpha: 0.12),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(
              attention
                  ? Icons.warning_amber_rounded
                  : Icons.check_circle_outline_rounded,
              color: attention ? AppColors.warning : AppColors.success,
              size: 20,
            ),
          ),
          const SizedBox(width: 13),
          Expanded(
            flex: 3,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  job.type,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontWeight: FontWeight.w900,
                    fontSize: 12,
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  job.message,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    color: AppColors.textMuted,
                    fontSize: 10,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              job.account,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w700),
            ),
          ),
          SizedBox(
            width: 90,
            child: Text(
              '${job.published}/${job.requested}',
              textAlign: TextAlign.center,
              style: const TextStyle(
                color: AppColors.cyan,
                fontWeight: FontWeight.w900,
              ),
            ),
          ),
          SizedBox(
            width: 130,
            child: StatusPill(
              label: job.status,
              color: attention ? AppColors.warning : AppColors.success,
            ),
          ),
        ],
      ),
    );
  }
}
