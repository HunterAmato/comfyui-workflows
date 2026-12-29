# Ad Resizer

Turn one ad into every placement: 16:9 to 9:16, 9:16 to 16:9, 1:1, 4:5 and more, for stills and for video.

The framing is math, not a guess. SAM 3.1 finds the subject, then one scale, one crop window and four pads are computed. Only the missing canvas is generated, and the source pixels are laid back over the result at the output size.

| Reframe | What happens | When to use it |
| --- | --- | --- |
| ON | The shot size is held. A close-up stays a close-up and the subject keeps its place in the frame. The excess is cropped; canvas is generated only if the subject would not fit | Most 16:9 to 9:16 work |
| OFF | The shot loosens. The source is cropped part of the way, framed on the subject, and the rest of the canvas is generated. *Crop amount* sets the split | When the new format should show more of the scene |

![Visual demonstration](preview.jpg)

*A vertical travel image expanded to widescreen using the image lane.*

## Status

Runs end to end in both lanes.

- **Stills:** a 768 x 1344 portrait to 16:9 at 1024 wide took 10 to 50 seconds, with Reframe on and off.
- **Video:** a 49-frame 960 x 540 clip to 9:16 took about 2 minutes, with the processing short side at 512.
- **Two faults found in testing and fixed.** With Reframe off, the crop cut off the subject's head: a vertical crop can no longer start below the top of the subject. The default fill prompt said "no new people", which made the model add people: it now describes empty surroundings.
- **The video seam, found and fixed (24 December).** The video lane showed a line where new canvas met source, with a tint beside it: a warm step in a sky, a pink band on a wall. The cause was the blend, not the model. Lightricks' example blends each stage's result into the *plate*, the frame with the area to generate painted key green. A Laplacian pyramid blend splits both pictures into frequency bands, and the bands of a hard green edge only cancel out if the green side is kept. It is not, so its opposite color was left behind as a halo on the source side. The final composite then pasted the source back through a narrow feather, on top of that halo. Now each stage's blend runs against the clean source frames with the generated picture already pasted into the new canvas, so neither picture contains green or gray. That removed the tint. It did not remove the seam: see the next point.
- The framing math was tested outside ComfyUI on 20,000 random cases: pads are never negative, crop plus pads always equals the output size exactly, an axis is cropped or padded and never both, and the top of the subject is never cropped.
- **The rest of the seam (24 December, second pass).** With the tint gone, three smaller things still let the eye find the join. Each was measured against the source itself, at full size, before it was changed.
  - *A soft strip inside the source.* The source's fine detail, measured in 20-pixel steps inward from the join, was at 60% of its true level for the first 90 pixels: that strip was the model's upscaled copy of the source, kept there to hide the join. Now the true source pixels go back in right up to the join (97 to 100% from the first step on), and the join is hidden by frequency instead of by distance: detail from the source, broad tone from the blended result (a wavelet split).
  - *A change of texture.* The video model invented the new canvas at half resolution, so a tiled wall or wallpaper leaving the frame came back coarser, and that reads as a seam however good the edge is. Now Qwen-Image paints the first frame at full detail, and LTX starts both stages from it. Tested at processing size 1088: the new canvas beside the join went from about 80% of the source's detail to 100% on one clip, tiles continued as tiles on the other, and frame-to-frame shimmer in the new canvas fell to a sixth.
  - *A picture one percent too large.* Snapping to a multiple of 64 by scale-and-crop cannot be undone by a resize, so the result came back about 1% larger around its center than the canvas it was laid over: a few pixels of offset at the joins. The snap is now a stretch, which is undone exactly.
- Loads with no missing nodes, the frontend's API export matches the intended value of every input in both lanes (67 and 139 nodes), and ComfyUI's server-side validation reports no type or wiring errors.
- **The shipped defaults, run from a cold start** (49 frames, processing size 768, first frame painted, 1920 x 1080 and 1080 x 1920 out): 2 minutes 38 seconds (9:16 to 16:9) and 2 minutes 16 seconds (16:9 to 9:16). Free system memory fell from 73 GB to 27 GB at the lowest point, so the run needs about 46 GB.
- **What did not fit.** 97 frames with the painted first frame ran the test machine out of memory twice, at processing size 1088 and at 768 (about 72 GB free at the start; a guard stopped both runs). The two models take turns in VRAM, but both stay in system memory for the whole run. That is why *Max frames* ships at 49, and why the painted first frame has a switch. 97 frames with the switch off ran in 2 minutes 49 seconds.
- The numbers behind "After" in the second pass, at the shipped defaults: source detail next to the join 0.69 to 0.99 of true in the first 20 pixels and 0.94 to 1.00 after that (it was 0.60 for 90 pixels); new canvas at 60% of the source's detail on the tiled wall and 115% on the wallpapered room.

