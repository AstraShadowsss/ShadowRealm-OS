Format: 3.0 (quilt)
Source: gnome-keyring
Binary: gnome-keyring, gnome-keyring-pkcs11, libpam-gnome-keyring
Architecture: any
Version: 48.0-1+shadowrealm1
Maintainer: Debian GNOME Maintainers <pkg-gnome-maintainers@lists.alioth.debian.org>
Uploaders: Dmitry Shachnev <mitya57@debian.org>, Iain Lane <laney@debian.org>, Jeremy Bícha <jbicha@ubuntu.com>, Tim Lunn <tim@feathertop.org>
Homepage: https://wiki.gnome.org/GnomeKeyring
Standards-Version: 4.7.0
Vcs-Browser: https://salsa.debian.org/gnome-team/gnome-keyring
Vcs-Git: https://salsa.debian.org/gnome-team/gnome-keyring.git
Build-Depends: debhelper-compat (= 13), dh-sequence-gnome, dpkg-build-api (= 1), ca-certificates, dbus <!nocheck>, docbook-xml, docbook-xsl, libgck-1-dev (>= 3.3.4), libgcr-3-dev (>= 3.27.90), libgcrypt20-dev (>= 1.2.2), libglib2.0-dev (>= 2.80), libglib2.0-doc, libp11-kit-dev (>= 0.15.1), libpam0g-dev, libselinux1-dev [linux-any], libsystemd-dev [linux-any], libtasn1-6-dev, libtasn1-bin, meson, openssh-client, python3:native <!nocheck>, systemd-dev [linux-any], xsltproc
Package-List:
 gnome-keyring deb gnome optional arch=any
 gnome-keyring-pkcs11 deb libs optional arch=any
 libpam-gnome-keyring deb admin optional arch=any
Checksums-Sha1:
 ea4575e0ff0c2bb89bd43c04a8e45e5bf5589b64 767428 gnome-keyring_48.0.orig.tar.xz
 5c37b572ade8ffc4bbeb1de26b684f2b53e04bad 10300 gnome-keyring_48.0-1+shadowrealm1.debian.tar.xz
Checksums-Sha256:
 f20518c920e9ea3f9c9b8b44be8c50d8d7feecd0dd5624960f77bd2ca4fbeb9d 767428 gnome-keyring_48.0.orig.tar.xz
 ae0dd9f54546856632ae76d34c07f3288c78d411cbc71ec81dd01c8e566d6a0c 10300 gnome-keyring_48.0-1+shadowrealm1.debian.tar.xz
Files:
 d19a99eadeb5d92774b7960c51d1c5dc 767428 gnome-keyring_48.0.orig.tar.xz
 b46098b59671975765ffb37f765b7964 10300 gnome-keyring_48.0-1+shadowrealm1.debian.tar.xz
