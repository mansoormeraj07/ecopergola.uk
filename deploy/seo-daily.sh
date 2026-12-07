#!/bin/bash
# Daily SEO routine, run by cPanel cron (no GitHub settings needed):
#   1. pull latest code from GitHub (main)
#   2. rebuild the site -> guides whose date has arrived go live, sitemap lastmod updates
#   3. copy into public_html
#   4. ping IndexNow (Bing, Yandex, Seznam, Naver) with pages changed today
#   30 4 * * * /bin/bash $HOME/repositories/ecopergola.uk/deploy/seo-daily.sh >/dev/null 2>&1
REPO="$HOME/repositories/ecopergola.uk"
WEBROOT="${WEBROOT:-$HOME/public_html}"
LOG="$HOME/logs/ecopergola-seo.log"
mkdir -p "$(dirname "$LOG")"
cd "$REPO" || exit 1
git fetch -q origin main && git reset -q --hard origin/main
PY=$(ls /opt/alt/python311/bin/python3 /opt/alt/python310/bin/python3 /opt/alt/python39/bin/python3 2>/dev/null | head -1); [ -z "$PY" ] && PY=$(command -v python3)
if [ -n "$PY" ] && $PY -c 'import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)'; then
  OUT=$($PY src/build.py 2>&1); echo "$(date -u '+%F %T') build: $OUT" >> "$LOG"
else
  echo "$(date -u '+%F %T') no python3.8+, using committed build" >> "$LOG"
fi
/bin/cp -R public/. "$WEBROOT/"
TODAY=$(date -u +%F)
URLS=$(grep "<lastmod>$TODAY</lastmod>" public/sitemap.xml | sed -E 's#.*<loc>([^<]+)</loc>.*#"\1"#' | paste -sd, -)
if [ -n "$URLS" ]; then
  KEY=$(cat src/indexnow_key.txt)
  CODE=$(curl -s -o /dev/null -w '%{http_code}' -X POST https://api.indexnow.org/indexnow -H 'Content-Type: application/json' \
    -d "{\"host\":\"ecopergola.uk\",\"key\":\"$KEY\",\"keyLocation\":\"https://ecopergola.uk/$KEY.txt\",\"urlList\":[$URLS]}")
  echo "$(date -u '+%F %T') IndexNow HTTP $CODE for [$URLS]" >> "$LOG"
fi
git checkout -q -- . 2>/dev/null
