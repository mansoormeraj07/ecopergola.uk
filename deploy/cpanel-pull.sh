#!/bin/bash
# Run by cPanel cron every 10 minutes. Pulls the latest site from GitHub and
# copies it into the web root only when something changed.
#   */10 * * * * /bin/bash $HOME/repositories/ecopergola.uk/deploy/cpanel-pull.sh >/dev/null 2>&1
REPO="$HOME/repositories/ecopergola.uk"
WEBROOT="${WEBROOT:-$HOME/public_html}"
LOG="$HOME/logs/ecopergola-deploy.log"
mkdir -p "$(dirname "$LOG")"
cd "$REPO" || exit 1
BEFORE=$(git rev-parse HEAD)
git fetch -q origin main && git reset -q --hard origin/main
AFTER=$(git rev-parse HEAD)
if [ "$BEFORE" != "$AFTER" ] || [ ! -f "$WEBROOT/index.html" ] || [ "$1" = "--force" ]; then
  /bin/cp -R public/. "$WEBROOT/"
  echo "$(date -u '+%F %T') deployed $AFTER" >> "$LOG"
fi
