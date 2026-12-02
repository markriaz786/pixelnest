export type Shot = { src: string; alt: string; width: number; height: number; caption?: string };

/** One tile of a showcase: the real UI in motion, a scene from rive/<project>-showcase played with GSAP. */
export type ShowcaseTile = {
  size: "full" | "half";
  /** Path without extension: <media>.json (the scene) and <media>-poster.webp (its first frame). */
  media: string;
  /** The artboard's width over its height, e.g. "1200/750". */
  ratio: string;
  /** What the tile shows and does, for screen readers. */
  alt: string;
  /** The decision, under the tile. */
  caption: { title: string; body: string };
  /** Deep and brand tones go on full-width tiles only; halves stay light. */
  tone?: "light" | "deep" | "brand";
};

/** A case study told in chapters: short statements, showcase grids and photo breaks. */
export type Chapter =
  | { kind: "statement"; label: string; heading: string; body: string[] }
  | { kind: "showcase"; label: string; heading: string; lead?: string; tiles: ShowcaseTile[] }
  | { kind: "media"; shots: Shot[] };

export type CaseStudy = {
  slug: string;
  title: string;
  client: string;
  category: string;
  kind: string;
  role: string;
  timeline: string;
  summary: string;
  cover: Shot;
  hero?: Shot;
  /** The hero as motion: an overview scene, shown instead of the hero image. */
  heroMotion?: { media: string; ratio: string; alt: string; tone?: "light" | "deep" | "brand" };
  hasPage: boolean;
  overview?: string[];
  scope?: { title: string; items: string[] }[];
  challenge?: { intro?: string; points: { title?: string; body: string }[]; outro?: string };
  solution?: { title: string; body: string[]; points?: string[] };
  highlight?: { title: string; body: string[] };
  gallery?: Shot[];
  /** When set, the page tells the study in these chapters instead of the overview blocks. */
  chapters?: Chapter[];
  /** A small note at the end of the chapters, e.g. that the screens use sample data. */
  note?: string;
  results?: { value: string; label: string }[];
};

const VID = "/showcase/moneyflow";
const v10 = (name: string, width: number, height: number, alt: string, caption?: string): Shot => ({
  src: `/images/work/moneyflow-v10-${name}.jpg`,
  width,
  height,
  alt,
  caption,
});

const img = (name: string, width: number, height: number, alt: string, caption?: string): Shot => ({
  src: `/images/work/${name}.jpg`,
  width,
  height,
  alt,
  caption,
});

