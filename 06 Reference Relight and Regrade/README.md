# Reference Relight & Regrade

Relight and regrade an image while aiming to preserve its composition and subject. Inspect results for incidental changes to fine details. Describe the light you want, or hand it a second image and let a vision model read the light off it. Four variants come back, each with a slider against the original.

![Visual demonstration](preview.jpg)

*The original scene and lighting reference, alongside a selected dusk variant.*

## Status

Runs end to end, with and without a reference image. It is a refactor of a workflow Hunter Amato uses in production.

- **Test:** four variants at the default 1 megapixel took 50 to 65 seconds, with and without a reference.
- **One fault found in testing and fixed.** At any size other than 1 megapixel the result came back re-framed, with the subject visibly larger. The cause and the fix are under "How it is built", step 5. After the fix, the tested example retained the source framing.
- **A second fault, found at the shipped defaults on 24 December and fixed.** With a reference image, the model did not just borrow its light: it replaced the base photo's background with the reference's, in four variants out of four when the task described the reference's light, and one in four when it did not. Making the reference smaller did not help. The reference is now blurred until nothing in it can be recognized before the model sees it, as an image and as a latent. It still carries where the light comes from and what color it is. Retest at 1 megapixel, a kitchen portrait against a neon street reference: four of four keep the kitchen, relit.
- **A third fault, found in the last check on 24 December and fixed: the reference did almost nothing unless you described it.** With a neon street as the reference and the default task text, all four variants came back sunlit. With "match the second image" they had a faint purple cast. Only with the light described in words did they take the reference's light. The words move the light; the blurred reference only tints it. So the workflow now does the describing: with the reference on, Qwen3-VL reads the sharp reference and fills in a short form (time, key light, second light, ambient, contrast), and that form is the brief. Two references, nothing typed: the neon street gave cyan and magenta light on a deep blue kitchen, a sunlit room gave warm amber light, and the kitchen stayed the kitchen in eight variants out of eight.
  - A free description did not work. The first version of the reader's prompt let it write a sentence, it wrote "wet pavement" and "rain-slicked", and the image model put a rainy street behind the subject four times out of four. A fill-in form leaves it only directions, hardness and color names to say.
- Loads with no missing nodes, the frontend's API export matches the intended value of every input in both setups (49 and 38 nodes), and ComfyUI's server-side validation reports no type or wiring errors.
- Not yet measured: peak VRAM.

Tested on 23 and 24 December 2026 on an RTX 4070 Ti SUPER (16 GB), ComfyUI 0.49.3, frontend 1.61.21. Times include loading the models.

## Files

| File | Use |
| --- | --- |
| `Reference Relight and Regrade.json` | Drag onto the ComfyUI canvas |
| `Reference Relight and Regrade - with reference (API).json` | API format with the reference on |
| `Reference Relight and Regrade - text only (API).json` | API format with the reference off |
| `controls.json` | Every control, seed and output by node id, for scripts and agents |
| `canvas-map.jpg` | A map of the canvas, rendered from the JSON |

## Models

