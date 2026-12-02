# ShadowRealm-OS

**R5 beta is available:** unified Icon Studio artwork, steadier widget layouts, Shadow Messenger and clearer installation guidance.

![ShadowRealm-OS SR logo and wordmark](https://raw.githubusercontent.com/AstraShadowsss/ShadowRealm-OS/main/branding/banner-neon.png)

A Debian 13 and Xfce desktop with coordinated themes, integrated controls and a live AMD64 installer. **2026.11 beta 1, R5.**

[Download the ISO](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/ShadowRealm-OS-2026.11-beta1-r5-amd64.iso/download) · [Checksums & licenses](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/) · [Custom source & source-download guide](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/Sources/) · [Third-party sources (GitHub)](https://github.com/AstraShadowsss/ShadowRealm-OS/releases/tag/2026.11-beta1-r5) · [Project website](https://shadowrealm-os.sourceforge.io/) · [Source and documentation](https://github.com/AstraShadowsss/ShadowRealm-OS)

- Twelve coordinated palettes, independent wallpapers and an editable dock.
- Shadow Icon Studio for creating, previewing and exporting application icons in every palette.
- Shadow Messenger, a native GTK4 Matrix client with encrypted rooms, device verification, account recovery, presence and desktop notifications.
- Eight configurable widgets, including resources, traffic, processes, security status, clock, calendar, Notes and optional Weather.
- Appearance, accounts, network, audio, Bluetooth and software controls.
- Signed custom component/game updates alongside Debian and configured vendor repositories.
- Everyday desktop applications and nine offline games.
- Graphical installation with optional disk encryption.

![Shadow Messenger signed in with a test account](https://raw.githubusercontent.com/AstraShadowsss/ShadowRealm-OS/main/screenshots/messenger/signed-in.png)

Shadow Messenger is included in the R5 beta image and signed package feed. It supports encrypted rooms, device verification, recovery, presence and notifications, and follows every ShadowRealm-OS palette. It only makes outbound connections. The screenshot uses a local demonstration account.

Read the installation and validation guides before changing disks. This is a public beta: hardware coverage is limited, and Secure Boot, shared-ESP dual boot and suspend/resume are not certified. Original project work is MIT; bundled third-party software retains its own licenses. Matching notices and corresponding source accompany the release.

[Updates & Packages](https://shadowrealm-os.sourceforge.io/apt/) - browse the signed component and game packages.

## Apps for Windows and Android

[Shadow Messenger downloads and setup](https://astrashadowsss.github.io/ShadowRealm-OS/docs/messenger-downloads.html) · [Shadow Games for Windows](https://astrashadowsss.github.io/ShadowRealm-OS/docs/shadow-games-windows.html) · [Shadow Games for Android](https://astrashadowsss.github.io/ShadowRealm-OS/docs/shadow-games-android.html)

Windows Messenger and the nine-game collection are portable downloads with their runtimes included. Messenger also has a native Android beta. App downloads, screenshots, license information and signed checksums are available on their linked release pages.

## Try or install

Verify the ISO against SHA256SUMS before writing a USB drive or attaching it in VirtualBox. Boot the ISO to try the live desktop; open Install ShadowRealm-OS to install. Back up your files before changing disk partitions. The live account is user, password live. Installed users choose their own account password and, if enabled, a separate disk-encryption passphrase.

R5 installation checks covered encrypted UEFI and unencrypted BIOS installations in VirtualBox, including normal login, Terminal, sudo and automatic media ejection/restart. See the [validation results](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/r5-installer-findings.md) for the exact image and follow-up rebuild scope. Physical hardware and Secure Boot coverage remain separate.

- [Installation and VirtualBox setup](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/installation.md)
- [System requirements and known limits](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/system-requirements.md)
- [Desktop guide](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/user-guide.md)
- [Project roadmap](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/roadmap.md)
- [Processes widget troubleshooting](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/widgets.md#if-the-processes-card-stays-empty)
- [Matching source downloads and instructions](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/Sources/)

![ShadowRealm-OS desktop](https://raw.githubusercontent.com/AstraShadowsss/ShadowRealm-OS/main/screenshots/desktop.png)

Keep the media connected until installation finishes. Choose Restart now and Done, then remove the USB when asked. Restart continues automatically after the countdown; no extra Enter key is needed. VirtualBox normally ejects its DVD automatically. If the live installer starts again, power off, detach the ISO and start the installed disk.
