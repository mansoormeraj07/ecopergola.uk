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
