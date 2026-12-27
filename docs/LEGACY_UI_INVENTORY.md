# Legacy FBVerse Exhaustive UI Inventory & Control Specification

This document provides a field-level, control-by-control forensic inventory of all user interface elements discovered across the decompiled Python source code and `.pyc` disassemblies of `FBVerse Bot.exe_extracted`.

---

## 0. Forensic Discrepancy Resolution: Item Sale Tab
- **Empirical Evidence:** Inspection of `main_window.py` line 802 confirms:
  `self.automation_tab = AutomationTab(self)`
  `self.tabs.addTab(self.automation_tab, 'Item Sale')`
- **Tab Layout & Data Entry:** The generic item listing tab in FBVerse was titled **`Item Sale`**. It instantiated `AutomationTab` directly as its UI container and popped `DataDialog` to enter item parameters (Titles, Min/Max Price, Category, Condition, Description, Tags, Locations, Upload Images).
- **Tab Inheritance:** `VehicleSaleTab` and `PropertySaleTab` subclassed `AutomationTab` and popped `VehicleDataDialog` and `PropertyDataDialog` respectively.

---

## 1. Main Window (`main_window.py` — `MainWindow`)
- **Class:** `MainWindow(QMainWindow)`
- **Purpose:** Top-level application shell, tab container, proxy configuration, auto-save, worker thread controller.

### Controls Inventory:
1. **Title Bar:** `{APP_NAME} v{TITLE_BAR_VERSION}` — Window title displaying branding and version.
2. **Icon:** `utils/favicon/favicon.ico` — Application title bar icon.
3. **Tab Widget:** `QTabWidget` (6 main operational tabs):
   - Tab 0: `Item Sale` (`AutomationTab`)
   - Tab 1: `Like Comment` (`LikeCommentTab`)
   - Tab 2: `Get Cookies` (`GetCookiesTab`)
   - Tab 3: `Vehicle` (`VehicleSaleTab`)
   - Tab 4: `Property` (`PropertySaleTab`)
   - Tab 5: `Scrap Data` (`ScrapDataTab`)
   - Tab 6: `Acc Manage` (`AccManageTab`)
   - Tab 7: `Settings` (`QWidget`)
4. **Header Status Row:**
   - Label: `Key Status:` (`self.status_label`) — Displays status ("Active", "Expired", "Checking...").
   - Label: `Expiration:` (`self.expiration_label`) — Displays formatted date or remaining days/hours.
   - Button: `Copy Key` (`copy_key_btn`) — Copies licensing key to system clipboard. Callback: `copy_key_to_clipboard`.
   - Button: `Support WhatsApp` (`support_btn`) — Opens WhatsApp chat link in default browser.
5. **Proxy Configuration Panel:**
   - Checkbox: `Enable Proxy` (`proxy_checkbox`) — Toggles proxy usage. Callback: `toggle_proxy_ui`.
   - Combobox: `Proxy Type` (`proxy_type_combo`) — Options: `HTTP`, `SOCKS5`. Default: `HTTP`.
   - Text Area: `Proxy List` (`proxy_input`) — Multiline text entry format `host:port:user:pass`.
   - Button: `Test Proxies` (`test_proxy_btn`) — Launches `ProxyTestThread`.
6. **Global Action Buttons:**
   - Button: `Save Data` (`save_btn`) — Triggers auto-save of current tab configurations. Callback: `_perform_auto_save`.
   - Button: `Clear Logs` (`clear_logs_btn`) — Clears log display area.
7. **Log Console Display:**
   - TextEdit: `Log Display` (`log_display`) — Read-only scrolling log output widget.
8. **Worker Threads Managed:**
   - `StatusCheckThread(QThread)`: Periodically checks license status.
   - `UserDataFetchThread(QThread)`: Asynchronously loads user profile data.
   - `AutomationThread(QThread)`: Single automation task execution thread.
   - `DataLoadThread(QThread)`: Cached storage loader.
   - `ProxyTestThread(QThread)`: Tests HTTP/SOCKS5 proxy connections.
   - `BatchProcessorThread(QThread)`: Concurrent multi-browser runner (`browsers_count`, `batch_size`, `delay`).

---

## 2. Account Management Tab (`acc_manage_tab.pyc` — `AccManageTab`)
- **Class:** `AccManageTab(QWidget)`
- **Purpose:** Manage saved Facebook browser profile containers, custom Chrome/Edge paths, launch profiles, and batch execution.

### Controls Inventory:
1. **Header Search Input:** `QLineEdit` (`search_input`) — Filters profile list by profile name or sub name. Callback: `filter_table`.
2. **Settings Button:** `QPushButton` (`settings_btn`) — Opens `BrowserSettingsDialog`. Callback: `open_settings`.
3. **Accounts Table:** `QTableWidget` (`table`) — Columns:
   - Column 0: `Profile Name` (Editable `QTableWidgetItem`)
   - Column 1: `Sub Name` (Editable `QTableWidgetItem`)
   - Column 2: `Actions` (Cell widget with `Open` green button and `Delete` red button)
