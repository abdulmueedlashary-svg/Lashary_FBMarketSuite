import 'package:flutter/material.dart';

import '../models/app_snapshot.dart';
import '../theme/app_theme.dart';
import '../widgets/glass_card.dart';

class WarmupPage extends StatefulWidget {
  const WarmupPage({
    super.key,
    required this.accounts,
    required this.busy,
    required this.onStart,
    this.onCommand,
    this.onGenerateComments,
  });

  final List<AccountSummary> accounts;
  final bool busy;
  final Future<bool> Function(Map<String, dynamic> command) onStart;
  final Future<bool> Function(String action)? onCommand;
  final Future<List<String>> Function({required String topic, int count, String tone})? onGenerateComments;

  @override
  State<WarmupPage> createState() => _WarmupPageState();
}

class _WarmupPageState extends State<WarmupPage> {
  final _durationCtrl = TextEditingController(text: '15');
  final _actionsCtrl = TextEditingController(text: '30');
  final _commentsCtrl = TextEditingController(
    text: 'Awesome share!, Looks great!, Very nice, Haha so funny, Great post!, Nice video!, Love this!, Truly amazing, So relatable haha, Where was this?, Super cool!, Good stuff!, Fantastic!',
  );
  final _selectedAccountIds = <String>{};

  bool _scrollFeed = true;
  bool _browseMarketplace = false;
  bool _viewStories = true;
  bool _humanDelays = true;
  bool _isGeneratingComments = false;
  bool _isStarting = false;

  @override
  void dispose() {
    _durationCtrl.dispose();
    _actionsCtrl.dispose();
    _commentsCtrl.dispose();
    super.dispose();
  }

