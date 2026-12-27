import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../theme/app_theme.dart';
import '../widgets/glass_card.dart';

class EngagementPage extends StatefulWidget {
  const EngagementPage({
    super.key,
    required this.accounts,
    required this.busy,
    required this.onStart,
    this.onGenerateComments,
  });

  final List<AccountSummary> accounts;
  final bool busy;
  final Future<bool> Function(Map<String, dynamic> command) onStart;
  final Future<List<String>?> Function(String topic, int count, String tone)? onGenerateComments;

  @override
  State<EngagementPage> createState() => _EngagementPageState();
}

class _EngagementPageState extends State<EngagementPage> {
  final _postUrlCtrl = TextEditingController();
  final _commentsCtrl = TextEditingController(
    text: 'Is this still available?\nGreat price! Interested.\nWhere is pickup located?\nSent you a DM!',
  );
  final _topicCtrl = TextEditingController(text: 'Marketplace Item');
  String? _selectedAccountId;
  bool _likeEnabled = true;
  bool _commentEnabled = true;
  bool _aiBusy = false;
  String _selectedReaction = 'LIKE';
  String _commentTone = 'buyer';

  static const reactions = [
    {'key': 'LIKE', 'label': 'Like', 'emoji': '👍'},
    {'key': 'LOVE', 'label': 'Love', 'emoji': '❤️'},
    {'key': 'CARE', 'label': 'Care', 'emoji': '🥰'},
    {'key': 'HAHA', 'label': 'Haha', 'emoji': '😂'},
    {'key': 'WOW', 'label': 'Wow', 'emoji': '😮'},
    {'key': 'SAD', 'label': 'Sad', 'emoji': '😢'},
    {'key': 'ANGRY', 'label': 'Angry', 'emoji': '😡'},
  ];

  @override
  void initState() {
    super.initState();
    if (widget.accounts.isNotEmpty) {
      _selectedAccountId = widget.accounts.first.id;
    }
  }

  @override
  void dispose() {
    _postUrlCtrl.dispose();
    _commentsCtrl.dispose();
    _topicCtrl.dispose();
    super.dispose();
  }

