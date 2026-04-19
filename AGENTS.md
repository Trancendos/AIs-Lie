# AGENTS.md — trancendos-3d-pipeline

## Repository Context

This repository contains the zero-cost sovereign pipeline for converting 2D
character artwork into rigged, animation-ready 3D GLB assets for the
Trancendos Foundry. It is part of **TuringsHub** within **Project 3D Spatial Flux**.

## Governance

- **Provenance agent:** Rocking Ricki — SHA-256 hashes on all input/output assets
- **Vendor lock-in audit:** Dorris Fontaine — all tools MIT / Apache 2.0 / GPL only
- **Data sovereignty:** Norman Hawkins — no source artwork leaves the sovereign boundary
- **Security:** The Guardian — all credentials via secrets, never in code
- **Orchestration:** Cornelius — GitHub Actions as the pipeline orchestrator

## Zero-Cost Tool Chain

| Stage | Tool | Licence | Cost |
|-------|------|---------|------|
| Background removal | rembg 2.0 | MIT | £0 |
| 3D generation (primary) | Hunyuan3D-2.1 | Apache 2.0 | £0 |
| 3D generation (fallback) | TripoSR | MIT | £0 |
| Auto-rigging (primary) | UniRig | Open source | £0 |
| Auto-rigging (fallback) | Adobe Mixamo | Free / Adobe ID | £0 |
| Asset storage | Cloudflare R2 EU-West | Free tier | £0 |

## Directory Structure

```
characters/
  source/          ← Push PNGs here to trigger the pipeline
  output/
    <character>/
      manifest.json        ← Provenance manifest (SHA-256 hashes)
      AGENTS.md            ← Per-character AI context file
      *_no_bg.png          ← Background-removed source
      *_solo.glb           ← 3D mesh, primary variant
      *_rigged.glb         ← Auto-rigged mesh
scripts/
  character_pipeline.py    ← Main pipeline orchestrator
.github/workflows/
  character-3d-pipeline.yml ← GitHub Actions workflow
docs/
  CHARACTER_3D_PIPELINE.md  ← Strategic master document
```

## Pipeline Trigger

Push any `.png` or `.jpg` to `characters/source/` — the Actions workflow
fires automatically. Manual dispatch available via the Actions tab.

## Compliance Precedence

Compliance/Legal → Zero Cost → Self-Healing → Modular → Performance
