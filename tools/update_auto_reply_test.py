path = 'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/test/auto_reply_tools_ui_test.dart'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target = "    expect(find.text('Anti-Ban Safety & Polling Parameters'), findsOneWidget);"
replacement = """    expect(find.text('Anti-Ban Safety & Polling Parameters'), findsOneWidget);
    expect(find.text('Realistic Voice Reply for Home Rentals'), findsOneWidget);
    expect(find.text('NEURAL LEASING AGENT'), findsOneWidget);
    expect(find.text('Enable Realistic Voice Replies for Rental Inquiries'), findsOneWidget);"""

assert target in content, 'target not found'
content = content.replace(target, replacement, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated auto_reply_tools_ui_test.dart successfully!')
