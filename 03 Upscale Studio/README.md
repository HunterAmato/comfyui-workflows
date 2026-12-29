# Upscale Studio

One graph that restores and upscales a still or a video. Switch a lane on, load the source, run.

It uses SeedVR2, which restores detail in a single sampling step. It is a generative finishing pass: it synthesizes plausible detail rather than reconstructing exact missing information.

| Lane | In | Out | Extras |
| --- | --- | --- | --- |
| IMAGE | Any still, with or without transparency | PNG | Before / after slider |
| VIDEO | Any clip | ProRes MOV with the source audio | Trim, time-chunking for long clips, optional FILM frame interpolation |

![Visual demonstration](preview.jpg)

*A compressed portrait and its 2× generative enhancement, shown at matching display size.*

## Status

Runs end to end in both lanes.

- **Stills:** 384 x 672 to 768 x 1344 in 8 seconds.
- **Video:** 49 frames at 480 x 270 to 97 frames at 960 x 540, with frame interpolation doubling 25 fps to 50, in 33 seconds. ProRes MOV out, source audio kept.
- Loads with no missing nodes, the frontend's API export matches the intended value of every input in both lanes (19 and 36 nodes), and ComfyUI's server-side validation reports no type or wiring errors.
- Not yet measured: 4K stills, clips longer than a few seconds, and peak VRAM.

Tested on 23 December 2026 on an RTX 4070 Ti SUPER (16 GB), ComfyUI 0.49.3, frontend 1.61.21. Times include loading the models and come from draft settings, so read them as orders of magnitude.

## Files

| File | Use |
| --- | --- |
| `Upscale Studio.json` | Drag onto the ComfyUI canvas |
| `Upscale Studio - image lane (API).json` | API format with the IMAGE lane live |
| `Upscale Studio - video lane (API).json` | API format with the VIDEO lane live |
| `controls.json` | Every control, seed and output by node id, for scripts and agents |
| `canvas-map.jpg` | A map of the canvas, rendered from the JSON |

## Models

ComfyUI offers these downloads when you open the workflow (Workflow Overview, Issues). Read each model's license on its page before commercial use.

