use std::fs;
use std::path::{Path, PathBuf};
use std::time::Duration;

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};

use crate::ai_router::load_skills;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct McpClientStatusItem {
    pub id: String,
    pub label: String,
    pub config_path: String,
    pub installed: bool,
    pub skills_installed: bool,
    pub snippet: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct McpStatusReport {
    pub binary_path: String,
    pub binary_exists: bool,
    pub skills_bundle_path: String,
    pub clients: Vec<McpClientStatusItem>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct McpInstallResult {
    pub ok: bool,
    pub target: String,
    pub config_path: String,
    pub skills_path: String,
    pub binary_path: String,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct McpSelfTestResult {
    pub ok: bool,
    pub binary_path: String,
    pub protocol_version: String,
    pub server_name: String,
    pub tool_count: usize,
    pub tools: Vec<String>,
    pub message: String,
}

fn user_home_dir() -> PathBuf {
    std::env::var_os("USERPROFILE")
        .or_else(|| std::env::var_os("HOME"))
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("."))
}

pub fn resolve_mcp_binary_path() -> PathBuf {
    let exe_name = if cfg!(target_os = "windows") {
        "marketdesk-mcp.exe"
    } else {
        "marketdesk-mcp"
    };

    if let Ok(cur_exe) = std::env::current_exe() {
        if let Some(dir) = cur_exe.parent() {
            let sibling = dir.join(exe_name);
            if sibling.exists() {
                return sibling;
            }
            // In `cargo test` / dev runs (`target/debug/deps/...`), walk up to `target/debug` or `target/release`
            for ancestor in dir.ancestors().take(4) {
                let direct = ancestor.join(exe_name);
                if direct.exists() {
                    return direct;
                }
                let rel = ancestor.join("release").join(exe_name);
                if rel.exists() {
                    return rel;
                }
                let dbg = ancestor.join("debug").join(exe_name);
                if dbg.exists() {
                    return dbg;
                }
            }
        }
    }

    if let Ok(cur_exe) = std::env::current_exe() {
        if let Some(dir) = cur_exe.parent() {
            return dir.join(exe_name);
        }
    }
    PathBuf::from(exe_name)
}

fn skills_bundle_dir() -> PathBuf {
    user_home_dir()
        .join(".agents")
        .join("skills")
        .join("marketdesk-suite")
}

/// Writes MarketDesk's unified `SKILL.md` + active workspace skills into `~/.agents/skills/marketdesk-suite/`
/// so Antigravity, Gemini CLI, OpenCode CLI, and Codex CLI auto-discover MarketDesk capabilities.
pub fn export_agent_skills_bundle() -> Result<PathBuf, String> {
    export_agent_skills_bundle_to(&skills_bundle_dir())
}

pub fn export_agent_skills_bundle_to(target_dir: &Path) -> Result<PathBuf, String> {
    fs::create_dir_all(target_dir).map_err(|e| format!("Failed creating skills dir: {e}"))?;
    let skills = load_skills();
    let mut doc = String::from(
        "---\nname: marketdesk-suite\ndescription: Control MarketDesk (Facebook Marketplace, Vehicles, Rentals, Groups, Pay-Per-Call, VIN Decoder, URL Importer, Analytics, and Multi-AI Waterfall) via the local marketdesk MCP server.\n---\n\n# MarketDesk Operator Skill Suite\n\nUse the connected `marketdesk` MCP server tools to inspect accounts, decode VINs, import product URLs, create/update listing groups, run MarketDesk's Free-First AI Waterfall, and check 30-day analytics.\n\n## Available MCP Tools\n- `marketdesk_status`: Live CPU/RAM telemetry and workspace counts.\n- `list_accounts`: List Facebook accounts and status (credentials redacted).\n- `list_listing_groups` / `save_listing_group`: Read and manage Marketplace listing groups.\n- `decode_vin`: Decode any 17-character vehicle VIN using NHTSA vPIC.\n- `import_product_url`: Extract title, price, brand, and description from any public store URL.\n- `generate_ai_copy`: Generate listing copy using MarketDesk's configured Free-First AI Waterfall and active Environment.\n- `get_30_day_analytics`: Read 30-day postings, leads, and automation health.\n- `list_drafts`: View saved Marketplace drafts.\n- `search_us_locations`: Search verified US Census cities for Marketplace targeting.\n- `list_skills` / `get_skill`: Inspect specialized MarketDesk operator skill packs.\n\n## Loaded Workspace Skill Packs\n",
    );

    for s in &skills {
        doc.push_str(&format!("\n### {} (`{}`)\n{}\n\n{}\n", s.name, s.id, s.description, s.content.trim()));
        let sub_path = target_dir.join(format!("{}.md", s.id));
        let _ = fs::write(sub_path, &s.content);
    }

    let skill_md = target_dir.join("SKILL.md");
    fs::write(&skill_md, doc).map_err(|e| format!("Failed writing SKILL.md: {e}"))?;
    Ok(skill_md)
}

fn client_config_path(target: &str) -> Result<PathBuf, String> {
    let home = user_home_dir();
    match target {
        "antigravity" => Ok(home.join(".gemini").join("antigravity").join("mcp_config.json")),
        "gemini_cli" => Ok(home.join(".gemini").join("settings.json")),
        "opencode" => Ok(home.join(".config").join("opencode").join("opencode.json")),
        "codex" => Ok(home.join(".codex").join("config.toml")),
        other => Err(format!(
            "Unsupported MCP client '{other}'. Expected antigravity, gemini_cli, opencode, or codex."
        )),
    }
}

pub fn merge_json_mcp_config(
    existing_raw: &str,
    target: &str,
    binary_path: &str,
) -> Result<String, String> {
    let mut root: Value = if existing_raw.trim().is_empty() {
        json!({})
    } else {
        serde_json::from_str(existing_raw)
            .map_err(|e| format!("Existing config JSON is invalid and was not overwritten: {e}"))?
    };

    if !root.is_object() {
        return Err("Existing JSON config root is not an object.".into());
    }

    match target {
        "opencode" => {
            if !root.get("mcp").map(|v| v.is_object()).unwrap_or(false) {
                root["mcp"] = json!({});
            }
            root["mcp"]["marketdesk"] = json!({
                "type": "local",
                "command": [binary_path],
                "enabled": true
            });
        }
        _ => {
            if !root.get("mcpServers").map(|v| v.is_object()).unwrap_or(false) {
                root["mcpServers"] = json!({});
            }
            root["mcpServers"]["marketdesk"] = json!({
                "command": binary_path,
                "args": []
            });
        }
    }

    serde_json::to_string_pretty(&root).map_err(|e| e.to_string())
}

pub fn merge_codex_toml_config(existing_raw: &str, binary_path: &str) -> String {
    let escaped = binary_path.replace('\\', "\\\\");
    let new_block = format!(
        "[mcp_servers.marketdesk]\ncommand = \"{escaped}\"\nargs = []\n"
    );

    if existing_raw.contains("[mcp_servers.marketdesk]") {
        let mut out = String::new();
        let mut skipping = false;
        for line in existing_raw.lines() {
            let trimmed = line.trim();
            if trimmed == "[mcp_servers.marketdesk]" {
                skipping = true;
                out.push_str(&new_block);
                continue;
            }
            if skipping && trimmed.starts_with('[') && trimmed.ends_with(']') {
                skipping = false;
            }
            if !skipping {
                out.push_str(line);
                out.push('\n');
            }
        }
        return out;
    }

    if existing_raw.trim().is_empty() {
        new_block
    } else {
        format!("{}\n\n{}", existing_raw.trim_end(), new_block)
    }
}

fn snippet_for_target(target: &str, binary_path: &str) -> String {
    match target {
        "opencode" => serde_json::to_string_pretty(&json!({
            "mcp": {
                "marketdesk": {
                    "type": "local",
                    "command": [binary_path],
                    "enabled": true
                }
            }
        }))
        .unwrap_or_default(),
        "codex" => merge_codex_toml_config("", binary_path),
        _ => serde_json::to_string_pretty(&json!({
            "mcpServers": {
                "marketdesk": {
                    "command": binary_path,
                    "args": []
                }
            }
        }))
        .unwrap_or_default(),
    }
}

pub fn get_mcp_status() -> McpStatusReport {
    let bin = resolve_mcp_binary_path();
    let bin_str = bin.to_string_lossy().to_string();
    let skills_md = skills_bundle_dir().join("SKILL.md");
    let skills_installed = skills_md.exists();

    let targets = [
        ("antigravity", "Antigravity IDE & App"),
        ("gemini_cli", "Gemini CLI"),
        ("opencode", "OpenCode CLI"),
        ("codex", "OpenAI Codex CLI"),
    ];

    let mut clients = Vec::new();
    for (id, label) in targets {
        let path = client_config_path(id).unwrap_or_default();
        let installed = fs::read_to_string(&path)
            .map(|c| c.contains("marketdesk"))
            .unwrap_or(false);
        clients.push(McpClientStatusItem {
            id: id.into(),
            label: label.into(),
            config_path: path.to_string_lossy().to_string(),
            installed,
            skills_installed,
            snippet: snippet_for_target(id, &bin_str),
        });
    }

    McpStatusReport {
        binary_path: bin_str,
        binary_exists: bin.exists(),
        skills_bundle_path: skills_md.to_string_lossy().to_string(),
        clients,
    }
}

/// Safely installs/merges the `marketdesk` MCP server entry into the chosen AI client
/// AND exports the MarketDesk operator skills bundle (`~/.agents/skills/marketdesk-suite/SKILL.md`).
pub fn install_mcp_client(target: &str) -> Result<McpInstallResult, String> {
    let cfg_path = client_config_path(target)?;
    let bin = resolve_mcp_binary_path();
    let bin_str = bin.to_string_lossy().to_string();

    if let Some(parent) = cfg_path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("Failed creating config dir: {e}"))?;
    }

    let existing = fs::read_to_string(&cfg_path).unwrap_or_default();
    let updated = if target == "codex" {
        merge_codex_toml_config(&existing, &bin_str)
    } else {
        merge_json_mcp_config(&existing, target, &bin_str)?
    };

    let tmp = cfg_path.with_extension("marketdesk.tmp");
    fs::write(&tmp, &updated).map_err(|e| format!("Failed writing temp config: {e}"))?;
    if cfg_path.exists() {
        let _ = fs::remove_file(&cfg_path);
    }
    fs::rename(&tmp, &cfg_path).map_err(|e| format!("Failed updating config file: {e}"))?;

    let skills_md = export_agent_skills_bundle()?;

    Ok(McpInstallResult {
        ok: true,
        target: target.to_string(),
        config_path: cfg_path.to_string_lossy().to_string(),
        skills_path: skills_md.to_string_lossy().to_string(),
        binary_path: bin_str,
        message: format!(
            "Registered MarketDesk MCP server and exported operator skills for {target}. Restart the client if it is already open."
        ),
    })
}

