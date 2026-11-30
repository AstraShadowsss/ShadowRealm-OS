# R5 source downloads

For a normal installation, download the ISO and signed checksums. The files below are for rebuilding the system and supplying matching third-party source.

## Original project source

The maintained source, package recipes, artwork generators, games and documentation are in the [GitHub repository](https://github.com/AstraShadowsss/ShadowRealm-OS). The matching custom-source archive is also in [SourceForge Sources](https://sourceforge.net/projects/shadowrealm-os/files/2026.11-beta1/Sources/). Large appearance inputs are checksum-pinned in `components/build-inputs.json`; the build guide explains how to obtain them.

## Third-party source

Download all five parts and the three manifests/signature files from the [R5 GitHub Release assets](https://github.com/AstraShadowsss/ShadowRealm-OS/releases/tag/2026.11-beta1-r5):

- `R5-third-party-source.tar.part01` through `R5-third-party-source.tar.part05`
- `R5-source-parts.json`
- `R5-source-SHA256SUMS`
- `R5-source-SHA256SUMS.asc`

Use the [public signing key](https://raw.githubusercontent.com/AstraShadowsss/ShadowRealm-OS/main/keys/shadowrealm-os-public-key.asc). Its fingerprint is `F4D5 FDF9 049F EF1E B4F0 844B F288 9DF2 870E 9430`.

Verify the checksum signature, then the downloaded files:

```sh
gpg --verify R5-source-SHA256SUMS.asc R5-source-SHA256SUMS
sha256sum -c R5-source-SHA256SUMS
```

Put [reassemble-sources.py](https://raw.githubusercontent.com/AstraShadowsss/ShadowRealm-OS/main/release/reassemble-sources.py) in the same folder and run:

```sh
python3 reassemble-sources.py R5-source-parts.json
tar -xf R5-third-party-source.tar
```

On Windows, use `py` instead of `python3` if that is how Python is installed. The helper verifies every part and the complete archive before naming the finished output. It leaves the downloaded parts unchanged and rejects an existing output file.

The combined archive is about 9.4 GB. Allow roughly 30 GB for the parts, joined archive and extracted sources; an ISO build needs additional workspace. The archive contains the matching Debian and maintained source inputs, LibreWolf source and an inventory. Package notices and the exact installed package/source-version list are in the release's **Licenses** folder and inside the ISO.

Original project work uses MIT where identified. Bundled software retains its own licenses. Earlier release sources remain in GitHub release history.
