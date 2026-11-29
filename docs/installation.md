# Installing ShadowRealm-OS

## Before you begin

Download the AMD64 ISO and its `SHA256SUMS` from the same release directory. On Windows, run `Get-FileHash -Algorithm SHA256 "path\to\ShadowRealm-OS-2026.11-beta1-r4-amd64.iso"` in PowerShell and compare all 64 characters. On Linux, put both files in one directory and run `sha256sum -c SHA256SUMS`.

Checksums detect a changed or incomplete download. They do not independently authenticate its publisher. This beta does not include a release signature.

The public download is currently the r4 image. An r5 development candidate has passed a clean ordinary UEFI install in VirtualBox but is not posted; the visual installer findings and the remaining release gates are listed in [r5 installer findings](r5-installer-findings.md). Do not change the download filename in these instructions until an r5 image is published with new checksums.

Back up the destination computer. If using a USB drive, write the ISO as a disk image with an image-writing application; copying the ISO file onto an ordinary filesystem is not enough. An 8 GB or larger USB drive is recommended. Writing an image erases the USB drive. The installer needs at least 20 GB of disk space and 2 GB of RAM; 40 GB and 4 GB leave more room for applications and updates.

## On a PC

1. Boot the USB using the computer's boot menu. Choose the live desktop entry.
2. Test display, keyboard, mouse, audio and network before installing. This beta has not been certified for Secure Boot; disable it if the image will not start.
3. Open **Install ShadowRealm-OS**. Read the pre-installer guidance, then choose your language, time zone and keyboard layout. The guidance restates that erase removes the selected disk, that manual partitioning is not automatic, and that an encryption recovery key must be kept separately.
4. Choose the destination disk. **Erase disk** is the simplest path for a dedicated disk and removes everything on it; back up first. Optional encryption protects the installed disk while powered off; keep the encryption passphrase safe. Manual partitioning and installing alongside another system need extra care and are not certified by this beta.
5. Create your own account and password. Use a username you are comfortable typing at the login screen, and keep the password somewhere safe. Read the installer's final summary before confirming disk changes. Installation uses the packages already on the image and does not need a network connection; updates after first boot do. With **Swap to file** selected, the installed system has a 512 MiB `/swapfile`; the Summary page can omit it because it lists partitions rather than the file.
6. Finish, restart and remove the USB when prompted. With encryption enabled, enter the disk passphrase during boot, then sign in with your account password.

The first sign-in may take longer while your desktop is prepared. Let the wallpaper and widgets finish loading; later sign-ins reuse your saved profile. A **Welcome Summary** then lists installed software, session services and network access. It is dismissible and can be reopened from the application menu.

The live environment is temporary and automatically signs in. Its account is `user`, password `live`; this is not the password of an installed system. The installer creates the account you specify.

Encryption can add a delay before the login screen, particularly in a VM. Do not interrupt an installation or power off while disk changes are in progress. Shared EFI partitions, manual partitioning and dual boot need additional care and are not certified by this beta's VM tests.

## In VirtualBox

Download VirtualBox from [Oracle's official downloads page](https://www.virtualbox.org/wiki/Downloads). The Extension Pack is optional and is not needed to boot or install this ISO; it has separate license terms.

1. Create a new Linux VM, Debian (64-bit). Select the ISO and **skip unattended installation** so the normal ShadowRealm-OS installer runs.
2. Assign 2 CPU cores and 4 GB RAM if the host can spare them. Create a dynamically allocated virtual disk of at least 32 GB; 40 GB gives more room for applications and updates.
3. Use VMSVGA graphics, 128 MB video memory and a USB Tablet pointing device. NAT networking is suitable for normal use. Leave 3D acceleration off initially.
4. Enable EFI for the recommended VirtualBox setup, boot the VM and follow the normal installer. Use the same firmware mode afterward. UEFI boot detects VirtualBox automatically; a named VirtualBox timing compatibility entry is also available in both boot menus.
5. After installation, detach the ISO from the virtual optical drive and boot the virtual disk.

Guest integration is included where available, but shared clipboard and host folders depend on VirtualBox settings. Do not expose shared folders containing sensitive host files to an untrusted guest. This release provides a bootable AMD64 ISO.

At the end of the live session, the media-removal instructions can appear in the small text console after the branded installer closes. After removing the installer USB, or once the virtual DVD has ejected, press Enter if the prompt remains. VirtualBox cannot hot-detach a SATA DVD while the VM is running; if the prompt cannot continue, power off the VM and start it from the installed disk. The r5 candidate's installation itself was complete in this situation.

For VirtualBox sound, enable Audio and Audio Output in the VM settings. Use Intel HD Audio and the host's default audio driver (Windows Audio Session/WASAPI on Windows). Microphone input can stay disabled. A null/silent host audio driver cannot play sound through your speakers.

## Leaving the live installer

After choosing Restart, the live system may eject the virtual DVD or ask you to remove the installation media. If it waits after media removal, press **Enter once** to continue. In VirtualBox, the optical drive should be empty before booting the installed disk. Do not reset the VM while installation is still running. The late live-media handoff switches from the graphical installer to a text console; on some VirtualBox SATA setups the DVD cannot be hot-detached, so the safe fallback is to power off after installation finishes and start the VM from the installed disk. Normal installed-system boot and shutdown retain their SR splash.
