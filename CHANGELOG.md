# Release notes

## Companion apps (2026-12-02)

- Add portable Windows downloads for Shadow Messenger and the nine-game Shadow Games collection.
- Publish the native Android Messenger beta with publisher signing, bundled dependency notices, encrypted attachments, themes and text scaling.
- Add platform download guides and current app screenshots across the project pages.
- Keep the R5 installer and Linux APT packages unchanged.

## 2026.11 beta 1 - R5 (2026-11-30)

- Publish the coordinated desktop 0.2.37, artwork 0.2.28, installer settings 0.2.9 and Messenger 0.1.3 package set.
- Refresh desktop and widget screenshots, signed ISO checksums, matching source downloads and package notices.
- Verify encrypted UEFI and ordinary BIOS installations, automatic media handoff, graphical login and the public Software & Updates upgrade path. See the validation guide for the tested image and final-image scope.

## Messenger sound and notification controls (2026-11-30)

- Add distinct original message, mention, sign-on and sign-off chimes, with a reproducible sound generator.
- Fall back when an audio player fails, and use the bundled chime when a custom file cannot play. Declare a compatible sound player as a package dependency.
- Show one labeled Open action in notification popups, removing the duplicate blank action.
- Describe the encrypted disk passphrase correctly on the installer completion page.

## New-install desktop layout (2026-11-30)

- Use the approved 76 px dock with 57 px icons at 1280x800, with matching display-scaling defaults.
- Fit the initial wallpaper to the whole display. Later theme changes preserve the user's chosen wallpaper fit.
- Space fresh status widgets using their actual rendered width and a consistent 16 px gap. Preserve saved widget positions.
- Keep automatic widgets aligned when the top panel reserves its desktop space during startup. Leave manually positioned and older saved layouts unchanged.
- Use the full available desktop for the installer, keeping Summary and navigation controls above the dock on compact displays.

## Live-session storage and media handoff (2026-11-29)

- Preserve shared storage for identical packaged icon aliases when creating or refreshing user profiles. Keep custom edits separate through atomic icon writes. Desktop 0.2.36 reduces live-session memory use and repairs unchanged duplicate aliases in partial profiles.
- Show the media-removal message after filesystems are unmounted, then continue automatically after 20 seconds. Artwork 0.2.28 retains Debian media ejection while disabling its additional Enter-key wait. Installed-system shutdown is unchanged.
- Clarify the installer completion, restart, media-removal and disk-passphrase instructions in installer settings 0.2.7.

## Packaged startup and installer handoff (2026-11-29)

- Package the longer panel startup window in panel 0.2.2, preserving the existing panel and dock configuration.
- Package the clearer live-media removal screen and timed continuation in artwork 0.2.27. Installed systems retain normal themed shutdown.
- Require those packaged helpers when assembling the ISO, rather than copying unversioned replacements into the image.
- Collect browser notices from the shipped LibreWolf version and include exact kernel Built-Using and maintained keyring source inputs.

## Managed runtime upgrades (2026-11-29)

- Migrate unchanged helper copies from earlier packaged desktops to shared package-managed programs. Preserve custom edited scripts and custom links; keep a backup when replacing a legacy split launcher.
- Ensure older installations use the updated helper code after the desktop refresh. Package the migration as desktop 0.2.35.

## Stable widget layouts (2026-11-29)

- Keep existing widgets at their saved size and position when another is enabled or hidden. Additional widgets find free space without shrinking the whole group.
- Preserve independent dragging and resizing. Make the global size setting apply consistently and avoid cumulative size/position drift after resolution changes.
- Package the layout repair as desktop 0.2.34.

## Firewall widget and light-theme controls (2026-11-29)

- Show active inbound allow ports in the Shadow Shield widget, with protocol names and a complete tooltip. Read effective nftables rules without changing them; mark source-restricted rules and distinguish inactive enforcement.
- Keep Terminal button labels readable against their dark controls in light themes.
- Package these changes as desktop 0.2.33, security 0.2.2 and Terminal 0.2.6.

## Desktop updates and r5 preparation (2026-11-29)

