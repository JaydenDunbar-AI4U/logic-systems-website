# Hosting Guide — Logic Systems Website

The site is 100% static (no build step, no server code), so hosting is free on
every major platform. Everything below is already prepared; the only decisions
left are the domain name and which host to press the button on.

## What's already done

- `favicon.ico`, `apple-touch-icon.png`, and `og-image.png` (link previews) are in place
- Open Graph / Twitter meta tags in `index.html`
- `robots.txt`, `sitemap.xml`, branded `404.html`
- Git repository with a GitHub Actions workflow (`.github/workflows/deploy-pages.yml`)
  that auto-deploys to GitHub Pages on every push to `main`

## Before launch (do these, in order)

1. **Domain: DONE — `logicsystems.tech` is owned.** It is already wired into
   `index.html` (canonical + OG tags), `robots.txt`, and `sitemap.xml`.
2. **Make the contact email real.** The site's contact link is `hello@logicsystems.tech`,
   which does not receive mail until you set up forwarding on the domain. Free and
   5 minutes: Cloudflare Email Routing (if DNS is on Cloudflare) or ImprovMX
   (hello@logicsystems.tech -> your Gmail). Until then, clicking Contact sends mail
   into the void.
3. Optional but nice: drop the founder photo and demo videos into a `media/` folder
   and wire up the placeholders (instructions are in comments in `index.html`).

## Recommended: GitHub Pages (free, auto-deploys)

One-time setup, ~5 minutes:

```bash
gh auth login
```

```bash
cd "C:\Users\jayde\Logic Systems\logic-systems-website" && gh repo create logic-systems-website --public --source . --push
```

Then enable Pages (one command):

```bash
gh api repos/{owner}/logic-systems-website/pages -X POST -f build_type=workflow
```

Push to `main` after that and the included workflow deploys automatically. The site
goes live at `https://<your-username>.github.io/logic-systems-website/` immediately.

**Custom domain (`logicsystems.tech`):** at your DNS provider (wherever the domain
is registered) add:

| Type | Name | Value |
|---|---|---|
| A | @ | 185.199.108.153 |
| A | @ | 185.199.109.153 |
| A | @ | 185.199.110.153 |
| A | @ | 185.199.111.153 |
| CNAME | www | `<your-username>.github.io` |

Then attach the domain to Pages and enforce HTTPS (or use repo Settings -> Pages ->
Custom domain -> `logicsystems.tech` + check "Enforce HTTPS"):

```bash
gh api repos/{owner}/logic-systems-website/pages -X PUT -f cname=logicsystems.tech
```

```bash
gh api repos/{owner}/logic-systems-website/pages -X PUT -F https_enforced=true
```

DNS + the HTTPS certificate can take up to an hour to settle; after that the site
lives at https://logicsystems.tech and https://www.logicsystems.tech.

(Prefer keeping the repo private? GitHub Pages from a private repo requires a paid
plan; the code of a marketing site is public anyway once served, so public is fine.)

## Alternate: Netlify or Cloudflare Pages (equally good)

- **Netlify:** app.netlify.com -> "Add new site" -> drag the whole website folder onto
  the page. Done. Custom domain + HTTPS in site settings. Or connect the GitHub repo
  for auto-deploys.
- **Cloudflare Pages:** dash.cloudflare.com -> Workers & Pages -> "Create" -> connect
  the GitHub repo, framework preset "None", no build command, output dir `/`.
  Pairs perfectly with a domain bought on Cloudflare.

## Updating the site later

Edit files, then:

```bash
cd "C:\Users\jayde\Logic Systems\logic-systems-website" && git add -A && git commit -m "Update site" && git push
```

GitHub Pages redeploys automatically within a minute or two.

## 2026-10-10: the full site, and how to work on it

The site is now 24 pages generated from `_src/` by `build.py` (Python 3, no
dependencies). GitHub Pages still serves the committed HTML, so nothing
changed on the hosting side.

Edit, build, publish:

```bash
cd "C:\Users\jayde\Logic Systems\logic-systems-website" && python build.py
```

```bash
cd "C:\Users\jayde\Logic Systems\logic-systems-website" && git add -A && git commit -m "Site update" && git push
```

What lives where:

- `_src/site.json`: booking, contact form, analytics, and pricing-floor settings. Edit this, rebuild, done.
- `_src/pages/*.html`: one file per page. The JSON comment at the top sets the title, description, URL, and nav highlight.
- `_src/tools.json`: every tool. Tool pages, the tools index, and the footer list are all rendered from it.
- `_src/layout.html`: header, nav, footer.
- `css/site.css`: styles for the inner pages (home keeps `css/style.css`).
- `docs/SITE-RESEARCH.md`: the research behind the page set, booking choice, and form choice.

### Switch on booking (10 minutes)

Recommended: Cal.com, free. Sign up with hello@ (or Gmail), connect Google
Calendar, create a "30 min" event type with Google Meet, copy the public link
(looks like `https://cal.com/yourname/30min`). Then in `_src/site.json`:

```
"booking": { "provider": "cal", "url": "https://cal.com/yourname/30min" }
```

Fallback with no new account: Google Calendar > Create > Appointment schedule,
turn on Meet, copy the "Open booking page" link, and use `"provider": "google"`.

Rebuild and push. Until you do this, the Book page offers an email with a
prefilled message asking for three times.

### Switch on the contact form (5 minutes)

Web3Forms, free, 250 messages a month: create an access key at web3forms.com
for hello@, then:

```
"forms": { "provider": "web3forms", "access_key": "PASTE-KEY", "hcaptcha": true, "endpoint": "" }
```

Rebuild and push. Submissions redirect to `/thanks/`.

### Optional: analytics with no cookies

Cloudflare dashboard > Web Analytics > add the site > copy the token:

```
"analytics": { "provider": "cloudflare", "token": "PASTE-TOKEN", "domain": "logicsystems.tech" }
```

Then add one sentence naming it under "Analytics" in `_src/pages/legal-privacy.html`.

### Still to do by hand

- hello@ forwarding (Cloudflare Email Routing, free, DNS is already there).
- Founder photo: `media/jayden.jpg`, then swap the tag in `_src/pages/home.html` and `_src/pages/about.html`.
- The two AutoCAD films (see `demo/RECORDING-AUTOCAD.md`).
- Attorney review of `/legal/privacy/` and `/legal/terms/` alongside the MSA.
- Hosting: GitHub's terms say Pages is not for commercial SaaS sites. A brochure
  site is normally tolerated, but Cloudflare Pages is a free move if you'd
  rather not rely on that; DNS is already on Cloudflare.
