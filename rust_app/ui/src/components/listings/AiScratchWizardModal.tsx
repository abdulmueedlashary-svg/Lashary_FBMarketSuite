import { useState } from "react";
import { Loader2, Sparkles } from "lucide-react";
import { api } from "../../ipc";
import { Modal } from "../ui/Modal";
import { toast } from "../ui/Toaster";

const POPULAR_STATES = ["TX", "FL", "CA", "NY", "GA", "IL", "OH", "NC", "PA", "AZ"];

export interface AiScratchResult {
  titles: string[];
  descriptions: string[];
  description: string;
  tags: string[];
  suggestedPrice: string;
  locations: string[];
  usedModel: string;
  targetMode: "template" | "catalog";
}

export function AiScratchWizardModal({
  open,
  defaultCategory,
  defaultCondition,
  defaultPrice,
  onClose,
  onGenerated,
}: {
  open: boolean;
  defaultCategory: string;
  defaultCondition: string;
  defaultPrice: string;
  onClose: () => void;
  onGenerated: (res: AiScratchResult) => void;
}) {
  const [topic, setTopic] = useState("");
  const [category, setCategory] = useState(defaultCategory || "Furniture");
  const [condition, setCondition] = useState(defaultCondition || "Like New");
  const [price, setPrice] = useState(defaultPrice || "");
  const [variationCount, setVariationCount] = useState<5 | 10 | 15 | 20>(10);
  const [selectedStates, setSelectedStates] = useState<string[]>(["TX", "FL"]);
  const [targetMode, setTargetMode] = useState<"template" | "catalog">("template");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);

  const toggleState = (st: string) => {
    setSelectedStates((prev) =>
      prev.includes(st) ? (prev.length > 1 ? prev.filter((s) => s !== st) : prev) : [...prev, st],
    );
  };

  const handleRun = async () => {
    if (!topic.trim()) {
      toast.warning("Describe the product or service you want to generate.");
      return;
    }
    setBusy(true);
    try {
      const res = await api.aiGenerateScratchVariations({
        topic: topic.trim(),
        category: category.trim() || "Miscellaneous",
        condition,
        price: price.trim(),
        states: selectedStates,
        variationCount,
        notes: notes.trim(),
      });
      onGenerated({ ...res, targetMode });
      toast.success(
        `Generated ${res.titles.length} unique variation(s), ${res.tags.length} SEO tags, and ${res.locations.length} metro cities.`,
      );
      onClose();
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open={open} title="AI Listing Scratch Wizard (5–20x)" maxWidth="max-w-[600px]" onClose={() => !busy && onClose()}>
      <div className="space-y-4">
        <p className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
          Generate anti-duplicate titles, fresh descriptions, 20 SEO tags, suggested pricing, and auto-mapped US Census cities in one step.
        </p>

        <div className="space-y-1.5">
          <label className="text-[12px] font-medium">What are you selling?</label>
          <input
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="e.g. Modern 3-piece charcoal sectional sofa with chaise, same-day delivery"
            className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
          />
        </div>

        <div className="grid sm:grid-cols-3 gap-2.5">
          <div className="space-y-1">
            <label className="text-[11.5px] font-medium">Category</label>
            <input
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
            />
          </div>
          <div className="space-y-1">
            <label className="text-[11.5px] font-medium">Condition</label>
            <select
              value={condition}
              onChange={(e) => setCondition(e.target.value)}
              className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
            >
              <option value="New">New</option>
              <option value="Like New">Used - Like New</option>
              <option value="Good">Used - Good</option>
              <option value="Fair">Used - Fair</option>
            </select>
          </div>
          <div className="space-y-1">
            <label className="text-[11.5px] font-medium">Price (blank = AI Price)</label>
            <input
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              placeholder="Auto suggest"
              className="w-full rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface outline-none"
            />
          </div>
        </div>

        <div className="grid sm:grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <label className="text-[11.5px] font-medium">Unique variations</label>
            <div className="grid grid-cols-4 gap-1.5">
              {([5, 10, 15, 20] as const).map((cnt) => (
                <button
                  key={cnt}
                  type="button"
                  onClick={() => setVariationCount(cnt)}
                  className={`rounded-lg py-1.5 text-[12px] font-mono font-medium ${
                    variationCount === cnt ? "btn-primary" : "btn-secondary"
                  }`}
                >
                  {cnt}x
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-[11.5px] font-medium">Output destination</label>
            <div className="grid grid-cols-2 gap-1.5">
              <button
                type="button"
                onClick={() => setTargetMode("template")}
                className={`rounded-lg py-1.5 text-[12px] font-medium ${
                  targetMode === "template" ? "btn-primary" : "btn-secondary"
                }`}
              >
                Template Pool
              </button>
              <button
                type="button"
                onClick={() => setTargetMode("catalog")}
                className={`rounded-lg py-1.5 text-[12px] font-medium ${
                  targetMode === "catalog" ? "btn-primary" : "btn-secondary"
                }`}
              >
                Catalog Items
              </button>
            </div>
          </div>
        </div>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between text-[11.5px]">
            <span className="font-medium">Auto-map US Census metro cities</span>
            <button
              type="button"
              onClick={() => setSelectedStates([...POPULAR_STATES])}
              className="hover:underline"
              style={{ color: "var(--accent)" }}
            >
              Select all 10 popular
            </button>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {POPULAR_STATES.map((st) => {
              const active = selectedStates.includes(st);
              return (
                <button
                  key={st}
                  type="button"
                  onClick={() => toggleState(st)}
                  className={`rounded-md px-2.5 py-1 text-[11.5px] font-mono font-medium ${
                    active ? "btn-primary" : "inset-surface"
                  }`}
                >
                  {st}
                </button>
              );
            })}
          </div>
        </div>

        <div className="space-y-1">
          <label className="text-[11.5px] font-medium">Extra selling points (optional)</label>
          <textarea
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="e.g. Cash or Zelle, pet-free warehouse, financing available..."
            className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
          />
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <button type="button" disabled={busy} onClick={onClose} className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary">
            Cancel
          </button>
          <button
            type="button"
            disabled={busy || !topic.trim()}
            onClick={() => void handleRun()}
            className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary"
          >
            {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
            {busy ? `Generating ${variationCount}x...` : `Generate ${variationCount} Variations`}
          </button>
        </div>
      </div>
    </Modal>
  );
}
