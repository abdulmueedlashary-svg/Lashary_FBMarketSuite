# Legacy FBVerse Feature Mapping Matrix

This matrix maps every single control, input, dialog, and capability discovered during the forensic inventory to its target location in **Lashary FBMarketSuite (v1.0)**.

---

## Forensic Discrepancy Resolution: Item Sale Workflow
- **Discovery:** Empirical inspection of `main_window.py` line 802 confirms that a general **`Item Sale`** tab existed in the legacy application (`self.tabs.addTab(self.automation_tab, 'Item Sale')`).
- **Implementation Mechanism:** It instantiated `AutomationTab` directly as its UI tab container and popped `DataDialog` to enter item parameters (Titles, Min/Max Price, Category, Condition, Description, Tags, Locations, Images).
- **Subclasses:** `VehicleSaleTab` and `PropertySaleTab` subclassed `AutomationTab` and popped `VehicleDataDialog` and `PropertyDataDialog` respectively.

---

## Detailed Control-by-Control Mapping Matrix

| Legacy Screen | Control / Feature | Display Label | Internal Variable | Callback | Dependency | Data Used | Disposition | New Location | Parity Requirement | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `main.py` | PyArmor Bootstrapper | N/A | `__pyarmor__` | N/A | `pyarmor_runtime` | Bytes Payload | **REMOVE-UNSAFE** | N/A | Excluded | Obsolete obfuscated wrapper. |
| `api_client.py` | License Server Verification | N/A | `check_key_status` | N/A | Remote API | Key String | **REMOVE-UNSAFE** | `auth/auth_service.py` | Excluded | Replaced by Firebase Auth & Firestore. |
| `registration_dialog.py` | License Key Registration | `Register Key` | `key_input` | `register` | Remote API | Activation Key | **REMOVE-UNSAFE** | `auth/` (Sign In / Sign Up) | Excluded | Replaced with Email/Password + Google Auth. |
| `setup_dialog.py` | Initial License Setup | `Setup License` | `SetupDialog` | `setup_ui` | Remote API | Activation Key | **REMOVE-UNSAFE** | `auth/` (Sign In) | Excluded | Replaced with Firebase Sign In. |
| `main_window.py` | Tab Navigation Bar | Tabs | `QTabWidget` | `on_tab_changed` | `PyQt5` | Tab Index | **REDESIGN** | `ui/shell/` (Navigation Rail) | Full | Left Fluent navigation rail. |
| `main_window.py` | Key Status Label | `Key Status:` | `status_label` | `check_key_status` | Remote API | Status String | **REPLACE** | `Dashboard` | Full | Displays Firestore subscription state. |
| `main_window.py` | Expiration Display | `Expiration:` | `expiration_label` | `check_key_status` | Remote API | Expiry Date | **REPLACE** | `Dashboard` | Full | Displays subscription expiration date. |
| `main_window.py` | Copy Key Action | `Copy Key` | `copy_key_btn` | `copy_key_to_clipboard` | `QClipboard` | Key String | **REMOVE-LEGACY-LICENSING** | N/A | Excluded | Key licensing obsolete. |
| `main_window.py` | Support Link Action | `Support WhatsApp` | `support_btn` | `open_external_url` | `QDesktopServices` | WhatsApp URL | **KEEP** | `Dashboard` & `Settings` | Full | Launches `wa.me/923347881924`. |
| `main_window.py` | Proxy Enable Checkbox | `Enable Proxy` | `proxy_checkbox` | `toggle_proxy_ui` | `QCheckBox` | Boolean | **KEEP** | `Settings -> Proxy` | Full | Toggles network proxy usage. |
| `main_window.py` | Proxy Type Dropdown | `Proxy Type` | `proxy_type_combo` | `currentIndexChanged` | `QComboBox` | Enum (`HTTP`/`SOCKS5`) | **KEEP** | `Settings -> Proxy` | Full | Selects proxy protocol. |
| `main_window.py` | Proxy List Entry | `Proxy List` | `proxy_input` | `textChanged` | `QTextEdit` | Multiline String | **KEEP** | `Settings -> Proxy` | Full | Proxy server list `host:port:user:pass`. |
| `main_window.py` | Proxy Test Action | `Test Proxies` | `test_proxy_btn` | `test_proxies` | `ProxyTestThread` | Network Requests | **KEEP** | `Settings -> Proxy` | Full | Tests proxy latency and connectivity. |
| `acc_manage_tab.py` | Accounts Profile Grid | Profiles Table | `table` | `update_table` | `QTableWidget` | Profiles JSON | **KEEP** | `Accounts -> Marketplace Accounts` | Full | Container list for FB browser profiles. |
| `acc_manage_tab.py` | Search Filter Input | Search | `search_input` | `filter_table` | `QLineEdit` | String | **KEEP** | `Accounts -> Marketplace Accounts` | Full | Real-time profile filter. |
| `acc_manage_tab.py` | Add Profile Action | `Add Profile` | `add_btn` | `add_account` | `QInputDialog` | Profile Name | **KEEP** | `Accounts -> Marketplace Accounts` | Full | Creates new browser profile container. |
| `acc_manage_tab.py` | Open Profile Action | `Open` | `open_btn` | `open_profile` | `subprocess` | Executable Path | **KEEP** | `Accounts -> Marketplace Accounts` | Full | Launches Chrome/Edge `--user-data-dir`. |
| `acc_manage_tab.py` | Open All Batch Action | `Open All` | `open_all_btn` | `open_all_accounts` | `threading` | Batch Config | **KEEP** | `Accounts -> Marketplace Accounts` | Full | Launches profiles in batches (`batch_size`, `delay`). |
| `acc_manage_tab.py` | Browser Executable Path | `Custom Chrome Path` | `custom_chrome_path_input` | `open_settings` | `QFileDialog` | File Path | **KEEP** | `Settings -> Browser` | Full | Custom Chrome/Edge binary path selector. |
| `get_cookies_tab.py` | Import Credentials Action | `Import Accounts` | `import_btn` | `import_accounts` | `ImportAccountsDialog` | Credentials Data | **KEEP** | `Accounts -> Cookies` | Full | Username/password & cookie string parser. |
| `get_cookies_handler.py` | Session Cookie Extractor | N/A | `GetCookiesThread` | `run` | `playwright` | Cookies JSON | **KEEP** | `Accounts -> Cookies` | Full | Automatic cookie session extraction. |
| `automation_tab.py` | Item Sale Tab Container | `Item Sale` | `automation_tab` | `setup_ui` | `QWidget` | Item Parameters | **KEEP** | `Listings -> Item Listings` | Full | General Marketplace item listing page. |
| `data_dialog.py` | Item Listing Mode | `Data Entry Mode:` | `mode_selector` | `on_mode_changed` | `QComboBox` | Enum | **KEEP** | `Listings -> Item Listings -> Config` | Full | Selects Standard vs Product Folders mode. |
| `data_dialog.py` | Tabs Count Field | `Number of Tabs` | `tabs_input` | `textChanged` | `QLineEdit` | Integer | **KEEP** | `Listings -> Item Listings -> Config` | Full | Number of tabs/listings per session. |
| `data_dialog.py` | Min / Max Price Fields | `Min / Max Price` | `min_price_input`, `max_price_input` | `textChanged` | `QLineEdit` | Integers | **KEEP** | `Listings -> Item Listings -> Config` | Full | Listing price min/max constraints. |
| `data_dialog.py` | Category Dropdown | `Category` | `category_combo` | `on_category_changed` | `QComboBox` | Category Key | **KEEP** | `Listings -> Item Listings -> Config` | Full | Marketplace item category. |
| `data_dialog.py` | Condition Dropdown | `Condition` | `condition_combo` | `on_condition_changed` | `QComboBox` | Condition Key | **KEEP** | `Listings -> Item Listings -> Config` | Full | New, Like New, Good, Fair selector. |
| `data_dialog.py` | Listing Titles Input | `Titles List` | `titles_input` | `update_titles_count` | `PlainTextEdit` | Multiline String | **KEEP** | `Listings -> Item Listings -> Config` | Full | Listing titles list with live counter. |
| `data_dialog.py` | Description Text | `Description` | `desc_input` | `textChanged` | `PlainTextEdit` | Text Template | **KEEP** | `Listings -> Item Listings -> Config` | Full | Listing description template text. |
| `data_dialog.py` | Target Locations | `Locations` | `locations_input` | `update_locations_count` | `PlainTextEdit` | Multiline String | **KEEP** | `Listings -> Item Listings -> Config` | Full | Target city/location strings list. |
| `data_dialog.py` | Image Upload Buttons | `Upload Images` | `upload_images_btn` | `upload_images` | `QFileDialog` | File Paths | **KEEP** | `Listings -> Item Listings -> Config` | Full | Image selection & path loader. |
| `vehicle_data_dialog.py` | Vehicle Specification Form | Vehicle Fields | `VehicleDataDialog` | `setup_ui` | `QDialog` | Vehicle Data | **KEEP** | `Listings -> Vehicle Listings` | Full | Complete vehicle parameters form. |
| `property_data_dialog.py` | Property Specification Form | Property Fields | `PropertyDataDialog` | `setup_ui` | `QDialog` | Property Data | **KEEP** | `Listings -> Property Listings` | Full | Complete real estate parameters form. |
| `like_comment_tab.py` | Post Engagement Controls | Engagement | `LikeCommentTab` | `add_custom_ui` | `QWidget` | Engagement Data | **KEEP** | `Automation -> Like & Comment` | Full | Post URL, like toggle, comment options. |
| `scrap_data_tab.py` | Data Scraper Utility | Data Scraper | `ScrapDataTab` | `get_data` | `QWidget` | Scraped Data | **KEEP** | `Data -> Scraping` | Full | Data collection and CSV exporter. |
