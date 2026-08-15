#!/usr/bin/env bash
#
# Plumb installer.
#
# Copies markdown and stdlib Python into your Claude config directory. It does
# not download anything, does not need the network, and does not require pip —
# the CLI has no dependencies, so it runs straight from source.
#
# Usage:
#   ./install.sh                 install into $CLAUDE_CONFIG_DIR (else ~/.claude)
#   ./install.sh --dry-run       show every change, write nothing
#   ./install.sh --uninstall     remove exactly what was installed
#   ./install.sh --config-dir D  target a specific directory

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$REPO_ROOT/src"

COMMAND="install"
ARGS=()

while [ $# -gt 0 ]; do
	case "$1" in
	--uninstall)
		COMMAND="uninstall"
		shift
		;;
	--dry-run | --force)
		ARGS+=("$1")
		shift
		;;
	--config-dir)
		ARGS+=("--config-dir" "${2:?--config-dir needs a path}")
		shift 2
		;;
	-h | --help)
		sed -n '3,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
		exit 0
		;;
	*)
		echo "unknown option: $1" >&2
		exit 2
		;;
	esac
done

# Python 3.10+ — that is the whole prerequisite list.
find_python() {
	local candidate
	for candidate in python3 python3.13 python3.12 python3.11 python3.10; do
		if command -v "$candidate" >/dev/null 2>&1 &&
			"$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
			echo "$candidate"
			return 0
		fi
	done
	return 1
}

if ! PYTHON="$(find_python)"; then
	echo "  Plumb needs Python 3.10 or newer, and none was found on PATH."
	echo ""
	echo "    macOS:  brew install python@3.12"
	echo "    Debian: sudo apt install python3"
	exit 1
fi

if [ ! -d "$SRC/plumb" ]; then
	echo "  Run this from a Plumb checkout — $SRC/plumb does not exist." >&2
	exit 1
fi

if ! command -v claude >/dev/null 2>&1; then
	echo "  Note: the 'claude' CLI is not on PATH. Plumb will still install its"
	echo "  files, but nothing will read them until Claude Code is installed."
	echo ""
fi

PYTHONPATH="$SRC${PYTHONPATH:+:$PYTHONPATH}" "$PYTHON" -m plumb.cli "$COMMAND" "${ARGS[@]+"${ARGS[@]}"}"

if [ "$COMMAND" = "install" ]; then
	cat <<'EOF'

  Optional: put `plumb` on your PATH for status/doctor/build.

    pipx install .            # or
    pip install --user -e .

EOF
fi