4. **Action Buttons:**
   - Button: `Add Profile` (`add_btn`) — Triggers `QInputDialog` to create profile. Callback: `add_account`.
   - Button: `Open All Profiles` (`open_all_btn`) — Opens batch profiles popup. Callback: `open_all_accounts`.
5. **Context Menu (`QMenu`):**
   - Option: `Rename Profile Name` — Triggers `QInputDialog` for profile name.
   - Option: `Rename Sub Name` — Triggers `QInputDialog` for sub name.
6. **Browser Launch Settings Dialog (`BrowserSettingsDialog`):**
   - Input: `Custom Chrome Path` (`custom_chrome_path_input`) — File selector (`QFileDialog.getOpenFileName`) targeting `chrome.exe`.

---

## 3. Cookie Management Tab (`get_cookies_tab.py` & `get_cookies_handler.py`)
- **Classes:** `GetCookiesTab(QWidget)`, `ImportAccountsDialog(QDialog)`, `_GetCookiesHandlerMixin`
- **Purpose:** Import Facebook credentials or cookie strings, automate session login, and export output cookies.

### Controls Inventory:
1. **Import Accounts Button:** `QPushButton` — Opens `ImportAccountsDialog`. Callback: `import_accounts`.
2. **Clear Accounts Button:** `QPushButton` — Clears imported account list. Callback: `clear_accounts`.
3. **Accounts Count Label:** `QLabel` (`status_label`) — Displays count of imported accounts.
4. **Cookie Output TextEdit:** `QTextEdit` (`cookies_output`) — Read-only display of extracted cookies.
5. **Copy Actions:**
   - Button: `Copy Cookies Only` — Copies cookie strings without credentials. Callback: `copy_cookies_only`.
   - Button: `Copy Cookies + Credentials` — Copies combined auth output. Callback: `copy_cookies_with_auths`.
6. **Import Dialog Controls (`ImportAccountsDialog`):**
   - Radio: `Credentials Mode` (`username|password`)
   - Radio: `Cookie String Mode` (`c_user=...`)
   - TextEdit: `Input Accounts Data` — Multiline text entry.

---

## 4. Base Automation Tab (`automation_tab.py` — `AutomationTab`)
- **Class:** `AutomationTab(QWidget)`
- **Purpose:** Abstract base class layout for all operational automation tabs (`Item Sale`, `VehicleSaleTab`, `PropertySaleTab`, `LikeCommentTab`).

### Controls Inventory:
1. **Authentication Method Section:**
   - Radio Button: `Login via Cookies` (`cookies_radio`)
   - Radio Button: `Login via Username/Password` (`credentials_radio`)
   - Combobox: `Auth Group` (`auth_group_combo`) — Dropdown selecting saved account group.
   - Button: `New Group` — Creates account group.
   - Button: `Delete Group` — Deletes selected group.
2. **Batch & Execution Settings Section:**
   - Combobox: `Parallel Browsers` (`browsers_count_combo`) — Options: `1`, `2`, `3`, `4`, `5`. Default: `1`.
   - Combobox: `Login Delay` (`delay_combo`) — Delay between batch launches in seconds.
3. **Batch Accounts Table:** `QTableWidget` — Displays account list, checkbox enable/disable, and execution status (`Pending`, `Running`, `Completed`, `Failed`).

---

## 5. Marketplace Listing Data Dialog (`data_dialog.pyc` — `DataDialog`)
- **Class:** `DataDialog(QDialog)`
- **Purpose:** Configuration dialog for item/general Marketplace listing data parameters.

### Detailed Field Level Inventory:
1. **Mode Selector:** Combobox `mode_selector` — Options: `Standard Mode (Bulk)`, `Product Folders (Multi-Image)`. Callback: `on_mode_changed`.
2. **Group Selector:** Combobox `group_selector` — Selects stored data configuration group.
3. **Tabs Count Input:** `QLineEdit` `tabs_input` — Number of tabs/listings to create in browser session.
4. **Price Range Inputs:**
   - Min Price: `QLineEdit` `min_price_input` (Numeric validator)
   - Max Price: `QLineEdit` `max_price_input` (Numeric validator)
5. **Category Selector:** Combobox `category_combo` — Facebook Marketplace category key mapping.
6. **Condition Selector:** Combobox `condition_combo` — Options: `New`, `Used - Like New`, `Used - Good`, `Used - Fair`.
7. **Listing Titles Input:** `PlainTextEdit` `titles_input` — Multiline list of titles (one per line). Includes live title count label.
8. **Listing Description:** `PlainTextEdit` `desc_input` — Text template for listing description.
9. **Tags Input:** `QLineEdit` / Checkboxes `tags_input` — Comma-separated listing tags.
10. **Target Locations:** `PlainTextEdit` `locations_input` — Target city/location strings. Includes YouTube guide link (`https://youtu.be/4oMOFNe4yys`).
11. **Images Container:**
    - Button: `Upload Images` — Opens `QFileDialog` for multi-image selection (`.png`, `.jpg`, `.jpeg`).
    - Button: `Remove Selected` — Removes selected image path.
    - Image List / Grid: Displays preview thumbnails and path lists.
