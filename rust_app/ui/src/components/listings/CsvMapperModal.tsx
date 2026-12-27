import { useMemo, useState } from "react";
import { Upload } from "lucide-react";
import { parseCsvLine } from "../../ipc";
import { Modal } from "../ui/Modal";
import { toast } from "../ui/Toaster";

type TargetField =
  | "ignore"
  | "title"
  | "price"
  | "location"
  | "description"
  | "category"
  | "condition"
  | "tags"
  | "images";

function autoGuessField(header: string, colIdx: number): TargetField {
  const h = header.trim().toLowerCase();
  if (h.includes("title") || h.includes("name") || h.includes("product")) return "title";
  if (h.includes("price") || h.includes("cost") || h.includes("amount")) return "price";
  if (h.includes("loc") || h.includes("city") || h.includes("state")) return "location";
  if (h.includes("desc") || h.includes("body") || h.includes("detail")) return "description";
  if (h.includes("cat")) return "category";
  if (h.includes("cond")) return "condition";
  if (h.includes("tag") || h.includes("keyword")) return "tags";
  if (h.includes("img") || h.includes("image") || h.includes("photo") || h.includes("pic")) return "images";
  const fallback: TargetField[] = ["title", "price", "location", "description", "images", "category", "condition", "tags"];
  return fallback[colIdx] || "ignore";
}

export function CsvMapperModal({
  open,
  defaultPrice,
  defaultDescription,
  defaultCategory,
  defaultCondition,
  onClose,
  onImport,
}: {
  open: boolean;
  defaultPrice: string;
  defaultDescription: string;
  defaultCategory: string;
  defaultCondition: string;
  onClose: () => void;
  onImport: (rows: Record<string, unknown>[]) => void;
}) {
  const [rawCsv, setRawCsv] = useState("");
  const [hasHeader, setHasHeader] = useState(true);
  const [mapping, setMapping] = useState<Record<number, TargetField>>({});

  const parsed = useMemo(() => {
    const lines = rawCsv
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter(Boolean);
    const grid = lines.map(parseCsvLine);
    if (grid.length === 0) return { headers: [] as string[], rows: [] as string[][] };
    if (hasHeader) {
      return { headers: grid[0], rows: grid.slice(1) };
    }
    const maxCols = Math.max(...grid.map((r) => r.length));
    return {
      headers: Array.from({ length: maxCols }, (_, i) => `Column ${i + 1}`),
      rows: grid,
    };
  }, [rawCsv, hasHeader]);

  const effectiveMap = useMemo(() => {
    const out: Record<number, TargetField> = {};
    parsed.headers.forEach((h, i) => {
      out[i] = mapping[i] ?? autoGuessField(h, i);
    });
    return out;
  }, [parsed.headers, mapping]);

  const handleImportNow = () => {
    const imported: Record<string, unknown>[] = [];
    for (const row of parsed.rows) {
      const rec: Record<string, unknown> = {
        price: defaultPrice || "0",
        location: "Dallas, TX",
        description: defaultDescription,
        category: defaultCategory || "Miscellaneous",
        condition: defaultCondition || "Like New",
        tags: [] as string[],
        images: [] as string[],
      };
      parsed.headers.forEach((_, idx) => {
        const field = effectiveMap[idx];
        const val = (row[idx] || "").trim();
        if (!val || field === "ignore") return;
        if (field === "images") {
          rec.images = val.split(/[;|]/).map((s) => s.trim()).filter(Boolean);
        } else if (field === "tags") {
          rec.tags = val.split(/[;|,]/).map((s) => s.trim()).filter(Boolean).slice(0, 20);
        } else if (field === "price") {
          rec.price = val.replace(/[$,]/g, "");
        } else {
          rec[field] = val;
        }
      });
      if (String(rec.title || "").trim()) {
        imported.push(rec);
      }
    }
    if (imported.length === 0) {
      toast.warning("No valid rows with a mapped Title column were found.");
      return;
    }
    onImport(imported);
    setRawCsv("");
    setMapping({});
    onClose();
  };

  return (
    <Modal open={open} title="Interactive CSV Column Mapper" maxWidth="max-w-[780px]" onClose={onClose}>
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg p-3 inset-surface">
          <div className="flex items-center gap-3 text-[12px]">
            <label className="inline-flex items-center gap-1.5 cursor-pointer select-none">
              <input type="checkbox" checked={hasHeader} onChange={(e) => setHasHeader(e.target.checked)} />
              First row has headers
            </label>
            <span className="font-mono text-[11px]" style={{ color: "var(--text-muted)" }}>
              {parsed.rows.length} row(s) detected
            </span>
          </div>
          <label className="inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-[11.5px] btn-secondary cursor-pointer shrink-0">
            <Upload className="h-3.5 w-3.5" /> Choose .csv file
            <input
              type="file"
              accept=".csv,.txt"
              className="hidden"
              onChange={async (e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                const text = await file.text();
                setRawCsv(text);
                setMapping({});
                toast.success(`Loaded ${file.name}`);
              }}
            />
          </label>
        </div>

        <textarea
          rows={5}
          value={rawCsv}
          onChange={(e) => setRawCsv(e.target.value)}
          placeholder={'title,price,location,category,description,tags,images\n"Oak Dining Table",450,"Dallas, TX",Furniture,"Solid oak set","oak;dining;table","C:\\photos\\table1.jpg"'}
          className="w-full rounded-lg px-3 py-2 text-[12px] font-mono inset-surface outline-none"
        />

        {parsed.headers.length > 0 && (
          <div className="rounded-xl inset-surface overflow-x-auto">
            <table className="w-full text-left text-[11.5px]">
              <thead>
                <tr className="border-b" style={{ borderColor: "var(--border)" }}>
                  {parsed.headers.map((h, idx) => (
                    <th key={idx} className="p-2 min-w-[130px]">
                      <div className="font-medium truncate mb-1" title={h}>
                        {h}
                      </div>
                      <select
                        value={effectiveMap[idx]}
                        onChange={(e) =>
                          setMapping((prev) => ({ ...prev, [idx]: e.target.value as TargetField }))
                        }
                        className="w-full rounded px-2 py-1 text-[11px] card-surface outline-none"
                      >
                        <option value="title">→ Title</option>
                        <option value="price">→ Price</option>
                        <option value="location">→ Location</option>
                        <option value="description">→ Description</option>
                        <option value="category">→ Category</option>
                        <option value="condition">→ Condition</option>
                        <option value="tags">→ SEO Tags</option>
                        <option value="images">→ Photos</option>
                        <option value="ignore">Ignore</option>
                      </select>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {parsed.rows.slice(0, 5).map((r, ri) => (
                  <tr key={ri} className="border-b last:border-0" style={{ borderColor: "var(--border)" }}>
                    {parsed.headers.map((_, ci) => (
                      <td key={ci} className="p-2 truncate max-w-[160px]" style={{ color: "var(--text-secondary)" }}>
                        {r[ci] || "—"}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary">
            Cancel
          </button>
          <button
            type="button"
            disabled={parsed.rows.length === 0}
            onClick={handleImportNow}
            className="rounded-lg px-4 py-2 text-[12.5px] btn-primary"
          >
            Import {parsed.rows.length} row(s)
          </button>
        </div>
      </div>
    </Modal>
  );
}
