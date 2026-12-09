# ecopergola.uk

Static, SEO-focused website for Eco Pergola (aluminium pergolas, glass and facades, Dubai).

## How it works
- Content lives in `src/data.py` (services, FAQs, contact details) and `src/guides/*.md` (articles).
- `python3 src/build.py` generates the site into `public/` (HTML, sitemap.xml, RSS, etc.).
- Guides with a future `date:` stay hidden until that day.

## SEO schedule
- cPanel cron `deploy/seo-daily.sh` runs daily 08:30 Dubai: pulls, rebuilds (publishes due guides, updates sitemap), deploys, pings IndexNow. This works even without GitHub Actions.
- GitHub Action `.github/workflows/seo-schedule.yml` runs daily at 08:15 Dubai time: rebuilds, publishes any guide whose date has arrived, updates `sitemap.xml` lastmod for changed pages, commits to `main`, and pings IndexNow (Bing etc.).
- Google reads `sitemap.xml` (submitted once in Search Console).
- To add a new article: copy a file in `src/guides/`, change the front matter (title, desc, date, image, service), write the text, push.

## Deployment (cPanel)
- Repo cloned on the server to `~/repositories/ecopergola.uk`.
- Cron every 10 min runs `deploy/cpanel-pull.sh`, which pulls `main` and copies `public/` into `public_html`.
- `.cpanel.yml` also supports manual "Deploy HEAD Commit" from cPanel Git Version Control.

## Contact form
`public/contact.php` (from `src/static/contact.php`) emails info@ecopergola.ae with Cc info@ecosmartline.com, and keeps a backup log in `~/enquiries/` outside the web root.

## Audit → fix → reindex routine
1. Run `python3 src/build.py && python3 tools/seo_audit.py` (free, checks titles, descriptions, headings, alt text, links, sitemap). An OpenSEO site audit (project "Eco Pergola UK (ecopergola.uk)") adds a live crawl but costs credits.
2. Fix the issues in `src/build.py`, `src/data.py` or `src/guides/*.md`, run `python3 src/build.py`, commit, merge to `main`.
3. Weekly scheduled task does this every Monday before the 04:30 UTC daily job, so `seo-daily.sh` deploys and pings IndexNow for pages whose sitemap lastmod is today. Otherwise wait for the 10-minute cron deploy, then confirm the live page changed.
4. Ping IndexNow (Bing, Yandex, Seznam, Naver) with only the changed URLs, with OpenSEO `submit_indexnow_urls` (key file `596d52f61e1e4f38b3ee55c691df7795.txt`) or the key in `src/indexnow_key.txt`:
   `curl -X POST https://api.indexnow.org/indexnow -H 'Content-Type: application/json' -d '{"host":"ecopergola.uk","key":"<key>","keyLocation":"https://ecopergola.uk/<key>.txt","urlList":[...]}'`
5. Google does not use IndexNow: the sitemap `lastmod` tells Google; for important pages use URL Inspection → Request indexing in Search Console.
