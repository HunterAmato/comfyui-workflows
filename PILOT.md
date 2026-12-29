# Driving the workflows from a script

Each workflow folder includes its human-facing canvas, API exports, controls manifest, and usage instructions. The optional root-level pilot.py is a standard-library Python client for an existing local ComfyUI server.

- Read the workflow README, including models, custom nodes, and memory requirements.
- List controls: python pilot.py list "<folder>/<workflow (API).json>"
- Run: python pilot.py run "<folder>/<workflow (API).json>" -s "Control=value"
- Use --sweep "Control=a|b|c" to compare settings, --seed N to control seeds, --download DIR to save results, and --min-ram GB to protect available system memory.
- Choose one job at a time. A successful server run does not replace visual review.

The API files contain model and image-generation inputs only. No keys are needed for the local server. Consult python pilot.py --help for supported arguments.

See LICENSE for the PolyForm Noncommercial 1.0.0 terms.