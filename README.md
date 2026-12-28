# Peme969 YouTube Banner Studio

The banner editor is hosted as Cloudflare Worker static assets. The Python renderer and GitHub Actions workflow update the actual YouTube channel banner daily.

## Deploy the editor with Cloudflare Workers

The editor files are in `site/`. `wrangler.jsonc` configures that directory as the Worker's static assets, so Python source and GitHub workflow files are not published as website files.

1. In the Cloudflare dashboard, open **Workers & Pages → Create → Connect to Git**.
2. Connect `peme969/peme969-youtube-banner`, select `main`, and deploy it as a Worker using the repository's `wrangler.jsonc`. No framework build command is needed; the deploy command is `npx wrangler deploy`.
3. After the first deploy, open the Worker **Settings → Domains & Routes**, add the custom domain `banner.peme969.dev`, and save. Cloudflare manages the DNS record and TLS certificate for this Worker custom domain.
4. Before attaching the hostname to the Worker, remove `banner.peme969.dev` from the old GitHub Pages custom-domain setting and remove any `banner` DNS record that still points at GitHub Pages. Do not change the apex `peme969.dev` DNS records.

Cloudflare Workers Builds can deploy the Worker after pushes to `main`. To use a manually managed GitHub Actions deploy instead, configure `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` secrets with the permissions required by Wrangler.

## YouTube automation setup

The `.github/workflows/daily-banner.yml` job runs at 05:00 and 06:00 UTC and uploads once per day after midnight in `America/Chicago`, accounting for daylight-saving changes. It renders a seasonal 2560 × 1440 banner and updates YouTube directly; generated images are not committed. GitHub Actions schedules may start late during busy periods.

1. In Google Cloud, create/select a project and enable **YouTube Data API v3**.
2. Configure OAuth consent and create an OAuth client. Authorize the Google account that manages the channel. Keep the OAuth app eligible for ongoing refresh-token use; set the publishing status to **In production**, because in Testing the refresh token expires after 7 days.
3. Request `https://www.googleapis.com/auth/youtube` for channel branding update access. To get the refresh token, create a **Desktop app** OAuth client and run `python get_token.py` on your computer.
4. In repository **Settings → Secrets and variables → Actions**, add:

   | Name | Kind | Value |
   | --- | --- | --- |
   | `YOUTUBE_API_KEY` | Secret | API key for public channel statistics |
   | `GOOGLE_CLIENT_ID` | Secret | OAuth client ID |
   | `GOOGLE_CLIENT_SECRET` | Secret | OAuth client secret |
   | `YOUTUBE_REFRESH_TOKEN` | Secret | Refresh token from the managing Google account |
   | `YOUTUBE_CHANNEL_ID` | Variable | Target channel ID |

Never commit OAuth credentials or paste them into the editor.

## Editing

Open the Worker URL to use the studio. It supports Minimal, Milestones, Dot trail and Orbit progress displays, seasonal previews, typography and milestone controls, PNG export, and `design.json` export. To use an editor configuration in the daily YouTube upload, update the root `design.json` in the repository with the exported values and commit the change.

## Winter design

From December to February the banner is the snow-capped ice bar drawn by `winter.py`, using the layers in `assets/winter/`. It takes its goal from `design.json`; the design, font and headline options apply to the other seasons only. When a goal is reached, every season moves on to the next one in `GOALS` in `winter.py`. Preview any count with `python winter.py --subs 312`.

From 1,000 subscribers up, YouTube's API rounds the count to three significant digits. Font licenses are in `fonts/`.

## Local renderer

```sh
python -m pip install -r requirements.txt
python banner.py
```

The renderer writes `banner.png` locally. The scheduled workflow does not commit generated images.
