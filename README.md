# <img width="48" height="48" alt="EverFrame logo" src="assets/brand/everframe-icon.png"> everframe ._.

![EverFrame: a YouTube banner that updates itself every day](assets/brand/everframe-banner.png)

[Website](https://everframe.peme969.dev) | [Privacy policy](https://everframe.peme969.dev/privacy) | [Terms of service](https://everframe.peme969.dev/terms)

Every day just after midnight Central, GitHub Actions reads the subscriber count for
@peme969, draws a 2560x1440 snow-capped progress bar and sets it as the channel banner.

## Setup

1. In [Google Cloud](https://console.cloud.google.com), enable **YouTube Data API v3**
   and create an **API key**.
2. Under **OAuth consent screen**, choose *External*, then **Audience > Publish app**.
   While the app is in Testing, the sign-in expires after 7 days.
3. Under **Clients**, create a **Desktop app** client. Copy the secret right away.
4. Run `python get_token.py` on your computer and sign in with the channel's account.
5. In this repo, open **Settings > Secrets and variables > Actions** and add:

   | Name | Kind |
   | --- | --- |
   | `YOUTUBE_API_KEY` | Secret |
   | `GOOGLE_CLIENT_ID` | Secret |
   | `GOOGLE_CLIENT_SECRET` | Secret |
   | `YOUTUBE_REFRESH_TOKEN` | Secret |
   | `YOUTUBE_CHANNEL_ID` | Variable |

6. Run **Actions > Daily YouTube banner** with "Upload now" ticked.

Never commit keys or tokens. This repo is public.

## Admin dashboard

<https://everframe.peme969.dev/admin> shows whether today's banner is live, uptime, the full
banner images, and every run with its log. It can only read. In Cloudflare, open the
**peme969-youtube-banner** Worker, then **Settings > Variables and Secrets**, and add two **Secrets**:

| Name | Value |
| --- | --- |
| `ADMIN_PASSWORD` | A long password used nowhere else, at least 12 characters |
| `GITHUB_TOKEN` | A [fine-grained token](https://github.com/settings/personal-access-tokens/new) for this repo only, with **Actions: Read-only** |

Changing either one signs everyone out. Each run also publishes `banner-full.png`,
`youtube-live.png` and `report.json` as artifacts for 30 days.

## Files

| File | What it does |
| --- | --- |
| `winter.py` | Draws the banner. Change the goals in `GOALS`. |
| `banner.py` | Reads the count, publishes the banner, updates `history.json` |
| `get_token.py` | One-time sign-in for the refresh token |
| `assets/`, `fonts/` | Artwork layers, logo, fonts and their licenses |
| `site/`, `wrangler.jsonc` | The website and its Cloudflare Workers settings |
| `src/` | Sign-in and data for the admin dashboard |

Preview any count without touching the channel:

```sh
pip install -r requirements.txt
python winter.py --subs 312
```

From 1,000 subscribers up, YouTube's API rounds the count to three significant digits.
