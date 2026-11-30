# Third-party software and source

The root MIT license covers original project work identified as MIT. It does **not** cover the whole operating system under one license.

| Component | Terms and location |
| --- | --- |
| Original desktop utilities, terminal code, games and original project assets | MIT, except where a file or embedded upstream notice says otherwise |
| GNOME Clocks, Drawing and XFCE Screensaver | Their upstream licenses and exact corresponding Debian source are included in the release source and notice archives |
| Original session and Messenger chimes, and screensaver animations | MIT; editable generators and animation code are in `components/` and `messenger/` |
| Modified Xfce panel | Upstream GPL-2.0-or-later; full upstream source, Debian packaging, patch and build script are in `components/` |
| GNOME-derived icon artwork | Upstream terms and credits retained in `components/adwaita-COPYRIGHT` and packaged icon notices |
| Calamares settings and installer framework | Upstream notices retained with the source/settings archive and installed package documentation |
| Linux, Debian packages, libraries, applications, fonts and firmware | Their individual licenses; consult the exact release's package notice archive and inventory |

Every release must distribute its matching package notice archive, package/source-version inventory and corresponding source files alongside the ISO. The release folder contains those materials. The ISO also includes notices under `LICENSES`; installed packages normally keep documentation under `/usr/share/doc`.

The matching R5 third-party source distribution is provided as five [GitHub Release attachments](https://github.com/AstraShadowsss/ShadowRealm-OS/releases/tag/2026.11-beta1-r5), with a signed checksum manifest and reassembly instructions. Large source archives are release downloads rather than Git commits. The ISO, exact package notices, package/source-version inventory, custom-source archive and source-download guide are on [SourceForge](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/).

Use the source materials matching the downloaded image. Earlier release sources remain available through [release history](https://github.com/AstraShadowsss/ShadowRealm-OS/releases). Preserve the matching corresponding source when redistributing binaries; links to upstream projects alone do not replace that requirement. The custom-source archive includes original components and the modified-panel build inputs.

The inventory records packages actually included in the image, not every package available in Debian. Preserve upstream copyright notices and license texts when modifying or redistributing the project.

MIT and many bundled free-software licenses permit commercial redistribution under their conditions. The MIT license does not imply that every component has identical redistribution obligations. See the [MIT license](https://opensource.org/license/mit) and [GNU source distribution guidance](https://www.gnu.org/licenses/gpl-faq.html#SourceAndBinaryOnDifferentSites).

VirtualBox is linked as an optional host application, not included in the ISO source repository. Its Extension Pack is a separate product and license. No rights to third-party product names or trademarks are granted here.
