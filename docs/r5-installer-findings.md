# r5 validation

The public installer remains r4. The replacement r5 image is under validation.

## Current package candidates

- Desktop 0.2.32; artwork 0.2.26; experience tools 0.2.1; Messenger 0.1.2.
- Package ownership, metadata, source payload checks and cross-package collision checks passed.
- Twelve themes passed the menu/export checks for twelve built-in actions and 74 installed applications. Launch commands were preserved.
- Icon Studio passed sample, library, export and custom-override checks across twelve themes. Resolution tests covered 1024x768, 1280x800, 1920x1080 and 2560x1600 after display scaling settled.
- NetworkManager MAC reads use canonical property names and unescaped address values. Saving a MAC mode does not restart the active connection.
- Selecting encrypted DNS switched the connection and system resolver exclusively to the local DNSCrypt resolver and resolved a test name. The original preference was restored after the check.
- Messenger was rebuilt from source. Four default native tests and eight separately run display, disposable-account and isolated-keyring checks passed.

## Installer gate

The replacement image still requires clean ordinary and encrypted installations, account login, reboot and live-media removal checks. Earlier candidate results do not establish that a newly rebuilt image passed these tests.

The preserved reference ISO has SHA256 `5a435e531065e203a3336bd3f7e524f38412b9c8135610e49e9fdb6c7f05fc25`. It predates this repair batch and is not the replacement release.

Hardware-specific and Secure Boot validation remain separate from VirtualBox checks.