- Render factory icon aliases and fixed-size images from the approved Icon Studio masters across twelve palettes. Keep menu exports, desktop shortcuts, dock entries and window icons aligned while preserving application commands and custom icons.
- Refresh installed desktop assets using component version stamps. Remove retired generated aliases that could override the selected palette.
- Make Icon Studio's Advanced page scroll and fit its window after display scaling changes. Update custom icons' fixed-size images together with their vectors.
- Give Welcome Summary, Local Search, the browser chooser and installer guidance matching window icons. Terminal 0.2.5 and the system panels follow icon-style changes in their window buttons.
- Watch local application and Flatpak export changes in the background. Refresh twelve-palette icons after installs, artwork changes and removals; leave missing artwork available for manual assignment in Icon Studio.
- Keep current-profile app launches independent of background icon rendering, and avoid rewriting unchanged palette settings.
- Restore the Clock launcher. Read NetworkManager MAC properties by their full names without address escaping, and save MAC changes for the next reconnect.
- Rebuild Messenger 0.1.2 with smaller-screen bounds, a scrollable signed-in view and clearer disabled controls. Include pinned dependency notices, source locations and Rust standard-library notices.
- Supply large appearance inputs as checksum-pinned release assets rather than oversized Git files.
- Keep r4 as the public installer until the rebuilt r5 image passes its installation checks.

## Full-width dock and complete menu borders (2026-11-28)

- Make the full-width dock shelf the fresh-profile default: panel 2 spans the bottom of the screen, the existing edge separators center the launchers, and the shelf background is visible at 88% opacity. **Fit dock to launchers** still returns to the compact strip.
- Add menu-only `sr-menu-*` plated aliases for every visible application entry. Games, absolute-path vendor icons and Flatpak exports now share the themed border without changing their native desktop or dock artwork.
- Make artwork 0.2.12 reproducible from the checked-in source: the build renders the missing palette circular marks from the Neon master and refuses to package unless all twelve circular menu icons and aliases exist.
- Bump the desktop package to 0.2.30. The public ISO remains the r4 beta while the r5 candidate finishes its release checks.

## Unified Studio palette and restored window frames (2026-11-28)

- Use the Shadow Icon Studio palette frame as the single source for the menu button, open-window tabs, desktop and Places icons, system categories and the dock. Older flat/raw menu and Places artwork no longer bypasses the frame.
- Add `canonical_icons.py` to render every generated palette through the same frame, including Home, Trash, File System, menu, system and dock aliases. Icon Studio and the installed themes now share one vector master.
- Restore the reference accents for White, Silver & Gold, Red & Black and Woodland so their icon borders match the twelve-palette preview instead of using the darker UI-only overrides.
- Restore the missing XFWM4 V2 window-frame artwork and GTK client-side window chrome across all twelve palettes. The build now renders the 61-frame master for every palette and applies the matching window CSS.
- Link each factory theme's Xfwm subtree to the installed artwork so Xfwm stops loading the stale copy under `~/.themes` after an artwork upgrade. The session refresh also updates the V2 GTK window CSS and the factory menu aliases.
- Give the Shadow Control Center window and taskbar entry the palette's Control Center app icon instead of the white fallback square.
- Restore the circular SR mark for the dock applications-menu button and its launcher aliases instead of the generic hamburger glyph.
- Remove the duplicate shared themes from the desktop package so it no longer conflicts with the artwork package on XFWM files.
- Bump artwork to 0.2.12 and desktop to 0.2.29. The full 128/256 px artwork source is recovered; the existing r5 ISO and published packages remain unchanged until the remaining release checks pass.

## r5 development candidate and clean install (2026-11-27)

- Desktop 0.2.24 records the rebuilt desktop package with the corrected twelve-mode icon catalog. It is the version in the r5 candidate and the signed feed.
- Build and install the r5 development candidate. `check-iso.sh` and `check-packaged-assets.py` passed; a fresh ordinary UEFI VirtualBox install reached the branded login and desktop with no failed system units and an active 512 MiB swapfile. The ISO remains unpublished.
- Record the installed-image findings: Debian GRUB artwork remains because `/etc/default/grub.d` is not sourced by `grub-mkconfig`; the installer progress slide has a white frame; the Summary omits the swapfile; and the live-media handoff uses the small text console. Source fixes for the GRUB background and slideshow are staged for the next rebuild.
- Keep the public download on r4 until the source fixes are rebuilt, the remaining hardware/Secure Boot gates pass and new checksums are published.

## In development for r5 (2026-11-27)

