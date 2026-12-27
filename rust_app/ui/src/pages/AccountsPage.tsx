import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  Check,
  ChevronDown,
  ChevronRight,
  Chrome,
  Cookie,
  Copy,
  Download,
  FolderPlus,
  KeyRound,
  Pencil,
  Plus,
  Power,
  Save,
  Search,
  Trash2,
  Upload,
} from "lucide-react";
import { api, parseCsvLine } from "../ipc";
import type { AccountSummary, ProxyTestResult } from "../types";
import { toast } from "../components/ui/Toaster";
import { ConfirmDialog, Modal } from "../components/ui/Modal";
import { StatusPill } from "../components/ui/StatusAndSkeleton";

export function AccountsPage({
  accounts,
  groups,
  onRefresh,
}: {
  accounts: AccountSummary[];
  groups: string[];
  onRefresh: () => Promise<void>;
}) {
  const [query, setQuery] = useState("");
  const [groupFilter, setGroupFilter] = useState("ALL");
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [showImport, setShowImport] = useState(false);
  const [showGroupModal, setShowGroupModal] = useState(false);
  const [newGroupName, setNewGroupName] = useState("");
  const [deleteTarget, setDeleteTarget] = useState<AccountSummary | null>(null);
  const [deleting, setDeleting] = useState(false);

  const [name, setName] = useState("");
  const [group, setGroup] = useState(groups[0] || "Default Group");
  const [proxy, setProxy] = useState("");
  const [proxyType, setProxyType] = useState("SOCKS5");
  const [cookies, setCookies] = useState("");
  const [twoFactorSecret, setTwoFactorSecret] = useState("");
  const [totpSecretInput, setTotpSecretInput] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [totpRemaining, setTotpRemaining] = useState(0);
  const [csvRaw, setCsvRaw] = useState("");
  const [pingById, setPingById] = useState<Record<string, ProxyTestResult>>({});
  const [pinging, setPinging] = useState(false);
  const [liveBrowserIds, setLiveBrowserIds] = useState<string[]>([]);
  const [launchingId, setLaunchingId] = useState<string | null>(null);
  const [syncingId, setSyncingId] = useState<string | null>(null);
  const [showAdvancedForm, setShowAdvancedForm] = useState(false);
  const [cookieTargetId, setCookieTargetId] = useState<string | null>(null);
  const [cookieText, setCookieText] = useState("");

  useEffect(() => {
    api.activeBrowserIds().then(setLiveBrowserIds).catch(() => {});
  }, [accounts]);

  // Live 1s countdown ring for active 2FA Base32 secret
  useEffect(() => {
    if (!totpSecretInput.trim() || !totpCode) return;
    const timer = setInterval(() => {
      setTotpRemaining((prev) => {
        if (prev <= 1) {
          api
            .generateTotp(totpSecretInput)
            .then((r) => {
              setTotpCode(r.code);
              setTotpRemaining(r.remainingSeconds);
            })
            .catch(() => {});
          return 30;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [totpSecretInput, totpCode]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return accounts.filter((a) => {
      if (groupFilter !== "ALL" && a.group !== groupFilter) return false;
      if (!q) return true;
      return (
        a.name.toLowerCase().includes(q) ||
        a.group.toLowerCase().includes(q) ||
        a.proxy.toLowerCase().includes(q)
      );
    });
  }, [accounts, query, groupFilter]);

  const openAddModal = () => {
    setEditingId(null);
    setName("");
    setGroup(groups[0] || "Default Group");
    setProxy("");
    setProxyType("SOCKS5");
    setCookies("");
    setTwoFactorSecret("");
    setShowAdvancedForm(false);
    setShowForm(true);
  };

  const openEditModal = (acc: AccountSummary) => {
    setEditingId(acc.id);
    setName(acc.name);
    setGroup(acc.group);
    setProxy(acc.proxy);
    setProxyType(acc.proxyType || "SOCKS5");
    setCookies("");
    setTwoFactorSecret("");
    setShowAdvancedForm(Boolean(acc.proxy));
    setShowForm(true);
  };

  const handleSaveForm = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.saveAccount({
        id: editingId || undefined,
        name,
        group,
        proxy: proxy.trim(),
        proxyType,
        cookies: cookies.trim() ? cookies : undefined,
        twoFactorSecret: twoFactorSecret.trim() ? twoFactorSecret.trim() : undefined,
        proxyEnabled: Boolean(proxy.trim()),
      });
      setShowForm(false);
      setEditingId(null);
      await onRefresh();
      toast.success(`Saved account "${name}".`);
    } catch (err) {
      toast.error(String(err));
    }
  };

  const handleCreateGroup = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = newGroupName.trim();
    if (!trimmed) return;
    try {
      await api.createAccountGroup(trimmed);
      setShowGroupModal(false);
      setNewGroupName("");
      await onRefresh();
      setGroupFilter(trimmed);
      toast.success(`Created account group "${trimmed}".`);
    } catch (err) {
      toast.error(String(err));
    }
  };

  const handleBulkImport = async () => {
    try {
      const lines = csvRaw.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
      let count = 0;
      for (const line of lines) {
        if (line.toLowerCase().startsWith("name,")) continue;
        const parts = parseCsvLine(line);
        const accName = parts[0];
        if (!accName) continue;
        await api.saveAccount({
          name: accName,
          group: parts[1] || "Default Group",
          proxy: parts[2] || "",
          cookies: parts.slice(3).join(",").trim(),
        });
        count++;
      }
      setShowImport(false);
      setCsvRaw("");
      await onRefresh();
      toast.success(`Imported ${count} account(s).`);
    } catch (err) {
      toast.error(String(err));
    }
  };

  const handleBatchPing = async () => {
    const withProxies = filtered.filter((a) => Boolean(a.proxy.trim()));
    if (withProxies.length === 0) {
      toast.warning("No filtered accounts have a configured proxy.");
      return;
    }
    setPinging(true);
    try {
      const checks = await api.testAccountsProxies(withProxies.map((a) => a.id));
      const map: Record<string, ProxyTestResult> = {};
      checks.forEach((c) => {
        map[c.accountId] = c.result;
      });
      setPingById((prev) => ({ ...prev, ...map }));
      const passed = checks.filter((c) => c.result.ok).length;
      if (passed === checks.length) {
        toast.success(`Proxy check complete: ${passed}/${checks.length} reachable.`);
      } else {
        toast.warning(`Proxy check complete: ${passed}/${checks.length} reachable.`);
      }
    } catch (err) {
      toast.error(String(err));
    } finally {
      setPinging(false);
    }
  };

  const handleLaunchCdp = async (acc: AccountSummary) => {
    if (launchingId === acc.id) return;
    setLaunchingId(acc.id);
    const t = toast.loading(`Opening Facebook for ${acc.name}...`);
    try {
      const outcome = await api.openAccountCdp(acc.id, acc.hasSavedCookies);
      toast.dismiss(t);
      if (outcome.ok) toast.success(outcome.message);
      else toast.info(outcome.message || "Log into Facebook in the window, then click Save Login.");
      setLiveBrowserIds(await api.activeBrowserIds());
      await onRefresh();
    } catch (err) {
      toast.dismiss(t);
      toast.error(String(err));
    } finally {
      setLaunchingId((prev) => (prev === acc.id ? null : prev));
    }
  };

  const handleSyncLogin = async (acc: AccountSummary) => {
    setSyncingId(acc.id);
    try {
      const outcome = await api.syncAccountSession(acc.id);
      if (outcome.ok) {
        toast.success(outcome.message || `Saved login for ${acc.name}.`);
      } else {
        toast.info(outcome.message || "Finish signing into Facebook first, then click Save Login again.");
      }
      setLiveBrowserIds(await api.activeBrowserIds());
      await onRefresh();
    } catch (err) {
      toast.error(String(err));
    } finally {
      setSyncingId(null);
    }
  };

  const handleCloseBrowser = async (acc: AccountSummary) => {
    await api.closeAccountCdp(acc.id);
    setLiveBrowserIds(await api.activeBrowserIds());
    toast.info(`Closed Facebook window for ${acc.name}.`);
  };

  const handleExportCsv = async () => {
    const rows = [
      "name,group,proxy,status",
      ...filtered.map(
        (a) =>
          `"${a.name.replace(/"/g, '""')}","${a.group.replace(/"/g, '""')}","${a.proxy.replace(/"/g, '""')}","${a.status}"`,
      ),
    ].join("\n");
    const blob = new Blob([rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `marketdesk_accounts_${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    await navigator.clipboard.writeText(rows).catch(() => {});
    toast.success(`Exported ${filtered.length} masked account rows to CSV file & clipboard.`);
  };

  return (
    <div className="space-y-4 max-w-[1440px]">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 flex-1 min-w-[260px]">
          <div className="relative flex-1 max-w-[340px]">
            <Search className="h-4 w-4 absolute left-3 top-2.5" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search accounts, group, proxy"
              className="w-full rounded-lg pl-9 pr-3 py-2 text-[12.5px] card-surface outline-none"
            />
          </div>
          <select
            value={groupFilter}
            onChange={(e) => setGroupFilter(e.target.value)}
            className="rounded-lg px-3 py-2 text-[12.5px] card-surface outline-none"
          >
            <option value="ALL">All groups ({accounts.length})</option>
            {groups.map((g) => (
              <option key={g} value={g}>
                {g}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => setShowGroupModal(true)}
            className="inline-flex items-center gap-1 rounded-lg px-2.5 py-2 text-[12px] btn-secondary"
            title="Create new account group"
          >
            <FolderPlus className="h-3.5 w-3.5" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
            New group
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={handleBatchPing}
            disabled={pinging}
            className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-[12px] btn-secondary"
          >
            <Activity className="h-3.5 w-3.5" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
            {pinging ? "Checking..." : "Test proxies"}
          </button>
          <button
            onClick={() => setShowImport(true)}
            className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-[12px] btn-secondary"
          >
            <Upload className="h-3.5 w-3.5" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
            Import CSV
          </button>
          <button
            onClick={handleExportCsv}
            className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-[12px] btn-secondary"
          >
            <Download className="h-3.5 w-3.5" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
            Export
          </button>
          <button
            onClick={openAddModal}
            className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12.5px] btn-primary"
          >
            <Plus className="h-4 w-4" strokeWidth={1.65} /> Add account
          </button>
        </div>
      </div>

      <div className="rounded-xl p-3.5 card-surface flex flex-wrap items-center gap-2.5">
        <KeyRound className="h-4 w-4 shrink-0" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
        <input
          value={totpSecretInput}
          onChange={(e) => setTotpSecretInput(e.target.value)}
          placeholder="2FA Authenticator Code — paste your 2FA key for a live 6-digit login code"
          className="flex-1 min-w-[240px] rounded-lg px-3 py-1.5 text-[12px] font-mono inset-surface"
        />
        <button
          onClick={async () => {
            try {
              const r = await api.generateTotp(totpSecretInput);
              setTotpCode(r.code);
              setTotpRemaining(r.remainingSeconds);
              await navigator.clipboard.writeText(r.code);
              toast.success(`Copied 2FA code ${r.code}.`);
            } catch (e) {
              toast.error(String(e));
            }
          }}
          className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] btn-secondary"
        >
          <Copy className="h-3.5 w-3.5" strokeWidth={1.65} />
          Get & copy code
        </button>
        {totpCode && (
          <button
            type="button"
            onClick={async () => {
              await navigator.clipboard.writeText(totpCode);
              toast.success(`Copied ${totpCode}.`);
            }}
            title="Click to copy code"
          >
            <StatusPill tone={totpRemaining <= 5 ? "warning" : "accent"}>
              <span className="font-mono font-semibold tabular-nums text-[12.5px]">{totpCode}</span>
              <span className="font-mono tabular-nums opacity-80">({totpRemaining}s)</span>
            </StatusPill>
          </button>
        )}
      </div>

      <div className="rounded-xl card-surface overflow-hidden">
        {filtered.length === 0 ? (
          <div className="p-10 text-center space-y-2">
            <div className="text-[14px] font-medium">No Facebook accounts yet</div>
            <p className="text-[12.5px] max-w-[420px] mx-auto" style={{ color: "var(--text-muted)" }}>
              Click <span className="md-highlight">Add account</span>, then click Open Facebook to sign in normally. Once signed in, click Save Login.
            </p>
          </div>
        ) : (
          <div className="divide-y" style={{ borderColor: "var(--border)" }}>
            {filtered.map((acc) => {
              const ping = pingById[acc.id];
              const isOpen = liveBrowserIds.includes(acc.id);
              const tone = acc.blocked ? "danger" : acc.ready ? "success" : "warning";
              return (
                <div
                  key={acc.id}
                  style={{ borderColor: "var(--border)" }}
                  className="p-4 flex flex-wrap items-center justify-between gap-4"
                >
                  <div className="min-w-0 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[13.5px] font-semibold">{acc.name}</span>
                      <StatusPill tone={tone}>{acc.ready ? "Ready" : acc.status}</StatusPill>
                      <span className="rounded px-2 py-0.5 text-[11px] inset-surface" style={{ color: "var(--text-muted)" }}>
                        {acc.group}
                      </span>
                      {acc.hasSavedCookies && <StatusPill tone="neutral">Login saved</StatusPill>}
                      {isOpen && <StatusPill tone="accent" pulse>Window open</StatusPill>}
                      {acc.blocked && acc.restriction && (
                        <span className="text-[11px] text-red-500 font-medium truncate max-w-[260px]">
                          {acc.restriction}
                        </span>
                      )}
                    </div>
                    <div className="flex flex-wrap items-center gap-3 text-[12px]" style={{ color: "var(--text-secondary)" }}>
                      <span className="font-mono">
                        {acc.proxy ? `${acc.proxy} (${acc.proxyType})` : "Direct internet"}
                      </span>
                      {acc.cUser && <span className="font-mono tabular-nums">Profile #{acc.cUser}</span>}
                      {ping && (
                        <span
                          className={`font-mono tabular-nums ${
                            ping.ok ? "text-emerald-600 dark:text-emerald-400" : "text-red-500"
                          }`}
                        >
                          {ping.ok ? `${ping.latencyMs}ms • ${ping.externalIp}` : ping.error}
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5">
                    {isOpen && (
                      <>
                        <button
                          onClick={() => handleSyncLogin(acc)}
                          disabled={syncingId === acc.id}
                          className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] btn-primary"
                          title="Save your active Facebook login without closing the window"
                        >
                          {syncingId === acc.id ? (
                            <Check className="h-3.5 w-3.5" strokeWidth={1.65} />
                          ) : (
                            <Save className="h-3.5 w-3.5" strokeWidth={1.65} />
                          )}
                          {syncingId === acc.id ? "Saving..." : "Save Login"}
                        </button>
                        <button
                          onClick={() => handleCloseBrowser(acc)}
                          className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-[12px] font-medium bg-red-500/10 text-red-500 border border-red-500/25"
                        >
                          <Power className="h-3.5 w-3.5" strokeWidth={1.65} /> Close
                        </button>
                      </>
                    )}
                    {!isOpen && (
                      <button
                        onClick={() => handleLaunchCdp(acc)}
                        className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] btn-primary"
                      >
                        <Chrome className="h-3.5 w-3.5" strokeWidth={1.65} />
                        Open Facebook
                      </button>
                    )}
                    <button
                      onClick={() => openEditModal(acc)}
                      className="rounded-lg p-2 btn-secondary"
                      title="Edit account"
                    >
                      <Pencil className="h-3.5 w-3.5" style={{ color: "var(--text-secondary)" }} strokeWidth={1.65} />
                    </button>
                    <button
                      onClick={() => {
                        setCookieTargetId(acc.id);
                        setCookieText("");
                      }}
                      className="rounded-lg p-2 btn-secondary"
                      title="Paste manual login cookies"
                    >
                      <Cookie className="h-3.5 w-3.5" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
                    </button>
                    <button
                      onClick={() => setDeleteTarget(acc)}
                      className="rounded-lg p-2 btn-secondary hover:border-red-500/40 hover:text-red-500"
                      title="Delete account"
                    >
                      <Trash2 className="h-3.5 w-3.5" strokeWidth={1.65} />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <Modal
        open={showForm}
        title={editingId ? "Edit Facebook Account" : "Add Facebook Account"}
        onClose={() => setShowForm(false)}
      >
        <form onSubmit={handleSaveForm} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[12px] font-medium mb-1">Account name</label>
              <input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Dallas Store 01"
                className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
              />
            </div>
            <div>
              <label className="block text-[12px] font-medium mb-1">Group</label>
              <input
                list="account-groups-list"
                value={group}
                onChange={(e) => setGroup(e.target.value)}
                className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
              />
              <datalist id="account-groups-list">
                {groups.map((g) => (
                  <option key={g} value={g} />
                ))}
              </datalist>
            </div>
          </div>

          <p className="text-[12px]" style={{ color: "var(--text-muted)" }}>
            After saving, click <strong style={{ color: "var(--text-primary)" }}>Open Facebook</strong> to sign in normally — you do not need to paste cookies unless you want to.
          </p>

          <button
            type="button"
            onClick={() => setShowAdvancedForm((v) => !v)}
            className="inline-flex items-center gap-1.5 text-[12px] font-medium"
            style={{ color: "var(--text-secondary)" }}
          >
            {showAdvancedForm ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
            More options (proxy, 2FA key & manual cookies)
          </button>

          {showAdvancedForm && (
            <div className="space-y-3 rounded-lg p-3.5 inset-surface">
              <div className="grid grid-cols-[120px_1fr] gap-2.5">
                <div>
                  <label className="block text-[11.5px] font-medium mb-1">Proxy type</label>
                  <select
                    value={proxyType}
                    onChange={(e) => setProxyType(e.target.value)}
                    className="w-full rounded-lg px-2.5 py-2 text-[12.5px] card-surface outline-none"
                  >
                    <option value="SOCKS5">SOCKS5</option>
                    <option value="HTTP">HTTP</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11.5px] font-medium mb-1">Proxy address (optional)</label>
                  <input
                    value={proxy}
                    onChange={(e) => setProxy(e.target.value)}
                    placeholder="host:port:user:pass"
                    className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface outline-none"
                  />
                </div>
              </div>
              <div>
                <label className="block text-[11.5px] font-medium mb-1">
                  {editingId ? "Replace 2FA Authenticator Key (optional)" : "2FA Authenticator Key (optional)"}
                </label>
                <input
                  value={twoFactorSecret}
                  onChange={(e) => setTwoFactorSecret(e.target.value)}
                  placeholder="Optional key for auto-filling 2FA login codes"
                  className="w-full rounded-lg px-3 py-2 text-[12px] font-mono card-surface outline-none"
                />
              </div>
              <div>
                <label className="block text-[11.5px] font-medium mb-1">
                  {editingId ? "Replace manual login cookies (leave blank to keep)" : "Manual login cookies (optional)"}
                </label>
                <textarea
                  rows={2}
                  value={cookies}
                  onChange={(e) => setCookies(e.target.value)}
                  placeholder="Optional cookie string or JSON"
                  className="w-full rounded-lg px-3 py-2 text-[11.5px] font-mono card-surface outline-none"
                />
              </div>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-1">
            <button type="button" onClick={() => setShowForm(false)} className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary">
              Cancel
            </button>
            <button type="submit" className="rounded-lg px-4 py-2 text-[12.5px] btn-primary">
              Save account
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(cookieTargetId)} title="Import Session Cookies" onClose={() => setCookieTargetId(null)}>
        <div className="space-y-4">
          <textarea
            rows={5}
            value={cookieText}
            onChange={(e) => setCookieText(e.target.value)}
            placeholder='Paste JSON cookies array or "c_user=...; xs=..." header'
            className="w-full rounded-lg px-3 py-2 text-[12px] font-mono inset-surface outline-none"
          />
          <div className="flex justify-end gap-2">
            <button onClick={() => setCookieTargetId(null)} className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary">
              Cancel
            </button>
            <button
              onClick={async () => {
                try {
                  if (cookieTargetId && cookieText.trim()) {
                    await api.importCookieSession(cookieTargetId, cookieText.trim());
                    setCookieTargetId(null);
                    toast.success("Saved session cookies.");
                    await onRefresh();
                  }
                } catch (err) {
                  toast.error(String(err));
                }
              }}
              className="rounded-lg px-4 py-2 text-[12.5px] btn-primary"
            >
              Import cookies
            </button>
          </div>
        </div>
      </Modal>

      <Modal open={showImport} title="Import Accounts (CSV)" maxWidth="max-w-[520px]" onClose={() => setShowImport(false)}>
        <div className="space-y-4">
          <p className="text-[12px] font-mono inset-surface rounded-lg p-2.5">
            Format: name,group,proxy,cookies
          </p>
          <textarea
            rows={6}
            value={csvRaw}
            onChange={(e) => setCsvRaw(e.target.value)}
            placeholder='Store 01,Retail,"socks5://u:p@1.2.3.4:1080","c_user=10001; xs=abc"'
            className="w-full rounded-lg px-3 py-2 text-[12px] font-mono inset-surface outline-none"
          />
          <div className="flex justify-end gap-2">
            <button onClick={() => setShowImport(false)} className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary">
              Cancel
            </button>
            <button onClick={handleBulkImport} className="rounded-lg px-4 py-2 text-[12.5px] btn-primary">
              Import rows
            </button>
          </div>
        </div>
      </Modal>

      <Modal open={showGroupModal} title="New Account Group" maxWidth="max-w-[380px]" onClose={() => setShowGroupModal(false)}>
        <form onSubmit={handleCreateGroup} className="space-y-4">
          <input
            autoFocus
            required
            value={newGroupName}
            onChange={(e) => setNewGroupName(e.target.value)}
            placeholder="e.g. Dallas Vehicles Fleet"
            className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
          />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setShowGroupModal(false)} className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary">
              Cancel
            </button>
            <button type="submit" className="rounded-lg px-4 py-2 text-[12.5px] btn-primary">
              Create group
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Account?"
        message={`Remove "${deleteTarget?.name || ""}" and its saved Facebook login from this PC?`}
        confirmLabel="Delete Account"
        busy={deleting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={async () => {
          if (!deleteTarget) return;
          setDeleting(true);
          try {
            await api.deleteAccount(deleteTarget.id);
            setDeleteTarget(null);
            await onRefresh();
            toast.success("Account deleted.");
          } catch (err) {
            toast.error(String(err));
          } finally {
            setDeleting(false);
          }
        }}
      />
    </div>
  );
}
