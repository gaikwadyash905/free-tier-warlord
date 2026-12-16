---
description: "Manage Hermes-style scheduled cron jobs and one-shot timers via scripts/scheduler.py."
---

Schedule task: $ARGUMENTS

Use `python3 ~/.config/opencode/scripts/scheduler.py` to manage recurring or one-shot automations:
- List jobs: `python3 ~/.config/opencode/scripts/scheduler.py list`
- Add cron job: `python3 ~/.config/opencode/scripts/scheduler.py add <name> --cron "0 9 * * *" --cmd "<command or opencode run ...>"`
- Add one-shot timer: `python3 ~/.config/opencode/scripts/scheduler.py add <name> --in 30m --cmd "<command>"`
- View logs: `python3 ~/.config/opencode/scripts/scheduler.py logs <name>`
- Remove job: `python3 ~/.config/opencode/scripts/scheduler.py remove <name>`

Always ask the user before installing or modifying system crontab entries or scheduling commands that touch external services.
