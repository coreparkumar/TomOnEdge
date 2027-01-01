# Orbis-Edge Lite: Building an Offline-Resilient EV Navigation MVP in Public

## Welcome to the Journey

Hello friends, fellow makers, and curious travelers! 👋

I'm Paritosh, and I'm building something weird and wonderful: a local-first, offline-resilient navigation assistant for electric vehicles. But not just any navigation system—this one doesn't quit when the internet does.

**The Orbis-Edge Lite mission:** Demonstrate a research-only, offline-resilient EV route assistant on a preselected Pune corridor using permitted TomTom online data and a locally routable graph. This is an independent portfolio project, not a TomTom product or safety-certified navigation system.

---

## Why This Matters

Here's the thing about modern navigation apps: they're beautiful when they work, but they're helpless when they don't.

Picture this: You're driving your EV on a scenic route through the Pune-Mumbai corridor. Suddenly—connectivity drops. Maybe you're in a valley, maybe the carrier's having a bad day, maybe you're just trying to conserve battery. Suddenly, your "smart" navigation turns into a brick. You're left staring at a spinning wheel, going "Really? Right now?"

Or imagine you're on a research project, testing how navigation behaves in offline scenarios. You need to prove things like:
- Can the system work without constant cloud calls?
- Can it make routing decisions with local data only?
- Can it fail gracefully, safely, intelligently?

That's exactly the gap Orbis-Edge Lite fills. It's not about replacing your favorite navigation app. It's about asking: *What happens when the network disappears? Can we still make good decisions?*

---

## The Problem Space

### The Challenge
Connectivity interruptions can make cloud-dependent navigation assistants unavailable. For an EV driver, this isn't just inconvenient—it can affect range planning, charger finding, and overall confidence in the system.

### The Scope
- **Primary reviewer:** TomTom navigation, maps-platform, and edge-software engineers
- **Demo user:** Simulated EV driver on a Pune Hinjewadi-to-Kothrud corridor
- **Scenario:** Start with a locally preloaded corridor and chargers (synthetic fixtures are sufficient); disable all external networking; ask "Find a reachable toll-free charger with my remaining battery"; parse locally, compute locally, validate locally, and display a route. Online ingestion is optional and license-gated.

### The Non-Negotiables
- ❌ No raw dashcam images, license plates, faces or persistent vehicle identifiers in cloud sync
- ❌ `OFFLINE_EDGE` means **zero external egress**, including browser assets, Ollama downloads, telemetry and third-party SDKs; localhost is allowed
- ❌ LLM extracts intent only. Deterministic routing and battery/safety validation cannot be bypassed
- ❌ Reject unknown or stale road constraints; mark all guidance simulation-only
- ❌ Never modify unrelated files or delete user data. Do not silently install packages or make network calls
- ❌ Verify data rights before caching or distributing TomTom content. Synthetic fixtures must be labeled

---

## What Orbis-Edge Lite Does

### The Core Outcome
A local, testable route decision over a small synthetic Pune-like graph, followed by a clearly labeled UI demonstration. The deterministic route path must work before model, live-data, or map integrations are added.

### The P0 Features (Seven-Day MVP)

**FR-01 — Fixture and graph:** Provide a labeled synthetic corridor fixture with nodes, directed edges, costs, restrictions, provenance and freshness. A polyline alone is insufficient.

**FR-02 — Deterministic route:** Search the local graph with Dijkstra or A*. Apply toll preference/filter, connector compatibility, configured energy consumption, battery state of charge, and a 20% minimum reserve. Reject missing or stale critical data with a typed reason; never invent a route or assume an unknown restriction is safe.

**FR-03 — Offline intent:** Accept a constrained intent from a deterministic form first. An optional local Ollama adapter may map text to that schema; validate its output and fall back to the form on timeout or invalid output. The model cannot produce route geometry or bypass route validation.

**FR-04 — Offline boundary:** `OFFLINE_EDGE` serves the local fixture/cache and blocks external egress from the application, browser, model support processes, and other demo processes. A UI indicator alone is not proof; document an independent host/network isolation method and its observed results.

