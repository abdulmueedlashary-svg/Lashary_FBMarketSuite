import { useState } from "react";
import { Loader2, MapPin, Shuffle, Sparkles } from "lucide-react";
import { api } from "../../ipc";
import { Modal } from "../ui/Modal";
import { toast } from "../ui/Toaster";

const US_STATES = [
  "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA",
  "HI","ID","IL","IN","IA","KS","KY","LA","ME","MD",
  "MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ",
  "NM","NY","NC","ND","OH","OK","OR","PA","RI","SC",
  "SD","TN","TX","UT","VT","VA","WA","WV","WI","WY",
];

const POPULAR_STATES = ["TX", "FL", "CA", "NY", "GA", "IL", "OH", "NC", "PA", "AZ"];

export function StateCityPickerModal({
  open,
  existingLocations,
  topicHint,
  onClose,
  onApplyLocations,
}: {
  open: boolean;
  existingLocations: string[];
  topicHint: string;
  onClose: () => void;
  onApplyLocations: (nextLocations: string[]) => void;
}) {
  const [selectedStates, setSelectedStates] = useState<string[]>(["TX"]);
  const [citiesPerState, setCitiesPerState] = useState(5);
  const [busy, setBusy] = useState(false);

  const toggle = (st: string) => {
    setSelectedStates((prev) =>
      prev.includes(st) ? prev.filter((x) => x !== st) : [...prev, st],
    );
  };

  const handleLoadCensusCities = async () => {
    if (selectedStates.length === 0) {
      toast.warning("Pick at least one US state.");
      return;
    }
    setBusy(true);
    try {
      const gathered: string[] = [];
      for (const st of selectedStates) {
        const rows = await api.searchLocations(st, "").catch(() => []);
        for (const r of rows.slice(0, citiesPerState)) {
          gathered.push(`${r.cityName}, ${r.stateCode}`);
        }
      }
      const merged = Array.from(new Set([...existingLocations, ...gathered]));
      onApplyLocations(merged);
      toast.success(`Added ${gathered.length} US Census cities across ${selectedStates.length} state(s).`);
      onClose();
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusy(false);
    }
  };

  const handleAiCities = async () => {
    setBusy(true);
    try {
      const statesStr = selectedStates.length > 0 ? selectedStates.join(", ") : "TX, FL, CA";
      const raw = await api.generateAiContent(
        `List 12 high-demand US Facebook Marketplace cities in ${statesStr} ideal for selling "${topicHint || "furniture and home goods"}". Format strictly as "City, ST" one per line with no numbering.`,
      );
      const parsed = raw
        .split(/\r?\n/)
        .map((s) => s.replace(/^[-*\d.)\s]+/, "").trim())
        .filter((s) => /,\s*[A-Z]{2}$/.test(s));
      if (parsed.length === 0) {
        await handleLoadCensusCities();
        return;
      }
      onApplyLocations(Array.from(new Set([...existingLocations, ...parsed])));
      toast.success(`Added ${parsed.length} AI-selected high-demand metro cities.`);
      onClose();
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusy(false);
    }
  };

  const handleShuffleExisting = () => {
    if (existingLocations.length < 2) {
      toast.info("Add at least 2 cities first to shuffle.");
      return;
    }
    const copy = [...existingLocations];
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    onApplyLocations(copy);
    toast.success("Shuffled city rotation order.");
  };

  return (
    <Modal open={open} title="US Census 50-State City Picker" maxWidth="max-w-[660px]" onClose={() => !busy && onClose()}>
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => setSelectedStates([...POPULAR_STATES])}
              className="rounded-lg px-2.5 py-1 text-[11.5px] btn-secondary"
            >
              Popular 10 States
            </button>
            <button
              type="button"
              onClick={() => setSelectedStates([])}
              className="rounded-lg px-2.5 py-1 text-[11.5px] btn-secondary"
            >
              Clear
            </button>
            <button
              type="button"
              onClick={handleShuffleExisting}
              className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11.5px] btn-secondary"
            >
              <Shuffle className="h-3 w-3" /> Shuffle Current ({existingLocations.length})
            </button>
          </div>
          <label className="flex items-center gap-2 text-[11.5px]">
            <span style={{ color: "var(--text-muted)" }}>Cities / state:</span>
            <select
              value={citiesPerState}
              onChange={(e) => setCitiesPerState(Number(e.target.value))}
              className="rounded-md px-2 py-1 font-mono inset-surface"
            >
              <option value={3}>3</option>
              <option value={5}>5</option>
              <option value={10}>10</option>
              <option value={15}>15</option>
            </select>
          </label>
        </div>

        <div className="grid grid-cols-10 gap-1.5">
          {US_STATES.map((st) => {
            const active = selectedStates.includes(st);
            return (
              <button
                key={st}
                type="button"
                onClick={() => toggle(st)}
                className={`rounded-md py-1.5 text-[11.5px] font-mono font-medium transition-colors ${
                  active ? "btn-primary" : "inset-surface hover:opacity-90"
                }`}
              >
                {st}
              </button>
            );
          })}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t hairline-divider">
          <span className="text-[11.5px] font-mono" style={{ color: "var(--text-muted)" }}>
            {selectedStates.length} state(s) selected
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleAiCities()}
              className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12px] btn-secondary"
            >
              {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
              AI Best Cities
            </button>
            <button
              type="button"
              disabled={busy || selectedStates.length === 0}
              onClick={() => void handleLoadCensusCities()}
              className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12px] btn-primary"
            >
              <MapPin className="h-3.5 w-3.5" />
              Add Census Cities
            </button>
          </div>
        </div>
      </div>
    </Modal>
  );
}
