# ShadowRealm-OS roadmap

ShadowRealm-OS is a Debian 13 and Xfce desktop with a recognizable visual identity, understandable system controls, and optional tools users can choose for themselves.

## Beta reliability

- Expand resource-widget checks across hardware, locales and longer sessions.
- Repeat live and installed checks on additional VirtualBox configurations and physical hardware. The [validation notes](validation.md) document the R5 encrypted UEFI and unencrypted BIOS installation runs.
- Make first login consistently show the intended desktop. Test the display, audio, Wi-Fi, Bluetooth and suspend behavior on representative hardware. Verify Secure Boot separately.

## Desktop and system controls

The signed desktop updates include Local Search, searchable settings, independent widgets, Notes, opt-in Weather, dock editing, Shadow Icon Studio and Shadow Messenger. R5 uses desktop 0.2.37, artwork 0.2.28, Terminal 0.2.6, installer settings 0.2.9 and Messenger 0.1.3. Display-aware scaling, Terminal tabs, themed window frames and a full-width dock shelf are implemented.
- Show current state at the point of action. Explain whether Bluetooth is off or an adapter is missing and why an administrative action failed. Provide visible keyboard focus, readable toggle labels, and clear confirmation for changes that can interrupt connectivity.
- Check the settings on smaller displays and with larger text. Carry the same focus and status conventions into the remaining system windows.
- Keep the dock's drag-and-drop behavior consistent on smaller displays. Check Local Search performance and keep Weather lookups optional.

## Implementation order

Local Search and opt-in Weather are available. The next optional profiles are:

1. Privacy controls and an optional rootless container setup.
2. Optional gaming support, including Steam, Proton, Vulkan and controllers.

Installer guidance, first-run transparency and hardware validation are tracked separately.

## Transparency and optional tools

- Keep the implemented pre-installer guidance and media-removal instructions aligned with installer behavior.
- Keep the dismissible Welcome Summary current as software, services and update sources change.
- Extend the existing Shadow Shield where useful. Test DNS and MAC privacy settings against real connection behavior and show the limits of each setting.
- Offer optional gaming, development and container profiles with clear package sources, service changes and uninstall behavior. Evaluate Steam, Proton and Linux controller support independently of the built-in games. Evaluate rootless containers as an optional development setup.
- Keep source, release checksums, signed package metadata, build instructions and supporting notices aligned. Test rebuilds from a clean environment before claiming reproducibility.

Disposable sessions and stronger isolation are longer-term research. They need their own threat models and verification before they become product features.

## Implementation checklist

| Work | First deliverable | How to check it |
| --- | --- | --- |
| First login | Apply the branded wallpaper early and show a clear state while optional setup finishes | Time a first login and a later login on a fresh account |
| Control Center | Check keyboard navigation, smaller displays, and large text across themes | Find and open common tools without clipped controls |
| Dock | Check physical multi-monitor and hot-plug behavior. Small screen and auto-hide passed in VirtualBox. | Verify drop placement, launching, removal, and saved order across logins and upgrades |
| Widgets | Check multi-monitor placement, time-zone changes, and large text | Widgets remain reachable after monitor changes, and user layouts and notes persist |
| Local Search follow-up | Check keyboard navigation and canceling on larger folders | Repeat the Xfce workflow with networking disabled and inspect accessibility |
| Weather | Add an opt-in widget with manual location and a visible provider | Confirm requests stop when disabled and handle offline and unknown-location states clearly |
| Installer guidance | Explain disk choices, encryption and first boot inside the installer | Test the explanation in fresh encrypted and unencrypted installs and confirm it appears before disk changes |
| First-run transparency | Summarize installed software, services and update sources with links to detail | Users can dismiss the screen, reopen it, and reach the relevant controls |
| Privacy controls | Audit outbound connections and add clear DNS, MAC randomization, permission and metadata controls where useful | Record what changes per connection, after reconnect and after reboot |
| Software profiles | Start with one optional profile and show packages, source, disk space and services | Install and remove it on a clean system while preserving personal data |
| Gaming | Validate Steam, Proton, Vulkan and representative USB and Bluetooth controllers | Record tested GPU and controller combinations and game compatibility limits |
| Containers | Prototype an optional Docker and Compose setup with rootless operation where supported | Explain access, ports and volumes, and preserve data on removal |
| Security research | Evaluate an optional isolated lab using a VM, with Kali as one possible guest | Check virtual networking and keep guest package repositories separate from the host |
| Hardware | Record physical graphics, Wi-Fi, Bluetooth, audio, webcam, peripherals, suspend and storage coverage | Publish results with hardware models and exact firmware/driver conditions |
| Secure Boot | Test an enrolled UEFI VM and selected physical hardware, including encrypted installation | Verify the boot chain and any driver-key enrollment requirements |
| Release engineering | Maintain signed APT metadata, signed ISO checksums, matching source and notices | Rebuild on clean infrastructure and test that clients reject altered updates |
| Disposable sessions | Prototype explicit persistence and network boundaries | Test what survives shutdown and whether traffic follows the intended route |
| Compartmentalization | Assess isolated workspaces backed by virtualization | Document the threat model and test the boundaries before making privacy claims |
| Emergency data protection | Explore recovery and realistic storage guarantees before designing any destructive action | Review clear consent, backups and failure consequences before implementation |


## Games

The games include twelve Marble Reactor tracks, Circuit Chase direction controls and expanded Skull Invaders progression. Android 1.0.1 includes the updated touch controls and progression. Continue longer desktop playthroughs and broader device coverage without expanding the default game lineup.

## Next desktop refinements

Refine window chrome, readable text, focus and selection states across applications while preserving the coordinated palette system. Continue dock drag/drop, small-screen and monitor-change coverage. Keep new applications consistent with the existing Terminal tabs, themed controls and bottom dock shelf.