Tested on 23 and 24 December 2026 on an RTX 4070 Ti SUPER (16 GB), ComfyUI 0.49.3, frontend 1.61.21. Times include loading the models.

## Files

| File | Use |
| --- | --- |
| `Ad Resizer.json` | Drag onto the ComfyUI canvas |
| `Ad Resizer - image lane (API).json` | API format with the IMAGE lane live |
| `Ad Resizer - video lane (API).json` | API format with the VIDEO lane live |
| `controls.json` | Every control, seed and output by node id, for scripts and agents |
| `canvas-map.jpg` | A map of the canvas, rendered from the JSON |

## Models

ComfyUI offers these downloads when you open the workflow (Workflow Overview, Issues). The IMAGE lane needs only the rows marked Image or Both. The VIDEO lane needs all of them: it paints its first frame with the still model. Read each model's license on its page before commercial use.

| File | Folder | Lane | Source |
| --- | --- | --- | --- |
| `sam3.1_multiplex_fp16.safetensors` (1.6 GiB) | `models/checkpoints` | Both | [Comfy-Org/sam3.1](https://huggingface.co/Comfy-Org/sam3.1) |
| `qwen_image_fp8_e4m3fn.safetensors` (19 GiB) | `models/diffusion_models` | Both | [Comfy-Org/Qwen-Image_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI) |
| `qwen_2.5_vl_7b_fp8_scaled.safetensors` | `models/text_encoders` | Both | [Comfy-Org/Qwen-Image_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI) |
| `qwen_image_vae.safetensors` | `models/vae` | Both | [Comfy-Org/Qwen-Image_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI) |
| `Qwen-Image-InstantX-ControlNet-Inpainting.safetensors` (3.9 GiB) | `models/controlnet` | Both | [Comfy-Org/Qwen-Image-InstantX-ControlNets](https://huggingface.co/Comfy-Org/Qwen-Image-InstantX-ControlNets) |
| `Qwen-Image-Lightning-4steps-V1.0.safetensors` (1.6 GiB) | `models/loras` | Both | [lightx2v/Qwen-Image-Lightning](https://huggingface.co/lightx2v/Qwen-Image-Lightning) |
| `ltx-2.3-22b-dev-fp8.safetensors` | `models/checkpoints` | Video | [Lightricks/LTX-2.3-fp8](https://huggingface.co/Lightricks/LTX-2.3-fp8) |
| `gemma_3_12B_it_fp4_mixed.safetensors` | `models/text_encoders` | Video | [Comfy-Org/ltx-2](https://huggingface.co/Comfy-Org/ltx-2) |
| `ltx_2.3_22b_distilled_1.1_lora_dynamic_fro09_avg_rank_111_bf16.safetensors` (2.6 GiB) | `models/loras` | Video | [Comfy-Org/ltx-2.3](https://huggingface.co/Comfy-Org/ltx-2.3) |
| `ltx-2.3-22b-ic-lora-in-outpainting-0.9.safetensors` (1.2 GiB) | `models/loras` | Video | [Lightricks/LTX-2.3-22b-IC-LoRA-In-Outpainting](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-In-Outpainting). Gated: sign in to Hugging Face and accept its license first |

The still pass uses the original Qwen-Image, not 2512, because the inpainting ControlNet was trained on it.

## Custom nodes

Core ComfyUI 0.49 or later, plus three packs:

- [rgthree-comfy](https://github.com/rgthree/rgthree-comfy): Fast Groups Muter (the lane selector), Any Switch, Power Lora Loader.
- [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes): Bbox To Int, Grow Mask With Blur.

The wavelet split is core ComfyUI (Color Transfer, method *wavelet*).
- [ComfyUI-LTXVideo](https://github.com/Lightricks/ComfyUI-LTXVideo): video lane only.

## Use it

1. **Lane selector**: switch on IMAGE or VIDEO. The other lane is muted.
2. Load the source in that lane.
3. Set **Target ratio** and **Output long side**. 1920 gives 1080 x 1920 for 9:16.
4. Set **Reframe**, and **Crop amount** if it is off (0 keeps the whole source, 1 is a pure crop).
   - **Subject focus** says which part of the subject the framing follows: 0 is its top, 0.5 its center. The default 0.35 sits on a person's face. Whatever the setting, a vertical crop never starts below the top of the subject, so it cannot cut off a head.
5. Write one sentence in **Scene description** about the whole picture.
6. Run, and look at **Framing preview** first. Gray is what will be generated.

To inpaint in the same pass (IMAGE lane), right-click **Source image**, open the Mask Editor and paint over anything that should go, such as a caption that no longer fits.

Outputs land in `output/ad-resizer/` at the exact output size. Video keeps the source audio.

## How it is built

![Canvas map](canvas-map.jpg)

*The canvas. Groups run left to right in the order the data flows.*

On the canvas, the two generation blocks of the video lane are subgraphs: **Paint the first frame (Qwen-Image)** (22 nodes) and **Carry it through the clip (LTX-2.3, two stages)** (31 nodes). Double-click one to open it; its groups are still inside. The first frame's own LoRA stack (**Your LoRAs (optional, first frame)**) is inside the first one. The top level keeps what a person sets or should see: the controls, the subject search, the framing math, the models, the plate and the composite. The subgraphs were made by ComfyUI's own "convert to subgraph", and the packed build's API export was checked against the flat build's: the same nodes, the same values and the same wiring.

1. **Find the subject.** SAM 3.1 detects the named subject on the first frame and returns its box. With detection off, the frame center is used.
2. **Framing math.** Fifteen small expression nodes compute the output size, one scale for the source, the crop window, and the four pads. Reframe ON scales the source so the subject fills the same share of the frame height, then keeps the subject at the same relative position. Reframe OFF blends between fitting the whole source and filling the canvas.
3. **Canvas.** The source is scaled, cropped and padded with core nodes. The pad mask, plus anything painted in the Mask Editor, becomes the fill mask.
4. **IMAGE lane.** Qwen-Image with the InstantX inpainting ControlNet, following ComfyUI's own outpainting template: sampling shift 3.1, the 4-step Lightning LoRA, cfg 1, euler and simple. It generates at *Working long side* and the result is composited at the output size.
5. **VIDEO lane, first frame.** The same Qwen-Image pass paints the new canvas of frame 1 at full detail. A still model is better at continuing a texture than a video model working at half resolution, and one frame costs seconds.
6. **VIDEO lane, the clip.** LTX-2.3 with the in/outpainting IC-LoRA in two stages, following Lightricks' distilled outpainting example: half resolution (8 steps), blend, upscale, full resolution (2 steps), blend. Four changes from the example:
   - Both stages start from the painted first frame (held at 0.7, then 1.0), so the model carries a finished picture through time and does not have to invent one. A lazy switch sits in front of each: with **Paint the first frame** off, the still model is never asked for the frame and never loads.
   - The fill mask is made hard and grown 4 pixels into the source, so the line of mixed pixels that resizing leaves at the pad, and any dark border the clip carries, is generated and never shown to the model as picture.
   - Each blend runs against the clean source frames with the new canvas pasted in, not against the green-keyed plate (see Status).
   - The frames are stretched to a multiple of 64, not scaled and cropped, so the result lines up with the canvas to the pixel when it is scaled back.
7. **Composite.** Stills: source pixels are kept and only the fill mask area comes from the model, through a soft edge. Video: the true source pixels are laid back over the result to within a few pixels of the join, then the picture is split by frequency. Fine detail comes from that composite, broad tone from the blended result, whose tone is continuous across the join. The source stays sharp to its edge, and there is no step in tone for the eye to find. Away from the join the output is the source.

## Built for 16 GB

Most people running ComfyUI locally have a 12 or 16 GB card, so that is the budget.

- The IMAGE lane loads only the still model. The VIDEO lane loads the still model for one frame, then the video model: one after the other in VRAM.
- Stills generate at 1536 on the long side with fp8 weights and four steps, then composite at full size.
- Video samples at half resolution before refining and decodes in tiles.
- **System memory is the real limit.** Every step holds the whole clip uncompressed, and the still model adds about 30 GB that stays for the run. *Max frames* ships at 49 (two seconds) for that reason: about 46 GB. For a longer pass or a smaller machine, switch **Paint the first frame with Qwen-Image** off. The still model then never loads, and LTX invents the canvas alone: softer, and a patterned surface may change at the join.
- *Processing short side* is 768. 1088 matches a 1080 output: about a tenth more detail in the new canvas, for twice the time and more memory.
- When a video reframe is a pure crop, the fill branch is skipped and no model loads.

## Limits

- The subject box comes from the first frame. For a subject that crosses the frame, lower *Subject margin* or turn *Reframe* off.
- SAM returns one box per object and the first is used. For a two-shot, name the pair in *Subject* or turn detection off.
- If SAM finds nothing, the run stops at *Subject box*. Change *Subject* or turn *Detect subject* off.
- New canvas is invented. The still model sets what it shows and the video model keeps it there. A wall of small tiles will continue as tiles, not as the same tiles.
- The first two or three frames of new canvas are a touch crisper than the rest: the painted still settling into video.
- The video model renders a shade darker and warmer than most footage. The new canvas carries that tone, and the wavelet split eases it into the source over the width of the blend.
- One window per pass: 49 frames with the painted first frame on the test machine. Cut longer spots into passes.
- 9:16 to 16:9 with Reframe ON generates about two thirds of the frame. That is the hardest case for any fill model.

## Drive it from a script or an agent

Everything a person sets on the canvas is listed in [`controls.json`](controls.json) by node id, with its type and default, for each API export in this folder. [`pilot.py`](../pilot.py) at the repository root reads it; [`PILOT.md`](../PILOT.md) has usage guidance.

```
python pilot.py list "02 Ad Resizer/Ad Resizer - image lane (API).json"
python pilot.py run  "02 Ad Resizer/Ad Resizer - image lane (API).json" -s "Source image=hero.png" -s "Scene description=A bright empty kitchen" --sweep "Target ratio=9:16|1:1|4:5"
```

Notes for whoever is piloting:

- Two exports: the image lane for stills, the video lane for clips. They share the framing controls.
- One ad to every placement is a sweep: `--sweep "Target ratio=9:16|1:1|4:5"`.
- **Scene description** names only what the new canvas should show. Writing "no people" adds people.
- Video is limited by system memory, not VRAM: the default 49 frames needed about 46 GB. For longer passes set `Paint the first frame with Qwen-Image=false`, and pass `--min-ram`.
- If SAM finds no subject the run fails at **Subject box**: change **Subject**, or set `Detect subject=false` to frame on the center.

**Ad Resizer - image lane (API).json**

| Control | Type | Default |
| --- | --- | --- |
| Source image | image file | `your_image.png` |
| Target ratio | choice: 9:16  vertical / 16:9  widescreen / 1:1  square / 4:5  portrait / 5:4 / 4:3 / 3:4 / 2:3 / 3:2 / 21:9  cinema | `9:16  vertical` |
| Output long side (px) | int | `1920` |
| Reframe (hold the shot size) | bool | `true` |
| Crop amount when Reframe is off (0 to 1) | float | `0.5` |
| Scene description | text | `Empty surroundings. The background continue...` |
| Subject (what to keep in frame) | text | `person` |
| Detect subject (off = frame on the center) | bool | `true` |
| Subject margin (share of the frame it may fill) | float | `0.9` |
| Subject focus, top to bottom (0 = top, 0.5 = center) | float | `0.35` |
| Working long side (px) | int | `1536` |

Seeds (`--seed N` moves them together): Generate the missing canvas (4 steps) `20261223`.

Outputs: `output/ad-resizer/still`.

**Ad Resizer - video lane (API).json**

| Control | Type | Default |
| --- | --- | --- |
| Source video | video file | `your_clip.mp4` |
| Max frames | int | `49` |
| Target ratio | choice: 9:16  vertical / 16:9  widescreen / 1:1  square / 4:5  portrait / 5:4 / 4:3 / 3:4 / 2:3 / 3:2 / 21:9  cinema | `9:16  vertical` |
| Output long side (px) | int | `1920` |
| Reframe (hold the shot size) | bool | `true` |
| Crop amount when Reframe is off (0 to 1) | float | `0.5` |
| Scene description | text | `Empty surroundings. The background continue...` |
| Subject (what to keep in frame) | text | `person` |
| Detect subject (off = frame on the center) | bool | `true` |
| Subject margin (share of the frame it may fill) | float | `0.9` |
| Subject focus, top to bottom (0 = top, 0.5 = center) | float | `0.35` |
| Processing short side (px) | int | `768` |
| Paint the first frame with Qwen-Image | bool | `true` |

Seeds (`--seed N` moves them together): Paint the first frame (4 steps) `20261223`, Seed, stage 1 `43`, Seed, stage 2 `42`.

Outputs: `output/ad-resizer/video`.


## Credit

Workflow design and direction by Hunter Amato, Amato Consulting ([amatoconsulting.ai](https://amatoconsulting.ai)); implemented and tested with AI coding agents under his direction. Source-available for noncommercial use under the [PolyForm Noncommercial License 1.0.0](../LICENSE); commercial use needs a license from Amato Consulting. The models and node packs keep their own licenses. The stills settings come from ComfyUI's `image_qwen_image_instantx_inpainting_controlnet` template and the video sampler settings from Lightricks' `LTX-2.3_ICLoRA_Outpaint_Two_Stage_Distilled` example.
