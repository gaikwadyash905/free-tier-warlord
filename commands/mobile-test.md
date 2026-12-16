---
description: "Build, install, and test an Android app via ADB (tester + security-tester)."
---

Android build & test: $ARGUMENTS

Coordinate Android build/test via the orchestrator:
1. If source changes or a build are needed, assign a coder to build the APK (`./gradlew assembleDebug` or similar) in its worktree.
2. Run `tester` (and `security-tester` if security scope is provided) using `~/.config/opencode/scripts/android-test.sh` (`devices`, `install <apk>`, `launch`, `screenshot`, `ui-dump`, `logs`, `tap`, `swipe`, `text`).
3. Confirm `OPENCODE_TEST_PACKAGE` (and `ANDROID_SERIAL` if multiple devices) before running app-scoped commands.