- Desktop 0.2.24 publishes the final panel, tray-icon and widget-layout scaling build. Desktop 0.2.23 is already published with different bytes, so the scaling changes keep a new version instead of replacing it.
- Ship Shadow Messenger 0.1.1 in the r5 image and the signed feed. The package installs the native GTK4 client with a `shadow-messenger-app` icon rendered from the existing theme artwork in all twelve palettes, plus a Secret Service dependency. The client no longer labels itself a development build; the preferences window shows the version and supported features.
- Publish the signed trixie index with a 90-day window (valid until 25 February 2027) and make 90 days the builder default, so an ordinary rebuild cannot leave installed systems with expired metadata.
- Add a dismissible first-run summary and a **Welcome Summary** application-menu entry that reopens it with `--force`. Add a pre-installer guidance window covering disk erasure, encryption recovery and media removal.
- Professional icon themes ship the light plates shown on the website again. Their raster app icons have no SVG master, so the artwork build now whitens each dark plate in place; the Icon Studio also treats the Professional theme names as unbranded even when an older mode manifest omits the flag. Artwork 0.2.7, desktop 0.2.22, Messenger 0.1.1.
- Shadow Messenger uses the mail glyph from the theme in every palette and menu, replacing the retired chat-bubble aliases (`shadow-messenger`, `orbital-dock-messenger`, `shadowrealm-os-app-messenger`) with the matching email artwork.
- Raise desktop to 0.2.22 for the Professional plate and Messenger role fixes; installer settings to 0.2.2; security to 0.2.1 for the scoped Docker forwarding rules.
- Stage the r5 package set and publish its packages to the signed feed (desktop 0.2.22, artwork 0.2.7, Terminal 0.2.4, installer settings 0.2.2, security 0.2.1, Messenger 0.1.1). The image build and fresh install gates remain blocked until a root-capable Debian builder is available, so no ISO is published.
- Add the optional Docker forwarding path without restoring global forwarding: Docker bridge traffic is accepted only on `docker0`/`br-*`, established/related traffic is allowed, and published ports are accepted through `ct status dnat`; the forward policy remains `drop`. Docker itself is still optional and was not exercised in this VM.
- Clean the release folder: the desktop 0.2.20 and Terminal 0.2.3 DEBs posted there were removed once the signed APT pool carried their successors. The SourceForge folder now holds the ISO, checksums, notices and source material only.
- Ship Shadow Icon Studio inside the desktop package: the studio, its render engine and glyphs, the launcher, the menu entry and the session hook now install from the same source tree as the desktop, so a fresh image no longer needs the private builder tree.
- Fix the blank Bluetooth glyph on every palette. Panel launchers ask for `shadow-panel-bluetooth`, but the themes only shipped `shadowrealm-os-release-shadow-panel-bluetooth`, so the icon lookup failed. The theme repair now writes the short names beside the prefixed artwork at every installed size.
- Control Center and the settings windows take their header mark from the active icon theme instead of the fixed Neon logo; unbranded Professional keeps its neutral symbol.
- Shadow Widgets settings: Weather is now an ordinary row with the same enable checkbox as the other widgets, and its location/units dialog is labelled. Each widget's background control is now a Theme checkbox plus a 0–100 percentage with working −/+ buttons; the previous single spin button could not step below its minimum and made the percentage look broken.
- Terminal: add native tabs with a + button in the tab strip, `Ctrl+Shift+T` to open a tab, `Ctrl+Shift+W` or the tab's × to close one, `Ctrl+Tab`/`Ctrl+Shift+Tab` to switch, and per-tab child-process cleanup. Each tab has its own shell, history and scroll position.
- Professional icon artwork uses light plates in the Icon Studio as well as the themes, so previews, applied icons and exports match the light Professional desktops. The base Professional accent remains `#326d59`; only the plate and per-family accents change.
- Raise the desktop package to 0.2.20 so a rebuilt image supersedes the published `0.2.19+…+launch1` package instead of being ignored as older. Artwork stays at 0.2.6: the committed artwork source cannot yet reproduce the published package (see the artwork note below).
- Artwork source gap: the committed `shadowrealm-os-artwork-source.tar.gz` has 18,202 entries and no 128x128 or 256x256 icon sizes, while the published package has 62,909 files including both sizes and the circuit-corridor backgrounds. A rebuild from the repository therefore produces a reduced package, so the published artwork package must be reused until the missing icon source is recovered or generated.
- Encode the artwork that is embedded in generated wallpapers before rendering it. Full-size wallpapers were embedded twice at their original size, which produced ten-megabyte SVGs that current librsvg releases refuse to parse; oversized artwork now falls back to JPEG at quality 95. Rendered wallpapers were inspected and show no visible change.
- Replace the legacy split `shadow-link` wrapper that could keep a stale menu binary after an upgrade; unrelated custom files are preserved.
- Installer: set the welcome-link toggles by name instead of rewriting every `true` in the file, style radio buttons and disabled/focused controls consistently, and let the installer lock fall back to `/tmp` when `XDG_RUNTIME_DIR` is unset.