| File | Folder | Source |
| --- | --- | --- |
| `qwen_image_edit_2511_fp8mixed.safetensors` | `models/diffusion_models` | [Comfy-Org/Qwen-Image-Edit_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image-Edit_ComfyUI) |
| `qwen_2.5_vl_7b_fp8_scaled.safetensors` | `models/text_encoders` | [Comfy-Org/Qwen-Image_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI) |
| `qwen_image_vae.safetensors` | `models/vae` | [Comfy-Org/Qwen-Image_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI) |
| `Qwen-Image-Edit-2511-Lightning-4steps-V1.0-fp32.safetensors` | `models/loras` | [lightx2v/Qwen-Image-Edit-2511-Lightning](https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning) |
| `qwen3vl_4b_fp8_scaled.safetensors` | `models/text_encoders` | [Comfy-Org/Qwen3-VL](https://huggingface.co/Comfy-Org/Qwen3-VL). Only loaded when the reference is on |

Read each model's license on its page before commercial use.

## Custom nodes

Core ComfyUI 0.49 or later, plus [rgthree-comfy](https://github.com/rgthree/rgthree-comfy): Fast Groups Muter (the on/off switch for the reference), Any Switch, Image Comparer, Power Lora Loader.

## Use it

1. **Base image**: the photo to relight.
2. **Relighting task**: the light and grade you want, in plain words.
3. **Lighting reference (OPTIONAL)**: switch the group on in **Optional parts** and load a frame whose light you want. A small vision model (Qwen3-VL 4B) reads that frame and writes the lighting brief; **What the reader wrote** shows it after the run. The Relighting task box is not used while the reference is on. To push the result, type into **Reference: extra direction** ("stronger from the right", "keep the face bright").
4. Run. Compare each variant against the base with its slider, and keep the ones you like from `output/relight/`.

Three knobs:

- **Reference size** is the influence knob. 0.5 MP is the default; smaller weakens the reference, larger strengthens it.
- **Blur the reference**: lower *blur_radius* only if you want the shapes of the reference's light as well, and check that the background holds.
- **Megapixels** sets the working size. 0.25 is a fast draft; 1.0 is the model's native size. The base is scaled, then trimmed by up to 15 pixels to a multiple of 16. It is never stretched.

## How it is built

![Canvas map](canvas-map.jpg)

*The canvas. Groups run left to right in the order the data flows.*

1. **Task wording.** The brief (yours, or the reader's) is wrapped in instructions that fence the edit to illumination, shadows, highlights, reflections, white balance and grade. There are two wrappers, one for two images and one for text only.
2. **One switch.** The reference image, its resize and blur, the light reader and the two-image wrapper live in one group. Mute the group and an Any Switch falls back to the text-only wrapper, and the reference input drops out of the encoder. Nothing else has to be rewired.
3. **The light reader.** `TextGenerate` on Qwen3-VL 4B, a core node and a core memory-managed model (about 5 GiB; ComfyUI swaps it with the image model). It sees the reference before the blur. Its prompt is a form to fill in, not a question, for the reason given under Status. Its answer is joined with your extra direction and shown in a preview node, so the brief is never hidden.
4. **Conditioning.** Qwen-Image-Edit 2511 with the reference method from ComfyUI's own 2511 template.
5. **Same-size reference.** Given a VAE, the Qwen edit encoder builds its own reference latent at about 1 megapixel whatever size you are sampling at. When the two sizes differ, the model re-frames the picture: at 0.5 megapixels the subject came back visibly larger. Here the encoder gets no VAE, and the latent being sampled is set as the reference by hand, so the result stays pixel-aligned with the source at any size. The lighting reference is added as a second reference latent at its own size, so **Reference size** is a real influence control: smaller means fewer reference tokens.
6. **Variants.** Four samplers with fixed seeds 101 to 104, four steps each with the Lightning LoRA, run one after another.

## Built for 16 GB

fp8 weights and four steps per variant. The variants are sequential, so peak memory is one sample, not four.

## Limits

- The output is at the working size, 1 megapixel by default. Hunter's production setting is 3. Run it through Upscale Studio for delivery sizes.
- A strong reference can still pull color into the subject. Lower **Reference size** first.
- A light needs a source. Asked for neon, the model turned the kitchen window into the neon. Say where the light comes from if that matters.
- The reference is blurred, and the reader reports direction and color only, so a pattern of light (blinds, a gobo) does not come across. Describe it in **Reference: extra direction**.
- The reader names at most two lights. A reference lit by many colored sources comes back as its two strongest.
- The model is told to leave everything but light alone, and usually does. Check faces and text at 100 %.

## Drive it from a script or an agent

Everything a person sets on the canvas is listed in [`controls.json`](controls.json) by node id, with its type and default, for each API export in this folder. [`pilot.py`](../pilot.py) at the repository root reads it; [`PILOT.md`](../PILOT.md) has usage guidance.

```
python pilot.py list "06 Reference Relight and Regrade/Reference Relight and Regrade - text only (API).json"
python pilot.py run  "06 Reference Relight and Regrade/Reference Relight and Regrade - text only (API).json" -s "Base image=portrait.png" -s "Relighting task=Low warm sunset light from camera right, long soft shadows"
```

Notes for whoever is piloting:

- Two exports: text only, and with a lighting reference. Describe the light in **Relighting task** either way; the reference steers its color.
- Four variants per run, about a minute at 1 megapixel. Pick by eye.

**Reference Relight and Regrade - text only (API).json**

| Control | Type | Default |
| --- | --- | --- |
| Base image (gets relit) | image file | `your_image.png` |
| Relighting task | text | `Natural photoreal sunlight from camera left...` |
| Megapixels (0.25 = draft, 1.0 = full) | float | `1` |

Seeds (`--seed N` moves them together): Variant 1 `101`, Variant 2 `102`, Variant 3 `103`, Variant 4 `104`.

Outputs: `output/relight/variant_1`, `output/relight/variant_2`, `output/relight/variant_3`, `output/relight/variant_4`.

**Reference Relight and Regrade - with reference (API).json**

| Control | Type | Default |
| --- | --- | --- |
| Base image (gets relit) | image file | `your_image.png` |
| Relighting task | text | `Natural photoreal sunlight from camera left...` |
| Megapixels (0.25 = draft, 1.0 = full) | float | `1` |
| Lighting reference | image file | `your_reference.png` |
| Reference: extra direction (optional) | text | (empty) |

Seeds (`--seed N` moves them together): Variant 1 `101`, Variant 2 `102`, Variant 3 `103`, Variant 4 `104`.

Outputs: `output/relight/variant_1`, `output/relight/variant_2`, `output/relight/variant_3`, `output/relight/variant_4`.

Reports (printed as `report: Title = text`, usable with `--require`): **What the reader wrote**.


## Credit

Workflow design and direction by Hunter Amato, Amato Consulting ([amatoconsulting.ai](https://amatoconsulting.ai)); implemented and tested with AI coding agents under his direction. Source-available for noncommercial use under the [PolyForm Noncommercial License 1.0.0](../LICENSE); commercial use needs a license from Amato Consulting. The models and node packs keep their own licenses. The conditioning follows ComfyUI's `image_qwen_image_edit_2511` template.