| File | Folder | Lane | Source |
| --- | --- | --- | --- |
| `seedvr2_3b_int8_convrot.safetensors` (3.2 GiB) | `models/diffusion_models` | Both | [Comfy-Org/SeedVR2](https://huggingface.co/Comfy-Org/SeedVR2) |
| `seedvr2_ema_vae_fp16.safetensors` (478 MiB) | `models/vae` | Both | [Comfy-Org/SeedVR2](https://huggingface.co/Comfy-Org/SeedVR2) |
| `film_net_fp16.safetensors` (66 MiB) | `models/frame_interpolation` | Video | [Comfy-Org/frame_interpolation](https://huggingface.co/Comfy-Org/frame_interpolation) |

## Custom nodes

Core ComfyUI 0.49 or later, plus one pack:

- [rgthree-comfy](https://github.com/rgthree/rgthree-comfy): Fast Groups Muter (the lane selector), Image Comparer, Power Lora Loader.

SeedVR2, frame interpolation, video trim and ProRes export are all core nodes. No SeedVR2 custom node pack is needed.

## Use it

1. **Lane selector**: switch on IMAGE or VIDEO. The other lane is muted.
2. Load the source in that lane.
3. Set **Upscale factor**. 2 doubles each side. The lane's **Cap the long side** wins if the result would be larger (4096 for stills, 1920 for video by default).
4. Run.

Video only:

- **Trim the clip?** Restore a few seconds first. It tells you what the whole clip will look like.
- **Split long clips in time** restores the clip in chunks sized to your free VRAM. Leave it on unless the clip is short.
- **Frame rate multiplier**: 1 leaves the motion alone. 2 doubles the frame rate with FILM, for example 24 to 48.
- **Save video** writes ProRes in a MOV, which drops into Premiere or Resolve with no recode. Set it to mp4 for H.264.

Outputs land in `output/upscale-studio/`.

## How it is built

![Canvas map](canvas-map.jpg)

*The canvas. Groups run left to right in the order the data flows.*

Both lanes follow ComfyUI's own SeedVR2 templates, laid out flat so every step is visible.

1. **Target size.** One expression takes the smaller of the upscale factor and the cap, and the source is resized with lanczos.
2. **Restore.** Pre-process, encode, one sampling step at cfg 1 (euler, simple), decode.
3. **Color match.** The post-process node pulls the result back to the colors of the resized source. `lab` is the default; `wavelet` keeps more new fine detail; `none` leaves the model's output alone.
4. **Video only.** The latent is split into chunks and joined again, both behind one switch. FILM interpolation runs after the restore, on finished frames, behind a second switch that also sets the output frame rate.
5. **Export.** Video is rebuilt with the source audio, bit depth and color space.

## Built for 16 GB

Most people running ComfyUI locally have a 12 or 16 GB card, so that is the budget.

- The 3B int8 model is about 3 GiB on disk.
- Video is capped at 1920 on the long side by default and restored in chunks. Raise the cap with more VRAM.
- Interpolation and restoration never share memory: one finishes before the other starts.
- One lane runs at a time.

## Limits

- Stills are encoded and decoded in one piece. Very large targets may need a lower cap on a 16 GB card.
- SeedVR2 is a restorer. It will not add detail that contradicts the source, and it will not fix a bad edit.
- Heavy compression artifacts can be sharpened along with the picture. Try `wavelet` or a smaller factor.
- No deflicker stage. ComfyUI's core deflicker needs an optical-flow model, which was left out to keep the download small.

## Drive it from a script or an agent

Everything a person sets on the canvas is listed in [`controls.json`](controls.json) by node id, with its type and default, for each API export in this folder. [`pilot.py`](../pilot.py) at the repository root reads it; [`PILOT.md`](../PILOT.md) has usage guidance.

```
python pilot.py list "03 Upscale Studio/Upscale Studio - image lane (API).json"
python pilot.py run  "03 Upscale Studio/Upscale Studio - image lane (API).json" -s "Source image=small.png" -s "Upscale factor=2"
```

Notes for whoever is piloting:

- Two exports: image lane and video lane. **Upscale factor** is the only control most runs need.
- SeedVR2 restores as it enlarges. On a very small face it changes the look a little: compare at 100% before delivering.

**Upscale Studio - image lane (API).json**

| Control | Type | Default |
| --- | --- | --- |
| Upscale factor | float | `2` |
| Seed | int | `20261223` |
| Source image | image file | `your_image.png` |
| Cap the long side at (px), image | int | `4096` |

Outputs: `output/upscale-studio/still`.

**Upscale Studio - video lane (API).json**

| Control | Type | Default |
| --- | --- | --- |
| Upscale factor | float | `2` |
| Seed | int | `20261223` |
| Source video | video file | `your_clip.mp4` |
| Trim the clip? | bool | `false` |
| Trim: start (seconds) | float | `0` |
| Trim: length (seconds) | float | `4` |
| Cap the long side at (px), video | int | `1920` |
| Split long clips in time (lower VRAM) | bool | `true` |
| Frame rate multiplier (1 = off) | int | `1` |

Outputs: `output/upscale-studio/video`.


## Credit

Workflow design and direction by Hunter Amato, Amato Consulting ([amatoconsulting.ai](https://amatoconsulting.ai)); implemented and tested with AI coding agents under his direction. Source-available for noncommercial use under the [PolyForm Noncommercial License 1.0.0](../LICENSE); commercial use needs a license from Amato Consulting. The models and node packs keep their own licenses. The restore settings come from ComfyUI's `utility_seedvr2_3b_int8_upscale_image` and `_video` templates, and the interpolation stage from `utility_video_frame_interpolation`.
