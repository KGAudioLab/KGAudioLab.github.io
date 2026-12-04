#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${SYNC_TOKEN:-}" ]]; then
  printf '%s\n' 'Missing Actions secret: VALKGARDR_PAGES_SYNC_TOKEN.' >&2
  exit 1
fi
: "${TARGET_REPOSITORY_URL:?Missing destination repository URL}"
: "${RUNNER_TEMP:?Missing runner temporary directory}"

# Keep the token out of the remote URL, Git configuration, and command arguments.
askpass="$(mktemp "$RUNNER_TEMP/valkgardr-askpass.XXXXXX")"
trap 'rm -f "$askpass"' EXIT
cat > "$askpass" <<'ASKPASS'
#!/usr/bin/env bash
case "$1" in
  *Username*) printf '%s\n' 'x-access-token' ;;
  *Password*) printf '%s\n' "$SYNC_TOKEN" ;;
  *) exit 1 ;;
esac
ASKPASS
chmod 700 "$askpass"

# Copy the exact commit, its tracked files, and its history. Never force-push:
# an old publication or a destination-only commit must not roll the mirror back.
GIT_ASKPASS="$askpass" GIT_TERMINAL_PROMPT=0 \
  git push -- "$TARGET_REPOSITORY_URL" HEAD:refs/heads/main
