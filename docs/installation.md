# Installing ShadowRealm-OS

## Before you begin

Download the AMD64 ISO and its `SHA256SUMS` from the same release directory. On Windows, run `Get-FileHash -Algorithm SHA256 "path\to\ShadowRealm-OS-2026.11-beta1-r5-amd64.iso"` in PowerShell and compare all 64 characters. On Linux, put both files in one directory and run `sha256sum -c SHA256SUMS`.

Checksums detect a changed or incomplete download. R5 also provides `SHA256SUMS.asc`, signed with the project's release key. Verify that signature with GnuPG and the public key in the repository's `keys` folder. Its fingerprint is `F4D5 FDF9 049F EF1E B4F0 844B F288 9DF2 870E 9430`.

See [R5 validation](r5-installer-findings.md) for the encrypted UEFI and unencrypted BIOS installation results, the exact test scope and the remaining hardware limits.

Back up the destination computer. If using a USB drive, write the ISO as a disk image with an image-writing application; copying the ISO file onto an ordinary filesystem is not enough. An 8 GB or larger USB drive is recommended. Writing an image erases the USB drive. The installer needs at least 20 GB of disk space and 2 GB of RAM; 40 GB and 4 GB leave more room for applications and updates.

## On a PC

1. Boot the USB using the computer's boot menu. Choose the live desktop entry.
2. Test display, keyboard, mouse, audio and network before installing. This beta has not been certified for Secure Boot; disable it if the image will not start.
3. Let the live desktop finish preparing, then open **Install ShadowRealm-OS**. Read the guidance and choose your language, time zone and keyboard layout. Erase removes the selected disk, manual partitioning needs your own layout, and the disk-encryption passphrase must be kept safely.
4. Choose the destination disk. **Erase disk** is the simplest path for a dedicated disk and removes everything on it; back up first. Optional encryption protects the installed disk while powered off; keep the encryption passphrase safe. Manual partitioning and installing alongside another system need extra care and are not certified by this beta.
5. Create your own account and password. Use a username you are comfortable typing at the login screen, and keep the password somewhere safe. Read the installer's final summary before confirming disk changes. Installation uses the packages already on the image and does not need a network connection; updates after first boot do. With **Swap to file** selected, the installed system has a 512 MiB `/swapfile`; the Summary page can omit it because it lists partitions rather than the file.
6. Keep the USB or DVD connected until installation finishes. Read **Before you restart**, click **Next**, enable **Restart now** and click **Done**. Remove the USB when the restart screen asks; restart continues automatically after 20 seconds, without an extra Enter key. VirtualBox normally ejects its virtual DVD automatically. With encryption enabled, enter the disk passphrase during boot, then sign in with your account password.

The first sign-in may take longer while your desktop is prepared. Let the wallpaper and widgets finish loading; later sign-ins reuse your saved profile. A **Welcome Summary** then lists installed software, session services and network access. It is dismissible and can be reopened from the application menu.

The live environment is temporary and automatically signs in. Its account is `user`, password `live`; this is not the password of an installed system. The installer creates the account you specify.

Encryption can add a delay before the login screen, particularly in a VM. Do not interrupt an installation or power off while disk changes are in progress. Shared EFI partitions, manual partitioning and dual boot need additional care and are not certified by this beta's VM tests.

## In VirtualBox

Download VirtualBox from [Oracle's official downloads page](https://www.virtualbox.org/wiki/Downloads). The Extension Pack is optional and is not needed to boot or install this ISO; it has separate license terms.

1. Create a new Linux VM, Debian (64-bit). Select the ISO and **skip unattended installation** so the normal ShadowRealm-OS installer runs.
2. Assign 2 CPU cores and 4 GB RAM if the host can spare them. Create a dynamically allocated virtual disk of at least 32 GB; 40 GB gives more room for applications and updates.
3. Use VMSVGA graphics, 128 MB video memory and a USB Tablet pointing device. NAT networking is suitable for normal use. Leave 3D acceleration off initially.
4. Enable EFI for the recommended VirtualBox setup, boot the VM and follow the normal installer. Use the same firmware mode afterward. UEFI boot detects VirtualBox automatically; a named VirtualBox timing compatibility entry is also available in both boot menus.
5. Finish the installer and select Restart now. Let the virtual DVD eject automatically. If the VM starts the live installer again, power it off, detach the ISO and start the installed disk.

Guest integration is included where available, but shared clipboard and host folders depend on VirtualBox settings. Do not expose shared folders containing sensitive host files to an untrusted guest. This release provides a bootable AMD64 ISO.

At the end of the live session, the media-removal instructions appear after filesystems have been unmounted. Remove the installation USB when asked. The countdown continues automatically; no keypress is required.

For VirtualBox sound, enable Audio and Audio Output in the VM settings. Use Intel HD Audio and the host's default audio driver (Windows Audio Session/WASAPI on Windows). Microphone input can stay disabled. A null/silent host audio driver cannot play sound through your speakers.

## Leaving the live installer

Leave the media connected while installation is still running. After choosing Restart now and Done, remove it when the restart screen asks. In VirtualBox, the optical drive should be empty before booting the installed disk. If the live desktop starts again, power off, detach the ISO and start the virtual disk. Keep the firmware mode used during installation. Normal installed-system boot and shutdown retain their SR splash.
