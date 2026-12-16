---
description: "Check or toggle the local NVIDIA NIM resilience proxy (429 backoff, key rotation, fallback)."
---

Manage NIM resilience proxy: $ARGUMENTS

Run the appropriate command and report the exact output:
- Status / stats: `bash ~/.config/opencode/scripts/models.sh proxy status`
- Enable proxy: `bash ~/.config/opencode/scripts/models.sh proxy on`
- Disable proxy: `bash ~/.config/opencode/scripts/models.sh proxy off`
- Live model tool-call check: `bash ~/.config/opencode/scripts/models.sh check`

If `$ARGUMENTS` is empty, run `status` and show available subcommands.
