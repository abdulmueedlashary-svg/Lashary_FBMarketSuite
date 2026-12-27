//! Windows startup (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run\MarketDesk`) manager.
//! Enables silent System Tray boot (`--autostart`) so Aria can greet the user and run
//! Auto-Inbox / Daily Autopilot without needing admin privileges.

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AutostartStatus {
    pub enabled: bool,
    pub command: String,
    pub supported: bool,
}

#[cfg(windows)]
mod imp {
    use super::AutostartStatus;
    use winreg::enums::*;
    use winreg::RegKey;

    const RUN_SUBKEY: &str = r"Software\Microsoft\Windows\CurrentVersion\Run";
    const VALUE_NAME: &str = "MarketDesk";

    fn desired_command() -> Result<String, String> {
        let exe = std::env::current_exe().map_err(|e| format!("Failed resolving exe path: {e}"))?;
        let exe_str = exe.to_string_lossy().to_string();
        Ok(format!("\"{exe_str}\" --autostart"))
    }

    pub fn get_status() -> AutostartStatus {
        let hkcu = RegKey::predef(HKEY_CURRENT_USER);
        if let Ok(key) = hkcu.open_subkey_with_flags(RUN_SUBKEY, KEY_READ) {
            if let Ok(val) = key.get_value::<String, _>(VALUE_NAME) {
                let trimmed = val.trim().to_string();
                if !trimmed.is_empty() {
                    return AutostartStatus {
                        enabled: true,
                        command: trimmed,
                        supported: true,
                    };
                }
            }
        }
        AutostartStatus {
            enabled: false,
            command: desired_command().unwrap_or_default(),
            supported: true,
        }
    }

    pub fn set_enabled(enable: bool) -> Result<AutostartStatus, String> {
        let hkcu = RegKey::predef(HKEY_CURRENT_USER);
        let (key, _) = hkcu
            .create_subkey(RUN_SUBKEY)
            .map_err(|e| format!("Could not open Windows startup registry key: {e}"))?;
        if enable {
            let cmd = desired_command()?;
            key.set_value(VALUE_NAME, &cmd)
                .map_err(|e| format!("Could not register MarketDesk startup entry: {e}"))?;
            Ok(AutostartStatus {
                enabled: true,
                command: cmd,
                supported: true,
            })
        } else {
            let _ = key.delete_value(VALUE_NAME);
            Ok(AutostartStatus {
                enabled: false,
                command: desired_command().unwrap_or_default(),
                supported: true,
            })
        }
    }
}

#[cfg(not(windows))]
mod imp {
    use super::AutostartStatus;

    pub fn get_status() -> AutostartStatus {
        AutostartStatus {
            enabled: false,
            command: String::new(),
            supported: false,
        }
    }

    pub fn set_enabled(_enable: bool) -> Result<AutostartStatus, String> {
        Ok(get_status())
    }
}

pub fn get_autostart_status() -> AutostartStatus {
    imp::get_status()
}

pub fn set_autostart_enabled(enable: bool) -> Result<AutostartStatus, String> {
    imp::set_enabled(enable)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn autostart_status_is_well_formed() {
        let st = get_autostart_status();
        #[cfg(windows)]
        assert!(st.supported);
        assert!(st.command.is_empty() || st.command.contains("--autostart") || st.enabled);
    }
}
