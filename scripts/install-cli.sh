#!/usr/bin/env sh
# Installer for create-django-bolt CLI binary with SHA-256 verification.
set -eu

REPO="bmartel/django-lightning"
BIN_NAME="create-django-bolt"

if [ -n "${CREATE_DJANGO_BOLT_INSTALL_DIR:-}" ]; then
    INSTALL_DIR="$CREATE_DJANGO_BOLT_INSTALL_DIR"
else
    INSTALL_DIR="${HOME}/.local/bin"
fi

mkdir -p "$INSTALL_DIR"

OS="$(uname -s)"
ARCH="$(uname -m)"

case "$OS" in
    Linux)
        case "$ARCH" in
            x86_64) ASSET="create-django-bolt-linux-x86_64.tar.gz" ;;
            aarch64|arm64) ASSET="create-django-bolt-linux-arm64.tar.gz" ;;
            *) echo "Unsupported architecture: $ARCH" >&2; exit 1 ;;
        esac
        ;;
    Darwin)
        case "$ARCH" in
            x86_64) ASSET="create-django-bolt-macos-x86_64.tar.gz" ;;
            arm64) ASSET="create-django-bolt-macos-arm64.tar.gz" ;;
            *) echo "Unsupported architecture: $ARCH" >&2; exit 1 ;;
        esac
        ;;
    *)
        echo "Unsupported OS: $OS" >&2
        exit 1
        ;;
esac

if [ -n "${CREATE_DJANGO_BOLT_RELEASE_BASE_URL:-}" ]; then
    BASE_URL="${CREATE_DJANGO_BOLT_RELEASE_BASE_URL%/}"
    case "$BASE_URL" in
        https://*) ;;
        *)
            echo "Error: CREATE_DJANGO_BOLT_RELEASE_BASE_URL must use https://." >&2
            exit 1
            ;;
    esac
elif [ -n "${CREATE_DJANGO_BOLT_VERSION:-}" ]; then
    VER="${CREATE_DJANGO_BOLT_VERSION#v}"
    case "$VER" in
        ""|*[!0-9A-Za-z._-]*)
            echo "Error: Invalid CREATE_DJANGO_BOLT_VERSION: ${CREATE_DJANGO_BOLT_VERSION}" >&2
            exit 1
            ;;
    esac
    BASE_URL="https://github.com/${REPO}/releases/download/v${VER}"
else
    BASE_URL="https://github.com/${REPO}/releases/latest/download"
fi

ARCHIVE_URL="${BASE_URL}/${ASSET}"
SUMS_URL="${BASE_URL}/SHA256SUMS"

TMP_DIR="$(mktemp -d)"
cleanup() {
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT INT TERM

echo "Downloading ${BIN_NAME} from ${ARCHIVE_URL}..."
curl -fsSL --proto '=https' --tlsv1.2 "$ARCHIVE_URL" -o "${TMP_DIR}/${ASSET}"

echo "Downloading checksum manifest from ${SUMS_URL}..."
curl -fsSL --proto '=https' --tlsv1.2 "$SUMS_URL" -o "${TMP_DIR}/SHA256SUMS"

expected_hash="$(awk -v asset="$ASSET" '
    NF >= 2 {
        file = $2
        sub(/^\.\//, "", file)
        if (file == asset) {
            print tolower($1)
            exit
        }
    }
' "${TMP_DIR}/SHA256SUMS")"

if [ "${#expected_hash}" -ne 64 ]; then
    echo "Error: Could not find valid SHA-256 checksum for ${ASSET} in SHA256SUMS." >&2
    exit 1
fi
case "$expected_hash" in
    *[!0-9a-f]*)
        echo "Error: Could not find valid SHA-256 checksum for ${ASSET} in SHA256SUMS." >&2
        exit 1
        ;;
esac

if command -v sha256sum >/dev/null 2>&1; then
    actual_hash="$(sha256sum "${TMP_DIR}/${ASSET}" | awk '{print tolower($1)}')"
elif command -v shasum >/dev/null 2>&1; then
    actual_hash="$(shasum -a 256 "${TMP_DIR}/${ASSET}" | awk '{print tolower($1)}')"
else
    echo "Error: Neither sha256sum nor shasum is installed; cannot verify archive integrity." >&2
    exit 1
fi

if [ "$actual_hash" != "$expected_hash" ]; then
    echo "Error: SHA-256 checksum mismatch for ${ASSET}!" >&2
    echo "  Expected: ${expected_hash}" >&2
    echo "  Actual:   ${actual_hash}" >&2
    exit 1
fi

echo "Verified SHA-256 checksum (${actual_hash})."

archive_entry="$(tar -tzf "${TMP_DIR}/${ASSET}" | awk -v bin="$BIN_NAME" '
    {
        if ($0 ~ /\.\./ || $0 ~ /^\//) {
            print "UNSAFE"
            exit
        }
        if ($0 == bin || $0 == ("./" bin)) {
            found = $0
        }
    }
    END {
        if (found != "") {
            print found
        }
    }
')"

if [ "$archive_entry" = "UNSAFE" ] || [ -z "$archive_entry" ]; then
    echo "Error: Archive does not contain a safe ${BIN_NAME} binary entry." >&2
    exit 1
fi

EXTRACT_DIR="${TMP_DIR}/extract"
mkdir -p "$EXTRACT_DIR"
tar -xzf "${TMP_DIR}/${ASSET}" -C "$EXTRACT_DIR" "$archive_entry"

EXTRACTED_BIN="${EXTRACT_DIR}/${archive_entry#./}"
if [ ! -f "$EXTRACTED_BIN" ] || [ -L "$EXTRACTED_BIN" ]; then
    echo "Error: Extracted ${BIN_NAME} is missing or not a regular file." >&2
    exit 1
fi

TMP_TARGET="${INSTALL_DIR}/.${BIN_NAME}.tmp.$$"
cp "$EXTRACTED_BIN" "$TMP_TARGET"
chmod 0755 "$TMP_TARGET"
mv -f "$TMP_TARGET" "${INSTALL_DIR}/${BIN_NAME}"

echo "Successfully installed ${BIN_NAME} to ${INSTALL_DIR}/${BIN_NAME}!"

case ":${PATH}:" in
    *":${INSTALL_DIR}:"*) ;;
    *)
        echo ""
        echo "Note: ${INSTALL_DIR} is not on your PATH."
        echo "Add it to your shell profile, for example:"
        echo "  export PATH=\"${INSTALL_DIR}:\$PATH\""
        ;;
esac

echo "Run '${BIN_NAME} new my-app' to get started."
