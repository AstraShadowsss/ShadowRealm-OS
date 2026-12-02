# Windows Messenger checks

Run `cargo test --release --locked --manifest-path messenger/native/Cargo.toml` in the Windows UCRT64 build environment.

The native runtime tests cover XML-safe and bounded notification text, callback routing to the main application, rejection of stale-session callbacks, and forwarding a second launch to the first instance through a Windows event. Test instance names are separate from the interactive application. Credential-store tests use disposable entries, including sessions larger than one Windows credential.

The callback test invokes the Windows event handler directly. It does not prove that the Windows shell displayed a notification or delivered a real click. Check that separately on the installed build: send a test notification, click it and confirm Messenger returns to the foreground; then check a message notification opens its conversation. Sign out and confirm that Messenger alerts are removed from Notification Center. Clearing is restricted to Messenger's own application ID; unrelated alerts stay in place. Notifications are available while Messenger is running. There is no background push service after the application exits.

Launch the executable twice and confirm that only one process and one account store remain active. Check both a normal and minimized first window.

The notification worker registers only Messenger's own display name and icon under the current user's `AppUserModelId` entry. It does not change Windows notification permissions, focus settings or security settings. Notification XML uses silent audio because Messenger's existing sound settings control message sounds.

## Disposable Matrix acceptance fixture

On Linux/WSL, use a Python environment with `matrix-synapse==1.166.0` and PyYAML, then run `create-matrix-fixture.py /private/path/to/new-fixture`. The path must be new. The fixture listens on loopback and creates a local CA and disposable accounts. Keep this directory private and remove it after preserving test results; none of its credentials belong in a release.

The Windows CI workflow exports `messenger-tests.exe` separately from the user application. Run the acceptance runner on Windows with the matching runtime:

```powershell
python messenger/windows/tests/run-matrix-tests.py --binary C:/private/messenger-tests.exe --runtime 'C:/path/to/Shadow Messenger Windows Preview' --fixture C:/private/fixture.json --ca C:/private/ca.pem --output C:/private/results
```

Use the fixture's generated `accounts.json` and CA certificate file for those arguments. The runner refuses non-local fixture servers, isolates `LOCALAPPDATA` and uses a unique test credential namespace for each test. It provisions a fresh recovery account for each suite and removes isolated credentials after each case, including failures. Keep the generated result directory private: its fixture file contains disposable passwords.

The suite checks all factory palette styles, login/restore/sign-out, registration, encrypted conversations/invitations, SDK message decryption, encrypted attachment round trips, device verification and recovery. Attachment checks include identical downloaded bytes, rejection of files over 25 MiB, refusal to overwrite existing files, and rejection of a corrupt encryption hash without creating a destination file. Unix runs additionally require mode 0600 on saved decrypted attachments.

The incoming-verification worker case drives the account worker's real command/event path: an external SDK device requests verification, the worker reports the request, cancellation leaves trust unchanged, and a second accepted request compares matching numbers before both devices become verified. The client-inspection command exists only in test builds and requires the isolated-test flag. This covers worker routing and observers, not interaction with the GTK confirmation buttons.

For changes limited to tests, the workflow's `tests_only` option skips the application build and portable packaging and exports the `Messenger-Windows-tests` artifact. Run that test executable against the matching, already-checked runtime. Production application files are not replaced by a tests-only run.

Read the generated result file before describing a run as passed; ignored tests in an ordinary build are not acceptance results. Every selected case must report one actual passing test. Older test executables without the cleanup helper record a null cleanup result rather than claiming that cleanup ran.