/// Spawns `marketdesk-mcp.exe` and performs a real JSON-RPC 2.0 `initialize` + `tools/list` handshake.
pub async fn test_mcp_handshake() -> Result<McpSelfTestResult, String> {
    let bin = resolve_mcp_binary_path();
    let bin_str = bin.to_string_lossy().to_string();
    if !bin.exists() {
        return Err(format!(
            "MCP server binary not found at {bin_str}. Build `marketdesk-mcp` or install via the MarketDesk setup package."
        ));
    }

    let mut cmd = tokio::process::Command::new(&bin);
    cmd.stdin(std::process::Stdio::piped())
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::null());

    #[cfg(target_os = "windows")]
    {
        cmd.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
    }

    let mut child = cmd
        .spawn()
        .map_err(|e| format!("Failed launching {bin_str}: {e}"))?;

    let mut stdin = child
        .stdin
        .take()
        .ok_or_else(|| "Could not open MCP stdin pipe.".to_string())?;
    let stdout = child
        .stdout
        .take()
        .ok_or_else(|| "Could not open MCP stdout pipe.".to_string())?;
    let mut reader = BufReader::new(stdout).lines();

    let init_req = json!({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": { "name": "marketdesk-selftest", "version": "2.1.0" }
        }
    });
    let list_req = json!({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list",
        "params": {}
    });

    stdin
        .write_all(format!("{init_req}\n{list_req}\n").as_bytes())
        .await
        .map_err(|e| format!("Failed writing MCP requests: {e}"))?;
    stdin.flush().await.ok();
    drop(stdin);

    let handshake = tokio::time::timeout(Duration::from_secs(6), async {
        let first = reader
            .next_line()
            .await
            .map_err(|e| format!("Read init failed: {e}"))?
            .ok_or_else(|| "MCP server closed before initialize response.".to_string())?;
        let second = reader
            .next_line()
            .await
            .map_err(|e| format!("Read tools/list failed: {e}"))?
            .ok_or_else(|| "MCP server closed before tools/list response.".to_string())?;
        Ok::<(String, String), String>((first, second))
    })
    .await
    .map_err(|_| "MCP server handshake timed out after 6s.".to_string())??;

    let _ = child.kill().await;

    let init_val: Value =
        serde_json::from_str(&handshake.0).map_err(|e| format!("Bad init JSON: {e}"))?;
    let list_val: Value =
        serde_json::from_str(&handshake.1).map_err(|e| format!("Bad tools/list JSON: {e}"))?;

    let protocol_version = init_val
        .pointer("/result/protocolVersion")
        .and_then(|v| v.as_str())
        .unwrap_or("unknown")
        .to_string();
    let server_name = init_val
        .pointer("/result/serverInfo/name")
        .and_then(|v| v.as_str())
        .unwrap_or("marketdesk-mcp")
        .to_string();
    let tools: Vec<String> = list_val
        .pointer("/result/tools")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|t| t["name"].as_str().map(str::to_string))
                .collect()
        })
        .unwrap_or_default();

    Ok(McpSelfTestResult {
        ok: !tools.is_empty(),
        binary_path: bin_str,
        protocol_version,
        server_name,
        tool_count: tools.len(),
        tools,
        message: "MCP JSON-RPC 2.0 handshake succeeded cleanly.".into(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn merges_json_and_toml_mcp_configs_without_clobbering_existing_servers() {
        let existing_ag = r#"{"mcpServers":{"firebase":{"command":"npx","args":["firebase"]}}}"#;
        let merged = merge_json_mcp_config(existing_ag, "antigravity", r"C:\MarketDesk\marketdesk-mcp.exe").unwrap();
        let val: Value = serde_json::from_str(&merged).unwrap();
        assert_eq!(val["mcpServers"]["firebase"]["command"], "npx");
        assert_eq!(
            val["mcpServers"]["marketdesk"]["command"],
            r"C:\MarketDesk\marketdesk-mcp.exe"
        );

        let existing_oc = r#"{"theme":"dark","mcp":{"other":{"type":"local","command":["foo"]}}}"#;
        let merged_oc = merge_json_mcp_config(existing_oc, "opencode", r"C:\MarketDesk\marketdesk-mcp.exe").unwrap();
        let oc_val: Value = serde_json::from_str(&merged_oc).unwrap();
        assert_eq!(oc_val["theme"], "dark");
        assert_eq!(oc_val["mcp"]["other"]["type"], "local");
        assert_eq!(oc_val["mcp"]["marketdesk"]["enabled"], true);

        let existing_codex = "model = \"gpt-5\"\n\n[mcp_servers.other]\ncommand = \"other\"\n";
        let merged_toml = merge_codex_toml_config(existing_codex, r"C:\MarketDesk\marketdesk-mcp.exe");
        assert!(merged_toml.contains("[mcp_servers.other]"));
        assert!(merged_toml.contains("[mcp_servers.marketdesk]"));
        let idempotent = merge_codex_toml_config(&merged_toml, r"D:\New\marketdesk-mcp.exe");
        assert_eq!(idempotent.matches("[mcp_servers.marketdesk]").count(), 1);
        assert!(idempotent.contains("D:\\\\New\\\\marketdesk-mcp.exe"));
    }
}
