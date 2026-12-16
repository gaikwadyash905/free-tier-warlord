#!/usr/bin/env bash
# Update both OpenCode CLI and native OpenCode Desktop (.rpm on Fedora / .deb on Debian/Ubuntu).
set -euo pipefail

echo "== Updating OpenCode CLI =="
opencode upgrade || true

echo "== Checking latest OpenCode Desktop release =="
latest_url="$(curl -fsIL -o /dev/null -w '%{url_effective}' https://github.com/anomalyco/opencode/releases/latest)"
latest_tag="${latest_url##*/}"
latest_ver="${latest_tag#v}"

arch="$(uname -m)"
if command -v rpm >/dev/null 2>&1 && command -v dnf >/dev/null 2>&1; then
  case "$arch" in
    x86_64) rpm_name="opencode-desktop-linux-x86_64.rpm" ;;
    aarch64|arm64) rpm_name="opencode-desktop-linux-aarch64.rpm" ;;
    *) echo "Unsupported arch: $arch" >&2; exit 1 ;;
  esac
  installed_ver="$(rpm -q --qf '%{VERSION}' opencode 2>/dev/null || echo 'none')"
  echo "Installed RPM: $installed_ver | Latest: $latest_ver"
  if [[ "$installed_ver" == "$latest_ver" ]]; then
    echo "OpenCode Desktop is already up to date ($installed_ver)."
    exit 0
  fi
  tmp_rpm="/tmp/${rpm_name}"
  echo "Downloading ${latest_tag} (${rpm_name})..."
  curl -fL --progress-bar -o "$tmp_rpm" "https://github.com/anomalyco/opencode/releases/download/${latest_tag}/${rpm_name}"
  echo "Installing native RPM (requires sudo)..."
  sudo dnf install -y "$tmp_rpm"
  rm -f "$tmp_rpm"
  if [[ -f "$HOME/.local/bin/opencode-desktop" ]]; then
    echo "Removing old standalone/AppImage binary at ~/.local/bin/opencode-desktop..."
    rm -f "$HOME/.local/bin/opencode-desktop"
  fi
  echo "Updated OpenCode Desktop to ${latest_ver}."
else
  echo "Non-Fedora system detected; download native package from https://github.com/anomalyco/opencode/releases/tag/${latest_tag}"
fi
