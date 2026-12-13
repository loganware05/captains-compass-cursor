# Handy v0.10.3 security audit

- Date: 2026-12-12
- Repo: https://github.com/cjpais/Handy
- Tag: `v0.10.3` @ `bd77b22ee33231114da09aff91b37810b9d0e955`
- Scope: source review, release integrity, privacy posture, dependency advisories, and a secure local-use profile for dictation into AI prompts
- Out of scope: installing Handy, granting macOS permissions, and any NorthStar product changes
- Verdict: **Conditional GO** for local dictation after signature checks and hardened settings. Do not enable cloud post-processing or the transcription hook for prompt dictation.

## Artifact verification

| Check | Result |
|---|---|
| GitHub release | `v0.10.3` published 2026-12-07 |
| macOS ARM DMG SHA-256 | `b3309a06ff4ed8b9347761051207827a430181038ba9d2f6f589b09032a25a83` |
| Updater tarball SHA-256 | `2787fa6a4bfd645c20307c3cbe1dce17d4bb906f8400ecc430c4d5cc8e48f097` |
| Tauri minisign on `Handy_aarch64.app.tar.gz` | Valid; key id `BAB72095206601F9` |
| `latest.json` darwin-aarch64 signature | Matches the `.sig` file |
| Apple codesign | Developer ID Application: Christopher Pais (`UWFLB4GC25`); hardened runtime |
| Gatekeeper | `accepted`, `source=Notarized Developer ID` |
| App notarization ticket | Stapled and valid |
| DMG notarization ticket | Not stapled (the app inside is stapled) |
| Entitlements | Microphone and audio-input only |

Install from the official GitHub DMG, not the community Homebrew cask. Homebrew is documented as unofficial and may lag the signed release.

## What Handy is

Handy is a Tauri 2 desktop speech-to-text app. A global shortcut records the microphone, local models transcribe, and the text is pasted into the focused field. Transcription is on-device. Network use in the default path is model download and update checks.

## Findings

### High — inherent to paste-anywhere dictation

Handy needs macOS Accessibility so it can type or paste into other apps. That permission is required for the product, and it is also a powerful local capability. Keep the shortcut hold-to-talk, keep auto-submit off, and treat any field that currently has focus as the destination of the next dictation.

### Medium

1. **Unencrypted local store.** History, WAV recordings, settings, and optional API keys live under `~/Library/Application Support/com.pais.handy/` with OS account permissions only. Anyone who can read that directory can read recent prompts.
2. **API keys returned to the webview.** `get_app_settings` returns full `AppSettings`, including `post_process_api_keys`. Keys are redacted in Debug logs, not in the settings IPC payload.
3. **Tauri CSP is `null` and the asset protocol scope is `**`.** Release-note markdown is allowlisted and HTML is skipped, which reduces XSS risk. The missing CSP still leaves less defense in depth if the webview is later compromised.
4. **Transcription hook executes a local binary.** If `hooks/transcription` exists, Handy runs it with the transcript on stdin and pastes stdout. A 30s timeout and failure fallback exist. Any process that can write that path can rewrite pasted prompt text. Leave the hook absent for this use case.
5. **Custom models skip SHA-256.** Catalog and URL models verify hashes. User-dropped `.bin` files do not.
6. **Clipboard paste race.** Handy restores the previous clipboard after a delay. Under load, the target app can paste the old clipboard. Debug paste-delay settings exist.
7. **Local IPC can start recording.** Another process running as the same user can invoke `--toggle-transcription`. This is a local same-user control path, not a remote one.
8. **No `SECURITY.md` / CODEOWNERS / Dependabot config** in the tagged tree. CI runs tests and builds; this audit found no cargo-audit or npm-audit job.

### Low

- Default history keeps 5 entries and matching recordings (`PreserveLimit`).
- Update checks are on by default.
- Updater endpoint is GitHub Releases `latest.json`, authenticated by the minisign key in `tauri.conf.json`.
- Four git-pinned dependencies: `cjpais/hf-hub`, `rustdesk-org/rdev`, `cjpais/tao`, `ahkohd/tauri-nspanel`.
- OSV reported 36 crates.io packages and 22 npm packages with advisories. Most npm hits are Vite/dev tooling. Runtime-relevant items include i18next (moderate), Zod (high, DoS on oversized collections), tar/zip crates (extraction helpers; this tree does not call `ZipArchive`/`tar::` in app source), and bundled `webpki-roots` trust of distrusted emSign intermediates.
- rustls `0.23.46` and rustls-webpki `0.103.16` are present; v0.10.1 already shipped the earlier TLS advisory bump.

## Privacy posture (verified against docs and code)

- No account, no first-party telemetry found in the tagged source search.
- Audio and transcripts stay local unless post-processing is enabled and invoked.
- Model downloads contact Hugging Face and, on fallback, `blob.handy.computer`.
- Cloud post-processing is off by default.

## Secure-use profile for AI prompting

Apply after install, before first dictation of prompts:

1. Install `/tmp` or Downloads copy of `Handy_0.10.3_aarch64.dmg` only after the SHA-256 and Gatekeeper checks above.
2. Grant Microphone and Accessibility. Confirm Login Items shows Christopher Pais; that is expected.
3. Leave **Experimental / Post Processing** off.
4. Leave **Auto Submit** off so a dictation cannot press Enter in a chat or terminal.
5. Set **History Limit** to `0` if prompts may include secrets; otherwise keep a small limit and enable recording auto-delete.
6. Keep **Don't Modify Clipboard** so the previous clipboard is restored.
7. Do not create `hooks/transcription`.
8. Do not load custom unverified models.
9. Prefer Parakeet V3 for English prompting speed; use Whisper if digits and broader languages matter.
10. Hold-to-talk rather than toggle, so the mic is live only while the shortcut is held.
11. Never dictate API keys, passwords, or other secrets.
12. After first launch, inspect `~/Library/Application Support/com.pais.handy/` and confirm no hook file exists.

## Residual risk

Even with the profile above, Handy is a local microphone plus Accessibility agent. Compromised same-user software can read history files or toggle recording. Cloud prompt hygiene still applies after text lands in Cursor or T3.

## Recommendation

Captain may install the verified v0.10.3 DMG and apply the secure-use profile. Installation was not performed in this audit.
