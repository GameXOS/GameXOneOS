# GameXOS Android 17 — OneOS image review
Requested deliverable: GameXOS.img.gz, not a new OneOS host APK.

The existing A37 hosted runtime and catalog checks are unchanged. This is an AOSP ARM64 ext4 image candidate, not a flashable ROM and not a verified OneOS guest. The existing OneOS host requires image-specific raw and compressed hashes, framework compatibility and runtime tests before registration. No new kernel is supplied; the hosted runtime uses the device kernel.

## Build
- Dedicated trusted x86_64 Linux runner labelled gamexos-aosp, at least 400 GB free, AOSP dependencies, repo, Java and Android SDK required. Prefer a private isolated runner; do not run untrusted PRs on it.
- Obtain GameXOS-A37-Android17-review-v2.zip from the developer privately, verify SHA-256 1416fdf239dcbc1a61ebedfa302e4c5c5c7e619bd6e61a83d620de3e6219b0a0. The binary archive is not committed here; review redistribution rights first.
- Set repository variables GAMEXOS_REVIEW_ARCHIVE (local absolute path on runner), GAMEXOS_BUILD_VOLUME (large local volume) and GAMEXOS_AOSP_RUNNER_READY=true. Push an image-build change to this branch or dispatch the workflow once available.
- Alternatively on the dedicated build host: bash gamexos-image/build-image.sh /path/to/review-v2.zip /large/new-work-dir /large/output
- The script builds the supplied ZFL launcher as a normal unprivileged app, uses Settings 0.6, ten companion APKs and supplied boot animation, and hides only duplicate launcher icons via the review package patch.
- The exact AOSP release manifest is recorded. The lunch target defaults to gsi_arm64-aosp_current-userdebug and can be overridden after upstream verification.

## Output and review
GameXOS.img.gz, SHA256SUMS, image-info.txt, aosp-manifest.xml. The workflow uploads the image only after actual filesystem checks and gzip round-trip hash verification. No placeholder output or bypass of OneOS guards. SDK/Soong build and runtime compatibility have not yet been demonstrated. Fadi should review the image-specific runtime integration and test on a spare device before accepting the PR.

## CI input resolution (updated)
The image job is never conditionally skipped. Without the dedicated runner, the standard GitHub runner runs the disk preflight and fails explicitly if insufficient. Run #2 reported 87 GiB free (insufficient).

The V2 archive may be supplied as a local runner path (GAMEXOS_REVIEW_ARCHIVE), as a file under gamexos-image/inputs/ (if stored appropriately; do not commit the 166 MiB ZIP as a normal Git blob), or via an HTTPS download URL stored as the Actions secret GAMEXOS_REVIEW_URL. The archive SHA-256 is checked before extraction. No URL credentials should be committed or printed. GAMEXOS_BUILD_VOLUME defaults to RUNNER_TEMP; set it to a large disk on the dedicated runner. The image remains unavailable until these infrastructure and input requirements are met.
