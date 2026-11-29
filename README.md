# ShadowRealm-OS

A Debian 13 desktop with its own look, built around Xfce and a set of small, integrated desktop tools.

<p align="center"><img src="branding/banner-neon.png" alt="ShadowRealm-OS - SR logo and wordmark" width="880"></p>

**2026.11 beta 1 | AMD64 | live desktop and installer**

![ShadowRealm-OS desktop](screenshots/desktop.png?v=20261123b)

ShadowRealm-OS keeps the familiar Linux desktop: applications, files, a terminal and a package manager. Its custom panel, dock, widgets and Control Center bring the everyday controls together. Twelve coordinated palettes, eight branded styles and four Professional accents, range from Neon and Hacker to White, Silver & Gold and a quieter Professional theme. Wallpapers can be changed separately.

## Download and install

[Download the beta ISO](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/ShadowRealm-OS-2026.11-beta1-r4-amd64.iso/download) | [Checksums](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/SHA256SUMS/download) | [Licenses & source-download guide](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/)

Check the ISO against `SHA256SUMS` before writing it to a USB drive or attaching it to a virtual machine.

The download above is the public r4 beta. A replacement r5 candidate is **not published** while its package, desktop and installer checks are completed.

The AMD64 ISO starts a live desktop so you can try it before installing. Open **Install ShadowRealm-OS** to install to a disk. The installer supports BIOS and UEFI systems and offers disk encryption. Back up your files first; choosing to erase a disk deletes its contents.

- [Install on a PC or in VirtualBox](docs/installation.md)
- [System requirements and test limits](docs/system-requirements.md)
- [Desktop, software and updates](docs/user-guide.md)
- [Build from source](docs/build-guide.md)

## Included

- Custom application menu with categories, favorites and adjustable sizing; editable dock and desktop shortcuts.
- Coordinated GTK, window, icon, terminal, login and boot artwork using the SR identity. The menu, open-window tabs, desktop/Places icons and dock all use the same palette frame shown in Shadow Icon Studio.
- Shadow Icon Studio for importing, previewing and exporting application icons in all twelve palettes, with batch export, custom logo packs and a built-in guide.
- Shadow Messenger, a native GTK4 Matrix client with encrypted rooms, device verification, recovery, presence and desktop notifications, installed from the signed feed.
- Control Center for appearance, accounts, network, audio, Bluetooth and system tools. Hardware controls depend on the available device and driver.
- Debian APT packages, the signed LibreWolf repository, and Flatpak support.
- LibreWolf, Thunderbird, LibreOffice, VLC, Thunar, Mousepad and other desktop applications. See the release package inventory for exact versions.
- Shadow Shield controls for the firewall and privacy tools, plus AppArmor policies. These tools do not make a system anonymous or immune to attacks.
- Drawing for simple painting; GNOME Clocks for alarms, timers, world clocks and stopwatch.
- Customizable login backgrounds, optional original session chimes and three screensaver animations with standard XFCE locking.
- Nine offline games, including Shadow Pinball, Skull Invaders, Shadow Runner, Circuit Chase, Snake, Shadow Spider Solitaire, Neon Ascent, Neon Breaker and Marble Reactor. Scores and settings stay local.

**Current development targets:** desktop 0.2.32, artwork 0.2.26, experience tools 0.2.1 and Messenger 0.1.2. These updates coordinate icon rendering, exported launchers and custom-icon refreshes; repair network controls and Clock launching; and improve smaller-screen windows. The public ISO remains r4 until the replacement image completes its installation checks.

## Screenshots

### r5 clean-install check

The r5 development candidate reached the branded desktop after a clean UEFI install. The desktop, panel and four live widget panels loaded without failed system units. This is test-VM evidence, not a public image announcement.

![Installed r5 development desktop](screenshots/r5/installed-desktop.png)

The first-run summary covers installed software, session services, network access and recovery, and can be reopened from the application menu.

![Welcome Summary on the installed r5 desktop](screenshots/r5/welcome-summary.png)

### Terminal

A familiar shell with live system information, adjustable text and desktop-matched colors.

![Terminal on the current desktop](screenshots/terminal-current.png?v=20261127tabs)

### Control Center

Network, audio, Bluetooth, accounts, appearance and software tools in one place.

![Searchable Control Center in Neon](screenshots/control-center-neon.png?v=20261123b)



### Widgets and system tools

Eight independent widgets, shown together in Professional styling. They follow your desktop theme and can be moved, resized and customized separately.

| System overview | Network | Processes | Shadow Shield |
| --- | --- | --- | --- |
| ![System overview](screenshots/widgets/system.png) | ![Network](screenshots/widgets/network.png) | ![Processes](screenshots/widgets/processes.png) | ![Shadow Shield](screenshots/widgets/shield.png) |
| CPU, memory, swap and system disk usage. | Active interface, address and live transfer rates in Mb/s. | Process names, PIDs, CPU and memory usage. | Firewall, AppArmor, Tor and VPN service status. |

