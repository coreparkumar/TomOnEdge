# TomOnEdge

**Local-first Edge AI & Offline Navigation Intelligence** — prototyping sub-200 ms, privacy-preserving co-pilots using small language models (Ollama), Folder-Agent ICM architecture, and TomTom's developer ecosystem (`tomtom-maps-mcp` & `maps-sdk-plugin-agent-toolkit`).

- **Flagship Project:** [`orbis-edge`](https://github.com/TomOnEdge/orbis-edge) — Offline-resilient EV co-pilot for Madrid corridors with ~200 B OpenLR-style hazard deltas
- **Stack:** Python · FastAPI · Ollama (`qwen2.5:3b` / `phi-3.5`) · ONNX/YOLOv8 · MapLibre GL · TomTom Maps MCP & SDK
- **Hardware Target:** Consumer Edge Proxy (6 GB VRAM · < 3 GB VRAM runtime budget · < 200 ms TTFT)

*Disclaimer: Independent open-source hackathon prototype built using public developer APIs. Not affiliated with or endorsed by TomTom N.V.*