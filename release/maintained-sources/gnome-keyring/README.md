# Maintained GNOME Keyring source

These inputs match `gnome-keyring`, `gnome-keyring-pkcs11` and `libpam-gnome-keyring` version `48.0-1+shadowrealm1` included in the installer.

The Debian 48.0-1 source carries the upstream collection-registration correction backported by Debian in [commit 911cc3f](https://salsa.debian.org/gnome-team/gnome-keyring/-/commit/911cc3fca1726cc4f9d44f19b8af0f660c9ccdb5). Existing upstream and Debian license terms apply; see `debian/copyright` after extraction.

On Debian 13 with source repositories enabled:

```sh
sudo apt build-dep gnome-keyring
dpkg-source -x gnome-keyring_48.0-1+shadowrealm1.dsc
cd gnome-keyring-48.0
dpkg-buildpackage -us -uc -b
```

Build and test as an ordinary user. Some permission tests deliberately deny access and are unsuitable for a root test runner.

The recovered source was compiled against the release build environment. The daemon, PAM module and PKCS11 module executable and read-only data sections matched the installed binaries byte for byte. This confirms the source-to-binary code comparison; it does not claim a successful full upstream test run or bit-identical package archives.
