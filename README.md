# Peme969 YouTube Banner Studio

A small static design studio for a 2560 × 1440 YouTube channel banner, plus a Python renderer and a scheduled GitHub Actions job that can publish the current seasonal banner directly to YouTube. The editor has no server and stores its working state in the current browser.

## What is here

- `index.html`, `styles.css`, `app.js`: responsive editor with Minimal, Milestones, Dot trail and Orbit progress treatments; typography, headline, subscriber count and goal controls; live seasonal preview; PNG and `design.json` exports.
- `banner.py`: daily image renderer with four calendar-selected illustrated scenes and YouTube upload flow.
- `.github/workflows/pages.yml`: deploys the editor to GitHub Pages.
- `.github/workflows/daily-banner.yml`: checks the clock at both UTC offsets used by Central Time and uploads once in the midnight window. Generated PNGs are not committed.

The daily banner uses `design.json` in the repository. The browser editor is a separate static page. To carry a browser edit into the daily upload, export its `design.json` and replace the repository file with that exported content in a commit.

## GitHub Pages and domain

In the repository, open **Settings → Pages** and choose **GitHub Actions** as the build and deployment source. Add this DNS record with your domain provider:

| Type | Name | Target |
| --- | --- | --- |
| CNAME | `banner` | `peme969.github.io` |

GitHub Pages will serve the studio at `https://banner.peme969.dev` after DNS and certificate provisioning complete. Keep the `CNAME` file in the repository.

## YouTube automation setup

1. In Google Cloud, create/select a project and enable **YouTube Data API v3**.
2. Configure OAuth consent and create an OAuth client. The channel banner API needs an OAuth access token for an account that owns/manages the target channel. Keep the OAuth app eligible for ongoing refresh token use; Google's OAuth Testing state commonly limits refresh token lifetime.
3. Request the `https://www.googleapis.com/auth/youtube` scope. `channelBanners.insert` accepts upload scope, while applying the returned banner URL through `channels.update` needs channel management access.
4. In repository **Settings → Secrets and variables → Actions**, add:

   | Name | Kind | Value |
   | --- | --- | --- |
   | `YOUTUBE_API_KEY` | Secret | API key for public channel statistics |
   | `GOOGLE_CLIENT_ID` | Secret | OAuth client ID |
   | `GOOGLE_CLIENT_SECRET` | Secret | OAuth client secret |
   | `YOUTUBE_REFRESH_TOKEN` | Secret | Refresh token from the managing Google account |
   | `YOUTUBE_CHANNEL_ID` | Variable | Target channel ID |

Never commit OAuth credentials or paste them into the editor. The API key is used only to read public statistics. The OAuth refresh token authorizes the upload and branding update.

The workflow cron runs at 05:00 and 06:00 UTC. The script proceeds only during the midnight window in `America/Chicago`, so the correct UTC run is selected after daylight-saving changes. GitHub scheduled jobs can start late during busy periods, and GitHub Actions is not a guaranteed real-time scheduler.

To manually publish immediately, use the workflow's **Run workflow** action and set **Upload now instead of waiting for midnight Central**. Leave it off to keep the midnight guard.

## Local use

Open `index.html` in a browser to design and export a PNG. To run the repository renderer locally:

```sh
python -m pip install -r requirements.txt
python banner.py
```

The renderer writes `banner.png` in the working copy. The daily workflow does not commit this generated file.
