# Stable announcement gate

Only a push of stable.json and its binary detached SHA-256 signature stable.sig on port/gamexos-dual-preview can start this workflow. Store the independent QA public key in ONEOS_PC_QA_PUBLIC_KEY, never a private key. The existing TELEGRAM_BOT_TOKEN secret is scoped to the send step. No report or key is bundled. Lab and preview runs cannot announce.

The QA signer must review real per-model logs and release hashes before signing. See verify.py for required fields and exact test names. A stable GitHub release must contain the independently distributed OneOS-PC-Installer.zip with no Microsoft payload. The portal must publish data/oneos-pc-stable.json with the same tag and installer_sha256. No available board qualifies today. A notice tag reserves the send attempt once per version. If delivery is uncertain, check the chat manually before any action.
