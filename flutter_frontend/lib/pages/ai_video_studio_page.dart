import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../constants/creative_styles.dart';
import '../services/backend_service.dart';
import '../theme/app_theme.dart';
import '../theme/omni_icons.dart';
import '../widgets/glass_card.dart';

class AiVideoStudioPage extends StatefulWidget {
  const AiVideoStudioPage({super.key, this.backend});

  final BackendClient? backend;

  @override
  State<AiVideoStudioPage> createState() => _AiVideoStudioPageState();
}

class _AiVideoStudioPageState extends State<AiVideoStudioPage>
    with AutomaticKeepAliveClientMixin {
  @override
  bool get wantKeepAlive => true;

  bool _loading = true;
  bool _generating = false;
  bool _writingScript = false;
  String? _exportStage;
  String? _loadError;

  final _titleController = TextEditingController();
  final _priceController = TextEditingController();
  final _cityController = TextEditingController();
  final _scriptController = TextEditingController();
  final _badgeController = TextEditingController();

  String _selectedVoiceId = 'en-US-JennyNeural';
  int _selectedDuration = 15;
  String _visualStyle = 'default';
  String _camera = 'push-in';
  String _transition = 'orbit';
  bool _captions = true;
  bool _kinetic = true;
  bool _lowerThird = true;
  bool _sfx = false;
  bool _ffmpegAvailable = false;
  List<String> _images = [];
  List<dynamic> _videos = [];
  List<dynamic> _voices = [];

  @override
  void initState() {
    super.initState();
    _loadVideosAndVoices();
  }

  @override
  void dispose() {
    _titleController.dispose();
    _priceController.dispose();
    _cityController.dispose();
    _scriptController.dispose();
    _badgeController.dispose();
    super.dispose();
  }

  void _check(Map<String, dynamic> result, String fallback) {
    if (result['ok'] != true) {
      throw StateError(
        (result['message'] ?? result['error'] ?? fallback).toString(),
      );
    }
  }

  void _notice(String message) {
    if (mounted) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(message)));
    }
  }

  String _error(Object error) =>
      error is StateError ? error.message : error.toString();

  Future<void> _loadVideosAndVoices() async {
    setState(() {
      _loading = true;
      _loadError = null;
    });
    try {
      final backend = widget.backend;
      if (backend == null) throw StateError('Video service is disconnected.');
      final results = await Future.wait([
        backend.get('/v1/video/list'),
        backend.get('/v1/video/voices'),
        backend.get('/v1/video/status'),
      ]);
      for (final result in results) {
        _check(result, 'Could not load the video studio.');
      }
      if (!mounted) return;
      setState(() {
        _videos = results[0]['videos'] as List? ?? [];
        _voices = results[1]['voices'] as List? ?? [];
        if (_voices.isNotEmpty &&
            !_voices.any((voice) => voice['id'] == _selectedVoiceId)) {
          _selectedVoiceId = _voices.first['id'] as String;
        }
        _ffmpegAvailable = results[2]['ffmpeg_available'] == true;
      });
    } catch (error) {
      if (mounted) setState(() => _loadError = _error(error));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _pickImages() async {
    try {
      final files = await FilePicker.pickFiles(
        type: FileType.custom,
        allowedExtensions: ['png', 'jpeg', 'jpg', 'webp'],
      );
      if (!mounted || files.isEmpty) return;
      if (files.length > 12) throw StateError('Choose up to 12 images.');
      setState(
        () => _images = files
            .map((file) => file.path)
            .whereType<String>()
            .toList(),
      );
    } catch (error) {
      _notice(_error(error));
    }
  }

  Map<String, dynamic> get _listing => {
    'title': _titleController.text.trim(),
    'price': _priceController.text.trim(),
    'city': _cityController.text.trim(),
  };

  Future<void> _generateScriptWithAi() async {
    if (_titleController.text.trim().isEmpty) {
      _notice('Enter a product or service title.');
      return;
    }
    setState(() => _writingScript = true);
    try {
      final res = await widget.backend!.post('/v1/video/script', {
        ..._listing,
        'language': _selectedVoiceId.startsWith('ur-') ? 'ur' : 'en',
      });
      _check(res, 'Could not draft the script.');
      if (mounted) _scriptController.text = res['script'] as String;
    } catch (error) {
      _notice(_error(error));
    } finally {
      if (mounted) setState(() => _writingScript = false);
    }
  }

  Future<void> _createVideoClip() async {
    if (_titleController.text.trim().isEmpty) {
      _notice('Enter a product or service title.');
      return;
    }
    setState(() {
      _generating = true;
      _exportStage = null;
    });
    try {
      final res = await widget.backend!.postTask(
        '/v1/video/generate',
        {
          ..._listing,
          'script': _scriptController.text.trim(),
          'voice_id': _selectedVoiceId,
          'duration': _selectedDuration,
          'image_paths': _images,
          'async': true,
          'design': {
            'style': _visualStyle,
            'motion': _camera,
            'transition': _transition,
            'captions': _captions,
            'kinetic_title': _kinetic,
            'lower_third': _lowerThird,
            'sound_effects': _sfx,
            'badge': _badgeController.text.trim(),
          },
        },
        timeout: const Duration(minutes: 6),
        onProgress: (progress, stage) {
          if (mounted && stage != null && stage.isNotEmpty) {
            final pct = progress != null && progress > 0 && progress < 1
                ? ' (${(progress * 100).round()}%)'
                : '';
            setState(() => _exportStage = '$stage$pct');
          }
        },
      );
      _check(res, 'Could not export the video.');
      if (!mounted) return;
      final video = res['video'] as Map;
      setState(() => _videos = [video, ..._videos]);
      _notice(
        video['has_narration'] == true
            ? 'Video exported.'
            : 'Video exported without narration. The speech service was unavailable.',
      );
    } catch (error) {
      _notice(_error(error));
    } finally {
      if (mounted) {
        setState(() {
          _generating = false;
          _exportStage = null;
        });
      }
    }
  }

  Future<void> _deleteVideo(String videoId) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Delete this video?'),
        content: const Text(
          'The MP4 and its thumbnail will be removed from disk.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      final res = await widget.backend!.post('/v1/video/delete', {
        'video_id': videoId,
      });
      _check(res, 'Could not delete the video.');
      if (mounted) {
        setState(() => _videos.removeWhere((video) => video['id'] == videoId));
      }
    } catch (error) {
      _notice(_error(error));
    }
  }

  Future<void> _attachToListing(String videoId) async {
    try {
      final res = await widget.backend!.post('/v1/video/attach-to-listing', {
        'video_id': videoId,
      });
      _check(res, 'Could not attach the video.');
      _notice(
        res['message']?.toString() ?? 'Video attached to a listing draft.',
      );
    } catch (error) {
      _notice(_error(error));
    }
  }

  Widget _designChoice(
    String label,
    String selected,
    Map<String, String> options,
    ValueChanged<String> change,
  ) {
    return DropdownButtonFormField<String>(
      initialValue: selected,
      isExpanded: true,
      decoration: InputDecoration(labelText: label),
      items: [
        for (final option in options.entries)
          DropdownMenuItem(
            value: option.key,
            child: Text(option.value, overflow: TextOverflow.ellipsis),
          ),
      ],
      onChanged: _generating
          ? null
          : (value) {
              if (value != null) setState(() => change(value));
            },
    );
  }

  Widget _designControls() => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Wrap(
        spacing: 8,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          OutlinedButton.icon(
            onPressed: _generating ? null : _pickImages,
            icon: const Icon(Icons.add_photo_alternate_outlined, size: 18),
            label: Text(
              _images.isEmpty
                  ? 'Choose product images'
                  : '${_images.length} images selected',
            ),
          ),
          if (_images.isNotEmpty)
            TextButton(
              onPressed: _generating
                  ? null
                  : () => setState(() => _images = []),
              child: const Text('Clear'),
            ),
        ],
      ),
      const SizedBox(height: 12),
      _designChoice(
        'Visual style',
        _visualStyle,
        creativeStyles,
        (value) => _visualStyle = value,
      ),
      const SizedBox(height: 12),
      _designChoice('Camera motion', _camera, const {
        'still': 'Still',
        'push-in': 'Push in',
        'pull-back': 'Pull back',
        'pan-left': 'Pan left',
        'pan-right': 'Pan right',
        'float': 'Float',
      }, (value) => _camera = value),
      const SizedBox(height: 12),
      _designChoice('Slide transition', _transition, const {
        'cut': 'Cut',
        'dissolve': 'Dissolve',
        'orbit': 'Orbit',
      }, (value) => _transition = value),
      const SizedBox(height: 12),
      Wrap(
        spacing: 8,
        runSpacing: 6,
        children: [
          FilterChip(
            label: const Text('Word captions'),
            selected: _captions,
            onSelected: _generating
                ? null
                : (value) => setState(() => _captions = value),
          ),
          FilterChip(
            label: const Text('Animated title'),
            selected: _kinetic,
            onSelected: _generating
                ? null
                : (value) => setState(() => _kinetic = value),
          ),
          FilterChip(
            label: const Text('Listing lower third'),
            selected: _lowerThird,
            onSelected: _generating
                ? null
                : (value) => setState(() => _lowerThird = value),
          ),
          FilterChip(
            label: const Text('Sound effects'),
            selected: _sfx,
            onSelected: _generating
                ? null
                : (value) => setState(() => _sfx = value),
          ),
        ],
      ),
      const SizedBox(height: 12),
      TextField(
        controller: _badgeController,
        enabled: !_generating,
        maxLength: 24,
        decoration: const InputDecoration(
          labelText: 'Motion badge',
          hintText: 'Optional',
        ),
      ),
    ],
  );

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final isLight = Theme.of(context).brightness == Brightness.light;

    return Scaffold(
      backgroundColor: Colors.transparent,
      body: _loading
          ? const Center(
              child: CircularProgressIndicator(color: OmniSellerBrand.orange),
            )
          : _loadError != null
          ? Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(_loadError!, textAlign: TextAlign.center),
                  const SizedBox(height: 12),
                  FilledButton(
                    onPressed: _loadVideosAndVoices,
                    child: const Text('Retry'),
                  ),
                ],
              ),
            )
          : SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Page Header
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Video Studio',
                              style: TextStyle(
                                fontSize: 22,
                                fontWeight: FontWeight.w700,
                                color: isLight
                                    ? OmniSellerLightTokens.text
                                    : Colors.white,
                                letterSpacing: -0.5,
                              ),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              'Compose a vertical product video from images, narration, and listing details.',
                              style: TextStyle(
                                fontSize: 13,
                                color: isLight
                                    ? OmniSellerLightTokens.textSecondary
                                    : AppColors.textSecondary,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 16),
                      ElevatedButton.icon(
                        onPressed: _generating ? null : _loadVideosAndVoices,
                        icon: const Icon(Icons.refresh_rounded, size: 16),
                        label: const Text('Refresh Studio'),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: isLight
                              ? OmniSellerLightTokens.surface
                              : OmniSellerDarkTokens.surface,
                          foregroundColor: isLight
                              ? OmniSellerLightTokens.text
                              : Colors.white,
                          elevation: 0,
                          side: BorderSide(
                            color: isLight
                                ? OmniSellerLightTokens.border
                                : OmniSellerDarkTokens.border,
                          ),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(8),
                          ),
                          padding: const EdgeInsets.symmetric(
                            horizontal: 14,
                            vertical: 12,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 20),

                  // 4 KPI Summary Cards
                  LayoutBuilder(
                    builder: (context, constraints) {
                      final columns = constraints.maxWidth < 720 ? 2 : 4;
                      final cardWidth =
                          (constraints.maxWidth - 12 * (columns - 1)) / columns;
                      return Wrap(
                        spacing: 12,
                        runSpacing: 12,
                        children: [
                          _buildKpiCard(
                            'GENERATED VIDEOS',
                            '${_videos.length}',
                            'Local exports',
                            OmniSellerBrand.orange,
                            cardWidth,
                            isLight,
                          ),
                          _buildKpiCard(
                            'NEURAL VOICES',
                            '${_voices.length}',
                            'Urdu & English',
                            OmniIconColors.purple,
                            cardWidth,
                            isLight,
                          ),
                          _buildKpiCard(
                            'VIDEO RESOLUTION',
                            '1080p MP4',
                            '1080 × 1920 vertical',
                            OmniIconColors.teal,
                            cardWidth,
                            isLight,
                          ),
                          _buildKpiCard(
                            'RENDER ENGINE',
                            _ffmpegAvailable ? 'Ready' : 'Unavailable',
                            'Local FFmpeg',
                            OmniIconColors.mintGreen,
                            cardWidth,
                            isLight,
                          ),
                        ],
                      );
                    },
                  ),
                  const SizedBox(height: 20),

                  LayoutBuilder(
                    builder: (context, constraints) {
                      final stacked = constraints.maxWidth < 840;
                      return Flex(
                        direction: stacked ? Axis.vertical : Axis.horizontal,
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          // Left Column: Video Generation Studio
                          SizedBox(
                            width: stacked ? constraints.maxWidth : 420,
                            child: GlassCard(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    children: [
                                      const Icon(
                                        Icons.movie_creation_rounded,
                                        size: 18,
                                        color: OmniSellerBrand.orange,
                                      ),
                                      const SizedBox(width: 8),
                                      Expanded(
                                        child: Text(
                                          'New video',
                                          style: TextStyle(
                                            fontSize: 14,
                                            fontWeight: FontWeight.w700,
                                            color: isLight
                                                ? OmniSellerLightTokens.text
                                                : Colors.white,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 14),
                                  TextField(
                                    controller: _titleController,
                                    enabled: !_generating,
                                    maxLength: 160,
                                    decoration: const InputDecoration(
                                      labelText: 'Product / Service Title',
                                      hintText: 'e.g. 2022 Honda Civic Touring',
                                      prefixIcon: Icon(
                                        Icons.title_rounded,
                                        size: 16,
                                      ),
                                    ),
                                  ),
                                  const SizedBox(height: 12),
                                  Row(
                                    children: [
                                      Expanded(
                                        child: TextField(
                                          controller: _priceController,
                                          enabled: !_generating,
                                          decoration: const InputDecoration(
                                            labelText: 'Price Tag',
                                            hintText: 'e.g. \$21,500',
                                            prefixIcon: Icon(
                                              Icons.attach_money_rounded,
                                              size: 16,
                                            ),
                                          ),
                                        ),
                                      ),
                                      const SizedBox(width: 12),
                                      Expanded(
                                        child: TextField(
                                          controller: _cityController,
                                          enabled: !_generating,
                                          decoration: const InputDecoration(
                                            labelText: 'City / Location',
                                            hintText: 'e.g. Dallas, TX',
                                            prefixIcon: Icon(
                                              Icons.location_on_outlined,
                                              size: 16,
                                            ),
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 12),
                                  DropdownButtonFormField<String>(
                                    isExpanded: true,
                                    initialValue: _selectedVoiceId,
                                    decoration: const InputDecoration(
                                      labelText: 'Narration voice',
                                      prefixIcon: Icon(
                                        Icons.record_voice_over_rounded,
                                        size: 16,
                                      ),
                                    ),
                                    items:
                                        (_voices.isNotEmpty
                                                ? _voices
                                                : [
                                                    {
                                                      'id': 'en-US-JennyNeural',
                                                      'name':
                                                          'Jenny (English - Commercial)',
                                                    },
                                                    {
                                                      'id': 'en-US-GuyNeural',
                                                      'name':
                                                          'Guy (English - Conversational)',
                                                    },
                                                    {
                                                      'id': 'ur-PK-UzmaNeural',
                                                      'name':
                                                          'Uzma (Urdu - Commercial)',
                                                    },
                                                    {
                                                      'id': 'ur-PK-AsadNeural',
                                                      'name':
                                                          'Asad (Urdu - Authority)',
                                                    },
                                                  ])
                                            .map<DropdownMenuItem<String>>((v) {
                                              return DropdownMenuItem<String>(
                                                value: v['id'] as String,
                                                child: Text(
                                                  v['name'] as String,
                                                  overflow:
                                                      TextOverflow.ellipsis,
                                                  style: const TextStyle(
                                                    fontSize: 12,
                                                  ),
                                                ),
                                              );
                                            })
                                            .toList(),
                                    onChanged: _generating
                                        ? null
                                        : (val) {
                                            if (val != null) {
                                              setState(
                                                () => _selectedVoiceId = val,
                                              );
                                            }
                                          },
                                  ),
                                  const SizedBox(height: 12),
                                  Wrap(
                                    crossAxisAlignment:
                                        WrapCrossAlignment.center,
                                    spacing: 8,
                                    runSpacing: 4,
                                    children: [
                                      const Text(
                                        'Duration:',
                                        style: TextStyle(
                                          fontSize: 12,
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                                      ChoiceChip(
                                        label: const Text('15s (Reel)'),
                                        selected: _selectedDuration == 15,
                                        onSelected: _generating
                                            ? null
                                            : (_) => setState(
                                                () => _selectedDuration = 15,
                                              ),
                                        selectedColor: OmniSellerBrand.orange
                                            .withValues(alpha: 0.2),
                                      ),
                                      ChoiceChip(
                                        label: const Text('30s (Showcase)'),
                                        selected: _selectedDuration == 30,
                                        onSelected: _generating
                                            ? null
                                            : (_) => setState(
                                                () => _selectedDuration = 30,
                                              ),
                                        selectedColor: OmniSellerBrand.orange
                                            .withValues(alpha: 0.2),
                                      ),
                                      ChoiceChip(
                                        label: const Text('60s (Explainer)'),
                                        selected: _selectedDuration == 60,
                                        onSelected: _generating
                                            ? null
                                            : (_) => setState(
                                                () => _selectedDuration = 60,
                                              ),
                                        selectedColor: OmniSellerBrand.orange
                                            .withValues(alpha: 0.2),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 12),
                                  Wrap(
                                    alignment: WrapAlignment.spaceBetween,
                                    crossAxisAlignment:
                                        WrapCrossAlignment.center,
                                    children: [
                                      const Text(
                                        'Narration script',
                                        style: TextStyle(
                                          fontSize: 12,
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                                      TextButton.icon(
                                        onPressed: _generating || _writingScript
                                            ? null
                                            : _generateScriptWithAi,
                                        icon: const Icon(
                                          Icons.auto_awesome,
                                          size: 14,
                                          color: AppColors.primary,
                                        ),
                                        label: Text(
                                          _writingScript
                                              ? 'Writing…'
                                              : 'Draft script',
                                          style: TextStyle(
                                            fontSize: 11,
                                            color: AppColors.primary,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                  TextField(
                                    controller: _scriptController,
                                    enabled: !_generating && !_writingScript,
                                    maxLength: 1500,
                                    maxLines: 3,
                                    decoration: const InputDecoration(
                                      hintText:
                                          'Leave empty to use a listing script.',
                                    ),
                                  ),
                                  const SizedBox(height: 12),
                                  _designControls(),
                                  const SizedBox(height: 12),
                                  if (!_ffmpegAvailable)
                                    const Padding(
                                      padding: EdgeInsets.only(bottom: 12),
                                      child: Text(
                                        'FFmpeg is unavailable. Install FFmpeg and refresh the studio.',
                                      ),
                                    ),
                                  SizedBox(
                                    width: double.infinity,
                                    child: ElevatedButton.icon(
                                      onPressed:
                                          _generating ||
                                              _writingScript ||
                                              !_ffmpegAvailable
                                          ? null
                                          : _createVideoClip,
                                      icon: _generating
                                          ? const SizedBox(
                                              width: 16,
                                              height: 16,
                                              child: CircularProgressIndicator(
                                                strokeWidth: 2,
                                                color: Colors.white,
                                              ),
                                            )
                                          : const Icon(
                                              Icons.video_library_rounded,
                                              size: 18,
                                            ),
                                      label: Text(
                                        _generating
                                            ? (_exportStage != null
                                                ? '${_exportStage!}…'
                                                : 'Exporting MP4…')
                                            : 'Export MP4',
                                      ),
                                      style: ElevatedButton.styleFrom(
                                        backgroundColor: Theme.of(
                                          context,
                                        ).colorScheme.primary,
                                        foregroundColor: Theme.of(
                                          context,
                                        ).colorScheme.onPrimary,
                                        padding: const EdgeInsets.symmetric(
                                          vertical: 14,
                                        ),
                                        shape: RoundedRectangleBorder(
                                          borderRadius: BorderRadius.circular(
                                            8,
                                          ),
                                        ),
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                          SizedBox(
                            width: stacked ? 0 : 16,
                            height: stacked ? 16 : 0,
                          ),

                          // Right Column: Video Gallery & Fast Post Actions
                          Flexible(
                            flex: stacked ? 0 : 1,
                            child: SizedBox(
                              width: stacked ? constraints.maxWidth : null,
                              child: GlassCard(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Row(
                                      mainAxisAlignment:
                                          MainAxisAlignment.spaceBetween,
                                      children: [
                                        Text(
                                          'Video library (${_videos.length})',
                                          style: TextStyle(
                                            fontSize: 14,
                                            fontWeight: FontWeight.w700,
                                            color: isLight
                                                ? OmniSellerLightTokens.text
                                                : Colors.white,
                                          ),
                                        ),
                                      ],
                                    ),
                                    const SizedBox(height: 14),
                                    if (_videos.isEmpty)
                                      const Center(
                                        child: Padding(
                                          padding: EdgeInsets.all(40),
                                          child: Text(
                                            'Export a video to see it here.',
                                          ),
                                        ),
                                      )
                                    else
                                      ListView.separated(
                                        shrinkWrap: true,
                                        physics:
                                            const NeverScrollableScrollPhysics(),
                                        itemCount: _videos.length,
                                        separatorBuilder: (_, _) =>
                                            const Divider(height: 16),
                                        itemBuilder: (context, idx) {
                                          final vid = _videos[idx];
                                          return Container(
                                            padding: const EdgeInsets.all(12),
                                            decoration: BoxDecoration(
                                              color: isLight
                                                  ? OmniSellerLightTokens
                                                        .surfaceInset
                                                  : OmniSellerDarkTokens
                                                        .surfaceInset,
                                              borderRadius:
                                                  BorderRadius.circular(8),
                                              border: Border.all(
                                                color: isLight
                                                    ? OmniSellerLightTokens
                                                          .border
                                                    : OmniSellerDarkTokens
                                                          .controlBorder,
                                              ),
                                            ),
                                            child: Row(
                                              crossAxisAlignment:
                                                  CrossAxisAlignment.start,
                                              children: [
                                                Container(
                                                  width: 70,
                                                  height: 90,
                                                  decoration: BoxDecoration(
                                                    color: Colors.black87,
                                                    borderRadius:
                                                        BorderRadius.circular(
                                                          6,
                                                        ),
                                                  ),
                                                  clipBehavior: Clip.antiAlias,
                                                  child:
                                                      (vid['thumbnail_path']
                                                                  as String? ??
                                                              '')
                                                          .isEmpty
                                                      ? const Icon(
                                                          Icons.movie_outlined,
                                                          color: Colors.white,
                                                        )
                                                      : Image.file(
                                                          File(
                                                            vid['thumbnail_path']
                                                                as String,
                                                          ),
                                                          fit: BoxFit.cover,
                                                          errorBuilder:
                                                              (
                                                                _,
                                                                _,
                                                                _,
                                                              ) => const Icon(
                                                                Icons
                                                                    .movie_outlined,
                                                                color: Colors
                                                                    .white,
                                                              ),
                                                        ),
                                                ),
                                                const SizedBox(width: 14),
                                                Expanded(
                                                  child: Column(
                                                    crossAxisAlignment:
                                                        CrossAxisAlignment
                                                            .start,
                                                    children: [
                                                      Row(
                                                        mainAxisAlignment:
                                                            MainAxisAlignment
                                                                .spaceBetween,
                                                        children: [
                                                          Expanded(
                                                            child: Text(
                                                              vid['title'] ??
                                                                  'Video',
                                                              style: const TextStyle(
                                                                fontWeight:
                                                                    FontWeight
                                                                        .w700,
                                                                fontSize: 13,
                                                              ),
                                                              overflow:
                                                                  TextOverflow
                                                                      .ellipsis,
                                                            ),
                                                          ),
                                                          Container(
                                                            padding:
                                                                const EdgeInsets.symmetric(
                                                                  horizontal: 6,
                                                                  vertical: 2,
                                                                ),
                                                            decoration: BoxDecoration(
                                                              color: AppColors
                                                                  .mint
                                                                  .withValues(
                                                                    alpha: 0.15,
                                                                  ),
                                                              borderRadius:
                                                                  BorderRadius.circular(
                                                                    4,
                                                                  ),
                                                            ),
                                                            child: Text(
                                                              '${vid['duration_seconds']}s • 1080p',
                                                              style: const TextStyle(
                                                                fontSize: 10,
                                                                fontWeight:
                                                                    FontWeight
                                                                        .w700,
                                                                color: AppColors
                                                                    .mint,
                                                              ),
                                                            ),
                                                          ),
                                                        ],
                                                      ),
                                                      const SizedBox(height: 4),
                                                      Text(
                                                        'Voice: ${vid['voice_id']} • Category: ${vid['niche_or_category']}',
                                                        style: TextStyle(
                                                          fontSize: 11,
                                                          color: isLight
                                                              ? OmniSellerLightTokens
                                                                    .textSecondary
                                                              : AppColors
                                                                    .textSecondary,
                                                        ),
                                                      ),
                                                      const SizedBox(height: 4),
                                                      Text(
                                                        vid['script'] ?? '',
                                                        maxLines: 2,
                                                        overflow: TextOverflow
                                                            .ellipsis,
                                                        style: TextStyle(
                                                          fontSize: 11,
                                                          color: isLight
                                                              ? OmniSellerLightTokens
                                                                    .textMuted
                                                              : AppColors
                                                                    .textMuted,
                                                        ),
                                                      ),
                                                      const SizedBox(height: 8),
                                                      Wrap(
                                                        spacing: 8,
                                                        runSpacing: 6,
                                                        children: [
                                                          OutlinedButton.icon(
                                                            onPressed: () {
                                                              Clipboard.setData(
                                                                ClipboardData(
                                                                  text:
                                                                      vid['video_path'] ??
                                                                      '',
                                                                ),
                                                              );
                                                              ScaffoldMessenger.of(
                                                                context,
                                                              ).showSnackBar(
                                                                const SnackBar(
                                                                  content: Text(
                                                                    'Video path copied to clipboard!',
                                                                  ),
                                                                ),
                                                              );
                                                            },
                                                            icon: const Icon(
                                                              Icons
                                                                  .copy_rounded,
                                                              size: 14,
                                                            ),
                                                            label: const Text(
                                                              'Copy Path',
                                                              style: TextStyle(
                                                                fontSize: 11,
                                                              ),
                                                            ),
                                                          ),
                                                          const SizedBox(
                                                            width: 6,
                                                          ),
                                                          OutlinedButton.icon(
                                                            onPressed: () =>
                                                                _attachToListing(
                                                                  vid['id'],
                                                                ),
                                                            icon: const Icon(
                                                              Icons
                                                                  .playlist_add_rounded,
                                                              size: 14,
                                                            ),
                                                            label: const Text(
                                                              'Attach to listing draft',
                                                              style: TextStyle(
                                                                fontSize: 11,
                                                              ),
                                                            ),
                                                          ),
                                                          const SizedBox(
                                                            width: 6,
                                                          ),
                                                          IconButton(
                                                            icon: const Icon(
                                                              Icons
                                                                  .delete_outline_rounded,
                                                              size: 16,
                                                            ),
                                                            tooltip:
                                                                'Delete Video',
                                                            onPressed: () =>
                                                                _deleteVideo(
                                                                  vid['id'],
                                                                ),
                                                          ),
                                                        ],
                                                      ),
                                                    ],
                                                  ),
                                                ),
                                              ],
                                            ),
                                          );
                                        },
                                      ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                        ],
                      );
                    },
                  ),
                ],
              ),
            ),
    );
  }

  Widget _buildKpiCard(
    String label,
    String value,
    String subtext,
    Color accent,
    double width,
    bool isLight,
  ) {
    return Container(
      width: width,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: isLight
            ? OmniSellerLightTokens.surface
            : OmniSellerDarkTokens.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: isLight
              ? OmniSellerLightTokens.border
              : OmniSellerDarkTokens.border,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w600,
              color: isLight
                  ? OmniSellerLightTokens.textSecondary
                  : AppColors.textSecondary,
              letterSpacing: 0.5,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            value,
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.w800,
              color: accent,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            subtext,
            style: TextStyle(
              fontSize: 11,
              color: isLight
                  ? OmniSellerLightTokens.textMuted
                  : AppColors.textMuted,
            ),
          ),
        ],
      ),
    );
  }
}