export const caseStudies: CaseStudy[] = [
  {
    slug: "moneyflow",
    title: "MoneyFlow",
    client: "MoneyFlow",
    category: "Fintech",
    kind: "Mobile app",
    role: "Sr. Product Designer & Researcher",
    timeline: "2 months",
    summary:
      "A banking app rebuilt around the question people open it for: can I spend this?",
    cover: v10("cover", 2131, 1087, "MoneyFlow open on a folding phone: card and coach on the left, Safe to Spend and bills on the right"),
    hero: v10("hero", 1448, 1086, "A hand holding an iPhone with the MoneyFlow home screen"),
    heroMotion: {
      media: `${VID}/cover`,
      ratio: "1200/900",
      alt: "MoneyFlow in use: from Home a hand opens Safe to Spend, the gauge fills to $840, the forecast fixes a low point by moving a transfer, then $50 is reviewed and sent to Jason and the app returns to Home",
      tone: "brand",
    },
    hasPage: true,
    chapters: [
      {
        kind: "statement",
        label: "The problem",
        heading: "A balance isn't an answer.",
        body: [
          "The old home showed a balance, a stack of widgets and a few promos. People still had to do the sums themselves: what's left after rent, the gym and the trip fund. Transfers were hard to find, and alerts never said what to do next.",
          "So we rebuilt MoneyFlow around one figure that answers the question, and made every number in the app explain itself.",
        ],
      },
      {
        kind: "showcase",
        label: "At a glance",
        heading: "Home, in the order that matters",
        lead: "The card and balance first, then what's safe to spend, then what's due this week.",
        tiles: [
          {
            size: "full",
            media: `${VID}/home`,
            ratio: "1200/750",
            alt: "The MoneyFlow home screen scrolling, with its Safe to Spend, Per day, Today's briefing and bills cards lighting up beside it in turn",
            caption: {
              title: "One figure above the fold",
              body: "Safe to Spend sits right under the balance, with a per-day amount and today's briefing beside it. Bills due this week come next, so nothing lands as a surprise.",
            },
            tone: "deep",
          },
        ],
      },
      {
        kind: "showcase",
        label: "Safe to Spend",
        heading: "Can I spend this?",
        lead: "The balance, minus bills, savings and a cushion, worked out to the next payday.",
        tiles: [
          {
            size: "half",
            media: `${VID}/safe`,
            ratio: "600/600",
            alt: "The Safe to Spend gauge sweeping up as the figure counts to $840.00",
            caption: {
              title: "Spend to payday",
              body: "One gauge shows how much of the balance is really free, and for how long: $840 until Friday, or $93 a day.",
            },
          },
          {
            size: "half",
            media: `${VID}/cushion`,
            ratio: "600/600",
            alt: "A hand dragging the cushion slider from $200 to $350 while the Safe to Spend line updates, then pressing Save",
            caption: {
              title: "A cushion you choose",
              body: "Drag the cushion and Safe to Spend updates before you save, so the trade-off is right there.",
            },
          },
        ],
      },
      {
        kind: "showcase",
        label: "Forecast",
        heading: "See the low point before you hit it",
        lead: "Thirty days of bills and paydays drawn as one line, with a way out when it dips.",
        tiles: [
          {
            size: "full",
            media: `${VID}/forecast`,
            ratio: "1200/750",
            alt: "The cash flow forecast dips to $83. A hand taps Review, a sheet shows what moving a transfer changes, Move transfer is pressed, and the chart beside the phone sweeps to a new line with a low of $233",
            caption: {
              title: "Fix it from the warning",
              body: "The forecast spots a low of $83 and suggests moving one transfer. The sheet shows exactly what changes before anything moves, the low becomes $233, and there's an undo.",
            },
            tone: "brand",
          },
        ],
      },
      {
        kind: "media",
        shots: [
          v10("hero", 1448, 1086, "A hand holding an iPhone with the MoneyFlow home screen"),
          v10("hands", 1452, 1083, "Two hands holding a folding phone sideways with MoneyFlow's home across both panes", "The same home on a folding phone: card and coach on one side, Safe to Spend and bills on the other."),
        ],
      },
      {
        kind: "showcase",
        label: "Coach",
        heading: "A coach that shows its working",
        lead: "Answers come from your own numbers, with the sources a tap away. You decide what happens next.",
        tiles: [
          {
            size: "half",
            media: `${VID}/coach`,
            ratio: "600/600",
            alt: "The coach's By category card, with October and November bars filling row by row",
            caption: {
              title: "The why, not just the what",
              body: "Asked about a big month, Coach compares each category with last month, so the one large order and the dinners stand out.",
            },
          },
          {
            size: "half",
            media: `${VID}/reject`,
            ratio: "600/600",
            alt: "A hand taps Not now under a coach suggestion, picks Too risky in the sheet that rises, and rejects the recommendation",
            caption: {
              title: "Always your call",
              body: "Every suggestion can be reviewed, rejected or left for later. Saying no takes a tap, and the reason helps Coach suggest better.",
            },
          },
        ],
      },
      {
        kind: "showcase",
        label: "Pay & Transfer",
        heading: "One flow to send money",
        lead: "Pick a person, set the amount, check it, send.",
        tiles: [
          {
            size: "full",
            media: `${VID}/pay`,
            ratio: "1200/750",
            alt: "Three phones: Jason is picked, $50 is reviewed in a sheet showing the fee and arrival time, Send is pressed, and the confirmation's check pops in",
            caption: {
              title: "A review before it goes",
              body: "The review sheet shows the account, when it arrives, the fee and what Safe to Spend becomes. Then a plain confirmation with a reference.",
            },
            tone: "deep",
          },
        ],
      },
      {
        kind: "showcase",
        label: "Grow",
        heading: "Goals you can steer",
        lead: "Change one number and see what it does to the date.",
        tiles: [
          {
            size: "half",
            media: `${VID}/goal`,
            ratio: "600/600",
            alt: "A hand drags a goal's monthly amount from $150 to $245 and the plan updates to reach the target in October 2027",
            caption: {
              title: "Try an amount",
              body: "Drag the monthly amount and the plan shows when you'd get there. $245 a month brings the Japan trip back on target.",
            },
          },
          {
            size: "half",
            media: `${VID}/health`,
            ratio: "600/600",
            alt: "The health check, with its habit bars filling one after another",
            caption: {
              title: "Five habits, plainly scored",
              body: "Savings, spending, cash flow and debt, each with a line on why. It's not a credit score and it isn't shared with lenders.",
            },
          },
        ],
      },
      {
        kind: "media",
        shots: [
          v10("fold", 1447, 1087, "MoneyFlow's home on a folding phone, half closed, standing on a glass shelf"),
          v10("fold-open", 1447, 1087, "MoneyFlow open flat on a folding phone, with the tab bar down the side", "Built for folding phones too: the home splits into two panes and the tab bar moves to the side."),
        ],
      },
    ],
    note: "Names and figures in the screens are sample data.",
    results: [
      { value: "28%", label: "Navigation clarity" },
      { value: "−47%", label: "Errors" },
      { value: "+36%", label: "Task efficiency" },
    ],
  },
  {
    slug: "caseiq",
    title: "CaseIQ",
    client: "CaseIQ",
    category: "Legal tech",
    kind: "SaaS web app",
    role: "Sr. Product Designer & Researcher",
    timeline: "5 months",
    summary:
      "An end-to-end law firm management platform for attorneys, paralegals and operations teams, redesigned into a calm command centre for matters, billing and performance.",
    cover: img("caseiq-cover", 2400, 2000, "CaseIQ dashboard on an iPad propped on a bed"),
    hero: img("caseiq-laptop", 2400, 2000, "CaseIQ dashboard on a laptop by a window"),
    hasPage: true,
    overview: [
      "CaseIQ is an end-to-end law firm management platform used by attorneys, paralegals and operations teams to manage matters, billing, communication and performance. The goal was a modern, intuitive and scalable system with real-time visibility and efficient workflows.",
      "The redesign focuses on the high-traffic screens (Dashboard, Intake, Matter Details, Email and Billing), with a unified design language, clearer hierarchy and smoother navigation. The result feels lighter, smarter and closer to how legal teams actually work.",
    ],
    scope: [
      {
        title: "Research & benchmarking",
        items: [
          "Studied leading legal-tech tools (Clio, MyCase, PracticePanther, RocketMatter) for dashboards, matter management, timekeeping and invoicing.",
          "Ran a heuristic evaluation of the existing CaseIQ experience.",
        ],
      },
      {
        title: "UX strategy & IA",
        items: [
          "Mapped journeys for attorneys, paralegals and billing specialists.",
          "Reorganised navigation for faster access to high-value actions.",
          "Simplified matter workflows and billing data flows.",
        ],
      },
      {
        title: "UI/UX redesign",
        items: [
          "Built a modular design system with scalable components.",
          "Redesigned Dashboard, Intake Board, Matter Details and Billing.",
          "Introduced visual analytics, cleaner layouts and consistent spacing and type.",
        ],
      },
      {
        title: "Interaction & prototype",
        items: [
          "Interactive prototypes with better cards, tabs, filters and lists.",
          "Designed empty, loading, error, quick-action and inline states.",
        ],
      },
      {
        title: "Handoff & documentation",
        items: [
          "Annotated wireframes, component guidelines and developer-ready specs.",
          "Recommendations for next iterations: AI summaries, smart intake and automated analytics.",
        ],
      },
    ],
    challenge: {
      intro: "Firms rely on CaseIQ for daily operations, but the old interface got in the way:",
      points: [
        {
          title: "Cluttered density",
          body: "Dense layouts and inconsistent spacing made financial summaries, matters and email threads hard to scan.",
        },
        {
          title: "Fragmented flows",
          body: "Intake, matter management and billing felt disconnected, adding clicks and cognitive load.",
        },
        {
          title: "No actionable insight",
          body: "Dashboards showed raw metrics without context, limiting decisions for partners and administrators.",
        },
        {
          title: "Dated UI",
          body: "Weak hierarchy, contrast and polish made onboarding harder for new users.",
        },
        {
          title: "Complex billing",
          body: "Financial screens lacked structure, so tracking balances and payment status was difficult.",
        },
      ],
      outro:
        "The challenge was to rebuild the experience without disrupting existing workflows, while making the system easier, faster and more insightful for everyday legal work.",
    },
    highlight: {
      title: "Dashboard overview",
      body: [
        "The new dashboard is the firm's command centre. Performance, billable hours, revenue and inbox tasks sit in structured, easy-to-scan modules, each focused on a single KPI, supported by subtle financial indicators and clear charts.",
        "Recent Matters is streamlined with cleaner tags, avatars and quick actions so attorneys can resume work in seconds, and forecasting visuals help partners make strategic decisions.",
      ],
    },
    gallery: [
      img("caseiq-overview", 2400, 1800, "Overview of CaseIQ screens: dashboard, intake, matter details and billing", "Key screens"),
      img("caseiq-dashboard", 2400, 1800, "CaseIQ dashboard with practice areas, billable hours, revenue and invoices", "Dashboard"),
      img("caseiq-billing", 2400, 2000, "CaseIQ billing screen on an iPad", "Billing"),
      img("caseiq-brand", 2400, 1686, "CaseIQ marketing and brand visuals with financial performance chart", "Brand touchpoints"),
      img("caseiq-in-use", 1860, 1184, "Man using a tablet with CaseIQ charts floating beside him", "In use"),
      img("caseiq-tokens", 2400, 1557, "CaseIQ design tokens and text styles in Figma", "Design tokens"),
      img("caseiq-typography", 2400, 1880, "Geist typeface specimen used in CaseIQ", "Typography"),
    ],
    results: [
      { value: "+32%", label: "Workflow speed" },
      { value: "−41%", label: "User errors" },
      { value: "+36%", label: "Task efficiency" },
    ],
  },
  {
    slug: "ai-food-tracker",
    title: "AI Food Tracker",
    client: "Concept",
    category: "Health",
    kind: "Mobile app",
    role: "Product design",
    timeline: "",
    summary:
      "An AI-powered nutrition and health tracker that makes daily food logging effortless, personalised and motivating.",
    cover: img("food-cover", 2400, 1705, "AI food tracking app home screen on an iPhone over blue textured fabric"),
    hasPage: false,
  },
];

export const getCaseStudy = (slug: string) => caseStudies.find((c) => c.slug === slug);
