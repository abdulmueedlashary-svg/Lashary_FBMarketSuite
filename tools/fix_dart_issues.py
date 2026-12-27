# 1. Fix auto_reply_page.dart
path_page = 'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/lib/pages/auto_reply_page.dart'
with open(path_page, 'r', encoding='utf-8') as f:
    page_content = f.read()

old_str_1 = "'Spoken Voice Script Preview (' + (_rentalVoiceSelected.contains('ur-PK') ? 'Urdu' : 'English') + ')'"
new_str_1 = "'Spoken Voice Script Preview (${_rentalVoiceSelected.contains(\"ur-PK\") ? \"Urdu\" : \"English\"})'"
page_content = page_content.replace(old_str_1, new_str_1)

old_str_2 = 'The rent is $1,500 per month'
new_str_2 = r'The rent is \$1,500 per month'
page_content = page_content.replace(old_str_2, new_str_2)

with open(path_page, 'w', encoding='utf-8') as f:
    f.write(page_content)
print('Fixed auto_reply_page.dart!')

# 2. Fix widget_test.dart
path_test = 'G:/Saas Softwares/Lashary_FBMarketSuite/flutter_frontend/test/widget_test.dart'
with open(path_test, 'r', encoding='utf-8') as f:
    test_content = f.read()

target = '''  @override
  Future<Map<String, dynamic>> testAutoReplyVoice({String? voice, String? text, String? apiKey, String? model}) async => {
    'ok': true,
    'message': 'Voice sample playing',
  };'''

replacement = '''  @override
  Future<Map<String, dynamic>> testAutoReplyVoice({String? voice, String? text, String? apiKey, String? model}) async => {
    'ok': true,
    'message': 'Voice sample playing',
  };
  @override
  Future<Map<String, dynamic>> testRentalVoice({
    String? voiceId,
    String? text,
    String? intent,
    String? price,
    String? location,
    String? apiKey,
    String? engine,
  }) async => {
    'ok': true,
    'message': 'Rental voice sample playing',
  };
  @override
  Future<Map<String, dynamic>> getRentalVoiceScript({
    String? buyerName,
    String? inquiryText,
    String? price,
    String? location,
    String? intent,
    bool? isUrdu,
  }) async => {
    'ok': true,
    'script': 'Sample rental script',
    'companion_text': 'Sample companion text',
  };'''

assert target in test_content, 'target not found in widget_test.dart'
test_content = test_content.replace(target, replacement, 1)

with open(path_test, 'w', encoding='utf-8') as f:
    f.write(test_content)
print('Fixed widget_test.dart!')
