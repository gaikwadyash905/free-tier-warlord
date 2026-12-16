#!/usr/bin/env bash
# Constrained Android app testing helper. Never exposes arbitrary adb shell.
# Set OPENCODE_TEST_PACKAGE=com.example.app; optionally ANDROID_SERIAL=<serial>.
set -euo pipefail
ADB="${ADB:-adb}"
PKG="${OPENCODE_TEST_PACKAGE:-}"
usage() {
  cat <<'HELP'
Usage: scripts/android-test.sh <command> [args]
Environment: OPENCODE_TEST_PACKAGE (required for app-scoped commands), ANDROID_SERIAL (optional)
Commands:
  devices                         List connected devices
  status                          Show selected device state and Android version
  package                         Verify the configured package is installed
  install <apk_path>              Install/update a local .apk file (adb install -r)
  launch                          Launch the configured app's launcher activity
  screenshot [path]               Save screenshot (default .scratch/android.png)
  ui-dump [path]                  Save UI hierarchy XML (default .scratch/window.xml)
  logs [lines]                    Show recent logcat lines filtered to the configured app PID
  info                            Show package version/UID/permissions summary
  tap <x> <y>                     Tap screen coordinates (app must be foreground)
  swipe <x1> <y1> <x2> <y2> [ms]  Swipe gesture (app must be foreground; max 5000ms)
  text <value>                    Type text (app must be foreground)
  key <BACK|HOME|ENTER|TAB|...>   Send an allow-listed key event (app must be foreground)

Not supported: arbitrary adb shell, root, uninstall, clear-data, APK installation,
port forwarding, arbitrary file pulls, package dumps of other apps or network scans.
HELP
}
fail() { echo "ERROR: $*" >&2; exit 2; }
cmd="${1:-help}"
shift || true
if [[ "$cmd" == help || "$cmd" == -h || "$cmd" == --help ]]; then usage; exit 0; fi
command -v "$ADB" >/dev/null 2>&1 || fail "adb not found; install Android platform-tools"
serial_args=()
if [[ -n "${ANDROID_SERIAL:-}" ]]; then serial_args=(-s "$ANDROID_SERIAL"); fi
adb() { "$ADB" "${serial_args[@]}" "$@"; }
need_pkg() { [[ -n "$PKG" ]] || fail 'Set OPENCODE_TEST_PACKAGE to the authorized app package name'; }
ensure_pkg() { need_pkg; adb shell pm path "$PKG" >/dev/null 2>&1 || fail "Package not installed: $PKG"; }
ensure_foreground() {
  ensure_pkg
  local focus
  focus="$(adb shell dumpsys window 2>/dev/null | grep -E 'mCurrentFocus|mFocusedApp' | head -3 || true)"
  grep -Fq "$PKG" <<<"$focus" || fail "Configured app is not foreground; launch it first and verify the device screen"
}
case "$cmd" in
  devices) adb devices -l ;;
  status)
    adb get-state
    printf 'Android: '
    adb shell getprop ro.build.version.release | tr -d '\r\n'
    printf '\n'
    ;;
  package) ensure_pkg; echo "Installed: $PKG" ;;
  install)
    apk="${1:-}"
    [[ -n "$apk" && -f "$apk" && "$apk" == *.apk ]] || fail "Provide an existing .apk path"
    adb install -r "$apk"
    ;;
  launch) ensure_pkg; adb shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 ;;
  screenshot)
    out="${1:-.scratch/android.png}"
    mkdir -p "$(dirname "$out")"
    adb shell screencap -p /sdcard/opencode-test-screen.png >/dev/null
    adb pull /sdcard/opencode-test-screen.png "$out" >/dev/null
    adb shell rm /sdcard/opencode-test-screen.png >/dev/null
    echo "$out"
    ;;
  ui-dump)
    out="${1:-.scratch/window.xml}"
    mkdir -p "$(dirname "$out")"
    adb shell uiautomator dump /sdcard/opencode-window.xml >/dev/null
    adb pull /sdcard/opencode-window.xml "$out" >/dev/null
    adb shell rm /sdcard/opencode-window.xml >/dev/null
    echo "$out"
    ;;
  logs)
    ensure_pkg
    n="${1:-300}"
    [[ "$n" =~ ^[0-9]+$ ]] || fail 'lines must be numeric'
    pid="$(adb shell pidof "$PKG" | tr -d '\r' | awk '{print $1}')"
    [[ -n "$pid" ]] || fail 'App is not running'
    adb logcat -d -t "$n" --pid="$pid"
    ;;
  info)
    ensure_pkg
    adb shell dumpsys package "$PKG" | grep -E 'versionName=|versionCode=|userId=|requested permissions:|install permissions:|runtime permissions:' -A20 | head -100
    ;;
  tap)
    ensure_foreground
    [[ $# -eq 2 && "$1" =~ ^[0-9]+$ && "$2" =~ ^[0-9]+$ ]] || fail 'tap requires numeric x y'
    adb shell input tap "$1" "$2"
    ;;
  swipe)
    ensure_foreground
    [[ $# -ge 4 && $# -le 5 ]] || fail 'swipe requires x1 y1 x2 y2 [duration_ms]'
    for v in "$1" "$2" "$3" "$4"; do [[ "$v" =~ ^[0-9]+$ ]] || fail 'coordinates must be numeric'; done
    ms="${5:-400}"
    [[ "$ms" =~ ^[0-9]+$ && "$ms" -le 5000 ]] || fail 'duration must be 0..5000 ms'
    adb shell input swipe "$1" "$2" "$3" "$4" "$ms"
    ;;
  text)
    ensure_foreground
    [[ $# -ge 1 ]] || fail 'text requires a value'
    value="$*"
    value="${value//%/%25}"
    value="${value// /%s}"
    adb shell input text "$value"
    ;;
  key)
    ensure_foreground
    [[ $# -eq 1 ]] || fail 'key requires one name'
    case "$1" in
      BACK) k=4;; HOME) k=3;; ENTER) k=66;; TAB) k=61;; DEL) k=67;; MENU) k=82;; APP_SWITCH) k=187;;
      DPAD_UP) k=19;; DPAD_DOWN) k=20;; DPAD_LEFT) k=21;; DPAD_RIGHT) k=22;;
      *) fail 'key not allow-listed';;
    esac
    adb shell input keyevent "$k"
    ;;
  *) usage; fail "unknown command: $cmd" ;;
esac
