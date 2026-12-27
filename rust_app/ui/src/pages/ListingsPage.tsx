import { useEffect, useState } from "react";
import { convertFileSrc } from "@tauri-apps/api/core";
import {
  CheckCircle2,
  CheckSquare,
  Copy,
  Download,
  Edit3,
  Eye,
  Folder,
  FolderInput,
  FolderPlus,
  Globe,
  Image as ImageIcon,
  MapPin,
  PackagePlus,
  Play,
  Plus,
  Save,
  Search,
  Shuffle,
  Sparkles,
  Star,
  Tag,
  Trash2,
  Upload,
  Wand2,
  X,
} from "lucide-react";
import { api, type ListingFolderRecord } from "../ipc";
import type { AccountSummary, ListingGroupSummary } from "../types";
import { toast } from "../components/ui/Toaster";
import { ConfirmDialog, Modal } from "../components/ui/Modal";
import { SegmentedControl } from "../components/ui/SegmentedControl";
import { StatusPill } from "../components/ui/StatusAndSkeleton";
import { PhotoDropzone } from "../components/ui/PhotoDropzone";
import { AiScratchWizardModal, type AiScratchResult } from "../components/listings/AiScratchWizardModal";
import { CatalogProductInspector } from "../components/listings/CatalogProductInspector";
import { CsvMapperModal } from "../components/listings/CsvMapperModal";
import { StateCityPickerModal } from "../components/listings/StateCityPickerModal";