## Desktop runtime fix (2026-11-26)

- Replace the legacy split `shadow-link` wrapper left in the user runtime directory by older installs. Provisioning skipped existing files, so upgrades could keep launching the stale menu binary instead of the packaged one. Only that known runtime filename is replaced; unrelated custom files are preserved.

## Desktop 0.2.19+window1.icon1.clean3+refresh1+launch1 (2026-11-25)

- Activate applications asynchronously from the menu with a native launch context, so an application that starts through D-Bus presents its main window instead of a hidden one.
- Keep the menu alive until the launch finishes, and report a launch failure inside the menu rather than closing it.
- Apply coordinated window borders and GTK interaction styling across all twelve palettes. Vendor application icons stay native.
- Replace superseded factory icon artwork through a versioned migration. Unchanged factory files are updated; modified files, custom logos, launchers and wallpapers are preserved.
- Refresh the panel after a theme change so updated glyphs and styles appear without restarting the session.

## Shadow Icon Studio (2026-11-25)

- Add Shadow Icon Studio under Appearance → Icons & Dock.
- Import PNG, JPEG, SVG or WebP artwork, or load the artwork already installed for an application.
- Preview all twelve palettes, then apply the result to the menu, desktop and dock.
- Export SVG and the eight standard PNG sizes, batch export up to 100 source files, and export or import custom logo packs.
- Keep named personal icons separate from installed application overrides, and restore overrides individually or all at once.
- Include a built-in user guide. Local creation needs no network connection and no root access.
- Ship a 3,483-entry application catalog as identifiers and aliases only. Icon artwork is read from the applications already installed on the machine; no third-party logos are redistributed with the package.

## GNOME Keyring and repository policy (2026-11-25)

- Backport Debian's login-collection D-Bus registration correction as gnome-keyring, gnome-keyring-pkcs11 and libpam-gnome-keyring 48.0-1+shadowrealm1.
- Publish shadowrealm-os-archive-keyring 2026.11-2, which authorises the three keyring packages at priority 500 while keeping the restriction that stops the custom repository replacing unrelated Debian packages.
- Existing installations may need two update cycles: the policy package first, then the keyring packages. Sign out and back in, or restart, after the keyring update.

## Dock shelf (desktop 0.2.20+)

- Add an optional full-width dock shelf with centered launchers and a compact-layout switch.
- Preserve launcher order, size and visibility settings; keep structural spacing out of the editable launcher list.
- Restore the prior compact layout and background opacity when switching back.
- Included in the private desktop 0.2.20 package and therefore in the r5 image. The signed feed still publishes desktop 0.2.19+window1.icon1.clean3+refresh1+launch1, so the shelf was not published as an update; publish 0.2.20/0.2.21 before advertising it. Direct dragging, edge drops, multi-monitor behavior and final visual polish still need coverage.

## Shadow Games for Android 1.0.1 (2026-11-23)

- Equal Pinball flippers, centered Launch and working first-press/multitouch input.
- Keep landscape controls beside each game and repair selected-stack dragging in Spider Solitaire.
- Add twelve rounded Marble Reactor tracks and expanded Skull Invaders enemies, bosses and power-ups.
- Buffer quick Snake direction taps, fix Back navigation and stop game progression after fatal hits.
- Refresh Android screenshots and installation instructions. Preserve the existing app ID, signing certificate and local score storage.
- Validate all nine games in the installed emulator APK and run rule/progression checks. Physical-device coverage remains outstanding.

## Desktop 0.2.19 and artwork 0.2.6 (2026-11-23)

- Add Debian package removal to Software & Updates, with APT's interactive removal plan and an explanation for shared desktop tools.
- Restore the SR logo and wordmark on White, Silver & Gold's Circuit Corridor wallpaper.
- Refresh unchanged factory corridor copies while preserving custom backgrounds.
- Round panel buttons and notebook tabs consistently, and strengthen default light-theme text contrast.
- Apply the control styles to existing local theme copies without replacing their other edits.
- Exclude the retired HexChat add-ons from the next installer build.

