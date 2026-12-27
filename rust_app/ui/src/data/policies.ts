export const LEGAL_POLICY_VERSION = "2.7.0";

export interface PolicyDocument {
  id: "terms" | "privacy" | "acceptable-use";
  title: string;
  updated: string;
  sections: { heading: string; body: string }[];
}

export const LEGAL_DOCUMENTS: PolicyDocument[] = [
  {
    id: "terms",
    title: "License Agreement & Terms of Service",
    updated: "December 2026 · MarketDesk v2.7.0 Atelier",
    sections: [
      {
        heading: "1. Your Software License",
        body: "Lashary Softwares grants you a personal or business license to install and use MarketDesk on the number of Windows computers included in your active plan (Go, Pro, Pro+, or Max).",
      },
      {
        heading: "2. Intellectual Property & Fair Use",
        body: "MarketDesk, its design, workflows, and brand assets belong to Lashary Softwares. Attempting to copy, tamper with, bypass licensing, or share one seat across unauthorized devices is prohibited and may suspend access.",
      },
      {
        heading: "3. Marketplace & Local Rules",
        body: "MarketDesk is an independent productivity app and is not affiliated with Meta Platforms, Inc. You are responsible for ensuring your listings, pricing, vehicle details, rentals, and buyer replies follow Facebook Commerce Policies and local laws.",
      },
      {
        heading: "4. Plans, Trials & Updates",
        body: "Subscriptions activate once confirmed by Lashary Softwares. Free 24-hour evaluation trials are limited to one per account and computer. Automatic compatibility updates keep posting smooth when Marketplace layouts change.",
      },
    ],
  },
  {
    id: "privacy",
    title: "Privacy & Private Local Storage",
    updated: "December 2026 · MarketDesk v2.7.0 Atelier",
    sections: [
      {
        heading: "1. Your Passwords & Accounts Stay on Your PC",
        body: "Your Facebook logins, saved sessions, and keys stay locked safely on your own Windows computer. They are never uploaded to Lashary Softwares servers.",
      },
      {
        heading: "2. Screen View Only When You Ask",
        body: "Aria only inspects your screen when you explicitly enable 'Screen & PC' (or Autonomous mode). Screen snapshots remain strictly in memory unless you save a project artifact, and are sent only to your selected AI provider.",
      },
      {
        heading: "3. Optional Error & Improvement Reports",
        body: "If you leave error reporting turned on, MarketDesk sends short, cleaned error summaries (never passwords, logins, or personal buyer details) so our team can fix posting issues quickly. You can turn this off anytime in Settings.",
      },
    ],
  },
  {
    id: "acceptable-use",
    title: "Safe Selling & Acceptable Use",
    updated: "December 2026 · MarketDesk v2.7.0 Atelier",
    sections: [
      {
        heading: "1. Honest Listings Only",
        body: "Do not use MarketDesk to post counterfeit items, restricted goods, misleading ads, or scams. Built-in safety checks warn you before publishing risky wording.",
      },
      {
        heading: "2. Healthy Daily Posting Pace",
        body: "Keep your accounts healthy by letting MarketDesk space out posts naturally, use unique titles across different cities, and stay within safe daily limits.",
      },
    ],
  },
];

export interface OperatorGuide {
  id: string;
  title: string;
  duration: string;
  category: string;
  summary: string;
  steps: string[];
}