export function ListingsPage({
  groups,
  accounts = [],
  onRefresh,
}: {
  groups: ListingGroupSummary[];
  accounts?: AccountSummary[];
  onRefresh: () => Promise<void>;
}) {
  const [groupName, setGroupName] = useState(groups[0]?.name || "Standard Campaign");
  const [mode, setMode] = useState<"item" | "vehicle" | "property" | "service">("item");
  const [tab, setTab] = useState<"standard" | "products">("standard");
  const [titles, setTitles] = useState("Solid Oak Dining Table\nMid-Century Wood Dining Set");
  const [price, setPrice] = useState("450");
  const [category, setCategory] = useState("Furniture");
  const [condition, setCondition] = useState("Like New");
  const [availability, setAvailability] = useState("In Stock");
  const [deliveryMethod, setDeliveryMethod] = useState("Local Pickup");
  const [brand, setBrand] = useState("");
  const [sku, setSku] = useState("");
  const [hideFromFriends, setHideFromFriends] = useState(false);
  const [crossPostGroups, setCrossPostGroups] = useState("0");
  const [description, setDescription] = useState(
    "Clean solid wood furniture, smoke-free home, {local pickup|same-day pickup} available.",
  );
  const [locations, setLocations] = useState("Dallas, TX\nAustin, TX\nHouston, TX");
  const [imagesText, setImagesText] = useState("");
  const [tags, setTags] = useState<string[]>([]);
  const [tagDraft, setTagDraft] = useState("");

  // Vehicle fields
  const [vin, setVin] = useState("");
  const [decodingVin, setDecodingVin] = useState(false);
  const [year, setYear] = useState("2022");
  const [make, setMake] = useState("");
  const [model, setModel] = useState("");
  const [mileage, setMileage] = useState("");
  const [bodyStyle, setBodyStyle] = useState("Sedan");
  const [fuelType, setFuelType] = useState("Gasoline");
  const [transmission, setTransmission] = useState("Automatic");
  const [exteriorColor, setExteriorColor] = useState("");
  const [interiorColor, setInteriorColor] = useState("");
  const [titleStatus, setTitleStatus] = useState("Clean");

  // Property fields
  const [beds, setBeds] = useState("2");
  const [baths, setBaths] = useState("2");
  const [sqFt, setSqFt] = useState("");
  const [homeType, setHomeType] = useState("Apartment");
  const [saleOrRent, setSaleOrRent] = useState("For rent");
  const [laundry, setLaundry] = useState("In-unit");
  const [parking, setParking] = useState("Garage");
  const [petFriendly, setPetFriendly] = useState(false);

  // Service fields
  const [servicePhone, setServicePhone] = useState("");

  // Catalog products + multi-select + bulk tools
  const [products, setProducts] = useState<Record<string, unknown>[]>([]);
  const [selectedProdIndices, setSelectedProdIndices] = useState<number[]>([]);
  const [inspectIdx, setInspectIdx] = useState<number | null>(null);
  const [bulkPriceOp, setBulkPriceOp] = useState<"exact" | "add" | "sub" | "pct">("exact");
  const [bulkPriceVal, setBulkPriceVal] = useState("");
  const [newProdTitle, setNewProdTitle] = useState("");
  const [newProdPrice, setNewProdPrice] = useState("");
  const [newProdLoc, setNewProdLoc] = useState("Dallas, TX");

  // Modals & tools
  const [showCsv, setShowCsv] = useState(false);
  const [showUrlImport, setShowUrlImport] = useState(false);
  const [showScratchWizard, setShowScratchWizard] = useState(false);
  const [showStatePicker, setShowStatePicker] = useState(false);
  const [importUrl, setImportUrl] = useState("");
  const [importingUrl, setImportingUrl] = useState(false);
  const [scrapeQuery, setScrapeQuery] = useState("");
  const [scraping, setScraping] = useState(false);
  const [busyBulkAi, setBusyBulkAi] = useState(false);
  const [busyAutoFulfill, setBusyAutoFulfill] = useState(false);
  const [busyPost, setBusyPost] = useState(false);

  // State management
  const [dirty, setDirty] = useState(false);
  const [hydratedInit, setHydratedInit] = useState(false);
  const [pendingSwitch, setPendingSwitch] = useState<(() => void) | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<string | null>(null);
  const [censusQuery, setCensusQuery] = useState("");
  const [censusState, setCensusState] = useState("TX");
  const [censusMatches, setCensusMatches] = useState<{ cityName: string; stateCode: string; population: number }[]>([]);

  // Listing Folders & Group Search/Rename (Atelier v2.7)
  const [folders, setFolders] = useState<ListingFolderRecord[]>([]);
  const [activeFolderId, setActiveFolderId] = useState<string>("all");
  const [groupSearch, setGroupSearch] = useState("");
  const [newFolderName, setNewFolderName] = useState("");
  const [showNewFolder, setShowNewFolder] = useState(false);

  useEffect(() => {
    api.atelierListingFoldersList().then(setFolders).catch(() => {});
  }, []);

  const handleCreateFolder = async () => {
    const clean = newFolderName.trim();
    if (!clean) return;
    try {
      const next = await api.atelierListingFolderUpsert({
        id: "",
        name: clean,
        color: "#10B981",
        favorite: false,
        archived: false,
        groupNames: groupName ? [groupName] : [],
        createdAt: "",
        updatedAt: "",
      });
      setFolders(next);
      setNewFolderName("");
      setShowNewFolder(false);
      toast.success(`Created folder "${clean}".`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleToggleGroupInFolder = async (folder: ListingFolderRecord, gName: string) => {
    const exists = folder.groupNames.includes(gName);
    const updatedNames = exists
      ? folder.groupNames.filter((n: string) => n !== gName)
      : [...folder.groupNames, gName];
    try {
      const next = await api.atelierListingFolderUpsert({ ...folder, groupNames: updatedNames });
      setFolders(next);
      toast.success(exists ? `Removed "${gName}" from ${folder.name}.` : `Moved "${gName}" into ${folder.name}.`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleRenameGroup = async (g: ListingGroupSummary) => {
    const nextName = window.prompt(`Rename listing group "${g.name}" to:`, g.name)?.trim();
    if (!nextName || nextName === g.name) return;
    try {
      await api.atelierListingGroupRename(g.name, nextName, g.listingType);
      if (groupName === g.name) setGroupName(nextName);
      await onRefresh();
      toast.success(`Renamed group to "${nextName}".`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  const applyGroupToEditor = (g: ListingGroupSummary) => {
    setGroupName(g.name);
    setMode(
      g.listingType === "vehicle" || g.listingType === "property" || g.listingType === "service"
        ? g.listingType
        : "item",
    );
    const std = (g.data.standard as Record<string, unknown> | undefined) || g.data;
    const tList = (std.titles as string[] | undefined) || [];
    const lList = (std.locations as string[] | undefined) || [];
    const imgList = (std.images as string[] | undefined) || [];
    const tagList = Array.isArray(std.tags) ? std.tags.map(String).slice(0, 20) : [];
    setTitles(tList.join("\n"));
    setPrice(String(std.min_price ?? ""));
    setCategory(String(std.category ?? ""));
    setCondition(String(std.condition ?? "Like New"));
    setAvailability(String(std.availability ?? "In Stock"));
    setDeliveryMethod(String(std.delivery ?? "Local Pickup"));
    setBrand(String(std.brand ?? ""));
    setSku(String(std.sku ?? ""));
    setHideFromFriends(Boolean(std.hide_from_friends));
    setCrossPostGroups(String(std.cross_post_groups ?? "0"));
    setDescription(String(std.description ?? ""));
    setLocations(lList.join("\n"));
    setImagesText(imgList.join("\n"));
    setTags(tagList);
    setVin(String(std.vin ?? ""));
    setYear(String(std.year ?? "2022"));
    setMake(String(std.make ?? ""));
    setModel(String(std.model ?? ""));
    setMileage(String(std.mileage ?? ""));
    setBodyStyle(String(std.body_style ?? "Sedan"));
    setFuelType(String(std.fuel_type ?? "Gasoline"));
    setTransmission(String(std.transmission ?? "Automatic"));
    setExteriorColor(String(std.exterior_color ?? ""));
    setInteriorColor(String(std.interior_color ?? ""));
    setTitleStatus(String(std.title_status ?? "Clean"));
    setBeds(String(std.beds ?? "2"));
    setBaths(String(std.baths ?? "2"));
    setSqFt(String(std.sq_ft ?? ""));
    setHomeType(String(std.home_type ?? "Apartment"));
    setSaleOrRent(String(std.sale_or_rent ?? "For rent"));
    setLaundry(String(std.laundry ?? "In-unit"));
    setParking(String(std.parking ?? "Garage"));
    setPetFriendly(Boolean(std.pet_friendly));
    setServicePhone(String(std.service_phone ?? ""));
    const prods = (g.data.products as Record<string, unknown>[] | undefined) || [];
    setProducts(prods);
    setSelectedProdIndices([]);
    if (prods.length > 0 && tList.length === 0) setTab("products");
    else setTab("standard");
    setDirty(false);
  };

  useEffect(() => {
    if (!hydratedInit && groups.length > 0) {
      setHydratedInit(true);
      const first = groups[0];
      if (first.data && Object.keys(first.data).length > 0) {
        applyGroupToEditor(first);
      } else {
        api
          .getListingGroupDetail(first.name)
          .then((full) => full && applyGroupToEditor(full))
          .catch(() => {});
      }
    }
  }, [groups, hydratedInit]);

  const loadExistingNow = async (g: ListingGroupSummary) => {
    if (g.data && Object.keys(g.data).length > 0) {
      applyGroupToEditor(g);
      return;
    }
    try {
      const full = await api.getListingGroupDetail(g.name);
      applyGroupToEditor(full || g);
    } catch (e) {
      toast.error(String(e));
    }
  };

  const guardSwitch = (fn: () => void) => {
    if (dirty) {
      setPendingSwitch(() => fn);
    } else {
      fn();
    }
  };

  const selectExisting = (g: ListingGroupSummary) => {
    guardSwitch(() => {
      void loadExistingNow(g);
    });
  };

  const buildGroupPayload = () => ({
    listing_type: mode,
    mode: tab,
    standard: {
      titles: titles.split(/\r?\n/).map((s) => s.trim()).filter(Boolean),
      min_price: price.trim(),
      category: category.trim(),
      condition: condition.trim(),
      availability: availability.trim(),
      delivery: deliveryMethod.trim(),
      tags: tags.slice(0, 20),
      brand: brand.trim(),
      sku: sku.trim(),
      hide_from_friends: hideFromFriends,
      cross_post_groups: Math.min(20, Math.max(0, Number(crossPostGroups) || 0)),
      description: description.trim(),
      locations: locations.split(/\r?\n/).map((s) => s.trim()).filter(Boolean),
      images: imagesText.split(/\r?\n/).map((s) => s.trim()).filter(Boolean),
      vin: vin.trim().toUpperCase(),
      year,
      make,
      model,
      mileage,
      body_style: bodyStyle,
      fuel_type: fuelType,
      transmission,
      exterior_color: exteriorColor,
      interior_color: interiorColor,
      title_status: titleStatus,
      beds,
      baths,
      sq_ft: sqFt,
      home_type: homeType,
      sale_or_rent: saleOrRent,
      laundry,
      parking,
      pet_friendly: petFriendly,
      service_phone: servicePhone.trim(),
    },
    products,
  });

  const handleSave = async (): Promise<boolean> => {
    if (!groupName.trim()) {
      toast.error("Please give this listing group a name.");
      return false;
    }
    const titleList = titles.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
    if (tab === "standard" && titleList.length === 0) {
      toast.warning("Add at least one listing title before saving.");
      return false;
    }
    if (tab === "products" && products.length === 0) {
      toast.warning("Add at least one item to your catalog before saving.");
      return false;
    }
    const cleanedPrice = price.trim().replace(/[$,\s]/g, "");
    if (cleanedPrice && cleanedPrice.toLowerCase() !== "free" && Number.isNaN(Number(cleanedPrice))) {
      toast.warning("Base price should be a number (for example 450 or 0 for Free).");
      return false;
    }
    try {
      await api.saveListingGroup(groupName.trim(), buildGroupPayload());
      setDirty(false);
      await onRefresh();
      toast.success(`Saved "${groupName.trim()}".`);
      return true;
    } catch (e) {
      toast.error(String(e));
      return false;
    }
  };

  const handleDuplicateGroup = async () => {
    const base = groupName.trim() || "Listing Group";
    let copyName = `${base} (Copy)`;
    let n = 2;
    while (groups.some((g) => g.name.toLowerCase() === copyName.toLowerCase())) {
      copyName = `${base} (Copy ${n})`;
      n++;
    }
    try {
      await api.saveListingGroup(copyName, buildGroupPayload());
      setGroupName(copyName);
      setDirty(false);
      await onRefresh();
      toast.success(`Duplicated as "${copyName}".`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleCheckCensusLocations = async () => {
    const firstLoc = locations.split(/\r?\n/)[0] || "Dallas, TX";
    const match = firstLoc.match(/\b([A-Z]{2})\b/);
    const stateCode = censusState.trim().toUpperCase() || (match ? match[1] : "TX");
    try {
      const res = await api.locationPreflight(stateCode, 25);
      toast.success(`${stateCode}: ${res.citiesAvailable} ready cities available (${res.statesCount} states).`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleSearchCensus = async (q: string, stCode: string) => {
    setCensusQuery(q);
    try {
      const rows = await api.searchLocations(stCode.toUpperCase() || "TX", q);
      setCensusMatches(rows.slice(0, 8));
    } catch {
      setCensusMatches([]);
    }
  };

  const handleAiTitles = async () => {
    const seed = titles.split(/\r?\n/).find((s) => s.trim()) || groupName;
    const t = toast.loading("Generating title variants...");
    try {
      const raw = await api.generateAiContent(
        `Generate 8 concise Facebook Marketplace ${mode} listing titles based on "${seed}". Return one title per line with no numbering.`,
      );
      toast.dismiss(t);
      const cleaned = raw.split(/\r?\n/).map((s) => s.replace(/^[-*\d.)\s]+/, "").trim()).filter(Boolean);
      if (cleaned.length > 0) {
        setDirty(true);
        setTitles(cleaned.join("\n"));
      }
      toast.success(`Generated ${cleaned.length} titles.`);
    } catch (e) {
      toast.dismiss(t);
      toast.error(String(e));
    }
  };

  const handleAiPrice = async () => {
    const seed = titles.split(/\r?\n/).find((s) => s.trim()) || groupName;
    const t = toast.loading("Estimating market price...");
    try {
      const raw = await api.generateAiContent(
        `Suggest a realistic competitive USD Facebook Marketplace price for "${seed}" (${condition}, category: ${category}). Reply with ONLY a single integer number.`,
      );
      toast.dismiss(t);
      const num = raw.replace(/[^0-9]/g, "").slice(0, 6);
      if (num) {
        setDirty(true);
        setPrice(num);
        toast.success(`Suggested competitive price: $${num}`);
      }
    } catch (e) {
      toast.dismiss(t);
      toast.error(String(e));
    }
  };

  const handleAiTags = async () => {
    const seed = titles.split(/\r?\n/).find((s) => s.trim()) || groupName;
    const t = toast.loading("Generating 20 SEO tags...");
    try {
      const raw = await api.generateAiContent(
        `Generate 20 short, high-search Facebook Marketplace SEO tags for "${seed}" (${category}). Return comma-separated lowercase keywords only, no hashtags or numbering.`,
      );
      toast.dismiss(t);
      const parsed = raw
        .split(/[,\n;|]/)
        .map((s) => s.replace(/^[-*\d.)#\s]+/, "").trim())
        .filter((s) => s.length >= 2 && s.length <= 28);
      if (parsed.length > 0) {
        setDirty(true);
        setTags(Array.from(new Set(parsed)).slice(0, 20));
        toast.success(`Generated ${Math.min(20, parsed.length)} SEO tags.`);
      }
    } catch (e) {
      toast.dismiss(t);
      toast.error(String(e));
    }
  };

  const handleAiDescription = async () => {
    const seed = titles.split(/\r?\n/).find((s) => s.trim()) || groupName;
    const t = toast.loading("Drafting description...");
    try {
      const copy = await api.generateAiContent(
        `Write a concise, clear 3-sentence Facebook Marketplace description for "${seed}" priced at $${price || "negotiable"} without placeholder text.`,
      );
      toast.dismiss(t);
      if (copy.trim()) {
        setDirty(true);
        setDescription(copy.trim());
      }
      toast.success("Updated description.");
    } catch (e) {
      toast.dismiss(t);
      toast.error(String(e));
    }
  };

  const addTagsFromString = (raw: string) => {
    const incoming = raw
      .split(/[,;\n]/)
      .map((s) => s.trim())
      .filter(Boolean);
    if (incoming.length === 0) return;
    setDirty(true);
    setTags((prev) => Array.from(new Set([...prev, ...incoming])).slice(0, 20));
    setTagDraft("");
  };

  const handleScratchGenerated = (res: AiScratchResult) => {
    setDirty(true);
    if (res.suggestedPrice && !price.trim()) setPrice(res.suggestedPrice);
    if (res.tags.length > 0) setTags(res.tags.slice(0, 20));
    if (res.locations.length > 0) setLocations(res.locations.join("\n"));

    if (res.targetMode === "catalog") {
      const nextItems = res.titles.map((t, i) => ({
        title: t,
        price: res.suggestedPrice || price || "0",
        category,
        condition,
        availability,
        delivery: deliveryMethod,
        location: res.locations[i % Math.max(1, res.locations.length)] || "Dallas, TX",
        description: res.descriptions[i] || res.description || description,
        tags: res.tags.slice(0, 20),
        images: [] as string[],
      }));
      setProducts((prev) => [...prev, ...nextItems]);
      setTab("products");
    } else {
      if (res.titles.length > 0) setTitles(res.titles.join("\n"));
      if (res.description) setDescription(res.description);
      setTab("standard");
    }
  };

  const handleImportSubfolders = async () => {
    try {
      const res = await api.importProductSubfolders();
      if (res.cancelled) return;
      if (res.products && res.products.length > 0) {
        setDirty(true);
        setProducts((prev) => [...prev, ...res.products]);
        setTab("products");
        toast.success(`Imported ${res.products.length} product folder(s) into Catalog.`);
      } else {
        toast.info("No product subfolders with images were found in that directory.");
      }
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleAutoFulfillFromFirst = async () => {
    if (products.length < 2) {
      toast.warning("Add at least 2 products to your catalog so item #1 can fulfill the rest.");
      return;
    }
    setBusyAutoFulfill(true);
    try {
      const states = Array.from(
        new Set(
          locations
            .split(/\r?\n/)
            .map((l) => l.match(/\b([A-Z]{2})\b/)?.[1])
            .filter(Boolean) as string[],
        ),
      );
      const updated = await api.aiAutoFulfillCatalog({
        templateProduct: products[0],
        products,
        states: states.length > 0 ? states : ["TX", "FL"],
      });
      setDirty(true);
      setProducts(updated);
      toast.success(`Auto-fulfilled ${updated.length} catalog item(s) from Product #1.`);
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusyAutoFulfill(false);
    }
  };

  const handleApplyBulkPrice = () => {
    const val = Number(bulkPriceVal);
    if (selectedProdIndices.length === 0 || Number.isNaN(val)) {
      toast.warning("Select items and enter a numeric price adjustment.");
      return;
    }
    setDirty(true);
    setProducts((prev) =>
      prev.map((p, idx) => {
        if (!selectedProdIndices.includes(idx)) return p;
        const cur = Number(String(p.price ?? "0").replace(/[^0-9.]/g, "")) || 0;
        let next = cur;
        if (bulkPriceOp === "exact") next = val;
        else if (bulkPriceOp === "add") next = cur + val;
        else if (bulkPriceOp === "sub") next = Math.max(0, cur - val);
        else if (bulkPriceOp === "pct") next = Math.max(0, Math.round(cur * (1 + val / 100)));
        return { ...p, price: String(Math.round(next)) };
      }),
    );
    toast.success(`Updated price for ${selectedProdIndices.length} selected item(s).`);
  };

  const handleBulkAiOptimize = async () => {
    if (selectedProdIndices.length === 0) return;
    setBusyBulkAi(true);
    try {
      const selectedTitles = selectedProdIndices
        .map((i) => String(products[i]?.title || `Item ${i + 1}`))
        .join("\n");
      const raw = await api.generateAiContent(
        `Rewrite each of these ${selectedProdIndices.length} Facebook Marketplace titles so they sound crisp, high-converting, and anti-duplicate. Return exactly ${selectedProdIndices.length} lines, one per item, no numbering:\n${selectedTitles}`,
      );
      const lines = raw.split(/\r?\n/).map((s) => s.replace(/^[-*\d.)\s]+/, "").trim()).filter(Boolean);
      if (lines.length > 0) {
        setDirty(true);
        setProducts((prev) =>
          prev.map((p, idx) => {
            const pos = selectedProdIndices.indexOf(idx);
            if (pos === -1 || !lines[pos]) return p;
            return { ...p, title: lines[pos] };
          }),
        );
        toast.success(`AI-optimized ${Math.min(lines.length, selectedProdIndices.length)} catalog item(s).`);
      }
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusyBulkAi(false);
    }
  };

  const handleValidateOrStart = async (dryRun: boolean) => {
    const saved = await handleSave();
    if (!saved) return;
    const acc = accounts.find((a) => a.status.toLowerCase() === "ready") || accounts[0];
    if (!acc) {
      toast.warning("Add a Facebook account first before starting automation.");
      return;
    }
    const automationKey =
      mode === "vehicle"
        ? "vehicle"
        : mode === "property"
          ? "property"
          : mode === "service"
            ? "service"
            : "thunder_fast_listings";
    setBusyPost(true);
    try {
      if (dryRun) {
        const rep = await api.validateAutomation({
          accountIds: [acc.id],
          listingGroup: groupName.trim(),
          automationKey,
        });
        if (rep.valid) {
          toast.success(
            `Dry Run Passed: Ready to post (${rep.summary || `${rep.passedChecks}/${rep.totalChecks} checks passed`})`,
          );
        } else {
          toast.error(
            `Dry Run Failed (${rep.errorChecks} error(s)): ${rep.summary || "Fix missing fields before posting."}`,
          );
        }
      } else {
        await api.startAutomation({
          accountIds: [acc.id],
          listingGroup: groupName.trim(),
          automationKey,
          headless: false,
          dryRun: false,
        });
        toast.success(`Started posting "${groupName.trim()}" on ${acc.name}.`);
      }
    } catch (e) {
      toast.error(String(e));
    } finally {
      setBusyPost(false);
    }
  };

  const toggleProdSelected = (idx: number) => {
    setSelectedProdIndices((prev) =>
      prev.includes(idx) ? prev.filter((i) => i !== idx) : [...prev, idx],
    );
  };

  const locationList = locations.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);

  const activeFolder = folders.find((f) => f.id === activeFolderId) || null;
  const visibleGroups = groups.filter((g) => {
    if (activeFolder && !activeFolder.groupNames.includes(g.name)) return false;
    if (groupSearch.trim() && !g.name.toLowerCase().includes(groupSearch.trim().toLowerCase())) return false;
    return true;
  });

  return (
    <div className="grid lg:grid-cols-[290px_1fr] gap-4 max-w-[1440px]">
      {/* Left Sidebar: Listing Folders + Saved Groups + SSD Backup/Restore */}
      <div className="rounded-xl p-4 card-surface flex flex-col justify-between gap-3">
        <div className="space-y-3">
          {/* Listing Folders Bar */}
          <div className="space-y-1.5 pb-2.5 border-b" style={{ borderColor: "var(--border)" }}>
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-wider" style={{ color: "var(--text-muted)" }}>
                Folders ({folders.length})
              </span>
              <button
                type="button"
                onClick={() => setShowNewFolder((v) => !v)}
                className="inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] btn-secondary"
              >
                <FolderPlus className="h-3 w-3" /> New
              </button>
            </div>
            {showNewFolder && (
              <div className="flex gap-1">
                <input
                  value={newFolderName}
                  onChange={(e) => setNewFolderName(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && void handleCreateFolder()}
                  placeholder="Folder name..."
                  className="flex-1 rounded-lg px-2 py-1 text-[11.5px] inset-surface outline-none"
                />
                <button type="button" onClick={() => void handleCreateFolder()} className="rounded-lg px-2.5 py-1 text-[11px] btn-primary">
                  Add
                </button>
              </div>
            )}
            <div className="flex flex-wrap gap-1">
              <button
                type="button"
                onClick={() => setActiveFolderId("all")}
                className={`rounded-md px-2 py-0.5 text-[11px] font-medium ${activeFolderId === "all" ? "btn-primary" : "inset-surface"}`}
              >
                All ({groups.length})
              </button>
              {folders
                .filter((f) => !f.archived)
                .map((f) => (
                  <div key={f.id} className="inline-flex items-center gap-0.5">
                    <button
                      type="button"
                      onClick={() => setActiveFolderId(f.id)}
                      className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-medium ${
                        activeFolderId === f.id ? "btn-primary" : "inset-surface"
                      }`}
                    >
                      <Folder className="h-3 w-3" />
                      <span className="max-w-[90px] truncate">{f.name}</span>
                      <span className="opacity-70 font-mono text-[10px]">({f.groupNames.length})</span>
                    </button>
                    <button
                      type="button"
                      title="Toggle favorite folder"
                      onClick={async () => {
                        const next = await api.atelierListingFolderUpsert({ ...f, favorite: !f.favorite });
                        setFolders(next);
                      }}
                      className="p-0.5 opacity-60 hover:opacity-100"
                    >
                      <Star className={`h-2.5 w-2.5 ${f.favorite ? "fill-amber-400 text-amber-400" : ""}`} />
                    </button>
                    <button
                      type="button"
                      title="Delete folder"
                      onClick={async () => {
                        if (!window.confirm(`Delete folder "${f.name}"? (Listing groups inside are kept.)`)) return;
                        const next = await api.atelierListingFolderDelete(f.id);
                        setFolders(next);
                        if (activeFolderId === f.id) setActiveFolderId("all");
                      }}
                      className="p-0.5 opacity-50 hover:text-red-500 hover:opacity-100"
                    >
                      <X className="h-2.5 w-2.5" />
                    </button>
                  </div>
                ))}
            </div>
          </div>

          <div className="flex items-center justify-between">
            <h2 className="text-[14px] font-semibold">Groups ({visibleGroups.length})</h2>
            <button
              type="button"
              onClick={async () => {
                try {
                  await api.loadDemoPack();
                  await onRefresh();
                  toast.success("Loaded sample listing group.");
                } catch (e) {
                  toast.error(String(e));
                }
              }}
              className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11.5px] btn-secondary"
            >
              <PackagePlus className="h-3.5 w-3.5" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
              Sample
            </button>
          </div>

          <input
            value={groupSearch}
            onChange={(e) => setGroupSearch(e.target.value)}
            placeholder="Filter groups..."
            className="w-full rounded-lg px-2.5 py-1.5 text-[12px] inset-surface outline-none"
          />

          <div className="space-y-1.5 max-h-[460px] overflow-y-auto">
            {visibleGroups.map((g) => (
              <div
                key={`${g.listingType}-${g.name}`}
                onClick={() => selectExisting(g)}
                className={`flex items-center justify-between rounded-lg px-3 py-2.5 cursor-pointer transition-colors ${
                  groupName === g.name ? "inset-surface border" : "hover:bg-black/[0.03] dark:hover:bg-white/[0.03]"
                }`}
                style={groupName === g.name ? { borderColor: "var(--accent)" } : undefined}
              >
                <div className="min-w-0">
                  <div className="text-[12.5px] font-medium truncate">{g.name}</div>
                  <div className="text-[11px] font-mono tabular-nums" style={{ color: "var(--text-muted)" }}>
                    {g.listingType} • {g.titleCount} items • {g.locationCount} cities
                  </div>
                </div>
                <div className="flex items-center gap-0.5 shrink-0">
                  {activeFolder && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        void handleToggleGroupInFolder(activeFolder, g.name);
                      }}
                      className="p-1 opacity-60 hover:opacity-100"
                      title={`Remove from ${activeFolder.name}`}
                    >
                      <FolderInput className="h-3 w-3" />
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      void handleRenameGroup(g);
                    }}
                    className="p-1 opacity-60 hover:opacity-100"
                    title="Rename group"
                  >
                    <Edit3 className="h-3 w-3" />
                  </button>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      setDeleteTarget(g.name);
                    }}
                    className="p-1 opacity-60 hover:text-red-500 hover:opacity-100"
                    title="Delete group"
                  >
                    <Trash2 className="h-3.5 w-3.5" strokeWidth={1.65} />
                  </button>
                </div>
              </div>
            ))}
            {folders.length > 0 && activeFolderId === "all" && groupName && (
              <div className="pt-2 flex flex-wrap items-center gap-1 text-[10.5px]" style={{ color: "var(--text-muted)" }}>
                <span>Assign &ldquo;{groupName}&rdquo; to folder:</span>
                {folders.filter((f) => !f.archived).map((f) => {
                  const inFolder = f.groupNames.includes(groupName);
                  return (
                    <button
                      key={f.id}
                      type="button"
                      onClick={() => void handleToggleGroupInFolder(f, groupName)}
                      className={`rounded px-1.5 py-0.5 ${inFolder ? "btn-primary" : "inset-surface"}`}
                    >
                      {inFolder ? "✓ " : "+ "}
                      {f.name}
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* SSD JSON Backup & Restore */}
        <div className="pt-3 border-t hairline-divider grid grid-cols-2 gap-1.5">
          <button
            type="button"
            onClick={async () => {
              try {
                const res = await api.exportListingsBackup();
                if (!res.cancelled && res.ok) {
                  toast.success(`Backed up ${res.count ?? 0} group(s) to JSON.`);
                }
              } catch (e) {
                toast.error(String(e));
              }
            }}
            className="inline-flex items-center justify-center gap-1 rounded-lg px-2 py-1.5 text-[11.5px] btn-secondary"
            title="Export all listing groups to local JSON backup"
          >
            <Download className="h-3.5 w-3.5" /> Backup
          </button>
          <button
            type="button"
            onClick={async () => {
              try {
                const res = await api.restoreListingsBackup();
                if (!res.cancelled && res.ok) {
                  await onRefresh();
                  toast.success(`Restored ${res.restored ?? 0} listing group(s) from backup.`);
                }
              } catch (e) {
                toast.error(String(e));
              }
            }}
            className="inline-flex items-center justify-center gap-1 rounded-lg px-2 py-1.5 text-[11.5px] btn-secondary"
            title="Restore listing groups from a JSON backup"
          >
            <Upload className="h-3.5 w-3.5" /> Restore
          </button>
        </div>
      </div>

      {/* Main Editor */}
      <div className="rounded-xl p-5 card-surface space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2.5">
          <div className="flex items-center gap-2">
            <SegmentedControl
              value={tab}
              onChange={setTab}
              options={[
                { id: "standard", label: "Template" },
                { id: "products", label: "Catalog", count: products.length },
              ]}
            />
            {dirty && <StatusPill tone="warning">Unsaved</StatusPill>}
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            <SegmentedControl
              size="sm"
              value={mode}
              onChange={(m) => {
                setDirty(true);
                setMode(m);
              }}
              options={[
                { id: "item", label: "Item" },
                { id: "vehicle", label: "Vehicle Pro" },
                { id: "property", label: "Real Estate" },
                { id: "service", label: "Service / PPC" },
              ]}
            />
            <button
              type="button"
              onClick={() => setShowScratchWizard(true)}
              className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-[12px] btn-primary"
              title="Generate 5 to 20 anti-duplicate listings from scratch with AI"
            >
              <Sparkles className="h-3.5 w-3.5" /> AI Scratch
            </button>
            <button
              type="button"
              onClick={() => void handleImportSubfolders()}
              className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-[12px] btn-secondary"
              title="Import numbered subfolders (1, 2, 3...) as separate catalog products"
            >
              <FolderInput className="h-3.5 w-3.5" strokeWidth={1.65} /> Folders 1..N
            </button>
            <button
              type="button"
              onClick={() => setShowUrlImport(true)}
              className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-[12px] btn-secondary"
            >
              <Globe className="h-3.5 w-3.5" strokeWidth={1.65} /> URL
            </button>
            <button
              type="button"
              onClick={() => setShowCsv(true)}
              className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-[12px] btn-secondary"
            >
              <Upload className="h-3.5 w-3.5" strokeWidth={1.65} /> CSV Map
            </button>
          </div>
        </div>

        {/* Core Metadata Row */}
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-[12px] font-medium mb-1">Group name</label>
            <input
              value={groupName}
              onChange={(e) => {
                setDirty(true);
                setGroupName(e.target.value);
              }}
              className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
            />
          </div>
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="text-[12px] font-medium">Base price</label>
              <button
                type="button"
                onClick={() => void handleAiPrice()}
                style={{ color: "var(--accent)" }}
                className="text-[11px] hover:underline"
              >
                AI Price
              </button>
            </div>
            <input
              value={price}
              onChange={(e) => {
                setDirty(true);
                setPrice(e.target.value);
              }}
              className="w-full rounded-lg px-3 py-2 text-[13px] font-mono inset-surface outline-none"
            />
          </div>
          <div>
            <label className="block text-[12px] font-medium mb-1">Category</label>
            <input
              value={category}
              onChange={(e) => {
                setDirty(true);
                setCategory(e.target.value);
              }}
              placeholder="Furniture"
              className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
            />
          </div>
          <div>
            <label className="block text-[12px] font-medium mb-1">Condition</label>
            <select
              value={condition}
              onChange={(e) => {
                setDirty(true);
                setCondition(e.target.value);
              }}
              className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
            >
              <option value="New">New</option>
              <option value="Like New">Used - Like New</option>
              <option value="Good">Used - Good</option>
              <option value="Fair">Used - Fair</option>
            </select>
          </div>
        </div>

        {mode === "item" && (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 items-center">
            <select
              value={availability}
              onChange={(e) => {
                setDirty(true);
                setAvailability(e.target.value);
              }}
              className="rounded-lg px-2.5 py-2 text-[12px] inset-surface outline-none"
              title="Listing availability"
            >
              <option value="In Stock">In Stock</option>
              <option value="Single Item">Single Item</option>
            </select>
            <select
              value={deliveryMethod}
              onChange={(e) => {
                setDirty(true);
                setDeliveryMethod(e.target.value);
              }}
              className="rounded-lg px-2.5 py-2 text-[12px] inset-surface outline-none"
              title="Delivery method"
            >
              <option value="Local Pickup">Local Pickup</option>
              <option value="Shipping">Shipping</option>
              <option value="Both">Pickup &amp; Shipping</option>
            </select>
            <input
              value={brand}
              onChange={(e) => {
                setDirty(true);
                setBrand(e.target.value);
              }}
              placeholder="Brand"
              className="rounded-lg px-3 py-2 text-[12px] inset-surface"
            />
            <input
              value={sku}
              onChange={(e) => {
                setDirty(true);
                setSku(e.target.value);
              }}
              placeholder="SKU / Stock #"
              className="rounded-lg px-3 py-2 text-[12px] font-mono inset-surface"
            />
            <input
              type="number"
              min={0}
              max={20}
              value={crossPostGroups}
              onChange={(e) => {
                setDirty(true);
                setCrossPostGroups(e.target.value);
              }}
              placeholder="Groups (0-20)"
              title="Auto-check up to 20 Buy/Sell groups on List in more places"
              className="rounded-lg px-3 py-2 text-[12px] font-mono inset-surface"
            />
            <label className="inline-flex items-center gap-2 text-[12px] px-1 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={hideFromFriends}
                onChange={(e) => {
                  setDirty(true);
                  setHideFromFriends(e.target.checked);
                }}
              />
              Hide friends
            </label>
          </div>
        )}

        {mode === "vehicle" && (
          <div className="space-y-2.5">
            <div className="flex gap-2">
              <input
                value={vin}
                onChange={(e) => {
                  setDirty(true);
                  setVin(e.target.value.toUpperCase());
                }}
                placeholder="17-digit VIN (auto-fills Year, Make, Model, Body, Fuel, and Transmission)"
                className="flex-1 rounded-lg px-3 py-2 text-[12.5px] font-mono uppercase inset-surface outline-none"
              />
              <button
                type="button"
                disabled={decodingVin || vin.trim().length < 17}
                onClick={async () => {
                  setDecodingVin(true);
                  try {
                    const dec = await api.decodeVin(vin);
                    setYear(dec.year || year);
                    setMake(dec.make || make);
                    setModel(dec.model || model);
                    setBodyStyle(dec.bodyStyle || bodyStyle);
                    setFuelType(dec.fuelType || fuelType);
                    setTransmission(dec.transmission || transmission);
                    if (dec.suggestedTitle) {
                      setTitles((prev) =>
                        [dec.suggestedTitle, ...prev.split(/\r?\n/).filter(Boolean)].slice(0, 6).join("\n"),
                      );
                    }
                    setDirty(true);
                    toast.success(`Decoded: ${dec.summary}`);
                  } catch (e) {
                    toast.error(String(e));
                  } finally {
                    setDecodingVin(false);
                  }
                }}
                className="rounded-lg px-3.5 py-2 text-[12px] btn-primary shrink-0"
              >
                {decodingVin ? "Decoding..." : "Decode VIN"}
              </button>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              <input value={year} onChange={(e) => { setDirty(true); setYear(e.target.value); }} placeholder="Year" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
              <input value={make} onChange={(e) => { setDirty(true); setMake(e.target.value); }} placeholder="Make" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
              <input value={model} onChange={(e) => { setDirty(true); setModel(e.target.value); }} placeholder="Model" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
              <input value={mileage} onChange={(e) => { setDirty(true); setMileage(e.target.value); }} placeholder="Mileage" className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface" />
              <input value={bodyStyle} onChange={(e) => { setDirty(true); setBodyStyle(e.target.value); }} placeholder="Body style (Sedan, SUV)" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
              <input value={fuelType} onChange={(e) => { setDirty(true); setFuelType(e.target.value); }} placeholder="Fuel (Gasoline, EV)" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
              <input value={transmission} onChange={(e) => { setDirty(true); setTransmission(e.target.value); }} placeholder="Transmission" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
              <input value={titleStatus} onChange={(e) => { setDirty(true); setTitleStatus(e.target.value); }} placeholder="Title (Clean/Salvage)" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
              <input value={exteriorColor} onChange={(e) => { setDirty(true); setExteriorColor(e.target.value); }} placeholder="Exterior color" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
              <input value={interiorColor} onChange={(e) => { setDirty(true); setInteriorColor(e.target.value); }} placeholder="Interior color" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
            </div>
          </div>
        )}

        {mode === "property" && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 items-center">
            <select value={saleOrRent} onChange={(e) => { setDirty(true); setSaleOrRent(e.target.value); }} className="rounded-lg px-3 py-2 text-[12.5px] inset-surface">
              <option value="For rent">For Rent</option>
              <option value="For sale">For Sale</option>
            </select>
            <input value={homeType} onChange={(e) => { setDirty(true); setHomeType(e.target.value); }} placeholder="Home type (Apartment, House)" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
            <input value={beds} onChange={(e) => { setDirty(true); setBeds(e.target.value); }} placeholder="Bedrooms" className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface" />
            <input value={baths} onChange={(e) => { setDirty(true); setBaths(e.target.value); }} placeholder="Bathrooms" className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface" />
            <input value={sqFt} onChange={(e) => { setDirty(true); setSqFt(e.target.value); }} placeholder="Sq. Ft." className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface" />
            <input value={laundry} onChange={(e) => { setDirty(true); setLaundry(e.target.value); }} placeholder="Laundry (In-unit)" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
            <input value={parking} onChange={(e) => { setDirty(true); setParking(e.target.value); }} placeholder="Parking (Garage/Street)" className="rounded-lg px-3 py-2 text-[12.5px] inset-surface" />
            <label className="inline-flex items-center gap-2 text-[12px] px-2 cursor-pointer select-none">
              <input type="checkbox" checked={petFriendly} onChange={(e) => { setDirty(true); setPetFriendly(e.target.checked); }} />
              Pet friendly
            </label>
          </div>
        )}

        {mode === "service" && (
          <div className="grid sm:grid-cols-2 gap-2.5">
            <input value={servicePhone} onChange={(e) => { setDirty(true); setServicePhone(e.target.value); }} placeholder="Tracking / Pay-Per-Call Phone" className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface" />
            <input type="number" min={0} max={20} value={crossPostGroups} onChange={(e) => { setDirty(true); setCrossPostGroups(e.target.value); }} placeholder="Cross-post to local groups (0-20)" className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface" />
          </div>
        )}

        {tab === "standard" ? (
          <>
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="text-[12px] font-medium">
                    Titles ({titles.split(/\r?\n/).filter((s) => s.trim()).length})
                  </label>
                  <button type="button" onClick={() => void handleAiTitles()} style={{ color: "var(--accent)" }} className="text-[11.5px] hover:underline">
                    Generate titles
                  </button>
                </div>
                <textarea
                  rows={4}
                  value={titles}
                  onChange={(e) => {
                    setDirty(true);
                    setTitles(e.target.value);
                  }}
                  className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
                />
              </div>
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                  <label className="text-[12px] font-medium">
                    Locations ({locationList.length} cities)
                  </label>
                  <div className="flex items-center gap-2.5 text-[11.5px]">
                    <button
                      type="button"
                      onClick={() => setShowStatePicker(true)}
                      className="inline-flex items-center gap-1 hover:underline font-medium"
                      style={{ color: "var(--accent)" }}
                    >
                      <MapPin className="h-3 w-3" /> 50-State Picker
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        if (locationList.length < 2) return;
                        const copy = [...locationList];
                        for (let i = copy.length - 1; i > 0; i--) {
                          const j = Math.floor(Math.random() * (i + 1));
                          [copy[i], copy[j]] = [copy[j], copy[i]];
                        }
                        setDirty(true);
                        setLocations(copy.join("\n"));
                        toast.success("Shuffled city list.");
                      }}
                      className="inline-flex items-center gap-1 hover:underline"
                      style={{ color: "var(--text-secondary)" }}
                    >
                      <Shuffle className="h-3 w-3" /> Shuffle
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleCheckCensusLocations()}
                      className="hover:underline"
                      style={{ color: "var(--text-muted)" }}
                    >
                      Check
                    </button>
                  </div>
                </div>
                <textarea
                  rows={3}
                  value={locations}
                  onChange={(e) => {
                    setDirty(true);
                    setLocations(e.target.value);
                  }}
                  className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
                />
                <div className="flex gap-1.5 mt-1.5">
                  <input
                    value={censusState}
                    onChange={(e) => setCensusState(e.target.value.toUpperCase().slice(0, 2))}
                    placeholder="TX"
                    className="w-[46px] rounded-md px-2 py-1 text-[11.5px] font-mono text-center uppercase inset-surface"
                  />
                  <input
                    value={censusQuery}
                    onChange={(e) => void handleSearchCensus(e.target.value, censusState)}
                    placeholder="Quick-search US Census cities..."
                    className="flex-1 rounded-md px-2.5 py-1 text-[11.5px] inset-surface outline-none"
                  />
                </div>
                {censusMatches.length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-1.5">
                    {censusMatches.map((m) => {
                      const label = `${m.cityName}, ${m.stateCode}`;
                      return (
                        <button
                          key={`${m.stateCode}-${m.cityName}`}
                          type="button"
                          onClick={() => {
                            setDirty(true);
                            const next = Array.from(new Set([...locationList, label]));
                            setLocations(next.join("\n"));
                            toast.success(`Added ${label}`);
                          }}
                          className="rounded px-2 py-0.5 text-[11px] btn-secondary"
                        >
                          + {label}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>

            {/* SEO 20 Tags Editor */}
            <div className="space-y-2 rounded-xl p-3.5 inset-surface">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label className="text-[12px] font-medium inline-flex items-center gap-1.5">
                  <Tag className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
                  Marketplace SEO Tags ({tags.length}/20)
                </label>
                <div className="flex items-center gap-3 text-[11.5px]">
                  <button
                    type="button"
                    onClick={() => void handleAiTags()}
                    className="inline-flex items-center gap-1 font-medium hover:underline"
                    style={{ color: "var(--accent)" }}
                  >
                    <Sparkles className="h-3 w-3" /> AI 20 Tags
                  </button>
                  {tags.length > 0 && (
                    <button
                      type="button"
                      onClick={() => {
                        setDirty(true);
                        setTags([]);
                      }}
                      className="text-red-500 hover:underline"
                    >
                      Clear
                    </button>
                  )}
                </div>
              </div>
              <div className="flex gap-1.5">
                <input
                  value={tagDraft}
                  onChange={(e) => setTagDraft(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === ",") {
                      e.preventDefault();
                      addTagsFromString(tagDraft);
                    }
                  }}
                  placeholder="Type keyword tags separated by commas and press Enter..."
                  className="flex-1 rounded-lg px-3 py-1.5 text-[12px] card-surface outline-none"
                />
                <button
                  type="button"
                  onClick={() => addTagsFromString(tagDraft)}
                  className="rounded-lg px-3 py-1.5 text-[12px] btn-secondary"
                >
                  Add
                </button>
              </div>
              {tags.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {tags.map((t) => (
                    <span
                      key={t}
                      className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] card-surface"
                    >
                      <span>{t}</span>
                      <button
                        type="button"
                        onClick={() => {
                          setDirty(true);
                          setTags(tags.filter((x) => x !== t));
                        }}
                        className="opacity-65 hover:opacity-100"
                      >
                        <X className="h-2.5 w-2.5" />
                      </button>
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* Listing Photos */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-[12px] font-medium">Listing Photos (Cover, Folder Import &amp; Pool)</label>
                <button
                  type="button"
                  onClick={async () => {
                    const paths = imagesText.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
                    if (paths.length === 0) {
                      toast.warning("Drop or browse at least one photo first.");
                      return;
                    }
                    const t = toast.loading("Inspecting photos with AI...");
                    try {
                      const pkg = await api.aiPhotosToListing({
                        imagePaths: paths.slice(0, 4),
                        hintCategory: category || "Miscellaneous",
                        notes: description,
                      });
                      toast.dismiss(t);
                      setDirty(true);
                      if (pkg.titles.length > 0) setTitles(pkg.titles.join("\n"));
                      if (pkg.description) setDescription(pkg.description);
                      if (pkg.category) setCategory(pkg.category);
                      if (pkg.condition) setCondition(pkg.condition);
                      if (pkg.suggestedPrice) setPrice(pkg.suggestedPrice);
                      if (pkg.tags.length > 0) setTags(pkg.tags.slice(0, 20));
                      toast.success(`Populated listing from photos via ${pkg.usedModel}.`);
                    } catch (e) {
                      toast.dismiss(t);
                      toast.error(String(e));
                    }
                  }}
                  style={{ color: "var(--accent)" }}
                  className="text-[11.5px] font-medium hover:underline"
                >
                  AI Fill from Photos
                </button>
              </div>
              <PhotoDropzone
                paths={imagesText.split(/\r?\n/).map((s) => s.trim()).filter(Boolean)}
                maxFiles={mode === "vehicle" || mode === "property" ? 20 : 10}
                onChange={(nextPaths) => {
                  setDirty(true);
                  setImagesText(nextPaths.join("\n"));
                }}
                onNotify={(msg) => toast.info(msg)}
              />
            </div>

            {/* Description with Spintax helper */}
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-[12px] font-medium">
                  Description <span className="font-normal opacity-70">(supports {"{spintax|variants}"})</span>
                </label>
                <div className="flex items-center gap-3 text-[11.5px]">
                  <button
                    type="button"
                    onClick={() => {
                      setDirty(true);
                      setDescription((d) =>
                        `${d.trim()} {Message me for details|DM to reserve today|Fast local pickup available}.`.trim(),
                      );
                    }}
                    className="hover:underline"
                    style={{ color: "var(--text-secondary)" }}
                  >
                    + Spintax CTA
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleAiDescription()}
                    style={{ color: "var(--accent)" }}
                    className="hover:underline"
                  >
                    Draft with AI
                  </button>
                </div>
              </div>
              <textarea
                rows={3}
                value={description}
                onChange={(e) => {
                  setDirty(true);
                  setDescription(e.target.value);
                }}
                className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
              />
            </div>

            {/* Live Facebook Marketplace Listing Preview */}
            {(() => {
              const firstTitle = titles.split(/\r?\n/).find((s) => s.trim()) || "Your listing title";
              const firstCity = locationList[0] || "Dallas, TX";
              const firstPhoto = imagesText.split(/\r?\n/).find((s) => s.trim());
              const photoSrc = firstPhoto
                ? /^https?:\/\//i.test(firstPhoto)
                  ? firstPhoto
                  : convertFileSrc(firstPhoto)
                : null;
              return (
                <div className="rounded-xl p-3.5 inset-surface space-y-2.5">
                  <div className="flex items-center justify-between text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                    <span className="inline-flex items-center gap-1.5 font-medium">
                      <Eye className="h-3.5 w-3.5" /> Live Marketplace Preview
                    </span>
                    <span>
                      {availability} · {deliveryMethod}
                    </span>
                  </div>
                  <div className="flex gap-3.5 items-start">
                    <div className="h-24 w-24 rounded-lg overflow-hidden shrink-0 card-surface flex items-center justify-center">
                      {photoSrc ? (
                        <img
                          src={photoSrc}
                          alt={firstTitle}
                          className="h-full w-full object-cover"
                          onError={(e) => {
                            (e.currentTarget as HTMLImageElement).style.display = "none";
                          }}
                        />
                      ) : (
                        <ImageIcon className="h-6 w-6 opacity-40" />
                      )}
                    </div>
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex items-baseline gap-2">
                        <span className="text-[16px] font-bold font-mono tabular-nums">
                          {price.trim() ? (price.trim().startsWith("$") ? price.trim() : `$${price.trim()}`) : "Free"}
                        </span>
                        <span className="text-[11px] rounded px-1.5 py-0.5 card-surface" style={{ color: "var(--text-secondary)" }}>
                          {condition}
                        </span>
                      </div>
                      <div className="text-[13.5px] font-semibold truncate">{firstTitle}</div>
                      <div className="text-[11.5px] inline-flex items-center gap-1" style={{ color: "var(--text-muted)" }}>
                        <MapPin className="h-3 w-3" /> {firstCity} {category ? `• ${category}` : ""}
                      </div>
                      <p className="text-[12px] line-clamp-2" style={{ color: "var(--text-secondary)" }}>
                        {description.trim() || "Add a short, honest description so buyers trust your listing."}
                      </p>
                    </div>
                  </div>
                </div>
              );
            })()}
          </>
        ) : (
          /* Catalog Tab: Full Multi-Product Suite */
          <div className="space-y-3">
            <div className="grid sm:grid-cols-[1fr_100px_140px_auto] gap-2">
              <input
                value={newProdTitle}
                onChange={(e) => setNewProdTitle(e.target.value)}
                placeholder="Item title"
                className="rounded-lg px-3 py-2 text-[12.5px] inset-surface"
              />
              <input
                value={newProdPrice}
                onChange={(e) => setNewProdPrice(e.target.value)}
                placeholder="Price"
                className="rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface"
              />
              <input
                value={newProdLoc}
                onChange={(e) => setNewProdLoc(e.target.value)}
                placeholder="City, ST"
                className="rounded-lg px-3 py-2 text-[12.5px] inset-surface"
              />
              <button
                type="button"
                onClick={() => {
                  if (!newProdTitle.trim()) return;
                  setDirty(true);
                  setProducts([
                    ...products,
                    {
                      title: newProdTitle.trim(),
                      price: newProdPrice.trim() || price || "0",
                      category,
                      condition,
                      availability,
                      delivery: deliveryMethod,
                      location: newProdLoc.trim(),
                      description,
                      tags: [...tags],
                      images: [],
                    },
                  ]);
                  setNewProdTitle("");
                  setNewProdPrice("");
                }}
                className="rounded-lg px-3 py-2 text-[12px] font-medium btn-secondary"
              >
                Add item
              </button>
            </div>

            <div className="flex flex-wrap gap-2 items-center pt-1">
              <button
                type="button"
                disabled={busyAutoFulfill || products.length < 2}
                onClick={() => void handleAutoFulfillFromFirst()}
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] btn-secondary"
                title="Use Catalog Product #1 as template to AI-fill missing copy, pricing & cities on all other items"
              >
                <Wand2 className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
                {busyAutoFulfill ? "Fulfilling..." : "Auto-Fulfill from #1"}
              </button>
              <input
                value={scrapeQuery}
                onChange={(e) => setScrapeQuery(e.target.value)}
                placeholder="Scrape Marketplace keyword into catalog..."
                className="flex-1 min-w-[200px] rounded-lg px-3 py-1.5 text-[12px] inset-surface"
              />
              <button
                type="button"
                disabled={scraping}
                onClick={async () => {
                  const acc = accounts[0]?.id;
                  if (!acc) {
                    toast.warning("Add an account first to scrape Marketplace.");
                    return;
                  }
                  setScraping(true);
                  try {
                    const rows = await api.scrapeMarketplaceListings({
                      accountId: acc,
                      query: scrapeQuery,
                      limit: 15,
                    });
                    if (rows.length === 0) {
                      toast.info("No listings found on Marketplace search page.");
                    } else {
                      const mapped = rows.map((r) => ({
                        title: r.title,
                        price: r.price.replace(/[^0-9.]/g, "") || "0",
                        location: r.location || "Dallas, TX",
                        description,
                        category,
                        condition,
                        tags: [...tags],
                        images: [],
                      }));
                      setDirty(true);
                      setProducts([...products, ...mapped]);
                      toast.success(`Scraped ${mapped.length} item(s) into Product Catalog.`);
                    }
                  } catch (e) {
                    toast.error(String(e));
                  } finally {
                    setScraping(false);
                  }
                }}
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] btn-secondary"
              >
                <Search className="h-3.5 w-3.5" strokeWidth={1.65} /> {scraping ? "Scraping..." : "Scrape"}
              </button>
            </div>

            {/* Multi-Select Bulk Action Bar */}
            {products.length > 0 && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl px-3.5 py-2.5 inset-surface text-[12px]">
                <div className="flex items-center gap-2.5">
                  <button
                    type="button"
                    onClick={() =>
                      setSelectedProdIndices(
                        selectedProdIndices.length === products.length ? [] : products.map((_, i) => i),
                      )
                    }
                    className="inline-flex items-center gap-1.5 font-medium hover:underline"
                  >
                    <CheckSquare className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
                    {selectedProdIndices.length === products.length ? "Deselect all" : "Select all"}
                  </button>
                  <span className="font-mono text-[11px]" style={{ color: "var(--text-muted)" }}>
                    {selectedProdIndices.length} / {products.length} selected
                  </span>
                </div>

                {selectedProdIndices.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <select
                      value={bulkPriceOp}
                      onChange={(e) => setBulkPriceOp(e.target.value as "exact" | "add" | "sub" | "pct")}
                      className="rounded-md px-2 py-1 text-[11.5px] card-surface"
                    >
                      <option value="exact">Set $</option>
                      <option value="add">+$ Add</option>
                      <option value="sub">-$ Sub</option>
                      <option value="pct">±% Pct</option>
                    </select>
                    <input
                      value={bulkPriceVal}
                      onChange={(e) => setBulkPriceVal(e.target.value)}
                      placeholder="Value"
                      className="w-[74px] rounded-md px-2 py-1 text-[11.5px] font-mono card-surface outline-none"
                    />
                    <button type="button" onClick={handleApplyBulkPrice} className="rounded-md px-2.5 py-1 text-[11.5px] btn-secondary">
                      Bulk Price
                    </button>
                    <button
                      type="button"
                      disabled={busyBulkAi}
                      onClick={() => void handleBulkAiOptimize()}
                      className="inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-[11.5px] btn-secondary"
                    >
                      <Sparkles className="h-3 w-3" style={{ color: "var(--accent)" }} />
                      {busyBulkAi ? "Optimizing..." : "Bulk AI Optimize"}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setDirty(true);
                        setProducts((prev) => prev.filter((_, i) => !selectedProdIndices.includes(i)));
                        setSelectedProdIndices([]);
                        toast.info("Deleted selected catalog items.");
                      }}
                      className="rounded-md px-2.5 py-1 text-[11.5px] text-red-500 card-surface"
                    >
                      Delete ({selectedProdIndices.length})
                    </button>
                  </div>
                )}
              </div>
            )}

            <div className="space-y-1.5 max-h-[340px] overflow-y-auto">
              {products.length === 0 ? (
                <div className="py-10 text-center text-[12.5px] inset-surface rounded-lg" style={{ color: "var(--text-muted)" }}>
                  No items in catalog yet. Add one above, run AI Scratch, import Folders 1..N, or map a CSV.
                </div>
              ) : (
                products.map((p, idx) => {
                  const imgs = Array.isArray(p.images) ? p.images.map(String) : [];
                  const tgs = Array.isArray(p.tags) ? p.tags.map(String) : [];
                  const selected = selectedProdIndices.includes(idx);
                  const cover = imgs[0]
                    ? /^https?:\/\//i.test(imgs[0])
                      ? imgs[0]
                      : convertFileSrc(imgs[0])
                    : null;
                  return (
                    <div
                      key={idx}
                      className="flex items-center justify-between gap-3 rounded-lg px-3 py-2 inset-surface"
                      style={selected ? { borderColor: "var(--accent)", borderWidth: 1 } : undefined}
                    >
                      <div className="flex items-center gap-2.5 min-w-0">
                        <input
                          type="checkbox"
                          checked={selected}
                          onChange={() => toggleProdSelected(idx)}
                          className="shrink-0"
                        />
                        <div className="h-10 w-10 rounded-md overflow-hidden card-surface shrink-0 flex items-center justify-center">
                          {cover ? (
                            <img src={cover} alt="" className="h-full w-full object-cover" />
                          ) : (
                            <ImageIcon className="h-4 w-4 opacity-40" />
                          )}
                        </div>
                        <div className="min-w-0">
                          <div className="text-[12.5px] font-medium truncate">
                            #{idx + 1} · {String(p.title || "Item")}
                          </div>
                          <div className="text-[11px] font-mono tabular-nums truncate" style={{ color: "var(--text-muted)" }}>
                            ${String(p.price || "0")} • {String(p.location || "Any city")} • {imgs.length} photo(s)
                            {tgs.length > 0 ? ` • ${tgs.length} tags` : ""}
                          </div>
                        </div>
                      </div>
                      <div className="flex items-center gap-1 shrink-0">
                        <button
                          type="button"
                          onClick={() => setInspectIdx(idx)}
                          className="inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-[11.5px] btn-secondary"
                        >
                          <Edit3 className="h-3 w-3" /> Inspect
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setDirty(true);
                            setProducts((prev) => prev.filter((_, i) => i !== idx));
                            setSelectedProdIndices((prev) =>
                              prev.filter((i) => i !== idx).map((i) => (i > idx ? i - 1 : i)),
                            );
                          }}
                          className="p-1.5 opacity-60 hover:text-red-500 hover:opacity-100"
                          title="Remove item"
                        >
                          <Trash2 className="h-3.5 w-3.5" strokeWidth={1.65} />
                        </button>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        )}

        {/* Bottom Action Bar (with direct Dry Run + Start Posting) */}
        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t hairline-divider">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={busyPost}
              onClick={() => void handleValidateOrStart(true)}
              className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12.5px] btn-secondary"
            >
              <CheckCircle2 className="h-3.5 w-3.5" /> Validate / Dry Run
            </button>
            <button
              type="button"
              disabled={busyPost}
              onClick={() => void handleValidateOrStart(false)}
              className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12.5px] btn-secondary"
              style={{ borderColor: "var(--accent)", color: "var(--accent)" }}
            >
              <Play className="h-3.5 w-3.5" /> Start Posting
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() =>
                guardSwitch(() => {
                  setGroupName(`Group ${groups.length + 1}`);
                  setTitles("");
                  setProducts([]);
                  setImagesText("");
                  setTags([]);
                  setDirty(false);
                })
              }
              className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12.5px] btn-secondary"
            >
              <Plus className="h-4 w-4" strokeWidth={1.65} /> New blank
            </button>
            <button
              type="button"
              onClick={() => void handleDuplicateGroup()}
              className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12.5px] btn-secondary"
            >
              <Copy className="h-4 w-4" strokeWidth={1.65} /> Duplicate
            </button>
            <button
              type="button"
              onClick={() => void handleSave()}
              className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary"
            >
              <Save className="h-4 w-4" strokeWidth={1.65} /> Save group
            </button>
          </div>
        </div>
      </div>

      {/* Modals */}
      <AiScratchWizardModal
        open={showScratchWizard}
        defaultCategory={category}
        defaultCondition={condition}
        defaultPrice={price}
        onClose={() => setShowScratchWizard(false)}
        onGenerated={handleScratchGenerated}
      />

      <StateCityPickerModal
        open={showStatePicker}
        existingLocations={locationList}
        topicHint={titles.split(/\r?\n/)[0] || groupName}
        onClose={() => setShowStatePicker(false)}
        onApplyLocations={(next) => {
          setDirty(true);
          setLocations(next.join("\n"));
        }}
      />

      <CsvMapperModal
        open={showCsv}
        defaultPrice={price}
        defaultDescription={description}
        defaultCategory={category}
        defaultCondition={condition}
        onClose={() => setShowCsv(false)}
        onImport={(rows) => {
          setDirty(true);
          setProducts((prev) => [...prev, ...rows]);
          setTab("products");
          toast.success(`Imported ${rows.length} item(s) via CSV Column Mapper.`);
        }}
      />

      <CatalogProductInspector
        open={inspectIdx !== null}
        index={inspectIdx ?? 0}
        product={inspectIdx !== null ? products[inspectIdx] || null : null}
        onClose={() => setInspectIdx(null)}
        onSave={(idx, updated) => {
          setDirty(true);
          setProducts((prev) => prev.map((p, i) => (i === idx ? updated : p)));
          toast.success(`Updated Catalog Item #${idx + 1}.`);
        }}
      />

      <Modal
        open={showUrlImport}
        title="Import Product from Link"
        maxWidth="max-w-[520px]"
        onClose={() => {
          if (!importingUrl) setShowUrlImport(false);
        }}
      >
        <div className="space-y-4">
          <p className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
            Paste any store or dealer product link to auto-fill the title, price, photos, and description.
          </p>
          <input
            type="url"
            value={importUrl}
            onChange={(e) => setImportUrl(e.target.value)}
            placeholder="https://example-store.com/products/oak-dining-table"
            className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              disabled={importingUrl}
              onClick={() => setShowUrlImport(false)}
              className="rounded-lg px-4 py-2 text-[12.5px] btn-secondary"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={importingUrl || !importUrl.trim()}
              onClick={async () => {
                setImportingUrl(true);
                try {
                  const res = await api.importProductUrl(importUrl.trim());
                  setDirty(true);
                  if (res.title) {
                    setTitles((prev) => (prev.trim() ? `${res.title}\n${prev}` : res.title));
                  }
                  if (res.price) setPrice(res.price);
                  if (res.description) setDescription(res.description);
                  if (res.categoryHint) setCategory(res.categoryHint);
                  if (res.imageUrls && res.imageUrls.length > 0) {
                    const existing = imagesText.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
                    const merged = Array.from(new Set([...existing, ...res.imageUrls])).slice(0, 10);
                    setImagesText(merged.join("\n"));
                  }
                  setShowUrlImport(false);
                  setImportUrl("");
                  toast.success(`Imported "${res.title || "product"}".`);
                } catch (err) {
                  toast.error(String(err));
                } finally {
                  setImportingUrl(false);
                }
              }}
              className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary disabled:opacity-50"
            >
              <Globe className="h-3.5 w-3.5" />
              {importingUrl ? "Importing..." : "Fetch & Fill"}
            </button>
          </div>
        </div>
      </Modal>

      <ConfirmDialog
        open={Boolean(pendingSwitch)}
        title="Unsaved Changes"
        message="You have unsaved edits in this listing group. Discard edits and switch?"
        confirmLabel="Discard & Switch"
        onCancel={() => setPendingSwitch(null)}
        onConfirm={() => {
          const fn = pendingSwitch;
          setPendingSwitch(null);
          setDirty(false);
          fn?.();
        }}
      />

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Listing Group?"
        message={`Delete "${deleteTarget || ""}" permanently from local storage?`}
        confirmLabel="Delete Group"
        onCancel={() => setDeleteTarget(null)}
        onConfirm={async () => {
          const target = deleteTarget;
          setDeleteTarget(null);
          if (!target) return;
          try {
            await api.deleteListingGroup(target);
            await onRefresh();
            toast.success(`Deleted "${target}".`);
          } catch (err) {
            toast.error(String(err));
          }
        }}
      />
    </div>
  );
}
