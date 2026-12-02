# Shadow Messenger for Android

A native Android companion to Shadow Messenger, using the official Matrix Rust SDK Android bindings. The Android beta is available from the Messenger Android release page.

## Install

The preview APK supports Android 8.0 or later on ARM64 phones/tablets and x86-64 emulators. Transfer the complete APK to your device, open it, and allow installation from that source if Android asks. Developer mode and USB debugging are not needed for ordinary APK installation. Turn off that source's installation permission afterward if you do not use it.

Public APKs are non-debuggable release builds signed with the ShadowRealm-OS Android publisher certificate. Its SHA-256 fingerprint is `b875f70b1bbf6d94f8731e7b533dce5fe1873c2911c688c310178b264640df10`. Keep private signing files outside the repository. Android cannot update a differently signed private preview in place.

## Use

Sign in with a password-based Matrix account and an HTTPS homeserver. Restore saved account reopens the same device session. Conversations show encryption status explicitly. New conversations are private encrypted direct-message rooms. Invitations can be accepted from the conversation list. Attach file sends files up to 25 MiB through the SDK, with encryption in encrypted rooms. Save file writes a received file only to the location you choose. Uploads and saved files are limited to 25 MiB; if the sender omitted its size, the SDK may fetch the file before that save limit can be checked. The SDK manages encryption, room keys, send queues and decryption. Recover encryption keys accepts your existing Matrix recovery key.

Settings contains twelve Messenger palettes with matching application artwork, text size, a sound preview, a notification preview, account/device and recovery status, and sign-out. Text also follows Android's system font size. Preferences remain local to the Android app.

The app syncs only while it is in the foreground. Background push, SSO, calls, and interactive device verification are not part of this preview. Do not use this preview as your only copy of an account's recovery material.

## Privacy and storage

The account password is not saved. Android Keystore encrypts the saved session and the SDK store passphrase using AES-GCM. Profiles are stored in the app's private, excluded-from-backup directory. No analytics, advertising, contacts, location, microphone or camera integration is included. Notification permission is requested only when using the notification preview. Homeserver TLS verification remains enabled and homeserver addresses must use HTTPS. The official rustls Android verifier may fetch signed certificate-revocation lists from its predefined certificate-authority domains over HTTP; this does not permit HTTP homeservers.

Sign-out revokes this device session before clearing its local account store. Uninstalling clears local app data but does not revoke an account's server-side session; sign out first when possible.

## Build

The Matrix SDK also requires the official rustls Android verifier support component and native Android context initialization; both are included.

Use JDK 17 or 21, Gradle 8.7, and Android SDK platform 36/build tools. Studio's newer JDK 25 cannot run this Gradle version. Set the SDK path in your private local.properties or ANDROID_HOME.

```sh
./gradlew :app:assembleDebug :app:testDebugUnitTest :app:assembleDebugAndroidTest
```

On Windows, use `gradlew.bat` instead. If needed on Linux, make the wrapper executable with `chmod +x gradlew`.

The APK is app/build/outputs/apk/debug/app-debug.apk. Production signing keys are not stored in this project.

Device smoke tests run with `gradle :app:connectedDebugAndroidTest`. The optional Matrix acceptance test requires a disposable HTTPS Synapse fixture, two throwaway accounts and its test CA in the app-private files directory. A private `-PqaCertificate=/path/to/ca.crt` debug-build property generates a localhost-only QA trust anchor and enables the compile-time QA_FIXTURE flag. The QA-only loopback client trusts only that CA through WebPKI and retains certificate chain, expiry and hostname checks. Normal builds do not include that CA and use unaltered platform TLS verification. Fixtures and accounts must stay outside the repository. Tests never contact a public provider or reuse a personal account.

## Dependency provenance

The native SDK identifies itself as Matrix Rust SDK commit `1278a0d747d772b387fd301afbf7ac788c3dfae8`. Maven artifacts and build inputs are recorded in dependency-provenance.json. The `:app:runtimeInventory` task records resolved Android runtime modules and their SHA-256 hashes.

## Licensing

Application source uses the repository's MIT license. The Matrix bindings and their dependencies keep their upstream licenses. License texts are included in the app assets. The APK includes dependency-notices.zip, containing the pinned native SDK and Rust standard-library lockfile inventories, attribution, license texts and Java dependency metadata. The Android release also supplies the notice ZIP and matching third-party source archives. The lockfile inventory includes optional and build dependencies conservatively.

## Public release build

Run `./gradlew :app:assembleRelease` without any QA certificate property. Sign `app/build/outputs/apk/release/app-release-unsigned.apk` with Android SDK `apksigner` using the existing publisher keystore, then run `apksigner verify --verbose --print-certs` on the output. Never commit the keystore or password. A QA certificate property is rejected for release tasks.

Regenerate native notices with `collect-native-notices.py`, using the exact SDK Cargo.lock and the pinned Rust library Cargo.lock; dependency-provenance.json identifies the source revisions. Keep both notice inventories and their source archive hashes with the release.