export const OPERATOR_GUIDES: OperatorGuide[] = [
  {
    id: "quickstart-5min",
    title: "Your First 5 Minutes in MarketDesk",
    duration: "5 min",
    category: "Start Here",
    summary: "Go from brand new to posting your first Marketplace listing without any technical setup.",
    steps: [
      "Sign in to OpenCode (Free) on first launch — it gives you free AI writing right away with no API keys.",
      "Open Facebook Accounts, click Add Account, click Open Facebook to sign in once, then click Save Login.",
      "Open My Listings, add your title, price, photos, and cities (or paste a store link or car VIN to auto-fill everything).",
      "Press Start on Home — MarketDesk posts quietly in the background while you keep using your computer normally.",
    ],
  },
  {
    id: "assistant-50x",
    title: "Ask the Assistant to Plan 50 Listings Across 5 Accounts",
    duration: "3 min",
    category: "Assistant",
    summary: "Turn any product list or open window on your screen into 50 unique listings spaced safely across your accounts.",
    steps: [
      "Open your product sheet, supplier website, or catalog on your computer.",
      "Click Assistant in the top bar (or press Ctrl+Shift+Space) and switch on Look at my screen.",
      "Type or speak: 'Look at my screen and prepare 50 Marketplace listings across all 5 accounts.'",
      "Check the clean summary card and click Approve & Start (or say Approve). Each account posts only its own unique listings.",
    ],
  },
  {
    id: "free-ai-models",
    title: "Choosing Your AI Engine, Model & Thinking Level",
    duration: "2 min",
    category: "AI Setup",
    summary: "Use free built-in OpenCode models by default, or switch to Antigravity, Claude, Codex, Gemini, or Grok anytime.",
    steps: [
      "OpenCode is ready out of the box with free models — no credit card or API key required.",
      "Inside Assistant chat, click the Model button to switch between fast models and deeper reasoning models.",
      "When a model supports extra thinking effort (Low, Medium, High), pick the speed vs quality balance you want.",
      "Want to connect Google Antigravity, Claude Code, Codex, Gemini, or Grok? Open AI Setup and click More AI options.",
    ],
  },
  {
    id: "dealership-vin",
    title: "Car Sellers: 1-Click VIN Fill & Photo Watermarks",
    duration: "3 min",
    category: "Selling",
    summary: "Fill year, make, model, trim, fuel, and transmission automatically from any 17-character VIN.",
    steps: [
      "Go to My Listings and select Vehicle.",
      "Paste the 17-character VIN and click Decode VIN to fill all vehicle details accurately.",
      "Open Creative Studio to add your dealership watermark and generate fresh photo variations.",
    ],
  },
  {
    id: "buyer-messages",
    title: "Answering Buyers Faster & Follow-Up Reminders",
    duration: "3 min",
    category: "Messages",
    summary: "Scan your Marketplace inbox, let AI write friendly replies, and follow up automatically with silent buyers.",
    steps: [
      "Open Buyer Messages and pick your Facebook account, then click Check Inbox.",
      "Click any buyer thread and press Draft with AI to generate a clean reply tailored to what they asked.",
      "Use Follow-Up Queue to gently remind buyers who went quiet after 2 hours, 24 hours, and 48 hours.",
    ],
  },
  {
    id: "safe-pacing",
    title: "Keeping Facebook Accounts Healthy Long-Term",
    duration: "3 min",
    category: "Safety",
    summary: "Simple habits that keep your listings visible and prevent account warnings.",
    steps: [
      "Warm up brand-new Facebook accounts slowly (start with 3–5 listings per day before scaling to 10+).",
      "Always give MarketDesk multiple title variations and cities so every post looks fresh and natural.",
      "Use Check Listing Visibility in Buyer Messages -> Radars if an item gets fewer clicks than normal.",
    ],
  },
  {
    id: "blank-canvas-studio",
    title: "Blank Generative Video Canvas (Cartoons, Anime, 3D & Audio MP4)",
    duration: "3 min",
    category: "Creator Studio",
    summary: "Describe any video idea and watch multi-agent cursors sketch, animate, and export audio-muxed MP4s.",
    steps: [
      "Open Creator Studio — it starts as a clean blank canvas without locking you into pre-filled sales templates.",
      "Pick any creative style (Cartoon Story, Motion Explainer, Anime Comic, YouTube Doc, 3D Studio, Music Visualizer, or PixelCore).",
      "Describe your scene and click Create — watch agents build live scenes, refine beats in the Scene Timeline, or export H.264 MP4 with audio.",
    ],
  },
  {
    id: "skydive-desktop-voice",
    title: "Live Voice-to-Voice Calls & Skydive Windows Desktop Control",
    duration: "3 min",
    category: "Aria & Desktop",
    summary: "Talk hands-free with Aria, ask what is on your screen, or run guided/autonomous Windows UIA actions safely.",
    steps: [
      "Open Aria Assistant and switch Voice to Call for hands-free live listening with instant barge-in.",
      "Toggle Screen Vision and ask 'What am I watching?' — Aria reads your live screen and Windows UIA Control Map.",
      "Switch Aria to Autonomous mode for Skydive desktop tasks. Move your mouse or press Esc anytime for instant takeover.",
    ],
  },
];
