import { useEffect, useState } from "react";
import { Save, Sparkles, Tag, X } from "lucide-react";
import { api } from "../../ipc";
import { Modal } from "../ui/Modal";
import { PhotoDropzone } from "../ui/PhotoDropzone";
import { toast } from "../ui/Toaster";

export function CatalogProductInspector({
  open,
  product,
  index,
  onClose,
  onSave,
}: {
  open: boolean;
  product: Record<string, unknown> | null;
  index: number;
  onClose: () => void;
  onSave: (index: number, updated: Record<string, unknown>) => void;
}) {
  const [title, setTitle] = useState("");
  const [price, setPrice] = useState("");
  const [category, setCategory] = useState("Furniture");
  const [condition, setCondition] = useState("Like New");
  const [location, setLocation] = useState("");
  const [description, setDescription] = useState("");
  const [availability, setAvailability] = useState("In Stock");
  const [delivery, setDelivery] = useState("Local Pickup");
  const [tags, setTags] = useState<string[]>([]);
  const [tagDraft, setTagDraft] = useState("");
  const [images, setImages] = useState<string[]>([]);
  const [busyAi, setBusyAi] = useState(false);

  useEffect(() => {
    if (!product) return;
    setTitle(String(product.title ?? ""));
    setPrice(String(product.price ?? ""));
    setCategory(String(product.category ?? "Furniture"));
    setCondition(String(product.condition ?? "Like New"));
    setLocation(String(product.location ?? "Dallas, TX"));
    setDescription(String(product.description ?? ""));
    setAvailability(String(product.availability ?? "In Stock"));
    setDelivery(String(product.delivery ?? "Local Pickup"));
    setTags(Array.isArray(product.tags) ? product.tags.map(String).slice(0, 20) : []);
    setImages(Array.isArray(product.images) ? product.images.map(String) : []);
  }, [product, open]);

  if (!product) return null;

  const addTags = (raw: string) => {
    const incoming = raw
      .split(/[,;\n]/)
      .map((s) => s.trim())
      .filter(Boolean);
    if (incoming.length === 0) return;
    setTags((prev) => Array.from(new Set([...prev, ...incoming])).slice(0, 20));
    setTagDraft("");
  };

  const handleAiFromPhotos = async () => {
    if (images.length === 0) {
      toast.warning("Attach at least one photo to this item first.");
      return;
    }
    setBusyAi(true);
    try {
      const pkg = await api.aiPhotosToListing({
        imagePaths: images.slice(0, 4),
        hintCategory: category || "Miscellaneous",
        notes: description,
      });
      if (pkg.titles[0]) setTitle(pkg.titles[0]);
      if (pkg.description) setDescription(pkg.description);
      if (pkg.category) setCategory(pkg.category);
      if (pkg.condition) setCondition(pkg.condition);
      if (pkg.suggestedPrice) setPrice(pkg.suggestedPrice);
      if (pkg.tags.length > 0) setTags(pkg.tags.slice(0, 20));
      toast.success(`Populated product from photos via ${pkg.usedModel}.`);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusyAi(false);
    }
  };

  const handleCommit = () => {
    onSave(index, {
      ...product,
      title: title.trim() || `Product #${index + 1}`,
      price: price.trim() || "0",
      category: category.trim(),
      condition,
      location: location.trim() || "Dallas, TX",
      description: description.trim(),
      availability,
      delivery,
      tags: tags.slice(0, 20),
      images,
    });
    onClose();
  };

  return (
    <Modal open={open} title={`Inspect Catalog Item #${index + 1}`} maxWidth="max-w-[720px]" onClose={onClose}>
      <div className="space-y-4 max-h-[75vh] overflow-y-auto pr-1">
        <div className="grid sm:grid-cols-3 gap-2.5">
          <div className="sm:col-span-2 space-y-1">
            <label className="text-[11.5px] font-medium">Title</label>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
            />
          </div>
          <div className="space-y-1">
            <label className="text-[11.5px] font-medium">Price ($)</label>
            <input
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              className="w-full rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface outline-none"
            />
          </div>
        </div>

        <div className="grid sm:grid-cols-4 gap-2.5">
          <div className="space-y-1">
            <label className="text-[11.5px] font-medium">Category</label>
            <input
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full rounded-lg px-2.5 py-1.5 text-[12px] inset-surface outline-none"
            />
          </div>
          <div className="space-y-1">
            <label className="text-[11.5px] font-medium">Condition</label>
            <select
              value={condition}
              onChange={(e) => setCondition(e.target.value)}
              className="w-full rounded-lg px-2.5 py-1.5 text-[12px] inset-surface outline-none"
            >
              <option value="New">New</option>
              <option value="Like New">Used - Like New</option>
              <option value="Good">Used - Good</option>
              <option value="Fair">Used - Fair</option>
            </select>
          </div>
          <div className="space-y-1">
            <label className="text-[11.5px] font-medium">Availability</label>
            <select
              value={availability}
              onChange={(e) => setAvailability(e.target.value)}
              className="w-full rounded-lg px-2.5 py-1.5 text-[12px] inset-surface outline-none"
            >
              <option value="In Stock">In Stock</option>
              <option value="Single Item">Single Item</option>
            </select>
          </div>
          <div className="space-y-1">
            <label className="text-[11.5px] font-medium">Delivery</label>
            <select
              value={delivery}
              onChange={(e) => setDelivery(e.target.value)}
              className="w-full rounded-lg px-2.5 py-1.5 text-[12px] inset-surface outline-none"
            >
              <option value="Local Pickup">Local Pickup</option>
              <option value="Shipping">Shipping</option>
              <option value="Both">Pickup &amp; Shipping</option>
            </select>
          </div>
        </div>

        <div className="space-y-1">
          <label className="text-[11.5px] font-medium">City, ST</label>
          <input
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="Dallas, TX"
            className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
          />
        </div>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label className="text-[11.5px] font-medium">Item Photos ({images.length})</label>
            <button
              type="button"
              disabled={busyAi}
              onClick={() => void handleAiFromPhotos()}
              className="inline-flex items-center gap-1 text-[11.5px] font-medium hover:underline"
              style={{ color: "var(--accent)" }}
            >
              <Sparkles className="h-3 w-3" /> {busyAi ? "Analyzing..." : "AI Fill from Photos"}
            </button>
          </div>
          <PhotoDropzone paths={images} maxFiles={10} onChange={setImages} onNotify={(m) => toast.info(m)} />
        </div>

        <div className="space-y-1">
          <label className="text-[11.5px] font-medium">Description (supports {"{spintax|variants}"})</label>
          <textarea
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
          />
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between text-[11.5px]">
            <span className="font-medium inline-flex items-center gap-1">
              <Tag className="h-3 w-3" /> SEO Tags ({tags.length}/20)
            </span>
          </div>
          <div className="flex gap-1.5">
            <input
              value={tagDraft}
              onChange={(e) => setTagDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === ",") {
                  e.preventDefault();
                  addTags(tagDraft);
                }
              }}
              placeholder="Add comma-separated tags and press Enter..."
              className="flex-1 rounded-lg px-3 py-1.5 text-[12px] inset-surface outline-none"
            />
            <button type="button" onClick={() => addTags(tagDraft)} className="rounded-lg px-3 py-1.5 text-[12px] btn-secondary">
              Add
            </button>
          </div>
          {tags.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {tags.map((t) => (
                <span key={t} className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] inset-surface">
                  <span>{t}</span>
                  <button type="button" onClick={() => setTags(tags.filter((x) => x !== t))} className="opacity-65 hover:opacity-100">
                    <X className="h-2.5 w-2.5" />
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="flex justify-end gap-2 pt-2 border-t hairline-divider">
          <button type="button" onClick={onClose} className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary">
            Cancel
          </button>
          <button type="button" onClick={handleCommit} className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary">
            <Save className="h-3.5 w-3.5" /> Save Item
          </button>
        </div>
      </div>
    </Modal>
  );
}
