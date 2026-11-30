# Using the desktop

Open the application menu at the upper left. Categories group programs by purpose; favorites and dock entries can be edited. Third-party applications keep their own names and icons. Desktop right-click actions create folders, documents and launchers; Trash uses the normal desktop file services.

## Local Search

Open **Local Search** from the Applications menu. Choose a folder and search by file name, then double-click a result or press Enter on a selected row to open it. **Find Settings** opens Control Center with the same query. The file search runs on demand without an index and skips hidden files and symbolic links.

## Control Center

Open **Shadow Control Center** to browse settings by section. Press **Ctrl+F** to find a setting by name or description. Use **Desktop → Dock** to change its size and visibility. **Fit dock to launchers** lets the dock expand as items are added. **Edit dock launchers and position** opens the dock’s panel preferences. Use the **Items** tab there to add, reorder or remove launchers. In the Applications menu, right-click an app and select **Pin to Dock** to add it. You can also drag a launcher along the dock to reorder it. Drag an application from the menu or a shortcut from the desktop onto the dock, then choose **Create Launcher**.

## First-run summary

A new account shows a short **Welcome Summary** covering installed software, session services, network access and first-boot recovery guidance. Clear **Don't show this summary again** and close it to dismiss future automatic prompts. To reread it, open **Welcome Summary** from the application menu; that entry starts the same summary with the last-used state ignored.

## Appearance

Use Control Center → Appearance → Themes and wallpapers to choose one of twelve coordinated palettes: Neon, Black & Blue, Red & Black, Purple & Black, Hacker, Woodland, White, Silver & Gold, Black & White, or Professional with Emerald, Ocean, Graphite or Plum accents. Wallpaper selection is separate, so changing a picture does not silently change the whole style. Terminal, widget and menu background transparency controls affect supported backgrounds; application text and controls remain readable. Some third-party applications draw their own interface and may not follow every GTK setting.

Appearance → Icons & Dock also opens Shadow Icon Studio, which imports, previews and exports application icons in all twelve palettes. See [Shadow Icon Studio](icon-studio.md).

## Applications and updates

Software tools expose installed applications and available packages. Debian applications are managed with APT; Flatpak applications use Flatpak. Updates need a working network connection. Read the operation summary before removing packages.

Debian and vendor repositories update their respective packages. The revised Beta 1 image includes the signed ShadowRealm-OS repository for custom desktop components and games. Open Software & Updates, refresh the package lists, review the offered updates and choose what to install. Flatpak updates are managed separately. The earlier Beta 1 image needs the one-time setup package described in [update repository](update-repository.md).

## Network and privacy

Network controls manage connections and custom DNS. Shadow Shield groups security controls. DNSCrypt encrypts DNS traffic to a compatible resolver; it is not a VPN and does not hide all traffic. Running its service does not, by itself, select it as the connection's DNS mode.

VPN support includes NetworkManager plugins and OpenVPN/WireGuard tools. A working VPN still needs a provider or server configuration and credentials. No VPN subscription or account is included. Tor Browser and the Tor service are different: the browser isolates and routes its own browsing traffic; starting the Tor service does not route every application through Tor. Tor Browser Launcher needs the internet for the browser download.

Internet pause/airplane controls can disconnect your session. The firewall starts with inbound connections restricted and allows users to manage explicit rules. There is no hidden, undeletable administrator SSH exception. Do not open ports you do not need. Messenger only makes outbound connections, so the default inbound policy does not block it; it still needs the homeserver to be reachable and the desktop keyring to be unlocked.

Docker is optional and not installed by the image. The firewall permits Docker bridge traffic and root-published container ports through scoped rules while leaving arbitrary forwarding blocked. This path was syntax-checked but not exercised with a running Docker engine in the build VM; test published ports and DNS before relying on them.

## Shadow Messenger

Open **Shadow Messenger** from the application menu. It is a native GTK4 Matrix client included in the R5 beta image and signed package feed. Enter an HTTPS homeserver and Matrix account, acknowledge the device-list notice, and sign in. If the provider allows registration, **Create a new account…** opens a separate form; captcha, email-verification and disabled-registration policies must be completed with the provider.

Encrypted rooms, device verification, account recovery, presence, notifications and per-palette styling are available. Saved sessions use the desktop keyring; signing out removes the saved session from the device. Test-account sign-in, encrypted send and receive, session restore, device verification and recovery controls have been exercised against the disposable local fixture. Cross-client interoperability, accessibility and physical-hardware checks remain in the release checklist. Shadow Messenger makes outbound connections only, so the default inbound firewall policy does not block it; the homeserver must be reachable and the keyring unlocked.

In **View → Preferences → Notifications**, test or replace the separate message, mention, sign-on and sign-off sounds. **Reset** restores the bundled chime. Playback follows the system output and mute setting. Notification popups provide one **Open** button for the conversation.

## Accounts

Installed users choose their own password during installation. Sudo normally asks for the current user's password when that user is allowed to administer the system. Account changes requiring administrator authorization use a local prompt. Keep a backup before renaming a login and its Home directory; third-party application files may contain paths the system cannot safely rewrite.

## Games

The Games category contains the Linux games. They run offline without accounts or ads and keep local settings/high scores. Each game can be removed separately. 

## Login picture, background and sounds

In **User Account**, Choose Login Picture changes both the account preview and the login picture. Fresh accounts use the SR logo. The password and login/Home rename controls remain separate.

Open **Login, Sounds & Screensaver** in Control Center or Settings. Choose Login Background installs a separate system login image after administrator authentication. Use Theme Background removes that override so the selected desktop theme supplies it again. This setting changes the greeter, not your desktop wallpaper.

Sign-in and sign-out/shutdown chimes are optional, original synthesized sounds. Their volume control follows the system output and mute; Preview Sign-in Chime lets you check it. The sign-out sound requires an active desktop audio session and is not a firmware/power-off sound.

Choose Bouncing SR logo, Circuit flow or ShadowRealm-OS digital rain, then use Screensaver Timeout, Enable & Lock Settings to control idle activation and password locking. The default is a ten-minute idle timeout with locking enabled. Mouse or keyboard activity wakes the saver; enter your password if locking is enabled.

**Alarms & Timers** in Shadow Clock opens GNOME Clocks, which also has world clocks and a stopwatch. Keep the application/session running for alarms and timers; they do not power on a shut-down computer. Its standard alarm and timer sounds are included. Additional original sound files are supplied in the media collection.

**Drawing**, under Graphics, is the lightweight paint application. Its own Help explains the tools.

Click the top-bar time to open Clocks, with world clocks, alarms, timers and a stopwatch. The application-menu entry opens the same app.


### Removing applications

In Software & Updates, select an application under Installed. Flatpak apps offer **Remove Flatpak**. Debian applications offer **Remove Package**, which opens APT in Terminal so you can review every proposed removal before confirming. Several launchers can belong to the same package. Built-in desktop tools explain when they share the desktop package and cannot be removed individually from this list. Application files and personal settings are separate; this removal path retains user files and does not run an automatic cleanup of other packages.
