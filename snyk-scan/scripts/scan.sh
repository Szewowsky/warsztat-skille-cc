#!/usr/bin/env bash
# snyk-scan — skanuje lokalny folder skilla albo repo z URL przez Snyk agent-scan.
# Użycie: scan.sh "<ścieżka-folderu | url-repo>"
set -euo pipefail

TARGET="${1:-}"
if [ -z "$TARGET" ]; then
  echo "Użycie: scan.sh \"<ścieżka-folderu | url-repo>\"" >&2
  exit 2
fi

if [ -z "${SNYK_TOKEN:-}" ]; then
  echo "BRAK SNYK_TOKEN. Ustaw jednorazowo:" >&2
  echo "  export SNYK_TOKEN=... (z https://app.snyk.io/account → API Token → KEY)" >&2
  exit 2
fi

# URL (http/https/git@) → sklonuj do temp, po skanie posprzątaj.
if printf '%s' "$TARGET" | grep -Eq '^(https?://|git@)'; then
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  echo "Klonuję $TARGET ..."
  if ! git clone --depth 1 "$TARGET" "$TMP/repo" >/dev/null 2>&1; then
    echo "Nie udało się sklonować: $TARGET" >&2
    exit 1
  fi
  SCAN_PATH="$TMP/repo"
else
  SCAN_PATH="$TARGET"
  if [ ! -e "$SCAN_PATH" ]; then
    echo "Ścieżka nie istnieje: $SCAN_PATH" >&2
    exit 1
  fi
fi

echo "Skanuję: $SCAN_PATH"
uvx snyk-agent-scan@latest "$SCAN_PATH"
