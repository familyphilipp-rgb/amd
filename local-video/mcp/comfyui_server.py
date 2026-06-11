#!/usr/bin/env python3
"""MCP server bridging Claude Code to a local ComfyUI instance for text-to-video generation.

Talks to ComfyUI's HTTP API (default http://127.0.0.1:8188), which is the API
exposed by ComfyUI when started normally (e.g. via Pinokio's ComfyUI app).
"""

import json
import os
import random
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from mcp.server.fastmcp import FastMCP

COMFYUI_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
WORKFLOW_PATH = Path(__file__).resolve().parent.parent / "workflows" / "hunyuan_text2video_fp8.json"
DOWNLOAD_DIR = Path(os.environ.get("LOCAL_VIDEO_OUTPUT_DIR", Path.home() / "local-video-outputs"))

mcp = FastMCP("comfyui-local")


def _load_workflow() -> dict:
    with open(WORKFLOW_PATH) as f:
        return json.load(f)


def _post_json(path: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{COMFYUI_URL}{path}", data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())


def _get_json(path: str) -> dict:
    with urllib.request.urlopen(f"{COMFYUI_URL}{path}", timeout=30) as resp:
        return json.loads(resp.read())


@mcp.tool()
def generate_video(
    prompt: str,
    negative_prompt: str = "",
    width: int = 848,
    height: int = 480,
    num_frames: int = 61,
    fps: int = 24,
    steps: int = 30,
    cfg: float = 6.0,
    seed: int = -1,
) -> str:
    """Submit a text-to-video job to the local ComfyUI HunyuanVideo (FP8) workflow.

    Args:
        prompt: Description of the video to generate.
        negative_prompt: Things to avoid in the generation (optional).
        width: Output width in pixels (multiple of 16 recommended). Default 848.
        height: Output height in pixels (multiple of 16 recommended). Default 480.
        num_frames: Number of frames. (frames - 1) must be divisible by 4. Default 61 (~2.5s @ 24fps).
        fps: Output frame rate. Default 24.
        steps: Sampling steps. Default 30.
        cfg: Classifier-free guidance scale. Default 6.0.
        seed: RNG seed. Use -1 for a random seed.

    Returns:
        A message with the prompt_id to poll via check_video_status.
    """
    workflow = _load_workflow()

    if seed < 0:
        seed = random.randint(0, 2**32 - 1)

    workflow["4"]["inputs"]["text"] = prompt
    workflow["5"]["inputs"]["text"] = negative_prompt
    workflow["6"]["inputs"]["width"] = width
    workflow["6"]["inputs"]["height"] = height
    workflow["6"]["inputs"]["length"] = num_frames
    workflow["7"]["inputs"]["seed"] = seed
    workflow["7"]["inputs"]["steps"] = steps
    workflow["7"]["inputs"]["cfg"] = cfg
    workflow["9"]["inputs"]["frame_rate"] = fps

    try:
        result = _post_json("/prompt", {"prompt": workflow})
    except urllib.error.URLError as e:
        return (
            f"Could not reach ComfyUI at {COMFYUI_URL}: {e}\n"
            "Make sure ComfyUI is running (start the ComfyUI app in Pinokio)."
        )
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        return f"ComfyUI rejected the job (HTTP {e.code}): {body}"

    prompt_id = result.get("prompt_id")
    if not prompt_id:
        return f"ComfyUI did not return a prompt_id: {result}"

    return (
        f"Job submitted with seed={seed}. prompt_id={prompt_id}\n"
        f"Call check_video_status(\"{prompt_id}\") to poll for completion "
        "(generation can take several minutes on consumer GPUs)."
    )


@mcp.tool()
def check_video_status(prompt_id: str) -> str:
    """Check progress of a ComfyUI job and return download links once it's done.

    Args:
        prompt_id: The id returned by generate_video.
    """
    try:
        history = _get_json(f"/history/{prompt_id}")
    except urllib.error.URLError as e:
        return f"Could not reach ComfyUI at {COMFYUI_URL}: {e}"

    if prompt_id not in history:
        try:
            queue = _get_json("/queue")
        except urllib.error.URLError as e:
            return f"Job not in history yet, and could not check queue: {e}"

        running = [item[1] for item in queue.get("queue_running", [])]
        pending_ids = [item[1] for item in queue.get("queue_pending", [])]
        if prompt_id in running:
            return "status: running"
        if prompt_id in pending_ids:
            return f"status: queued (position {pending_ids.index(prompt_id) + 1})"
        return "status: unknown (not found in history or queue)"

    entry = history[prompt_id]
    status = entry.get("status", {})
    if status.get("status_str") == "error":
        return f"status: error\n{json.dumps(status, indent=2)}"

    files = []
    for node_output in entry.get("outputs", {}).values():
        for key in ("gifs", "videos", "images"):
            files.extend(node_output.get(key, []))

    if not files:
        return "status: completed, but no output files were found"

    lines = ["status: completed"]
    for f in files:
        filename = f.get("filename")
        subfolder = f.get("subfolder", "")
        ftype = f.get("type", "output")
        rel = f"{subfolder}/{filename}" if subfolder else filename
        url = (
            f"{COMFYUI_URL}/view?"
            f"filename={urllib.parse.quote(filename)}"
            f"&subfolder={urllib.parse.quote(subfolder)}"
            f"&type={ftype}"
        )
        lines.append(f"  - {rel}\n    {url}")
    return "\n".join(lines)


@mcp.tool()
def download_video(prompt_id: str) -> str:
    """Download the finished output(s) of a completed job to local disk.

    Args:
        prompt_id: The id returned by generate_video. The job must already be
            "completed" (check with check_video_status first).

    Returns:
        Local file path(s) of the downloaded video(s).
    """
    try:
        history = _get_json(f"/history/{prompt_id}")
    except urllib.error.URLError as e:
        return f"Could not reach ComfyUI at {COMFYUI_URL}: {e}"

    if prompt_id not in history:
        return "Job not found in history yet. Check status with check_video_status first."

    files = []
    for node_output in history[prompt_id].get("outputs", {}).values():
        for key in ("gifs", "videos", "images"):
            files.extend(node_output.get(key, []))

    if not files:
        return "No output files found for this job yet."

    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved = []
    for f in files:
        filename = f.get("filename")
        subfolder = f.get("subfolder", "")
        ftype = f.get("type", "output")
        url = (
            f"{COMFYUI_URL}/view?"
            f"filename={urllib.parse.quote(filename)}"
            f"&subfolder={urllib.parse.quote(subfolder)}"
            f"&type={ftype}"
        )
        dest = DOWNLOAD_DIR / filename
        try:
            with urllib.request.urlopen(url, timeout=120) as resp, open(dest, "wb") as out:
                out.write(resp.read())
        except (urllib.error.URLError, urllib.error.HTTPError) as e:
            return f"Failed to download {filename}: {e}"
        saved.append(str(dest))

    return "Downloaded:\n" + "\n".join(f"  - {p}" for p in saved)


@mcp.tool()
def list_models() -> str:
    """List model files ComfyUI can currently see (diffusion models, CLIP, VAE)."""
    folders = ["diffusion_models", "unet", "checkpoints", "clip", "vae"]
    info = {}
    for folder in folders:
        try:
            info[folder] = _get_json(f"/models/{folder}")
        except urllib.error.HTTPError as e:
            info[folder] = f"HTTP {e.code}"
        except urllib.error.URLError as e:
            return f"Could not reach ComfyUI at {COMFYUI_URL}: {e}"
    return json.dumps(info, indent=2)


if __name__ == "__main__":
    mcp.run()
