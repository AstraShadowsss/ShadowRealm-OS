# Shadow Messenger

Encrypted Matrix conversations on Linux, Windows and Android, with coordinated themes, local preferences and no advertising or analytics.

## Downloads

| Platform | Download | Requirements |
| --- | --- | --- |
| Windows preview | [Portable ZIP](https://github.com/AstraShadowsss/ShadowRealm-OS/releases/download/messenger-windows-v0.1.3-beta1/Shadow-Messenger-Windows-0.1.3-beta1-portable.zip) | 64-bit Windows 10 or 11 |
| Android beta | [APK](https://github.com/AstraShadowsss/ShadowRealm-OS/releases/download/messenger-android-v0.1.0-beta1/Shadow-Messenger-Android-0.1.0-beta1.apk) | Android 8 or later, ARM64 or x86-64 |
| ShadowRealm-OS | Software & Updates | Included in the R5 desktop; updates use the signed APT feed |

[Windows checksums and notices](https://github.com/AstraShadowsss/ShadowRealm-OS/releases/tag/messenger-windows-v0.1.3-beta1) · [Android checksums, notices and source](https://github.com/AstraShadowsss/ShadowRealm-OS/releases/tag/messenger-android-v0.1.0-beta1)

### Windows

Extract the entire ZIP, then open **Shadow Messenger.exe**. Keep the bundled folders together. There is no installer, and no separate runtime or administrator access is needed.

![Shadow Messenger on Windows](../screenshots/messenger/windows-sign-in.png)

The program is portable; your account data stays separately in `%LOCALAPPDATA%\Shadow Messenger`. Session credentials use Windows Credential Manager. Copying the application folder does not copy your account. Sign out before deleting an account's local profile.

Windows may identify the executable as an unrecognized publisher because it is not Microsoft Authenticode-signed. Signed download checksums are supplied separately using the ShadowRealm-OS release key.

### Android

Download the APK and open it from your file manager. If prompted, allow installation from that source, install **Shadow Messenger**, then turn that source permission off again if you no longer need it. Developer mode is unnecessary. Leave Play Protect enabled.

<img src="../screenshots/messenger/android-sign-in.png" alt="Shadow Messenger Android sign-in" width="330"> <img src="../screenshots/messenger/android-settings.png" alt="Shadow Messenger Android appearance settings" width="330">

This release uses the Android publisher certificate rather than the earlier private development certificate. Android cannot install it over a differently signed private preview. If you used that preview, preserve your Matrix recovery key and sign out before uninstalling it. Subsequent releases using this publisher certificate can update this APK in place.

## Accounts and conversations

Use a password-based Matrix account and an HTTPS homeserver. Your provider controls registration, server storage and retention. Shadow Messenger does not run a homeserver for you.

Private direct conversations use Matrix end-to-end encryption. Send encrypted messages and attachments up to 25 MiB, accept invitations and recover room keys with your Matrix recovery key. Keep that recovery key outside Messenger as well.

Windows includes device verification and recovery controls, notification sounds and adjustable text size from 75% to 200%. Android uses the native Matrix SDK, Android Keystore protection, twelve palettes and saved text scaling. Neither app includes advertising or analytics.

## Preview limits

Windows receives messages while it is running; closing it exits the app. Android currently syncs while it is in the foreground. Android background push, calls, SSO and interactive device verification are not included. Keep another trusted Matrix client and your recovery material available while trying the previews.

## Source and licenses

Original application code is MIT licensed. Bundled libraries retain their own licenses. Windows includes a **Licenses** folder; Android includes `dependency-notices.zip` in the APK and provides the same notices and source downloads on its release page.

[Windows build instructions](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/messenger/windows/README.md) · [Android build instructions](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/messenger/android/README.md) · [Report an issue](https://github.com/AstraShadowsss/ShadowRealm-OS/issues)
