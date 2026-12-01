# Shadow Messenger for Windows — development preview

Extract the complete ZIP to a folder, then open **Shadow Messenger.exe**. Keep the bundled files together. No Linux system, VM, administrator access or separate GTK installation is required.

The application icon is the same Neon Messenger artwork shipped with the Linux application. Select another palette in Preferences → Appearance. Themes affect Messenger only. Text size is also adjustable in Appearance, from 75% to 200%, with live application and a saved preference. The Windows default is 125%.

Accounts use a Matrix homeserver. Use your existing Matrix account or create an account on a provider that accepts registration. Encrypted conversations, recovery and verification use the same messaging code as the Linux version.

Preferences and encrypted account databases are stored under `%LOCALAPPDATA%\Shadow Messenger`. Saved session credentials use Windows Credential Manager; there is no plaintext fallback. Deleting the program folder does not sign out or erase your profile. Sign out in Messenger before removing a saved account. Keep your Matrix recovery key separately.

Built-in chimes use Windows audio. Custom sounds in this preview use WAV files. Notification display was confirmed by the user after the initial host checks. Clicking an alert to open its conversation is still unfinished. Native clickable Windows notifications and encrypted-session restore still need implementation or acceptance testing before a public release. This preview is not a replacement for the tested Linux package.

## Build

Use MSYS2 UCRT64 with Rust, GCC, GTK4, pkgconf, Python and binutils installed. From the repository root:

```sh
cargo build --release --locked --manifest-path messenger/native/Cargo.toml
python messenger/windows/bundle.py --prefix /ucrt64 --binary messenger/native/target/release/shadow-messenger.exe --output outputs/Shadow-Messenger-Windows
```

The Windows build workflow performs the same build and uploads a development build artifact, without publishing a release or modifying the Linux APT feed.

The original application uses MIT. Bundled dependencies retain their own licenses; see Licenses. A development build is not Microsoft Authenticode-signed.
