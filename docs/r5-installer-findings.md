# r5 validation

This page records the R5 beta's image and installation checks.

## Current packages

- Desktop 0.2.37; artwork 0.2.28; experience tools 0.2.1; installer settings 0.2.9; Messenger 0.1.3.
- Package ownership, metadata, source payload checks and cross-package collision checks passed.
- Twelve themes passed the menu/export checks for twelve built-in actions and 74 installed applications. Launch commands were preserved.
- Icon Studio passed sample, library, export and custom-override checks across twelve themes. Resolution tests covered 1024x768, 1280x800, 1920x1080 and 2560x1600 after display scaling settled.
- NetworkManager MAC reads use canonical property names and unescaped address values. Saving a MAC mode does not restart the active connection.
- Selecting encrypted DNS switched the connection and system resolver exclusively to the local DNSCrypt resolver and resolved a test name. The original preference was restored after the check.
- Messenger was rebuilt from source. Four default native tests and eight separately run display, disposable-account and isolated-keyring checks passed.

## Installation checks — November 30

The candidate with SHA256 `ab9d4645a56fea8c3517e9a43d3bed4b77d12fb11e07864549e183db8169a045` passed both complete VirtualBox installations:

| Check | Encrypted UEFI | Unencrypted BIOS |
| --- | --- | --- |
| Erase-disk installation | Passed | Passed |
| Finish page and automatic DVD eject/restart | Passed | Passed |
| Installed boot and normal graphical login | Passed | Passed |
| Account password, Terminal and sudo | Passed | Passed |
| Root filesystem | LUKS mapping, ext4 | /dev/sda1, ext4 |
| Failed system services after login | None | None |

The installer navigation was also checked at 1280×800 and 1024×768. Its Summary and navigation controls stayed above the dock. Fresh desktops used a stretched wallpaper, the approved dock size and equal widget spacing.

The final R5 image has SHA256 `02a427e917b0357df3d2126545f6a24de082453edeaffbb6117b749369ee9b0e`. It adds Messenger audio/notification corrections and changes the completion page's “recovery key” wording to “disk passphrase”. The installer package's partitioning, encryption, account creation, boot and restart scripts are byte-identical to the installation-tested version. The full installations above were not repeated after these narrow changes.

Final image checks passed BIOS/UEFI boot-entry inspection, embedded checksums, factory privacy, all twelve palettes and packaged assets, and boot-maintenance coverage. Notices account for all 2,010 installed packages, including the complete Messenger third-party documentation. The installed Messenger test produced four distinct, unclipped audio events and one working Open notification action. The public APT upgrade completed through Software & Updates with no removals, no remaining updates and saved widget geometry unchanged.

Hardware-specific, dual-boot and Secure Boot validation remain separate from VirtualBox checks.
