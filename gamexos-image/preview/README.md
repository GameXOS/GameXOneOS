# Low disk image preview

This is a separate image-only CI path for a standard runner. It uses the exact publicly mirrored OneOS LineageOS24 Android 17 ext4 base recorded in OneOS Images.kt (compressed and raw SHA-256 pinned) and the ten previously built companion APKs. It modifies a local image file, not any device, and checks filesystem integrity, APK contents, SELinux labels and gzip round-trip integrity. It does not bypass OneOS catalog checks or claim A37 runtime compatibility.

The preview deliberately does not include the exact Settings 0.6, modified ZFL or supplied boot animation because those files have not been transferred to GitHub. Its filename is GameXOS-preview.img.gz, not the final GameXOS.img.gz. The full source build remains separate. Review the base image's third-party notices and redistribution permissions before distributing externally. No new OneOS APK is built.
