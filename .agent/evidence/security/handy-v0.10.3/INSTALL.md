# Handy v0.10.3 local install

- Date: 2026-12-12
- App: `/Applications/Handy.app`
- Version: 0.10.3
- Bundle ID: `com.pais.handy`
- Signer: Developer ID Application: Christopher Pais (`UWFLB4GC25`)
- Gatekeeper: accepted, Notarized Developer ID
- DMG SHA-256: `b3309a06ff4ed8b9347761051207827a430181038ba9d2f6f589b09032a25a83`

## Installed model

- File: `~/Library/Application Support/com.pais.handy/models/parakeet-tdt-0.6b-v3-Q8_0.gguf`
- Size: 739508576
- SHA-256: `5859f77944efcd8eafa23a6350731960b2b55b2203df51f319665c807d802cc7`
- Catalog revision: `85ac09ea12fc4b1112fa76810059364bc6adc9de`
- Registry id: `handy-computer/parakeet-tdt-0.6b-v3-gguf/parakeet-tdt-0.6b-v3-Q8_0.gguf`
- `handy --list-models --json` reports `is_downloaded: true`

Bundled VAD `silero-vad-v6.2-F32.gguf` hash matched catalog.

## Hardened settings applied

- Push-to-talk
- History limit 0
- Recording retention never
- Post-processing off
- Auto-submit off
- Experimental features off
- Clipboard restore (`dont_modify`) plus Reliable Paste
- Always-on microphone off
- Autostart off
- No `hooks/transcription`
- Data directory mode 700; settings and history 600

## Remaining Captain action

macOS Microphone and Accessibility permissions cannot be granted from this session. System Settings privacy panes were opened. Dictation paste will not work until Handy is allowed in both lists.
