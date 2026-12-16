---
name: image-generation
description: "Generate images via NVIDIA NIM GenAI API using scripts/generate-image.py."
---

# Image Generation (NVIDIA NIM)

Use `python3 ~/.config/opencode/scripts/generate-image.py` to generate images using `NVIDIA_API_KEY`:

```bash
python3 ~/.config/opencode/scripts/generate-image.py "isometric PCB enclosure render, studio lighting" -o .scratch/render.png
```

Options: `--model flux-dev|sd3-medium`, `--width 1024`, `--height 1024`, `--steps 25`.