  Future<void> _handleGenerateAiComments() async {
    if (widget.onGenerateComments == null) return;
    setState(() => _aiBusy = true);
    try {
      final topic = _topicCtrl.text.trim().isNotEmpty ? _topicCtrl.text.trim() : 'Marketplace Item';
      final comments = await widget.onGenerateComments!(topic, 8, _commentTone);
      if (comments != null && comments.isNotEmpty) {
        setState(() {
          _commentsCtrl.text = comments.join('\n');
        });
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('AI generated ${comments.length} natural, engaging comments!'),
              backgroundColor: AppColors.success,
            ),
          );
        }
      }
    } finally {
      if (mounted) setState(() => _aiBusy = false);
    }
  }

  Future<void> _handleStart() async {
    final account = widget.accounts.where((a) => a.id == _selectedAccountId).firstOrNull;
    if (account == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please select an active Facebook account first.')),
      );
      return;
    }

    final postUrl = _postUrlCtrl.text.trim();
    if (postUrl.isEmpty || !postUrl.toLowerCase().contains('facebook.com')) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enter a valid Facebook post URL.')),
      );
      return;
    }

    if (!_likeEnabled && !_commentEnabled) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enable Like/Reaction, Comment, or both.')),
      );
      return;
    }

    final comments = _commentsCtrl.text
        .split('\n')
        .map((s) => s.trim())
        .where((s) => s.isNotEmpty)
        .toList();

    if (_commentEnabled && comments.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please add at least one comment line.')),
      );
      return;
    }

    final command = <String, dynamic>{
      'automationKey': 'engagement',
      'accountId': account.id,
      'executionMode': 'AUTOMATIC',
      'publishStrategy': 'sequential',
      'targetUrl': postUrl,
      'like_enabled': _likeEnabled,
      'reaction': _selectedReaction,
      'comment_enabled': _commentEnabled,
      'comments': comments,
    };

    await widget.onStart(command);
  }

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Like & Comment Automation with AI', style: Theme.of(context).textTheme.headlineLarge),
          const SizedBox(height: 6),
          const Text(
            'Interact safely with targeted Facebook posts and marketplace listings with AI-generated humanized comments and custom reactions.',
            style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
          ),
          const SizedBox(height: 20),

          GlassCard(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Account Profile:', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                  const SizedBox(height: 8),
                  DropdownButtonFormField<String>(
                    initialValue: _selectedAccountId,
                    decoration: const InputDecoration(hintText: 'Select Account Profile'),
                    items: widget.accounts
                        .map((a) => DropdownMenuItem(
                              value: a.id,
                              child: Text('${a.name} (${a.group})${a.proxy.isNotEmpty ? " • Proxy" : ""}'),
                            ))
                        .toList(),
                    onChanged: (v) => setState(() => _selectedAccountId = v),
                  ),
                  const SizedBox(height: 16),

                  const Text('Target Facebook Post / Listing URL:', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                  const SizedBox(height: 8),
                  TextField(
                    controller: _postUrlCtrl,
                    decoration: const InputDecoration(hintText: 'https://www.facebook.com/.../posts/...'),
                  ),
                  const SizedBox(height: 16),

                  const Text('Reaction Type:', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: reactions.map((r) {
                      final isSelected = _likeEnabled && _selectedReaction == r['key'];
                      return ChoiceChip(
                        selected: isSelected,
                        label: Text('${r['emoji']} ${r['label']}'),
                        onSelected: (sel) {
                          setState(() {
                            if (sel) {
                              _likeEnabled = true;
                              _selectedReaction = r['key']!;
                            } else {
                              _likeEnabled = false;
                            }
                          });
                        },
                      );
                    }).toList(),
                  ),
                  const SizedBox(height: 16),

                  // Comment Section with AI Generator
                  Row(
                    children: [
                      Checkbox(
                        value: _commentEnabled,
                        onChanged: (v) => setState(() => _commentEnabled = v ?? true),
                      ),
                      const Text('Enable Comments Pool:', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                      const SizedBox(width: 12),
                      if (_commentEnabled) ...[
                        DropdownButton<String>(
                          value: _commentTone,
                          underline: const SizedBox.shrink(),
                          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: AppColors.cyan),
                          items: const [
                            DropdownMenuItem(value: 'buyer', child: Text('Buyer Inquiry')),
                            DropdownMenuItem(value: 'friendly', child: Text('Friendly')),
                            DropdownMenuItem(value: 'enthusiastic', child: Text('Enthusiastic')),
                          ],
                          onChanged: (val) {
                            if (val != null) setState(() => _commentTone = val);
                          },
                        ),
                      ],
                      const Spacer(),
                      if (widget.onGenerateComments != null && _commentEnabled)
                        FilledButton.tonalIcon(
                          onPressed: _aiBusy ? null : _handleGenerateAiComments,
                          style: FilledButton.styleFrom(
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                          ),
                          icon: _aiBusy
                              ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                              : const Icon(Icons.auto_awesome_rounded, size: 14, color: AppColors.cyan),
                          label: const Text('AI Generate Comments', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800)),
                        ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  if (_commentEnabled)
                    TextField(
                      controller: _commentsCtrl,
                      maxLines: 4,
                      decoration: const InputDecoration(
                        hintText: 'Enter comments (one per line)...',
                      ),
                    ),
                  const SizedBox(height: 20),

                  SizedBox(
                    width: double.infinity,
                    height: 48,
                    child: FilledButton.icon(
                      onPressed: widget.busy ? null : _handleStart,
                      style: FilledButton.styleFrom(
                        backgroundColor: AppColors.primary,
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                      ),
                      icon: widget.busy
                          ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                          : const Icon(Icons.thumb_up_alt_rounded, size: 18),
                      label: const Text('Execute Like & AI Comments', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 14)),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