**FR-05 — Demo UI:** Display the simulated route candidate, explanation or typed failure, source/data timestamp, offline state, and a persistent simulated/not-for-driving notice. Do not rely on external fonts, scripts, analytics, or map tiles in offline mode; a local neutral schematic is acceptable.

**FR-06 — Verification and measurement:** Add focused route and API tests, then record reproducible p50/p95 route and end-to-end latency, model TTFT when enabled, peak RAM/VRAM, and network observations. Report measured values with environment and method; targets are not claims.

**FR-07 — Optional online ingestion:** Add an adapter for approved TomTom data only after current terms and permitted cache/render/retention use are confirmed. Keep it disabled by default and retain fixture-only operation without credentials.

---

## What I've Built So Far (In Non-Tech Words)

Here's the honest truth: I'm building this in public, which means I'm sharing the messy, wonderful process of creation as it happens. Here's where we stand:

### 1. The Map Concept ✓
I started by figuring out the fundamental structure. Instead of just drawing a line on a map (which isn't a routable graph), I created a synthetic Pune corridor with:
- **Nodes** (like intersections or waypoints): HI (Hinjewadi start), IC1, IC2, KA (Kothrud end)
- **Edges** (like road segments connecting nodes): Each has distance, toll flags, restriction states, and connector types
- **Chargers** (like fuel stops at specific nodes): Available at HI and KA, with connector compatibility

This isn't just pretty drawing—it's a fully specified graph where the system knows exactly how to move from point A to point B, with all the rules encoded.

### 2. The Graph Engine ✓
I built a deterministic routing engine that:
- Uses Dijkstra's algorithm (a classic pathfinding method) to find routes
- Filters out toll roads if preferred
- Checks connector compatibility (e.g., CCS vs. CHAdeMO vs. J1772)
- Estimates battery usage based on distance and configured consumption
- Enforces a 20% minimum battery reserve—you can't drain the battery completely
- Returns typed failure reasons when things can't work (insufficient battery, unreachable destination, wrong connector, etc.)

### 3. The Synthetic Fixture ✓
I created a explicitly labeled "synthetic" fixture—meaning it's clearly marked as research/demo data, not real TomTom data. This includes:
- 4 nodes forming a corridor
- 3 directed edges with specific properties
- 2 chargers at strategic locations
- All data marked `synthetic` with version tracking
- A synthetic marker that follows through the entire system

This is essential for compliance: we're building research software, not a product, and everything must be explicitly labeled.

### 4. The FastAPI Application ✓
I built a minimal FastAPI app with four endpoints:

**`/api/health`** - Quick check: "Is the system up? Is it offline? Is the data synthetic?" Returns status, offline flag, graph age, and a synthetic marker.

**`/api/intent`** - Natural language parsing: "Find a route to a charger" gets translated into a deterministic action. No AI model calls that could produce unsafe results. Falls back to a form-based approach with timing measurements.

**`/api/route`** - The core routing: Given a starting node, intent, and battery state, compute a route. Returns:
- Success status with route nodes, distance (km), estimated energy usage (kWh), remaining reserve percentage, and data age
- Or failure with a stable reason code (no path available, insufficient battery reserve, etc.)

**`/api/mode`** - Mode switching: `OFFLINE_EDGE` (blocks external egress) or `ONLINE` (rejected until properly configured). This is how we prove the offline boundary.

### 5. The TomTom Adapter ✓
I built a TomTom API adapter that:
- Defaults to `SYNTHETIC_ONLY` mode (no live data)
- Stores the API key "orbis-edge-dev" for when we eventually enable live ingestion
- Provides synthetic fixtures that mimic TomTom road data format
- Has license/retention tracking (SESSION, ONE_HOUR, ONE_DAY, NEVER)
- Has `fetch_road_data()` and `update_cache()` that raise clear errors until explicitly approved
- Records audit trails for data source and retention decisions

### 6. The Tests ✓
I wrote 17 focused pytest tests covering:
- Fixture synthetic marker
- Required nodes and edges
- Directed edge structure
- Charger presence
- Battery range calculation
- Shortest path existence
- Path feasibility with sufficient/insufficient battery
- Toll edge detection
- Restriction states
- Connector types
- Fixture version tracking
- Energy consumption configuration
- Dynamic node/edge addition
- Connector mismatch detection
- Range with low SOC

All 17 pass. This is the safety net that gives me confidence we're not missing edge cases.

### 7. The Documentation ✓
I updated all the ICM (Interpretable Context Methodology) structure:
- Converted STAGE.md files to CONTEXT.md with contract format (inputs/process/outputs/check)
- Created `_shared/` factory layer with device_map.json and Python scripts
- Enhanced both CATALOG.md files (Madrid and Pune trips) with stage status
- Updated AGENTS.md to the Orbis-Edge global agent contract
- Added proper .gitignore entries for .env, logs, cache, video

### 8. The Walkthrough ✓
I verified everything with:
- Walk test: All 6 checks pass (root entry, contract status, status from disk, routing files, deduplication, token under 8000)
- Links check: `python -I _tools/links.py` → 23 files, 0 broken
- All API endpoints functional with TestClient

---

## The Journey Ahead

Where are we going from here? The StepbyStepGuidePrompts.md outlines the remaining prompts:

**Prompt 3:** Deterministic route engine (already done—this is the Dijkstra/A* implementation)

**Prompt 4:** Offline intent parser—adding an Ollama adapter for qwen2.5:7b with strict JSON schema, allowlisted intents, timeouts, output validation and deterministic fallback form. The model must never generate route geometry or override the validator. Measure TTFT separately from total time.

**Prompt 5:** UI and network mode—building a simple MapLibre frontend with simulation label, route polyline, data age, charger details, online/offline toggle and local telemetry. Ensuring no external fonts, scripts, tiles or analytics are fetched in OFFLINE_EDGE. Implementing backend outbound guard plus independent network isolation test instructions.

**Prompt 6:** Benchmarks and resilience—adding reproducible benchmark scripts for p50/p95 end-to-end latency, TTFT, peak RAM/VRAM, cache load and egress. Testing reconnect, corrupted cache, missing Ollama and empty graph. Generating benchmarks/RESULTS.md from measured output.

**Prompt 7:** Packaging—Updating README with tested Windows commands, architecture, demo script, known limitations, licensing/privacy notes and measured results. Producing a 2-minute demo checklist and clean git diff.

---

## Why "Working in Public" Matters

I'm choosing to build this openly for several reasons:

1. **Accountability:** Having an audience keeps me moving forward when perfectionism would otherwise paralyze me.

2. **Feedback:** Early input from people who know TomTom, EV systems, or offline-first architecture helps me avoid costly dead ends.

3. **Transparency:** I want to show that software development isn't magic—it's incremental, messy, verifiable work.

4. **Reproducibility:** By documenting everything, others can reproduce, verify, or build upon what I'm making.

5. **Community:** There are others tackling similar problems (offline navigation, edge computing, privacy-first systems). Being in the open helps us find each other.

6. **TomTom Relationship:** As an independent portfolio project (not a TomTom product), being transparent about my methods, data rights, and limitations builds trust and keeps the door open for future legitimate collaboration.

---

## A Note on the Name

"Orbis-Edge" combines two concepts:
- **Orbis:** Latin for "circle/world" — representing the global, connected nature of travel
- **Edge:** Representing the edge case, the boundary, the offline frontier

Orbis-Edge Lite is about what happens at the edge of the network — and finding we can still navigate intelligently.

---

## How You Can Follow Along

If you're interested in following the journey:

- **Star the repo** on GitHub to get updates
- **Watch the commits** — each one represents a small, verifiable advance
- **Ask questions** — I'm happy to explain design decisions or trade-offs
- **Share if** this resonates with your own work on offline, privacy-first, or edge computing systems

---

## Final Thought

We're building something that might one day help an EV driver feel more confident when the network drops. But more importantly, we're exploring a question that matters for the future of reliable, resilient software: *Can we build systems that work—especially when they can't depend on the network?*

That's worth exploring. Thanks for joining the journey.

— Paritosh

*Independent portfolio project • Not a TomTom product • Synthetic fixtures explicitly labeled • OFFLINE_EDGE means zero external egress • MIT-licensed methodology*

---

*This intro is living document. As the project evolves, so will this overview. Last updated: December 2026.*
