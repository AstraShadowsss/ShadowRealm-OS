# ShadowRealm-OS

![ShadowRealm-OS SR logo and wordmark](https://raw.githubusercontent.com/AstraShadowsss/ShadowRealm-OS/main/branding/banner-neon.png)

A Debian 13 and Xfce desktop with coordinated themes, integrated controls and a live AMD64 installer. **2026.11 beta 1.** The public download is r4; an r5 development candidate has passed a clean ordinary UEFI install and is not posted.

[Download the ISO](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/ShadowRealm-OS-2026.11-beta1-r4-amd64.iso/download) · [Checksums & licenses](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/) · [Custom source & source-download guide](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/Sources/) · [Third-party sources (GitHub)](https://github.com/AstraShadowsss/ShadowRealm-OS/releases/tag/2026.11-beta1-r2) · [Project website](https://shadowrealm-os.sourceforge.io/) · [Source and documentation](https://github.com/AstraShadowsss/ShadowRealm-OS)

- Twelve coordinated palettes, independent wallpapers and an editable dock.
- Shadow Icon Studio for creating, previewing and exporting application icons in every palette.
- Shadow Messenger, a native GTK4 Matrix client with encrypted rooms, device verification, account recovery, presence and desktop notifications.
- Four local desktop panels for resources, interface traffic, processes and security-service status.
- Appearance, accounts, network, audio, Bluetooth and software controls.
- Signed custom component/game updates alongside Debian and configured vendor repositories.
- Everyday desktop applications and nine offline games.
- Graphical installation with optional disk encryption.

![Shadow Messenger signed in with a test account](https://raw.githubusercontent.com/AstraShadowsss/ShadowRealm-OS/main/screenshots/messenger/signed-in.png)

Shadow Messenger is included in the r5 development image and signed package feed. It supports encrypted rooms, device verification, recovery, presence and notifications, and follows every ShadowRealm-OS palette. It only makes outbound connections. The screenshot shows the packaged client signed in to a disposable local test account.

Read the installation and validation guides before changing disks. This is a public beta: hardware coverage is limited, and Secure Boot, shared-ESP dual boot and suspend/resume are not certified. Original project work is MIT; bundled third-party software retains its own licenses. Matching notices and corresponding source accompany the release.

[Updates & Packages](https://shadowrealm-os.sourceforge.io/apt/) - browse the signed component and game packages.

## Try or install

Verify the ISO against SHA256SUMS before writing a USB drive or attaching it in VirtualBox. Boot the ISO to try the live desktop; open Install ShadowRealm-OS to install. Back up your files before changing disk partitions. The live account is user, password live. Installed users choose their own account password and, if enabled, a separate disk-encryption passphrase.

The r5 development candidate completed a clean ordinary UEFI install in VirtualBox with the branded installer, login and desktop. Its installed GRUB menu still used Debian's artwork and its progress slide had a white frame; both are source-fixed for the next rebuild. The download above remains r4 while those fixes, an encrypted r5 install, Secure Boot and physical-hardware checks are completed. See the [r5 installer findings](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/r5-installer-findings.md).

- [Installation and VirtualBox setup](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/installation.md)
- [System requirements and known limits](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/system-requirements.md)
- [Desktop guide](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/user-guide.md)
- [Project roadmap](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/roadmap.md)
- [Processes widget troubleshooting](https://github.com/AstraShadowsss/ShadowRealm-OS/blob/main/docs/widgets.md#if-the-processes-card-stays-empty)
- [Matching source downloads and instructions](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/Sources/)

![ShadowRealm-OS desktop](https://raw.githubusercontent.com/AstraShadowsss/ShadowRealm-OS/main/screenshots/desktop.png)

At the end of installation, wait for the media-removal prompt, remove the USB drive or eject the virtual disc, then press Enter. In VirtualBox with a SATA DVD that cannot be hot-detached, power off after the install completes and start the VM from the installed disk. The current r4 image passed a fresh encrypted UEFI installation in VirtualBox, including a signed update and encrypted restart; the r5 candidate passed a clean ordinary UEFI install and is still under test. [Validation results](https://astrashadowsss.github.io/ShadowRealm-OS/docs/validation.html).
