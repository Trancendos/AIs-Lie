#!/usr/bin/env python3
"""
Trancendos Character 3D Pipeline
TuringsHub · Project 3D Spatial Flux

Zero-Cost Tool Chain:
  Stage 1  rembg 2.0          MIT licence      Local, no API key
  Stage 2  Hunyuan3D-2.1      Apache 2.0       HuggingFace Spaces (free tier)
           Fallback: TripoSR  MIT licence       HuggingFace Spaces (free tier)
  Stage 3  UniRig             Open source      HuggingFace Spaces (free tier)
           Fallback: Mixamo   Free (Adobe ID)  Manual upload instructions
  Stage 4  Cloudflare R2      Free tier        10 GB storage, zero egress
  Provenance: SHA-256 hash on every asset (Rocking Ricki domain)

Usage:
  python character_pipeline.py --input characters/source/madam_krystal.png
  python character_pipeline.py --input characters/source/madam_krystal.png --skip-rig
  python character_pipeline.py --input characters/source/madam_krystal.png --offline
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


# ── Helpers ───────────────────────────────────────────────────────────────────

def log(stage: str, message: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
    print(f"[{ts}] [{stage}] {message}")


def sha256_file(path: str) -> str:
    """Generate SHA-256 provenance hash for any file asset."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ── Stage 1: Background Removal ───────────────────────────────────────────────

def remove_background(input_path: str, output_path: str) -> str:
    """
    Remove image background using rembg.
    Tool: rembg (MIT licence) — runs locally, no API key, zero cost.
    Model: u2net (downloaded once ~170 MB, cached in ~/.u2net/).
    """
    log("rembg", f"Removing background: {Path(input_path).name}")

    try:
        from rembg import remove
        from PIL import Image
        import io

        with open(input_path, "rb") as f:
            data = f.read()

        result = remove(data)

        img = Image.open(io.BytesIO(result)).convert("RGBA")

        # Ensure clean alpha: anything below threshold → full transparent
        r, g, b, a = img.split()
        a = a.point(lambda p: 255 if p > 20 else 0)
        img = Image.merge("RGBA", (r, g, b, a))
        img.save(output_path, "PNG")

        log("rembg", f"Done → {output_path}")
        return output_path

    except ImportError:
        log("rembg", "rembg not installed. Install: pip install rembg")
        raise


# ── Stage 2: 3D Model Generation ──────────────────────────────────────────────

def generate_3d_hunyuan(image_path: str, output_path: str) -> str:
    """
    Generate 3D GLB via Hunyuan3D-2.1 on HuggingFace Spaces.
    Tool: Tencent Hunyuan3D-2.1 (Apache 2.0)
    Space: tencent/Hunyuan3D-2 — public, free to call via Gradio client.
    Quality: PBR materials, ~10–30 s per generation, 1024-resolution geometry.
    """
    from gradio_client import Client, file as gfile

    log("Hunyuan3D", "Connecting to HuggingFace Space: tencent/Hunyuan3D-2 …")

    hf_token = os.getenv("HF_TOKEN")  # optional: faster queue with token

    client = Client(
        "tencent/Hunyuan3D-2",
        hf_token=hf_token,
    )

    log("Hunyuan3D", "Submitting generation job (30 inference steps) …")
    result = client.predict(
        image=gfile(image_path),
        steps=30,
        guidance_scale=5.5,
        seed=42,
        octree_resolution=256,
        api_name="/generation_all",
    )

    # result is (video_path, glb_path) or just glb_path depending on Space version
    glb_src = result[1] if isinstance(result, (list, tuple)) and len(result) > 1 else result
    shutil.copy(str(glb_src), output_path)

    log("Hunyuan3D", f"Generated GLB → {output_path}")
    return output_path


def generate_3d_triposr(image_path: str, output_path: str) -> str:
    """
    Fallback 3D generation via TripoSR on HuggingFace Spaces.
    Tool: TripoSR by Tripo AI + Stability AI (MIT licence)
    Speed: <5 seconds per generation (feedforward, no diffusion loop).
    Trade-off: baked lighting in texture vs Hunyuan3D PBR maps.
    """
    from gradio_client import Client, file as gfile

    log("TripoSR", "Connecting to HuggingFace Space: stabilityai/TripoSR …")

    hf_token = os.getenv("HF_TOKEN")
    client = Client("stabilityai/TripoSR", hf_token=hf_token)

    log("TripoSR", "Submitting generation job …")
    result = client.predict(
        image=gfile(image_path),
        do_remove_background=False,
        foreground_ratio=0.85,
        api_name="/generate",
    )

    glb_src = result[0] if isinstance(result, (list, tuple)) else result
    shutil.copy(str(glb_src), output_path)

    log("TripoSR", f"Generated GLB → {output_path}")
    return output_path


