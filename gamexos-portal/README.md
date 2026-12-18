# GameXOS Portal

A static, independently maintained project hub for the experimental GameXOS preview collection in [GameXOS/OneiOS](https://github.com/GameXOS/OneiOS/tree/port/gamexos-dual-preview). It does not replace, rebrand, or modify the underlying OneOS guest images or existing device compatibility checks.

Live portal: [GameXOS Release Center](https://gamexos.github.io/OneiOS/).

## Portal features

| Area | Purpose |
| --- | --- |
| Downloads | Link to the project's published GitHub release assets and supported system cards. |
| Update Center | Latest published GameXOS manager and release history, generated from GitHub Releases. This is an update index, not an installer or background Android OTA service. |
| Test Lab | Publish machine-readable release artifact validation results. Hardware testing remains unverified. |
| Bug Reporter | Prepare a reviewable GitHub issue draft locally; the visitor chooses whether to submit it. |
| Telegram Bot 2.0 | Optional, one-way announcement to the existing project chat after a successful verified deployment. |
| DevLog | Project milestones and links to release history, source and development notes. |
| Wiki | Plain-language architecture, supported profiles, verification and troubleshooting notes. |
| Device Lab | Select exact pinned tablet candidate profiles; use the separate diagnostics APK when published. |
| GameX Store | Published release APK assets, original landscape wallpapers and portal themes. |
| GameX Cloud | Local browser preference export/import only; no account, remote sync or device files. |
| GameX Engine | Read-only Android diagnostics through the separately published Device Tools APK. |
| GameXOS PC | OneOS/ColorOS 17 / Pad 4 target, original optional Android tablet launcher; no firmware redistribution. |
| GameXOS Status | Public Actions observations and explicit manual live refresh; no uptime guarantees. |

The current collection is published as an experimental manager preview, [Collection Preview 5](https://github.com/GameXOS/OneiOS/releases/tag/gamexos-multi-preview-5). Its seven cards select existing guest-image options through upstream device/package compatibility checks. The labels do not represent seven newly developed operating systems. A37 and SM-X110 have experimental entries, not confirmed boots. No hardware boot, navigation, or performance claim is made by this portal.

## GameXOS PC tablet project

The tablet desktop targets the existing compatible OneOS/ColorOS 17 / Pad 4 guest profiles. The original Android shell uses public APIs and does not copy, modify or redistribute Samsung DeX, Samsung system services or proprietary UI assets. Existing ColorOS apps remain untouched. Actual guest boot, freeform multi-window, OEM Control Center hosting and external-display support depend on OS/device support and are not verified by the portal. The Device Lab lists the 16 identified upstream Pad 4 candidate tablet models, each untested. Other Tab A/S/FE/FE+ Wi-Fi and cellular models are future targets and not supported by inference. Downloads are shown only when the exact project release has its matching APK and checksum.

## Local build and preview

Run from the repository root with Node.js 22 or newer. No package installation or external build framework is required.

```sh
node gamexos-portal/scripts/build.mjs --offline
node gamexos-portal/scripts/test.mjs
```

Output: `gamexos-portal/dist/`. Offline mode uses checked-in public release metadata to make the interface previewable without GitHub network access. It does **not** verify downloaded release bytes, APK signatures, or device operation and must not be announced as verified.

Serve the output directory using a local static HTTP server for browser testing. Opening the HTML directly as a file is not recommended because the page fetches relative JSON manifests. Use a trusted development server already installed on your machine.

## Verified Actions build and publication

The GitHub Actions workflow builds the portal on the existing `port/gamexos-dual-preview` branch, refreshes release data from the repository, verifies the latest published manager's APK against its checksum and checks the APK archive, then tests the generated static output. It publishes the portal artifact before the Pages deployment. A build/test failure must prevent publishing that deployment.

For a repository that does not already use GitHub Actions as its Pages source:

1. Open the repository's **Settings > Pages**.
2. Choose **GitHub Actions** under Build and deployment.
3. In **Settings > Environments > github-pages**, keep the existing `main` branch rule and add the exact `port/gamexos-dual-preview` deployment branch rule. Do not switch the environment to unrestricted deployment.
4. Check the workflow run under **Actions** and use the Pages deployment URL returned by the successful deployment job. The first verified deployment is recorded in [Actions run 50238448005](https://github.com/GameXOS/OneiOS/actions/runs/50238448005).

Do not change the preview branch or redirect existing releases just to activate Pages. A custom domain, if desired, is a separate Pages configuration decision. No Pages URL should be advertised as live until the deployment succeeds and the site can be opened. If repository settings or deployment protection prevent Pages publication, the generated artifact may still be downloaded for review.

## Data and release guarantees

The browser reads static resources from `dist/data/`:

- `catalog.json`: system card, device profile, DevLog and Wiki content with current limitations.
- `updates.json`: refresh time, repository, newest qualifying manager release, published releases and their assets.
- `test-report.json`: check time, evidence/run reference, individual results and hardware state.
- `status.json`: public workflow observation; offline/unavailable states cannot assert success. The visitor may explicitly refresh from the public API. No private GitHub or device data is requested.

Normal Actions generation checks the actual public manager asset. A checksum verifies that downloaded bytes agree with a reference; it does not establish safety, device compatibility, ownership rights, or an official manufacturer endorsement. The portal does not redistribute upstream images or binaries. It links to the existing project release rather than duplicating APKs inside the static site.

The Test Lab is a host-side release artifact checker, not an emulator, physical-device test, or certification service. Hardware is marked `not-tested`. A pending, unavailable, skipped or absent test is not treated as passed.

## Announcements

The existing Telegram project destination is `@gamexoschat`. An optional `TELEGRAM_BOT_TOKEN` repository Actions secret is consumed only by the announcement step; the token is never included in static website files, messages or logs. No user lists, private messages, passwords, phone numbers, or account identifiers are collected.

The workflow invokes the narrow announcement helper after a successful verified deployment:

```sh
node gamexos-portal/scripts/announce.mjs
```

It expects the GitHub Actions environment variables `GITHUB_REPOSITORY` and `GITHUB_SHA`, the deployment's HTTPS URL in `GAME_XOS_SITE_URL`, and the optional existing bot secret. A missing token produces an explicit skip. A Telegram rejection fails the announcement step without exposing credentials. Offline validation cannot cause a live announcement.

To inspect the outgoing message locally without any network call, run the helper with `--dry-run` after building the portal, supplying the repository, current commit SHA, and anticipated Pages URL. Dry runs clearly distinguish unverified offline data from verified release data. Do not send a second notice for a retry of the same deployment. The announcement step is intentionally skipped on reruns to prevent duplicate messages. The next verified fresh portal deployment may send one new announcement.

The DevLog links to the project's existing YouTube channel [@GameXOS](https://www.youtube.com/@GameXOS). Video publication remains manual through the channel's permitted YouTube Studio workflow; the portal does not authorize or call YouTube APIs. Do not circumvent upload limits.

## Privacy and support

The static portal has no analytics, telemetry, account sign-in, or remote form submission. The Bug Reporter should be used only to compose and review a minimal report locally. GitHub issues may be public: leave out passwords, API keys, tokens, device serial numbers, private logs and personal information. Review the issue before submitting it to the project.

Use the release notes to check exact model compatibility and known limitations. Never assume a card is a validated physical-device port or that guest-image availability overrides an upstream profile gate. Submit issues to the existing project repository. Hardware validation requires a real authorized device and should be reported separately with reproducible evidence.

The tablet preview release also includes the original optional Aurora Array Android-format bootanimation ZIP. The portal links it only when the published asset and combined checksum exist. It has not been installed into the actual ColorOS guest.