  Future<void> _generateAIComments() async {
    setState(() => _isGeneratingComments = true);
    try {
      List<String> comments = [];
      if (widget.onGenerateComments != null) {
        comments = await widget.onGenerateComments!(
          topic: 'viral relatable funny engaging everyday facebook reels and posts',
          count: 35,
          tone: 'natural, friendly, humorous and authentic buyer/viewer reactions',
        );
      } else {
        comments = [
          'Awesome share!', 'Looks great!', 'Very nice', 'Great post!', 'Nice video!',
          'Love this!', 'Truly amazing', 'So relatable haha', 'Where was this?', 'Super cool!',
          'Haha so funny', 'Great work!', 'Love the vibe', '100% true', 'Brilliant idea'
        ];
      }
      if (mounted && comments.isNotEmpty) {
        setState(() {
          _commentsCtrl.text = comments.join(', ');
        });
        ScaffoldMessenger.of(context).hideCurrentSnackBar();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Generated ${comments.length} human-like engagement comments with AI!'),
            backgroundColor: AppColors.success,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).hideCurrentSnackBar();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Could not generate comments: $e'), backgroundColor: AppColors.danger),
        );
      }
    } finally {
      if (mounted) setState(() => _isGeneratingComments = false);
    }
  }

  @override
  void initState() {
    super.initState();
    if (widget.accounts.isNotEmpty) {
      _selectedAccountIds.add(widget.accounts.first.id);
    }
  }

  Future<void> _handleStart() async {
    if (_selectedAccountIds.isEmpty) {
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please select at least one Facebook account to warm up.')),
      );
      return;
    }

    final command = <String, dynamic>{
      'automationKey': 'warm_up',
      'executionMode': 'AUTOMATIC',
      'confirmPublish': true,
      'accountIds': _selectedAccountIds.toList(),
      'durationMinutes': int.tryParse(_durationCtrl.text) ?? 15,
      'maxActions': int.tryParse(_actionsCtrl.text) ?? 30,
      'scrollFeed': _scrollFeed,
      'browseMarketplace': _browseMarketplace,
      'viewStories': _viewStories,
      'humanDelays': _humanDelays,
      'comments': _commentsCtrl.text,
    };

    setState(() => _isStarting = true);
    try {
      final ok = await widget.onStart(command);
      if (!mounted) return;
      if (ok) {
        ScaffoldMessenger.of(context).hideCurrentSnackBar();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Row(
              children: [
                const Icon(Icons.shield_rounded, color: Colors.white, size: 20),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Authentic warmup started for ${_selectedAccountIds.length} account(s). Smooth scrolling & video exploration running...',
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                ),
              ],
            ),
            backgroundColor: AppColors.primary,
            behavior: SnackBarBehavior.floating,
          ),
        );
      } else {
        showDialog(
          context: context,
          builder: (ctx) => AlertDialog(
            title: const Text('Warmup Could Not Start'),
            content: const Text(
              'Could not launch warmup session. Please verify selected account profiles.',
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('OK'),
              ),
            ],
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _isStarting = false);
    }
  }

  Future<void> _handleStop() async {
    if (widget.onCommand == null) return;
    final ok = await widget.onCommand!('stop');
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Row(
          children: [
            const Icon(Icons.stop_circle_rounded, color: Colors.white, size: 20),
            const SizedBox(width: 10),
            Text(
              ok ? 'Warmup session stopped safely.' : 'Stopping warmup session...',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
          ],
        ),
        backgroundColor: AppColors.danger,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Account Warmup & Anti-Ban Simulation', style: Theme.of(context).textTheme.headlineLarge),
          const SizedBox(height: 6),
          const Text(
            'Simulate authentic human interactions (smooth inertial scrolling, video & reels watching, marketplace inquiries & favorites, organic likes & comments) to build maximum account trust.',
            style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
          ),
          const SizedBox(height: 20),

          GlassCard(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Text('Select Accounts to Warmup:', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                      const Spacer(),
                      TextButton.icon(
                        onPressed: () {
                          setState(() {
                            if (_selectedAccountIds.length == widget.accounts.length) {
                              _selectedAccountIds.clear();
                            } else {
                              _selectedAccountIds.addAll(widget.accounts.map((a) => a.id));
                            }
                          });
                        },
                        icon: Icon(
                          _selectedAccountIds.length == widget.accounts.length
                              ? Icons.deselect_rounded
                              : Icons.select_all_rounded,
                          size: 16,
                        ),
                        label: Text(_selectedAccountIds.length == widget.accounts.length ? 'Deselect All' : 'Select All Accounts'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: widget.accounts.map((a) {
                      final isSelected = _selectedAccountIds.contains(a.id);
                      final hasProxy = a.proxy.isNotEmpty;
                      return FilterChip(
                        selected: isSelected,
                        avatar: hasProxy ? const Icon(Icons.vpn_lock_rounded, size: 14, color: AppColors.primary) : null,
                        label: Text('${a.name} (${a.group})${hasProxy ? ' • Proxy' : ''}'),
                        onSelected: (selected) {
                          setState(() {
                            if (selected) {
                              _selectedAccountIds.add(a.id);
                            } else {
                              _selectedAccountIds.remove(a.id);
                            }
                          });
                        },
                      );
                    }).toList(),
                  ),
                  const SizedBox(height: 18),

                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _durationCtrl,
                          decoration: const InputDecoration(labelText: 'Duration per Account (Minutes)', hintText: '15'),
                          keyboardType: TextInputType.number,
                        ),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: TextField(
                          controller: _actionsCtrl,
                          decoration: const InputDecoration(labelText: 'Maximum Actions', hintText: '30'),
                          keyboardType: TextInputType.number,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 18),

                  const Text('Hyper-Realistic Human Behaviors:', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 16,
                    runSpacing: 8,
                    children: [
                      _buildCheck('Smooth Inertial Scrolling & Post Likes', _scrollFeed, (v) => setState(() => _scrollFeed = v)),
                      _buildCheck('Marketplace Exploration & Item Views', _browseMarketplace, (v) => setState(() => _browseMarketplace = v)),
                      _buildCheck('Watch Facebook Videos & Reels (8-20s)', _viewStories, (v) => setState(() => _viewStories = v)),
                      _buildCheck('Natural Keystrokes & Micro-delays', _humanDelays, (v) => setState(() => _humanDelays = v)),
                    ],
                  ),
                  const SizedBox(height: 20),

                  // AI & Custom Engagement Comments Section
                  Row(
                    children: [
                      const Icon(Icons.forum_rounded, size: 16, color: AppColors.cyan),
                      const SizedBox(width: 8),
                      const Text('Organic Engagement Comments (Comma Separated):', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                      const Spacer(),
                      FilledButton.icon(
                        onPressed: _isGeneratingComments ? null : _generateAIComments,
                        style: FilledButton.styleFrom(
                          backgroundColor: AppColors.violet,
                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                        ),
                        icon: _isGeneratingComments
                            ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                            : const Icon(Icons.auto_awesome_rounded, size: 14, color: Colors.white),
                        label: const Text('AI Generate 50+ Comments', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: Colors.white)),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  TextField(
                    controller: _commentsCtrl,
                    maxLines: 3,
                    style: const TextStyle(fontSize: 12),
                    decoration: InputDecoration(
                      hintText: 'Enter custom comments separated by commas, or click AI Generate...',
                      filled: true,
                      fillColor: Colors.white.withValues(alpha: 0.03),
                      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: AppColors.border)),
                    ),
                  ),
                  const SizedBox(height: 22),

                  SizedBox(
                    width: double.infinity,
                    height: 48,
                    child: widget.busy
                        ? FilledButton.icon(
                            onPressed: _handleStop,
                            style: FilledButton.styleFrom(
                              backgroundColor: AppColors.danger,
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                            ),
                            icon: const Icon(Icons.stop_circle_rounded, size: 20, color: Colors.white),
                            label: const Text(
                              'Stop Warmup Session',
                              style: TextStyle(fontWeight: FontWeight.w900, fontSize: 14, color: Colors.white),
                            ),
                          )
                        : FilledButton.icon(
                            onPressed: _isStarting ? null : _handleStart,
                            style: FilledButton.styleFrom(
                              backgroundColor: AppColors.primary,
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                            ),
                            icon: _isStarting
                                ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                                : const Icon(Icons.shield_rounded, size: 18),
                            label: Text(
                              _selectedAccountIds.length > 1
                                  ? 'Start Simultaneous Multi-Account Warmup (${_selectedAccountIds.length} Accounts)'
                                  : 'Start Safe Warmup Session',
                              style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 14),
                            ),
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

  Widget _buildCheck(String label, bool value, ValueChanged<bool> onChanged) {
    return InkWell(
      onTap: () => onChanged(!value),
      borderRadius: BorderRadius.circular(8),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Checkbox(value: value, onChanged: (v) => onChanged(v ?? false)),
            Text(label, style: const TextStyle(fontSize: 13)),
          ],
        ),
      ),
    );
  }
}