## Desktop 0.2.18 (2026-11-22)

- Put Bluetooth power, device pairing and adapter preferences in one panel.
- Keep controller output and paired device addresses under a collapsed Technical Details section.
- Clearly distinguish unavailable, disabled and enabled Bluetooth states.

## Games update (2026-11-22)

- Marble Reactor 0.3.1: twelve distinct rounded tracks, varied entry angles and curvature, gradual color/speed progression, and a complete twelve-stage finish.
- Circuit Chase 0.2.1: swipe turns and an on-screen direction pad alongside keyboard controls; retain buffered turns and reachable objectives.
- Skull Invaders 0.2.1: three enemy types, three boss patterns, visible boss health, temporary shields, repair drops, and less frequent, shorter shot upgrades.
- Stop level progression and power-up collection after a fatal hit.
- Update the shared game runtime packages while retaining existing scores and settings.

The November 22 Linux update is separate from the Android 1.0.1 release above.
## Desktop 0.2.17 (2026-11-22)

- Add Appearance → Icons & Dock to select an icon family independently of desktop colors and wallpapers, with a Follow desktop theme default.
- Keep Signature dock shapes and dark surfaces consistent across palettes; Professional accents share their own coordinated family.
- Correct the Bluetooth symbol and panel glyph scaling across all twelve palettes.
- Label Weather location and temperature-unit settings together. Fahrenheit and Celsius selections persist independently of the forecast cache.
## Desktop 0.2.16, artwork 0.2.5 and Terminal 0.2.3 (2026-11-22)

- Refresh the coordinated theme collection, including Purple & Black and four Professional accents with matching system, dock and panel icons.
- Replace retired Professional backgrounds with Satin Bloom, Flowing Glass and Sculpted Silk. Use the current artwork for login and GRUB, with theme-matched boot and shutdown logos.
- Correct dock Move left/right changes so the visible panel follows the saved order.
- Improve widget settings, theme opacity inheritance, Notes scrolling and network-rate labels. Add Fahrenheit/Celsius selection.
- Keep Terminal text readable in light themes and remove the unused logo space in Professional mode.
- Correct public package-file permissions when building with a restrictive file-creation mask.

The r4 installer is unchanged. Install the desktop updates through Software & Updates or APT.

## Desktop update 0.2.15

- Add an optional Weather widget with manually entered coordinates, forecasts from MET Norway, and a locally cached forecast for interrupted connections. Weather is off by default.

## Desktop update 0.2.14

- Wait for the active connection and system resolver to switch to DNSCrypt before confirming Encrypted DNS. Restore the previous settings if the switch fails.

## Desktop update 0.2.13

- Add Local Search for file names in a folder you choose. Open matches with their normal applications or send the same query to Control Center to find a setting.

## Desktop 0.2.12 and panel 0.2.1

- Keep neighboring widgets in place when moving or resizing a widget.
- Restore cyan and magenta throughout the Neon circuit corridor and extend the circuit traces toward the SR emblem across all seven branded palettes.
- Drag dock launchers to reorder them, or drop a shortcut from the desktop or Applications menu and confirm its placement.

## Desktop update 0.2.11 (2026-11-15)

- Split Clock and Calendar into independently positioned and configurable widgets.
- Add a Notes widget for saving local notes.
- Add a dock control that fits its length to the installed launchers.

## Desktop update 0.2.10 (2026-11-15)

- Move widgets by dragging their headers and resize them from the bottom-right corner. Each widget remembers its layout and can be reset from its context menu.
- Set separate colors for borders, text and numbers, usage bars, and history graphs.

## Desktop update 0.2.9 (2026-11-15)

- Add an optional desktop clock and monthly calendar.
- Set border color, background opacity and visibility for each widget.
- Enable widgets in Professional through an explicit preference.

## Desktop update 0.2.8 and artwork update 0.2.4 (2026-11-15)

- Organize Control Center into searchable settings sections and give Dock and Panel separate entries.
- Add dock size and visibility controls, with access to the launcher editor.
- Match the headers of the built-in settings windows and refine the Professional theme with softer colors, clearer controls and more consistent spacing.
- Fix refresh callbacks in Audio and Network that could run after their window closed.

These updates are distributed through the signed APT repository.

## Desktop update 0.2.6

