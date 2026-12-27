import os

def update_titles():
    # 1. lashary_app.dart
    app_path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\lib\app\lashary_app.dart'
    with open(app_path, 'r', encoding='utf-8') as f:
        content = f.read()
    old_title = "title: 'Lashary FBMarketSuite'"
    new_title = "title: 'OmniSeller — by Lashary Softwares'"
    if old_title in content:
        content = content.replace(old_title, new_title)
        with open(app_path, 'w', encoding='utf-8', newline='') as f:
            f.write(content)
        print("Updated lashary_app.dart title")
    else:
        print("old_title not found in lashary_app.dart")

    # 2. main.cpp
    cpp_path = r'G:\Saas Softwares\Lashary_FBMarketSuite\flutter_frontend\windows\runner\main.cpp'
    with open(cpp_path, 'r', encoding='utf-8') as f:
        cpp_content = f.read()
    cpp_content = cpp_content.replace(
        'constexpr const wchar_t kMainWindowTitle[] = L"Lashary FBMarketSuite";',
        'constexpr const wchar_t kMainWindowTitle[] = L"OmniSeller — by Lashary Softwares";'
    )
    cpp_content = cpp_content.replace(
        'if (!window.Create(L"Lashary FBMarketSuite", origin, size)) {',
        'if (!window.Create(L"OmniSeller — by Lashary Softwares", origin, size)) {'
    )
    with open(cpp_path, 'w', encoding='utf-8', newline='') as f:
        f.write(cpp_content)
    print("Updated main.cpp title")

if __name__ == '__main__':
    update_titles()
