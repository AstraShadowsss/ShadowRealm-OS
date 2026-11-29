# Validation

The public ISO remains r4. See [r5 validation](r5-installer-findings.md) for the replacement candidate's current checks and open installer gate.

## November 29 package checks

The rebuilt desktop, artwork, experience, Terminal and Messenger packages passed metadata, owner, source-payload and cross-package file-collision checks. The reference VM accepted them without package removals.

Menu/export tests passed for twelve built-in actions and 74 installed applications in each of twelve palettes. Icon Studio's sample, saved-library operations, vector/raster exports and custom overrides were tested across the palette catalog. The artwork package's 8,028 vector aliases matched the approved masters.

The installed Icon Studio, signed-out Messenger and four visible widgets remained on screen at 1024x768, 1280x800, 1920x1080 and 2560x1600 after automatic display scaling settled. The display was returned to 1280x800. This does not replace signed-in, accessibility or physical multi-monitor coverage.

The local application watcher passed a real twelve-palette rendering check for native and Flatpak-style installs, icon-only updates and removal. An application without available artwork did not block the other updates. Debounced event and no-idle-loop tests passed. Current-profile launches passed a held-provisioning-lock check; changed component versions and missing helpers still invalidate the fast path.

The Clock launcher opened. NetworkManager returned the MAC mode through its canonical property names. Selecting DNSCrypt switched the active connection and system resolver exclusively to the local resolver, and a lookup succeeded. The original DNS preference was restored.

Messenger's optimized build and four default native tests passed. Eight additional checks passed separately: twelve-palette CSS parsing, isolated keyring storage, login/restore/sign-out, registration/restore, encrypted invitations, encrypted message delivery, device-number verification and encrypted backup recovery. Two initial account checks ran before the disposable server was ready and passed on a targeted retry. These checks use disposable local accounts; broader provider and independent-client coverage remain separate.

The firewall summary passed tests for TCP/UDP ports, ranges, anonymous and named sets, restricted rules, DHCP and the absence of service-port rules. The installed reference reported its existing restricted SSH allow rule from nftables; this check changed no firewall rules. Terminal 0.2.6 restored readable toolbar labels in White, Silver & Gold.

Widget activation was reproduced moving an existing card from 1077/67 at 191x106 to 1097/67 at 171x95. With the layout repair, enabling all eight cards preserved existing rectangles. Live pointer dragging and resizing affected only the selected card; hide/show, 70–100% size changes and a 1024x768 → 1920x1080 → 1280x800 round trip passed. The original selection and layout were restored. The standalone placement regression also passed eight-card and crowded-screen cases.

## Release gate

A newly assembled r5 ISO must pass the image inspection scripts and clean ordinary and encrypted installations before publication. Check account login, disk unlock, GRUB, desktop startup, restart/media removal and installed services. Earlier candidate observations do not certify a replacement image.

Secure Boot, real GPU, Wi-Fi, Bluetooth and other hardware claims require the relevant equipment. VirtualBox checks alone do not establish them.
