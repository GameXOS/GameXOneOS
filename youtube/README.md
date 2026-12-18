# GameXOS video automation

The separate Actions workflow renders a 15-second 1920×1080 teaser and a 1080×1920 vertical version. These are original motion-graphic promos, not screenshots, footage of a working OS, or promises of compatibility. Both files are fully decoded and checked before the artifact is uploaded. The verified APK workflow can call this workflow only after a newly published release succeeds.

## Channel-owner setup

Target: https://www.youtube.com/@GameXOS

Rendering works without credentials. Upload stays off until the authorized channel owner configures it. Use an eligible YouTube Data API OAuth project and authorize the intended channel through Google's official consent flow; do not use passwords or circumvent account restrictions. The refresh token needs YouTube upload and read-only scopes: `https://www.googleapis.com/auth/youtube.upload` and `https://www.googleapis.com/auth/youtube.readonly`. The read-only scope verifies the channel and detects duplicate uploads. Never paste credentials in chat or commit them.

In repository Settings → Secrets and variables → Actions, the channel owner sets:

- Secrets: `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`.
- Variables: `YOUTUBE_ENABLED=true` to opt in; `YOUTUBE_MADE_FOR_KIDS=true` or `false` according to the owner's actual audience designation; `YOUTUBE_PRIVACY=private` by default (or `unlisted` / `public` if chosen by the owner).
- Optional variable: `YOUTUBE_TELEGRAM=true` to post both processed public links to the existing @gamexoschat using the existing `TELEGRAM_BOT_TOKEN` secret.

The authorization is rejected if the associated channel doesn't match @GameXOS. YouTube's actual visibility and processing status are checked before announcing links. Uploads have a stable ID in the description to avoid duplicates on reruns. No Telegram announcement is made for private or unlisted uploads.

To render the teaser, use the GameXOS - YouTube video and Shorts workflow on the preview branch. A push touching this workflow or its scripts renders only; it never publishes. A manual run with publish selected requests upload; otherwise only the artifact is produced. GitHub's manual dispatch UI requires the workflow to exist on the default branch; while this project stays on its preview branch, the push/reusable workflow paths still work. On future successfully published release builds, the reusable workflow is invoked with the tag and the upload option; it still requires explicit channel-owner configuration.

If a run fails after an upload, check YouTube Studio before retrying. A missing or unverified OAuth project, account limits, or YouTube's privacy/processing restrictions may prevent publication. The workflow will not fake success or bypass limits.