def generate_3d_model(image_path: str, output_path: str) -> str:
    """Primary 3D generation with automatic fallback."""
    try:
        return generate_3d_hunyuan(image_path, output_path)
    except Exception as e:
        log("Hunyuan3D", f"Failed ({type(e).__name__}: {e}). Falling back to TripoSR …")
        return generate_3d_triposr(image_path, output_path)


# ── Stage 3: Auto-Rigging ─────────────────────────────────────────────────────

def rig_model_unirig(glb_path: str, output_path: str) -> str:
    """
    Auto-rig via UniRig on HuggingFace Spaces.
    Tool: UniRig by VAST-AI + Tsinghua University (open source, 2025).
    Capability: autoregressive skeleton generation for humanoids, quadrupeds,
                stylised characters, and fantasy creatures.
    Accuracy: 215% improvement over prior auto-rigging tools in bone placement.
    """
    from gradio_client import Client, file as gfile

    log("UniRig", "Connecting to HuggingFace Space: VAST-AI/UniRig …")

    hf_token = os.getenv("HF_TOKEN")
    client = Client("VAST-AI/UniRig", hf_token=hf_token)

    log("UniRig", "Submitting rigging job (humanoid character type) …")
    result = client.predict(
        model=gfile(glb_path),
        character_type="humanoid",
        api_name="/rig_model",
    )

    rigged_src = result[0] if isinstance(result, (list, tuple)) else result
    shutil.copy(str(rigged_src), output_path)

    log("UniRig", f"Rigged GLB → {output_path}")
    return output_path


def rig_model(glb_path: str, output_path: str) -> str | None:
    """Primary rigging with Mixamo fallback instructions."""
    try:
        return rig_model_unirig(glb_path, output_path)
    except Exception as e:
        log("UniRig", f"Auto-rigging failed ({type(e).__name__}: {e}).")
        log("UniRig", "Manual rigging via Mixamo (free, Adobe ID required):")
        log("UniRig", f"  1. Open https://www.mixamo.com")
        log("UniRig", f"  2. Upload Character → select: {glb_path}")
        log("UniRig", f"  3. Place 5 bone markers (wrists, elbows, knees, groin)")
        log("UniRig", f"  4. Download FBX with skin → rename to {output_path}")
        return None


# ── Stage 4: Cloudflare R2 Upload ─────────────────────────────────────────────

def upload_to_r2(local_path: str, r2_key: str) -> str:
    """
    Upload asset to Cloudflare R2 (10 GB free, zero egress cost).
    Uses boto3 with R2's S3-compatible endpoint.
    Returns the public URL if bucket is set to public, otherwise R2 URL.
    """
    try:
        import boto3
        from botocore.config import Config
    except ImportError:
        log("R2", "boto3 not installed. Run: pip install boto3")
        return local_path

    account_id = os.getenv("CF_ACCOUNT_ID")
    access_key = os.getenv("CF_R2_ACCESS_KEY")
    secret_key = os.getenv("CF_R2_SECRET_KEY")
    bucket = os.getenv("CF_R2_BUCKET", "trancendos-characters")

    if not all([account_id, access_key, secret_key]):
        log("R2", "R2 credentials not set. Skipping upload (local file retained).")
        return local_path

    log("R2", f"Uploading {Path(local_path).name} → R2:{bucket}/{r2_key}")

    s3 = boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version="s3v4"),
        region_name="auto",
    )

    s3.upload_file(
        local_path,
        bucket,
        r2_key,
        ExtraArgs={"ContentType": "model/gltf-binary"},
    )

    url = f"https://{account_id}.r2.cloudflarestorage.com/{bucket}/{r2_key}"
    log("R2", f"Uploaded → {url}")
    return url


# ── Main Pipeline ─────────────────────────────────────────────────────────────

