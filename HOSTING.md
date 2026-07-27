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

1. **Buy the domain.** Nobody can do this but you (it's a purchase). `logic-systems.co`
   is the name used as a placeholder throughout; check availability, or pick any
   variant. Cloudflare Registrar, Porkbun, or Namecheap are all fine (~$10-30/yr).
2. **Make the contact email real.** The site's contact link is `hello@logic-systems.co`,
   which DOES NOT EXIST yet. Either set up free email forwarding on your new domain
   (Cloudflare Email Routing or ImprovMX: hello@yourdomain -> your Gmail) or edit the
   `mailto:` in `index.html` to an address you actually check.
3. **Update the domain in three files** (search for `logic-systems.co`):
   `index.html` (canonical + og:url + og:image + twitter:image), `robots.txt`, `sitemap.xml`.
4. Optional but nice: drop the founder photo and demo videos into a `media/` folder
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

**Custom domain:** repo Settings -> Pages -> Custom domain -> enter your domain and
check "Enforce HTTPS". At your DNS provider add:

| Type | Name | Value |
|---|---|---|
| A | @ | 185.199.108.153 |
| A | @ | 185.199.109.153 |
| A | @ | 185.199.110.153 |
| A | @ | 185.199.111.153 |
| CNAME | www | `<your-username>.github.io` |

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