- Depend directly on the NetworkManager applet and connection editor and declare the XFCE desktop components used at runtime.
- Mark the custom desktop as manually installed on newly built images and check APT upgrade and autoremove plans for desktop-stack removals.

See the [desktop package investigation](docs/desktop-upgrade-investigation.md).

## Desktop update 0.2.5 (2026-11-15)

- Start live widgets independently of the initial theme and wallpaper copy.

- Apply the shipped wallpaper before first-login profile setup copies themes, icons and wallpapers. Preserve wallpaper choices already saved by the user.

Open Software & Updates and refresh to find this update in the signed APT repository.

## 2026.11 beta 1 r4 — live-media handoff (2026-11-09)

- Give live-media removal notices a separate persistent display and expose the console during the late live-session shutdown handoff.
- Rebuild early boot artwork with the underlying initramfs tool when Debian's live wrapper is present.
- Preserve r3's root-permission and installer-mount fixes. The r4 ISO replaces r3 after targeted live-boot and handoff verification. The installer, account, partitioning and network code are unchanged.

## 2026.11 beta 1

### Installer correction (r3 — 2026-11-09)

- Corrected filesystem-root permissions in the ISO build. The r2 root was mode 0700, which prevented D-Bus and other unprivileged services from starting after installation and caused both graphical and console login sessions to fail.
- Added explicit root ownership/mode checks to ISO generation and validation, plus an installer finalization safeguard.
- Added a target-mount check before copying the live system, so a failed mount cannot silently fill the live session's temporary filesystem.
- Replaced the withdrawn r2 installer with r3 after a complete fresh UEFI encrypted installation and successful installed graphical login. Matching custom source, notices and checksums are supplied; the third-party source bundle is unchanged.

### Revised initial build (r2)

- Added a readable update-feed page and package catalog with links from the project website and download overview.
- Added SourceForge-specific download notes and moved the large third-party source bundle to six verified GitHub Release attachments to respect hosting limits.

- Fixed Appearance startup after the palette replacement; theme controls now read the installed manifest and were tested through every page.
- Normalized owned UI text and source line endings to prevent encoding artifacts.

- Replaced Blue & White with Black & White across desktop controls, icons, wallpapers, widgets and window decorations.
- Expanded current system, dock and panel families to 89 roles per theme; retained the existing dock artwork in the other seven styles.
- Reconciled the media export with the installed icon families and removed the old branded Professional wallpaper.
- Added enlarged widget explanations/captures and network, security, update and wallpaper galleries.
- Added a shared Neon SR logo/wordmark banner and a project website.
- Replaced the old walking-figure jacket emblem across the wallpaper family using one cleaned master and the exact SR insert; added an unbranded Professional variant.
- Corrected the menu sizing button's ellipsis text.

- Added the signed ShadowRealm-OS APT repository and its scoped public signing key, allowing custom component and game updates through Software & Updates/APT.
- Restricted that repository to ShadowRealm-OS packages; Debian and vendor repositories continue supplying their packages.
- Tested a signed package upgrade over HTTPS with existing user settings preserved, and verified rejection of unsigned, altered, expired and corrupt update content.
- Added repository build/publish tools, public-key setup instructions and maintenance documentation.
- Retained the Beta 1 release name; the r2 filename, build ID and new checksums identify the revised image.
- Fixed an old live-build identity file so standard system information reports ShadowRealm-OS and the current build ID.
- Added automatic VirtualBox filesystem-driver initialization to avoid installer startup stalls while restoring the guest's configured CPUs afterward; physical-machine CPU settings are unchanged.

- First ShadowRealm-OS beta edition of the Debian-based desktop.
- Unified SR logo, shared wordmark and coordinated palette assets.
- Renamed custom package, service, configuration and application identifiers.
- Live desktop and Calamares installer for AMD64 BIOS/UEFI systems.
- Integrated desktop utilities, nine offline Linux games and Debian package management.

See `docs/validation.md` for the checks performed on the final image and known limits. This is a beta, not a declaration that all hardware or applications are free of bugs.

### Final desktop polish

- Unified SR palette colors with the desktop theme manifest and regenerated role icons from their transparent SVG masters.
- Corrected Professional Bluetooth glyph and removed the hooded wallpaper retouch patch.
- Added synchronized account/login pictures, customizable greeter backgrounds, optional original session chimes and three XFCE screensaver animations.
- Added Drawing and direct access to GNOME Clocks alarms and timers.
- Added visible Terminal action feedback and native GTK4 light/dark preference switching.
