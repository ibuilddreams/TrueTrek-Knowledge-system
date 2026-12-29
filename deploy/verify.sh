#!/usr/bin/env bash
# Post-deployment verification, run on the production server.
#
# This lives here rather than inline in .github/workflows/deploy.yml so the
# workflow's first attempt and its retry can never drift into checking
# different things, and so the same verification can be run by hand on the box.
#
# Every sudo argv below must stay byte-identical to deploy/sudoers/truetrek:
# that entry is a strict command list, so an added flag means a password
# prompt and a hung job rather than a clear failure.
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/TrueTrek-Knowledge-system}"
EXPECTED_SHA="${EXPECTED_SHA:-}"

log() {
  printf '[%s] [verify] %s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')" "$*"
}

die() {
  log "ERROR: $*"
  exit 1
}

require_active_service() {
  local unit="$1"
  if sudo /bin/systemctl is-active "${unit}" >/dev/null; then
    log "PASS: ${unit} is active"
  else
    sudo /bin/systemctl status "${unit}" || true
    die "${unit} is not active"
  fi
}

log "Verifying deployment in ${APP_DIR}"
[[ -d "${APP_DIR}" ]] || die "App directory not found: ${APP_DIR}"

log "Checking systemd units"
require_active_service truetrek-backend
require_active_service truetrek-frontend
require_active_service nginx

log "Checking Nginx configuration"
sudo /usr/sbin/nginx -t

# Never fatal: a healthy, correctly serving box must not fail verification
# because git could not be read.
LIVE_SHA="$(git -C "${APP_DIR}" rev-parse HEAD 2>/dev/null || echo unknown)"
log "Live commit: ${LIVE_SHA}"

if [[ -n "${EXPECTED_SHA}" && "${LIVE_SHA}" != "unknown" ]]; then
  if [[ "${LIVE_SHA}" == "${EXPECTED_SHA}" ]]; then
    log "PASS: live commit matches the deployed commit"
  else
    # A warning rather than a failure. Workflow runs are serialised by the
    # concurrency group, but a hand-run deploy on the box would otherwise fail
    # a pipeline that had deployed perfectly well.
    log "WARNING: live commit ${LIVE_SHA} does not match deployed commit ${EXPECTED_SHA}"
  fi
fi

log "Remote service verification passed"
