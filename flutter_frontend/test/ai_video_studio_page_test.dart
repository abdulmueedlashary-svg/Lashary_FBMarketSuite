import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lashary_fbmarketsuite_frontend/pages/ai_video_studio_page.dart';
import 'package:lashary_fbmarketsuite_frontend/services/backend_service.dart';

class _VideoBackend implements BackendClient {
  Map<String, dynamic>? renderRequest;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);

  @override
  Future<Map<String, dynamic>> get(String path) async => switch (path) {
    '/v1/video/list' => {
      'ok': true,
      'videos': [
        {'id': 'saved', 'title': 'Saved product clip', 'duration_seconds': 15},
      ],
    },
    '/v1/video/voices' => {
      'ok': true,
      'voices': [
        {'id': 'en-US-JennyNeural', 'name': 'Jenny (English)'},
      ],
    },
    '/v1/video/status' => {'ok': true, 'ffmpeg_available': true},
    _ => {'ok': false},
  };

  @override
  Future<Map<String, dynamic>> post(
    String path,
    Map<String, dynamic> body,
  ) async {
    if (path == '/v1/video/generate') {
      renderRequest = body;
      return {
        'ok': true,
        'video': {'id': 'new', 'title': body['title'], 'duration_seconds': 15},
      };
    }
    return {'ok': false};
  }
}

void main() {
  testWidgets('Video Studio renders its header, KPIs, controls and library', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1920, 1080);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final backend = _VideoBackend();

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(body: AiVideoStudioPage(backend: backend)),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Video Studio'), findsOneWidget);
    for (final label in [
      'GENERATED VIDEOS',
      'NEURAL VOICES',
      'VIDEO RESOLUTION',
      'RENDER ENGINE',
    ]) {
      expect(find.text(label), findsOneWidget);
    }
    expect(find.text('New video'), findsOneWidget);
    expect(find.text('Visual style'), findsOneWidget);
    expect(find.text('Saved product clip'), findsOneWidget);
    expect(find.text('Attach to listing draft'), findsOneWidget);

    await tester.enterText(find.byType(TextField).first, 'Desk lamp');
    await tester.tap(find.text('Default'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Cyberpunk').last);
    await tester.pumpAndSettle();
    final export = find.text('Export MP4');
    await tester.ensureVisible(export);
    await tester.tap(export);
    await tester.pumpAndSettle();

    expect(backend.renderRequest?['title'], 'Desk lamp');
    expect(backend.renderRequest?['design']['style'], 'cyberpunk');
    expect(backend.renderRequest?['design']['motion'], 'push-in');
  });
}
