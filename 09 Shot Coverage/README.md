# Shot Coverage

One frame in, nine shots of the same moment out: wide, medium, close-up, insert, over the shoulder, low angle, overhead, dutch and profile. A contact sheet comes with them.

It is what a director asks for on set ("get me coverage") applied to a single still: same character, same location, same light, new framing, and the action moved on a beat in each shot.

![Visual demonstration](preview.jpg)

*The source frame and three selected angles from a nine-shot run.*

## Status

Runs end to end. It is a refactor of a workflow Hunter Amato uses in production: the model stack, the continuity rules and the shot-list idea are his. Six of the nine briefs are his templates, tightened; three were replaced in testing (below).

- **Test, 24 December:** the shipped file at 1 megapixel on the portrait in the preview, with a one-line scene that names the mug. Nine shots and the contact sheet in 1 minute 58 seconds. One subject, one mug, the same sweater and the same kitchen in all nine.
- **What the nine look like, honestly.** Wide, medium, insert, over the shoulder, overhead and profile came back as asked. Low angle is right, with the face a little older than the source. Dutch tilts much further than the 20 degrees it asks for. Close-up came back framed like the medium: the weakest of the nine.
- **A fault found in review and fixed.** The first published preview showed one source, a different default scene and outputs that followed the scene instead of the picture: two people outdoors, from a frame of one woman in a kitchen. The default scene now describes no place and no people, and the preview is one run on one source.
- **Three briefs replaced.** "Point of view" came back as a frontal portrait; "over the shoulder" is what moves the camera behind the subject. "Cutaway" asks for a frame with nobody in it, which fights the continuity rules; it came back as the subject again, or as a split picture. The ninth shot is a profile. "Dutch" did not tilt at all until the framing line was repeated at the end of the brief.
- **Type the scene line. The default is the weaker path.** With nothing typed, four runs on the same portrait gave a second mug in one or two shots of nine in two of them, and in the shipped-default run the close-up's face drifted from the source. With "a red mug of coffee" in the scene there was one mug in every shot, in six runs of six. Name each important prop once.
- **One change made after the first run.** Encoding each brief inside the loop made the card swap the text encoder and the image model on every shot. Encoding all nine before the loop gave the same nine images 20 % sooner.
- Loads with no missing nodes, the frontend's API export matches the intended value of every input on all 44 nodes, and ComfyUI's server-side validation reports no type or wiring errors. Its loop check passes.
- Earlier testing focused on one synthetic portrait. A later exterior kayak example produced strong wide, close-up, and overhead options; one insert had a duplicate-hand defect. Review and select each angle. Two or more people and sizes above 1 megapixel remain unverified; peak VRAM was not measured.

Tested on 23 and 24 December 2026 on an RTX 4070 Ti SUPER (16 GB), ComfyUI 0.49.3, frontend 1.61.21. Times include loading the models.

## Files

| File | Use |
| --- | --- |
| `Shot Coverage.json` | Drag onto the ComfyUI canvas |
| `Shot Coverage (API).json` | The same graph in API format |
| `controls.json` | Every control, seed and output by node id, for scripts and agents |
| `canvas-map.jpg` | A map of the canvas, rendered from the JSON |

## Models

