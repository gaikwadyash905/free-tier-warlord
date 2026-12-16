#!/usr/bin/env bash
# Capture the local desktop for visual inspection by the current OpenCode task.
# Usage: screenshot.sh [full|window|region] [output.png]
set -euo pipefail
MODE="${1:-full}"
OUT="${2:-}"
ROOT="$(pwd)"
if [[ -z "$OUT" ]]; then
  mkdir -p "$ROOT/.scratch/screenshots"
  OUT="$ROOT/.scratch/screenshots/$(date +%Y%m%d-%H%M%S)-${MODE}.png"
else
  mkdir -p "$(dirname "$OUT")"
fi

fail() { printf 'screenshot: %s\n' "$*" >&2; exit 1; }

case "$MODE" in
  full)
    if command -v grim >/dev/null 2>&1 && [[ "${XDG_SESSION_TYPE:-}" == wayland ]]; then
      grim "$OUT"
    elif command -v spectacle >/dev/null 2>&1; then
      spectacle --fullscreen --background --nonotify --output "$OUT"
    elif command -v gnome-screenshot >/dev/null 2>&1; then
      gnome-screenshot --file="$OUT"
    elif command -v import >/dev/null 2>&1 && [[ "${XDG_SESSION_TYPE:-}" == x11 ]]; then
      import -window root "$OUT"
    else
      fail "no supported full-screen capture backend; install grim (wlroots/Hyprland), Spectacle (KDE), or gnome-screenshot (GNOME)"
    fi
    ;;
  window)
    if [[ "${XDG_SESSION_TYPE:-}" == wayland ]] && command -v hyprctl >/dev/null 2>&1 && command -v grim >/dev/null 2>&1; then
      GEOMETRY="$(hyprctl -j activewindow | python3 -c 'import json,sys; d=json.load(sys.stdin); x,y=d["at"]; w,h=d["size"]; print(f"{x},{y} {w}x{h}")')"
      [[ -n "$GEOMETRY" ]] || fail "could not read active Hyprland window geometry"
      grim -g "$GEOMETRY" "$OUT"
    elif command -v spectacle >/dev/null 2>&1; then
      spectacle --activewindow --background --nonotify --output "$OUT"
    elif command -v gnome-screenshot >/dev/null 2>&1; then
      gnome-screenshot --window --file="$OUT"
    elif [[ "${XDG_SESSION_TYPE:-}" == x11 ]] && command -v xdotool >/dev/null 2>&1 && command -v import >/dev/null 2>&1; then
      ID="$(xdotool getactivewindow)"
      import -window "$ID" "$OUT"
    else
      fail "active-window capture unavailable; install Spectacle, or use Hyprland + grim + hyprctl"
    fi
    ;;
  region)
    if [[ "${XDG_SESSION_TYPE:-}" == wayland ]] && command -v grim >/dev/null 2>&1 && command -v slurp >/dev/null 2>&1; then
      GEOMETRY="$(slurp)"
      [[ -n "$GEOMETRY" ]] || fail "region selection cancelled"
      grim -g "$GEOMETRY" "$OUT"
    elif command -v spectacle >/dev/null 2>&1; then
      spectacle --region --background --nonotify --output "$OUT"
    else
      fail "region capture unavailable; install grim + slurp (Wayland) or Spectacle (KDE)"
    fi
    ;;
  *) fail "usage: $0 [full|window|region] [output.png]" ;;
esac

[[ -s "$OUT" ]] || fail "capture backend returned without creating a non-empty image: $OUT"
if command -v file >/dev/null 2>&1; then file "$OUT" >&2; fi
printf '%s\n' "$(realpath "$OUT")"
