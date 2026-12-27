#include <flutter/dart_project.h>
#include <flutter/flutter_view_controller.h>
#include <windows.h>

#include "flutter_window.h"
#include "utils.h"

// ---------------------------------------------------------------------------
// Single-instance helpers
// ---------------------------------------------------------------------------
namespace {
// Unique mutex name for this application.
constexpr const wchar_t kSingleInstanceMutex[] =
    L"LasharyFBMarketSuite_SingleInstance_Mutex_v1";

// Window title used to locate an existing instance's main window.
constexpr const wchar_t kMainWindowTitle[] = L"OmniSeller — by Lashary Softwares";

// EnumWindows callback: bring the first matching top-level window to front.
BOOL CALLBACK BringExistingWindowToFront(HWND hwnd, LPARAM) {
  wchar_t title[256] = {};
  GetWindowTextW(hwnd, title, 256);
  if (wcsncmp(title, kMainWindowTitle, wcslen(kMainWindowTitle)) == 0) {
    if (IsIconic(hwnd)) {
      ShowWindow(hwnd, SW_RESTORE);
    }
    SetForegroundWindow(hwnd);
    return FALSE;  // Stop enumeration.
  }
  return TRUE;  // Keep looking.
}
}  // namespace

int APIENTRY wWinMain(_In_ HINSTANCE instance, _In_opt_ HINSTANCE prev,
                      _In_ wchar_t *command_line, _In_ int show_command) {
  // ---------------------------------------------------------------------------
  // Single-instance guard
  // ---------------------------------------------------------------------------
  HANDLE single_instance_mutex =
      ::CreateMutexW(nullptr, TRUE, kSingleInstanceMutex);
  if (::GetLastError() == ERROR_ALREADY_EXISTS) {
    ::EnumWindows(BringExistingWindowToFront, 0);
    if (single_instance_mutex) {
      ::CloseHandle(single_instance_mutex);
    }
    return 0;
  }

#if defined(_DEBUG)
  // Attach to console when present (e.g., 'flutter run') or create a
  // new console when running with a debugger.
  if (!::AttachConsole(ATTACH_PARENT_PROCESS) && ::IsDebuggerPresent()) {
    CreateAndAttachConsole();
  }
#endif

  // Initialize COM, so that it is available for use in the library and/or
  // plugins.
  ::CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);

  flutter::DartProject project(L"data");

  std::vector<std::string> command_line_arguments =
      GetCommandLineArguments();

  project.set_dart_entrypoint_arguments(std::move(command_line_arguments));

  FlutterWindow window(project);
  Win32Window::Point origin(10, 10);
  Win32Window::Size size(1440, 900);
  if (!window.Create(L"OmniSeller — by Lashary Softwares", origin, size)) {
    return EXIT_FAILURE;
  }
  window.SetQuitOnClose(true);

  ::MSG msg;
  while (::GetMessage(&msg, nullptr, 0, 0)) {
    ::TranslateMessage(&msg);
    ::DispatchMessage(&msg);
  }

  ::CoUninitialize();
  return EXIT_SUCCESS;
}