| Clock | Calendar | Notes | Weather |
| --- | --- | --- | --- |
| ![Clock](screenshots/widgets/clock.png) | ![Calendar](screenshots/widgets/calendar.png) | ![Notes](screenshots/widgets/notes.png) | ![Weather](screenshots/widgets/weather.png) |
| An independent, easy-to-read local clock. | Month view with today's date highlighted. | A small place to keep local notes and reminders. | An optional forecast for a manually chosen location. |

<details>
<summary>Arrange and customize your widgets</summary>

Choose which panels appear, adjust their text, graph and bar colors, and set background transparency. Theme follows the shared background setting in Appearance.

![Current widget controls](screenshots/widget-customization-final.png)

</details>

[Desktop widgets guide](docs/widgets.md)

[![Network, Shadow Shield and Software & Updates](screenshots/system-tools.png?v=20261123b)](screenshots/system-tools.png)

View full-size panels: [Network](screenshots/system-tools/network.png), [Shadow Shield](screenshots/system-tools/shield.png), [Software & Updates](screenshots/system-tools/software-updates.png).

### Applications

Search and browse installed applications by category. The dock keeps the shortcuts you choose.

![Application menu](screenshots/application-menu.png?v=20261123b)

### Shadow Icon Studio

Load your own artwork or the built-in Prism sample, then see the icon in all twelve palettes before applying it to an application, saving it to a personal library or exporting SVG and PNG files.

![Shadow Icon Studio previewing the Prism sample in all twelve themes](screenshots/icon-studio-final.png)

[Icon Studio guide](docs/icon-studio.md)

### Shadow Messenger

Shadow Messenger is the native GTK4 Matrix client included in the r5 development image and signed package feed. It supports encrypted rooms, device verification, account recovery, presence, notifications and every ShadowRealm-OS palette. This screenshot shows the packaged client signed in to the disposable local Matrix test fixture.

![Shadow Messenger signed in with a test account](screenshots/messenger/signed-in.png)

[Shadow Messenger guide](docs/user-guide.md#shadow-messenger)

### Games

Nine lightweight arcade and card games, with local scores and settings. No accounts or advertisements.

[![The nine games in action](screenshots/games-in-action.png)](https://astrashadowsss.github.io/ShadowRealm-OS/#games)

[Browse individual game screenshots](https://astrashadowsss.github.io/ShadowRealm-OS/#games).

### Wallpapers and themes

[![A selection from the coordinated wallpaper collection](screenshots/wallpaper-styles.png)](https://astrashadowsss.github.io/ShadowRealm-OS/#appearance)

[Browse the labeled wallpaper carousel](https://astrashadowsss.github.io/ShadowRealm-OS/#appearance), with theme and collection filters. The expanded appearance collection is available through the signed desktop updates.

[![Professional abstract wallpapers: Satin Bloom, Flowing Glass and Sculpted Silk](screenshots/professional-wallpapers.jpg)](https://astrashadowsss.github.io/ShadowRealm-OS/#professional)

Professional pairs these three unbranded designs with Emerald, Ocean, Graphite or Plum accents.

![Professional desktop with Satin Bloom and rounded widgets](screenshots/professional-desktop-final.png)

![Professional Control Center](screenshots/control-center-professional-final.png)


## Shadow Games for Android

Play nine offline games with touch controls on Android. [Download the APK](https://github.com/AstraShadowsss/ShadowRealm-OS/releases/tag/shadow-games-android-v1.0.1) or see the [installation guide and screenshots](docs/shadow-games-android.md).

## Beta status

This is an early public release. Installation and desktop checks are documented in [release validation](docs/validation.md). The r5 development candidate has completed a clean ordinary UEFI install; the installed GRUB artwork and installer slideshow still need the source fixes to be rebuilt and rechecked. Physical hardware coverage is limited; test your graphics, sound, wireless and suspend behavior from the live desktop. Secure Boot and dual-boot installations are not certified for this beta. Keep a backup and recovery media.

See the [project roadmap](docs/roadmap.md) for the Control Center redesign, desktop customization, and optional tools. If the Processes card stays empty, the [widget guide](docs/widgets.md#if-the-processes-card-stays-empty) explains what to include in a report.

Debian and configured vendor repositories provide their package updates. The revised Beta 1 image also includes the signed ShadowRealm-OS repository for custom desktop components and games. Refresh Software & Updates to see available APT updates; installing them remains your choice. Flatpak applications update separately. See [repository details and setup for the earlier image](docs/update-repository.md).

## Source and licenses

Original project work is supplied under the [MIT license](LICENSE). Linux, Debian packages, the modified Xfce panel, libraries, firmware, fonts and adapted icons retain their own licenses; they are not relicensed as MIT. See [third-party licensing and source availability](THIRD_PARTY_LICENSES.md).

This repository contains the custom source, configurations, artwork masters and build recipes. The ISO and matching third-party source distribution belong on SourceForge, outside Git history. Personal files and VM disks are not part of this repository.

[Report a bug](https://github.com/AstraShadowsss/ShadowRealm-OS/issues) | [SourceForge](https://sourceforge.net/projects/shadowrealm-os/)

Created and maintained by AstraShadows
