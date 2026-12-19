# GameXOS SM-X610 Input Lab 0.1

A separate Android diagnostic application. It links the original C HID
translation core from `oneos-pc/porting/input` into a native ARM64 library
and an x86_64 library for the Android emulator. Real Android MotionEvents
are passed through JNI to the same contact/pen encoder used in the ARM64
lab. The canvas visualizes contacts, pen position and hover; the UI
counts successful HID frames and rejected frames.

No permission, root, network access, persistent reports, shell, flash,
partition write, or input injection. User-initiated report copy only.
The report excludes network addresses, device descriptors, serials, raw
contact traces and individual IDs. It includes model/API, Android framework
axis range/resolution, observed pressure and frame counts. It is not a
Windows device driver; the generated reports are not injected anywhere.

Test on an ordinary Android session: open the app, move multiple fingers
inside the marked area, lift them, then use the S Pen, including hover and
its primary barrel button if available. Copy the report for review.
Physical geometry values in the native encoder are synthetic test
calibration; view coordinates are normalized and Android pressure is
clamped for the encoder. Android framework ranges are **not** raw SPI/I2C
register ranges. Eraser, tilt mapping and palm rejection are not tested.
No physical dualboot or Windows installation is enabled.

Build CI: the APK is built and signature/manifest checked before uploading.
An emulator smoke-test job separately checks JNI loading and touchscreen
events; only the actual tablet can verify its physical Android inputs.
The APK uses a per-build development signing key; upgrading a previous
build signed with a different key is not supported.
