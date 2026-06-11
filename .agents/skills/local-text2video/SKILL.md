---
version: 0.1.0
name: local-text2video
description: |
  Generate text-to-video clips on the user's own GPU via a local ComfyUI
  + HunyuanVideo (FP8) instance, reached through the `comfyui-local` MCP
  server. Use when: "generate a video locally", "use my GPU", "free
  video generation", "run it on ComfyUI/Pinokio", or whenever the user
  wants video output without spending Higgsfield credits.
  For prompt quality, pairs with cinema-worldbuilder-pro-2.0: that skill's
  locked Scene & Mood / Movement / Last Frame / World Plate / Sound Bed /
  Capture Realism structure is condensed into a single descriptive
  paragraph here (HunyuanVideo has no `@imageN` reference system and a
  single CLIP-L + LLaVA text encoder, so keep prompts as one flowing
  natural-language paragraph, not labeled blocks).
  NOT for: cloud generation with Higgsfield models (use
  higgsfield-generate), Soul/identity training (use higgsfield-soul-id).
argument-hint: "[prompt or scene description]"
allowed-tools: mcp__comfyui-local__generate_video, mcp__comfyui-local__check_video_status, mcp__comfyui-local__download_video, mcp__comfyui-local__list_models, Bash
---

# Local Text-to-Video (ComfyUI + HunyuanVideo)

Free, local, GPU-based text-to-video. Wraps the `comfyui-local` MCP server, which
talks to a ComfyUI instance the user runs via Pinokio. Setup details:
`local-video/README.md` in this repo.

## Step 0 — Bootstrap

1. Call `list_models`. If it returns "Could not reach ComfyUI", tell the user to
   start the ComfyUI app in Pinokio (see `local-video/README.md`) and stop here.
2. If `list_models` succeeds but `diffusion_models`/`unet` and `clip`/`vae` look empty,
   the HunyuanVideo files aren't downloaded yet — point the user at the model table in
   `local-video/README.md`.

## UX Rules

1. Be concise. Don't dump raw JSON or `prompt_id`s into chat unless useful for
   debugging.
2. Detect the user's language and reply in it. Keep the actual video prompt in
   English (HunyuanVideo's text encoders are English-trained).
3. Don't pre-ask about resolution/length/steps — pick sane defaults (848x480,
   ~2.5s/61 frames, 24fps, 30 steps) and mention them once you deliver.
4. Generation takes minutes. Submit, then poll `check_video_status` in the
   background (e.g. loop with short waits) rather than asking the user to wait
   synchronously for each check.
5. When done, call `download_video` and deliver the local file to the user (e.g. via
   SendUserFile if available), not just a `127.0.0.1` URL — that URL is only reachable
   on the user's own machine if Claude Code itself runs there.

## Crafting the prompt

HunyuanVideo prompts are a **single flowing paragraph**, not labeled blocks. If
`cinema-worldbuilder-pro-2.0` is available and the user wants cinematic quality, reuse
its thinking but flatten the result:

1. Pick a cinema mode (M1-M5) per that skill's mode-select table for tone/camera
   grammar.
2. Mentally fill the locked blocks (Scene & Mood, Movement, World Plate, Sound Bed,
   Capture Realism, Camera Capture) — but instead of labeling them, weave them into one
   continuous paragraph in this order: subject + setting -> action/movement -> camera
   behavior -> lighting/atmosphere -> lens/film-stock/grade. Keep diegetic-sound
   descriptions out (HunyuanVideo is silent/video-only).
3. Apply the same "positive lock" instinct (describe what IS happening/visible, not
   what to avoid) — HunyuanVideo, like Seedance, responds better to positive framing.
4. Target 40-80 words. HunyuanVideo prompts are much shorter than the
   280-400 word Seedance format — long prompts dilute adherence.
5. No on-screen text/captions requests, no real brand/character names.

If `cinema-worldbuilder-pro-2.0` isn't relevant (quick/simple request), just write a
clear, concrete, single-paragraph description directly.

## Workflow

1. Craft the prompt (see above). Confirm scene briefly if the request was vague.
2. Call `generate_video(prompt=..., negative_prompt=..., width=848, height=480,
   num_frames=61, fps=24, steps=30, cfg=6.0)`. Adjust `num_frames` for length
   (`(num_frames - 1) % 4 == 0`: 21≈0.9s, 41≈1.7s, 61≈2.5s, 81≈3.4s @ 24fps) and
   width/height for aspect ratio (multiples of 16).
3. Poll `check_video_status(prompt_id)` until `status: completed` (or `error`).
4. Call `download_video(prompt_id)` to save the MP4 locally.
5. Deliver the file to the user.

## Errors

- **"Could not reach ComfyUI"** — ComfyUI isn't running; point to
  `local-video/README.md` step 4.
- **HTTP 400 from generate_video** — usually a missing model or custom node
  (`VHS_VideoCombine`); check the ComfyUI log in Pinokio.
- **`status: error`** — print the returned error JSON; common cause is VRAM
  exhaustion — suggest lowering `width`/`height`/`num_frames`.
