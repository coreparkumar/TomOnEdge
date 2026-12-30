# AGENTS.md — Orbis-Edge Global Contract

## System Overview
Orbis-Edge is a local-first, offline-resilient automotive co-pilot using Folder-Agent ICM architecture.
Target Hardware: AMD Ryzen 7 7445HS, 16 GB RAM, NVIDIA RTX 4050 6 GB VRAM (Windows 64-bit).

## Safety & Resource Invariants
- Max VRAM Budget: 3.0 GB
- Max Offline Intent Latency: 200 ms TTFT
- Offline Isolation: Stage 04_edge_decision MUST have ZERO external network access.
- Privacy (GDPR): Zero raw video/images/plates leave the device. Only ~200-byte OpenLR-style JSON deltas are queued.
- Identity Wall: `_tools/device_map.json` is excluded from all SLM prompts.