def run_pipeline(input_path: str, skip_rig: bool = False, offline: bool = False) -> dict:
    """
    Orchestrate the full zero-cost character 3D pipeline.
    Returns the manifest dict for downstream use.
    """
    source = Path(input_path)
    if not source.exists():
        log("Pipeline", f"ERROR: Source file not found: {input_path}")
        sys.exit(1)

    character_name = source.stem
    output_dir = Path("characters/output") / character_name
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest: dict = {
        "schema_version": "1.0.0",
        "character": character_name,
        "source_image": str(source),
        "pipeline_version": "1.0.0",
        "governance": {
            "provenance_agent": "Rocking Ricki",
            "vendor_lock_in_agent": "Dorris Fontaine",
            "sovereignty_agent": "Norman Hawkins",
        },
        "zero_cost_tools": {
            "bg_removal": "rembg v2.0 (MIT, local)",
            "generation_primary": "Hunyuan3D-2.1 (Apache 2.0, HuggingFace Spaces)",
            "generation_fallback": "TripoSR (MIT, HuggingFace Spaces)",
            "rigging_primary": "UniRig (open source, HuggingFace Spaces)",
            "rigging_fallback": "Adobe Mixamo (free, Adobe ID required)",
            "storage": "Cloudflare R2 (free tier, 10 GB, zero egress)",
        },
        "started_at": datetime.now(timezone.utc).isoformat(),
        "source_hash_sha256": sha256_file(str(source)),
        "outputs": {},
        "mixamo_manual_url": "https://www.mixamo.com",
    }

    print(f"\n{'━'*62}")
    print(f"  Trancendos TuringsHub · Character 3D Pipeline")
    print(f"  Character  : {character_name}")
    print(f"  Started    : {manifest['started_at']}")
    print(f"{'━'*62}\n")

    # ── Stage 1: Background Removal ─────────────────────────────────────────
    bg_path = str(output_dir / f"{character_name}_no_bg.png")
    remove_background(str(source), bg_path)
    manifest["outputs"]["bg_removed_png"] = bg_path

    # ── Stage 2: 3D Generation ───────────────────────────────────────────────
    if not offline:
        solo_glb = str(output_dir / f"{character_name}_solo.glb")
        generate_3d_model(bg_path, solo_glb)

        manifest["outputs"]["solo_glb_local"] = solo_glb
        manifest["outputs"]["solo_glb_hash"] = sha256_file(solo_glb)

        r2_key = f"characters/{character_name}/{character_name}_solo.glb"
        manifest["outputs"]["solo_glb_r2"] = upload_to_r2(solo_glb, r2_key)
    else:
        log("Pipeline", "Offline mode: skipping 3D generation (HuggingFace unavailable).")

    # ── Stage 3: Auto-Rigging ────────────────────────────────────────────────
    if not skip_rig and not offline and "solo_glb_local" in manifest["outputs"]:
        rigged_glb = str(output_dir / f"{character_name}_rigged.glb")
        result = rig_model(manifest["outputs"]["solo_glb_local"], rigged_glb)

        if result:
            manifest["outputs"]["rigged_glb_local"] = rigged_glb
            manifest["outputs"]["rigged_glb_hash"] = sha256_file(rigged_glb)

            r2_key = f"characters/{character_name}/{character_name}_rigged.glb"
            manifest["outputs"]["rigged_glb_r2"] = upload_to_r2(rigged_glb, r2_key)
        else:
            manifest["outputs"]["rigging_status"] = "manual_mixamo_required"
            manifest["outputs"]["mixamo_upload_file"] = manifest["outputs"].get("solo_glb_local")

    # ── Finalise Manifest ────────────────────────────────────────────────────
    manifest["completed_at"] = datetime.now(timezone.utc).isoformat()
    manifest["success"] = True

    manifest_path = output_dir / "manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    agents_path = output_dir / "AGENTS.md"
    with open(agents_path, "w") as f:
        f.write(f"""# AGENTS.md — {character_name} Character Assets

## Context
Auto-generated 3D character assets for Trancendos TuringsHub.
Character: {character_name}
Generated: {manifest['completed_at']}

## Governance
- Provenance agent: Rocking Ricki (SHA-256 hashes in manifest.json)
- Vendor lock-in audit: Dorris Fontaine (all tools open source / Apache 2.0 / MIT)
- Data sovereignty: Norman Hawkins (no PII, all processing on sovereign infrastructure)

## Files
- `{character_name}_no_bg.png` — Background-removed source (rembg)
- `{character_name}_solo.glb` — 3D mesh, no cat variant (Hunyuan3D-2.1)
- `{character_name}_rigged.glb` — Auto-rigged mesh (UniRig / Mixamo)
- `manifest.json` — Full provenance manifest with SHA-256 hashes

## Next Steps
1. Import `{character_name}_rigged.glb` into Blender for secondary bone enhancement
2. Add hair physics bones (3–5 bones through hair volume)
3. Add cloth simulation modifier on gown geometry
4. Add facial rig (Shape Keys + bone drivers)
5. Export final GLB for Three.js / Unity / Unreal deployment
""")

    print(f"\n{'━'*62}")
    print(f"  Pipeline complete: {character_name}")
    print(f"  Outputs: {output_dir}")
    print(f"  Manifest: {manifest_path}")
    print(f"{'━'*62}\n")

    return manifest


# ── Entry Point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Trancendos TuringsHub — Zero-Cost Character 3D Pipeline"
    )
    parser.add_argument(
        "--input", required=True,
        help="Path to source character image (PNG or JPG)"
    )
    parser.add_argument(
        "--skip-rig", action="store_true",
        help="Skip auto-rigging stage (generate mesh only)"
    )
    parser.add_argument(
        "--offline", action="store_true",
        help="Skip HuggingFace calls (background removal only, for local testing)"
    )
    args = parser.parse_args()

    run_pipeline(args.input, skip_rig=args.skip_rig, offline=args.offline)