| File | Folder | Source |
| --- | --- | --- |
| `qwen_image_edit_2511_fp8mixed.safetensors` | `models/diffusion_models` | [Comfy-Org/Qwen-Image-Edit_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image-Edit_ComfyUI) |
| `qwen_2.5_vl_7b_fp8_scaled.safetensors` | `models/text_encoders` | [Comfy-Org/Qwen-Image_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI) |
| `qwen_image_vae.safetensors` | `models/vae` | [Comfy-Org/Qwen-Image_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI) |
| `Qwen-Image-Edit-2511-Lightning-4steps-V1.0-fp32.safetensors` | `models/loras` | [lightx2v/Qwen-Image-Edit-2511-Lightning](https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning) |
| `qwen-edit-skin.safetensors` (281 MiB) | `models/loras` | [tlennon-ie/qwen-edit-skin](https://huggingface.co/tlennon-ie/qwen-edit-skin) |

Read each model's license on its page before commercial use. The skin LoRA keeps faces from going waxy across nine re-renders. Bypass its loader for scenes without people.

## Custom nodes

Core ComfyUI 0.49 or later, plus [rgthree-comfy](https://github.com/rgthree/rgthree-comfy) for the Power Lora Loader. The loop, the list and the contact sheet are all core nodes.

## Use it

1. **Source frame**: the image that defines the character, the location and the light.
2. **Scene**: one or two sentences on what is happening in your frame, naming each important prop once ("a red mug of coffee"). The default suits any frame, but a prop it does not name can come back doubled. The scene text outranks the picture: name another place or more people and that is what you get, differently in every shot.
3. Run. Nine stills save in list order, then the contact sheet.

Outputs land in `output/shot-coverage/`.

To change the coverage, edit the text of any **Shot** box. To drop a shot, disconnect its box from **Shot list**. To add one, wire another text box into the list's empty slot. Nothing else needs to change.

## How it is built

![Canvas map](canvas-map.jpg)

*The canvas. Groups run left to right in the order the data flows.*

1. **A shot list, not nine pipelines.** The original graph had nine copies of the encode, sample and decode chain, one per shot, about 100 nodes. Here the nine briefs are text boxes feeding one list. 45 nodes on the canvas, and a tenth shot costs one text box.
2. **One brief, four parts.** Each brief joins the shot's own line, the shared **Continuity rules**, your scene, and the shot's line again as the last thing the model reads. With the rules and the scene after it, the framing lost to the picture on the hardest shots; the repeat is one core node. The rules are what hold the face, wardrobe, location and grade across the set, and what tell the model to move the action on instead of re-rendering the source.
3. **Encode once, then loop.** A list wired into a node runs that node once per item, so the nine briefs become nine conditionings in a single pass of the text encoder. ComfyUI's core loop then walks the conditionings with one sampler. On a 16 GB card this matters: encoding inside the loop swapped the text encoder and the image model in and out on every shot.
4. **A seed per shot.** Base seed plus the shot's index, so the set is reproducible and one change of the base seed re-rolls it.
5. **Conditioning.** Qwen-Image-Edit 2511 with the reference method from ComfyUI's own 2511 template, four Lightning steps. Every shot starts from the source frame's latent at full denoise, with the source as the reference image.
6. **After the loop.** Core loops do not allow a preview or save inside the loop body, so the loop collects the nine images and hands them on as a list. The list is saved, gathered into one batch and laid out as a contact sheet whose cells keep the source's aspect ratio.

## Changes from the original

- Nine sampler chains became one loop, and nine text-encoder passes became one.
- The original could also run without a source image (text to image) and at an exact pixel size. This version is image-driven only and sizes by megapixels. That is the mode that produces coverage of an existing frame, which is the point of the piece.
- KJNodes switches and calculators were replaced with core nodes.

## Built for 16 GB

fp8 weights and four steps per shot. The loop runs the shots one after another, so peak memory is one sample at about 1 megapixel, the same as a single edit.

## Limits

- This is an edit model re-staging a scene, not a 3D camera. Geometry is plausible, not exact, and angles are approximate: the dutch shot over-tilts and the close-up can come back as a medium.
- No brief can ask for an empty frame. The model keeps the subject; a cutaway with nobody in it is a job for a text-to-image pass.
- The more the shot differs from the source (insert, overhead, over the shoulder), the more the model invents. Say what should be in those shots in **Scene**.
- Identity holds best when the face is clearly visible in the source frame. It is not guaranteed: check the face in the low-angle and overhead shots.
- Inspect each output for continuity before using it.
- Outputs are about 1 megapixel. Use Upscale Studio for delivery sizes.

## Drive it from a script or an agent

Everything a person sets on the canvas is listed in [`controls.json`](controls.json) by node id, with its type and default, for each API export in this folder. [`pilot.py`](../pilot.py) at the repository root reads it; [`PILOT.md`](../PILOT.md) has usage guidance.

```
python pilot.py list "09 Shot Coverage/Shot Coverage (API).json"
python pilot.py run  "09 Shot Coverage/Shot Coverage (API).json" -s "Source frame=frame.png" -s "Scene=A woman sits at a kitchen table with a red mug in morning light."
```

Notes for whoever is piloting:

- One source frame in, nine shots and a contact sheet out. Each **Shot N** line is the framing for that shot; **Scene** is shared.
- **Scene** outranks the picture. Describe what is in the frame, and name each prop once (`a red mug`): a prop the scene does not name can come back doubled. People or places named in **Scene** that are not in the source frame are invented, differently in every shot.

**Shot Coverage (API).json**

| Control | Type | Default |
| --- | --- | --- |
| Source frame | image file | `your_image.png` |
| Scene (what is happening) | text | `The person in the source frame stays where ...` |
| Megapixels | float | `1` |
| Base seed | int | `1` |
| Contact sheet columns | int | `3` |
| Shot 1: wide | text | `NEXT SHOT - WIDE: a WIDE ESTABLISHING SHOT ...` |
| Shot 2: medium | text | `NEXT SHOT - MEDIUM: a MEDIUM SHOT of the ma...` |
| Shot 3: close-up | text | `NEXT SHOT - CLOSE-UP: head and shoulders of...` |
| Shot 4: insert | text | `NEXT SHOT - INSERT: an EXTREME CLOSE-UP of ...` |
| Shot 5: over the shoulder | text | `NEXT SHOT - OVER THE SHOULDER: the camera i...` |
| Shot 6: low angle | text | `NEXT SHOT - LOWANGLE: a LOW-ANGLE shot from...` |
| Shot 7: overhead | text | `NEXT SHOT - OVERHEAD: an OVERHEAD BIRD'S-EY...` |
| Shot 8: dutch | text | `NEXT SHOT - DUTCH: the camera is tilted har...` |
| Shot 9: profile | text | `NEXT SHOT - PROFILE: the camera has moved 9...` |
| Continuity rules (added to every shot) | text | `Advance the action visibly - a new pose, th...` |

Outputs: `output/shot-coverage/shot`, `output/shot-coverage/contact_sheet`.


## Credit

Workflow design and direction by Hunter Amato, Amato Consulting ([amatoconsulting.ai](https://amatoconsulting.ai)); implemented and tested with AI coding agents under his direction. Source-available for noncommercial use under the [PolyForm Noncommercial License 1.0.0](../LICENSE); commercial use needs a license from Amato Consulting. The models and node packs keep their own licenses. The conditioning follows ComfyUI's `image_qwen_image_edit_2511` template.
