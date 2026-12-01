# Shadow Messenger

Shadow Messenger is a Matrix client with themed conversations, encrypted messaging, device verification and account recovery.

The Linux 0.1.3 package ships with ShadowRealm-OS R5. The [Windows client](windows/README.md) and [Android companion](android/README.md) are separate development previews. Changes to these previews do not replace the published Linux package or installer.

## Accounts and conversations

Use an HTTPS Matrix homeserver and an account on that provider. Your operating-system login is separate from your Matrix account. Creating accounts depends on the provider: some accept registration in the app; others require a website, invitation or another sign-in method.

The desktop client provides a connection list, direct conversations, private groups, invitations, older history, message queues and retry controls. Conversations have separate drafts, timestamps and day separators. Enter sends a message; Shift+Enter inserts a line break. Available commands include `/me`, `/away`, `/back`, `/status`, `/shrug` and `/help`.

New direct and group conversations enable encryption before inviting people. Existing rooms display their encryption state. Sending to an unencrypted room requires an explicit choice. Unavailable encryption keys produce a clear notice rather than unreadable ciphertext.

Devices & security provides number-comparison verification. Account recovery can create an encrypted backup or restore one with an existing recovery key. Save the recovery key outside the app before relying on it for older history. Setup does not silently replace an existing identity or backup.

The Windows preview and current desktop source include file attachments up to 25 MiB. Files use the room's encryption; downloads are checked before saving, never opened automatically and never overwrite an existing file. These attachment changes are not included in the frozen Linux 0.1.3 package.

## Appearance and notifications

The desktop client has twelve palettes, matching Messenger artwork, and saved text-size controls under Preferences → Appearance. Text size ranges from 75% to 200%; defaults are 100% on Linux and 125% on Windows.

Presence and custom away messages are shared through Matrix. Do Not Disturb and Invisible suppress alerts and sounds. Notification previews can hide message text. Four original chimes distinguish messages, mentions, sign-on and sign-off; each has a preview and reset control. Windows custom sounds use WAV files.

Notifications arrive while the desktop app is running. Linux alerts have an Open action; Windows alerts open Messenger or the conversation when selected. Closing the app exits it; there is no closed-app background push service.

Android has its own touch interface and feature scope; see its [guide](android/README.md).

## Storage and privacy

Session credentials and SDK store passphrases use Secret Service on Linux, Credential Manager on Windows and Android Keystore on Android. Account databases use the Matrix SDK's encrypted storage. There is no plaintext credential fallback. Windows profiles live under `%LOCALAPPDATA%\Shadow Messenger`, outside the portable program folder.

The application does not operate a homeserver or include advertising or analytics. Your chosen Matrix provider handles account and server-side metadata. End-to-end encryption does not conceal all connection or room metadata from that provider.

Sign out before removing a saved account when possible so its server-side session is revoked. Keep recovery material separately. The previews still need broader provider, independent-client, accessibility and device coverage. Incoming verification reliability also needs wider coverage; cancel a stalled request before starting another.

## Build the desktop client

From this directory, use Rust 1.96 or later, GTK 4.8 or later development libraries, pkg-config, a C compiler, OpenSSL, SQLite and D-Bus development libraries. Dependency lockfiles are included.

```sh
cargo test --locked --manifest-path core/Cargo.toml
CARGO_BUILD_JOBS=1 cargo build --locked --manifest-path native/Cargo.toml
cargo test --locked --manifest-path native/Cargo.toml
bash build-deb.sh ../outputs
```

The Debian builder uses a release build unless `MESSENGER_BINARY` supplies an existing binary. It installs the application, launcher, themed icon family and third-party notices. A Secret Service provider and PulseAudio-compatible or PipeWire sound player are required on Linux. Assign a new package version before distributing a changed Debian payload; published package versions are immutable.

Regenerate the original tones with `python3 generate-sounds.py`. To regenerate the icon family:

```sh
python3 packaging/build-icons.py ../branding/palettes.json packaging/icons
```

Windows build and test instructions are in [windows/README.md](windows/README.md) and [windows/tests/README.md](windows/tests/README.md). Android uses its included Gradle wrapper; see [android/README.md](android/README.md).

## Validation

The Windows acceptance suite exercises the compiled Windows executable against disposable TLS Matrix accounts: registration, sign-in, same-device restore, sign-out, encrypted invitations and messages, encrypted file transfer and integrity failures, device verification, recovery and historical decryption. It uses isolated credential namespaces and removes them after each case. All twelve desktop palette styles are parsed as part of the suite.

Fixture tests are ignored by ordinary `cargo test` runs. Run them only with disposable accounts, an isolated profile and the required local fixture settings. Do not point them at a personal account or desktop keyring. Build checks and fixture passes do not certify every public provider or every GUI interaction. Platform guides describe the remaining limits.

Original application source is MIT licensed. Dependencies retain their own licenses. Linux packages and Windows bundles include dependency notices and source locations; Android's guide records its distribution requirements.
