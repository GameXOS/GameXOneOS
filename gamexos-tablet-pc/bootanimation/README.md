# GameXOS PC "Aurora Array" boot animation

An original 16:10 landscape concept for the tablet desktop project: a dark aurora gradient, three converging luminous glass panels, a crossed-ribbon emblem, and custom drawn GameXOS PC lettering. No Samsung, ColorOS, or other vendor artwork, font file, or binary is reused.

This is an **optional standalone Android-format artwork package**, not an installed system modification. Neither the OneOS guest nor the stock ColorOS boot animation is modified by generating this file. Compatibility with an individual guest boot implementation, its path/permissions and device playback must be independently verified before any future integration. No flashing, root, or installation is performed here.

## Build and validate

Node.js 20 or newer; no npm dependencies or image tools required.

```sh
node gamexos-tablet-pc/bootanimation/build.mjs out/gamexos-pc-bootanimation
node gamexos-tablet-pc/bootanimation/verify.mjs out/gamexos-pc-bootanimation/GameXOS-PC-bootanimation.zip
(
  cd out/gamexos-pc-bootanimation
  sha256sum -c GameXOS-PC-bootanimation.zip.sha256
)
```

The deterministic ZIP uses only STORE entries and the Android bootanimation structure: 960×600 landscape at 24 fps, a 48-frame finite intro (2 seconds) followed by a 24-frame idle loop (1 second, repeated until Android signals completion). The manifest is `desc.txt`, with `p 1 0 part0` and `p 0 0 part1`. PNGs are 8-bit RGB with sequential names. The verifier checks the archive and PNG headers, CRCs, decoded rows, image sizes, filenames, manifest, distinct frames and exact intro-to-idle continuity before the ZIP's SHA-256 checksum is written. This is host package validation only, not a physical boot or a promise of correct portrait playback or OS integration.

Only these reviewed source files are committed. The generated ZIP and checksum are build output.
