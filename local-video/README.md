# Local Text-to-Video (ComfyUI + HunyuanVideo, free, runs on your GPU)

This sets up a fully local, no-cost text-to-video pipeline:

```
Claude Code  <--MCP-->  comfyui_server.py  <--HTTP-->  ComfyUI (run via Pinokio)  -->  HunyuanVideo (FP8)
```

Once set up, just ask Claude Code to generate a video and it will submit the job to your
local GPU through ComfyUI.

## Requirements

- NVIDIA GPU with **>= 12 GB VRAM** (FP8 HunyuanVideo). 16GB+ recommended for 720p.
- ~30 GB free disk space for models.
- Python 3.10+ on the machine running Claude Code (same machine as ComfyUI, or one that
  can reach it over HTTP).

## 1. Install Pinokio

Pinokio is a one-click installer/launcher for local AI apps.

1. Download from https://pinokio.computer and install it.
2. Open Pinokio, go to the **Discover/Community** tab, search for **"ComfyUI"**, and
   install it. This sets up ComfyUI plus a Python venv automatically.

## 2. Install the required custom node (VideoHelperSuite)

The workflow uses `VHS_VideoCombine` to write an MP4. Easiest way: run `setup.sh` with
the path to the ComfyUI folder Pinokio created — it clones the node for you:

```bash
./setup.sh ~/pinokio/api/comfy.git/app/ComfyUI   # adjust to your actual path
```

(Start ComfyUI once via Pinokio first, so the folder structure exists.)

Alternatively, do it by hand:

1. In ComfyUI, install **ComfyUI-Manager** if it's not already bundled (Pinokio's
   ComfyUI install usually includes it).
2. Open the Manager -> "Install Custom Nodes" -> search for
   **"ComfyUI-VideoHelperSuite"** -> install -> restart ComfyUI.

Or clone it manually into `ComfyUI/custom_nodes/`:

```bash
git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git
```

## 3. Download the HunyuanVideo models

Place these files in your ComfyUI install (paths relative to the `ComfyUI/` folder
that Pinokio created):

| File | Goes in | Source path on Hugging Face |
|---|---|---|
| `hunyuan_video_t2v_720p_bf16.safetensors` | `models/diffusion_models/` | `split_files/diffusion_models/` |
| `llava_llama3_fp8_scaled.safetensors` | `models/clip/` | `split_files/text_encoders/` |
| `clip_l.safetensors` | `models/clip/` | `split_files/text_encoders/` |
| `hunyuan_video_vae_bf16.safetensors` | `models/vae/` | `split_files/vae/` |

All four files are in **`Comfy-Org/HunyuanVideo_repackaged`** on Hugging Face
(https://huggingface.co/Comfy-Org/HunyuanVideo_repackaged). Download each file from its
`split_files/...` path in that repo and place it in the corresponding `models/...`
folder of your ComfyUI install (text encoder files both go into `models/clip/`). The
workflow loads the `bf16` diffusion model with
`weight_dtype: fp8_e4m3fn` (set in `workflows/hunyuan_text2video_fp8.json`), so ComfyUI
quantizes it to FP8 on load — no separate FP8 checkpoint download needed, and VRAM use
drops to roughly 12-16 GB.

## 4. Start ComfyUI

In Pinokio, open the ComfyUI app and click **Start**. By default it serves the API at:

```
http://127.0.0.1:8188
```

Leave this running in the background.

## 5. Install the MCP server's Python dependency

Already done if you ran `setup.sh` in step 2. Otherwise:

```bash
cd /home/user/amd/local-video/mcp
pip install -r requirements.txt
```

## 6. Register the MCP server with Claude Code

A `.mcp.json` is already committed at the repo root pointing Claude Code at
`local-video/mcp/comfyui_server.py` with `COMFYUI_URL=http://127.0.0.1:8188`.

If ComfyUI runs on a different host/port (e.g. a separate machine on your LAN), edit
`.mcp.json` and change the `COMFYUI_URL` value, e.g. `http://192.168.1.50:8188`.

Restart Claude Code (or run `claude mcp list`) so it picks up the new server. You should
see `comfyui-local` listed with four tools: `generate_video`, `check_video_status`,
`download_video`, `list_models`.

For best results, also use the **`local-text2video`** project skill
(`.agents/skills/local-text2video/SKILL.md`) — it knows how to craft good HunyuanVideo
prompts (optionally borrowing cinema framing from `cinema-worldbuilder-pro-2.0`) and
runs the full generate -> poll -> download flow.

## 7. Generate a video

Just ask, e.g.:

> Generate a local video of a fox running through a snowy forest using comfyui-local.

Claude will call `generate_video(prompt=...)`, get back a `prompt_id`, poll with
`check_video_status(prompt_id)` until `status: completed`, then call
`download_video(prompt_id)` to save the MP4 to disk (default
`~/local-video-outputs/`, override with the `LOCAL_VIDEO_OUTPUT_DIR` env var in
`.mcp.json`).

### Tuning

`generate_video` parameters (all optional):

- `width` / `height` — default `848x480`. Multiples of 16. Higher = more VRAM/time.
- `num_frames` — default `61` (~2.5s @ 24fps). Must satisfy `(num_frames - 1) % 4 == 0`
  (valid: 21, 41, 61, 81, ...).
- `fps` — output frame rate, default `24`.
- `steps` / `cfg` — sampler quality knobs, defaults `30` / `6.0`.
- `seed` — set for reproducibility, default random.

A 61-frame 848x480 clip at 30 steps takes roughly 5-15 minutes on a 16-24GB consumer GPU
(RTX 3090/4080/4090 class). Lower resolution/frames/steps for faster iteration.

## Troubleshooting

- **"Could not reach ComfyUI"** — make sure the ComfyUI app is running in Pinokio and
  `COMFYUI_URL` in `.mcp.json` matches the address shown in the Pinokio app window.
- **HTTP 400 from `/prompt`** — usually a missing model file or custom node. Check the
  ComfyUI terminal/log in Pinokio for the exact missing node/model name.
- **Out of memory** — lower `width`/`height`/`num_frames`, or switch
  `weight_dtype` in `workflows/hunyuan_text2video_fp8.json` to `fp8_e5m2` (slightly
  different quality/speed tradeoff), or reduce to a 12GB-friendly resolution like
  `640x368`.
- **Generation is very slow / CPU only** — verify Pinokio's ComfyUI is using your GPU
  (check the startup log for CUDA device detection).

## Swapping in other models later

The MCP server (`mcp/comfyui_server.py`) just loads
`workflows/hunyuan_text2video_fp8.json`, fills in prompt/size/seed/etc., and posts it to
`/prompt`. To use a different model (e.g. Wan 2.2, LTX-Video), export a working workflow
from the ComfyUI UI as "API format", drop it in `workflows/`, point
`WORKFLOW_PATH` in `comfyui_server.py` at the new file, and adjust the node-id field
mapping in `generate_video` to match the new workflow's node IDs.
