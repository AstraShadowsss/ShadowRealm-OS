"""Run the compiled Windows acceptance tests against a disposable local fixture.

Requires the test-only credential namespace support. Never point this runner at
production credentials or change the fixture URL. Logs remain in the private
output directory and are not included in portable release artifacts.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import ssl
import subprocess
import tempfile
import urllib.request
import urllib.error
import uuid

CASES = [
    "windows_lifecycle_tests::main_close_exits_with_hidden_auxiliary_window",
    "appearance::tests::factory_palette_sheets_parse",
    "vault::tests::secret_service_round_trip",
    "persistence::matrix_integration::login_restore_and_sign_out",
    "persistence::matrix_integration::registration_creates_and_restores_a_fresh_account",
    "conversations::tests::encrypted_creation_and_invitation_accept_decline",
    "persistence::encrypted_message_integration::encrypted_message_reaches_sdk_timeline",
    "persistence::device_verification_integration::matching_numbers_verify_the_other_device",
    "worker::tests::incoming_verification_routes_through_account_worker",
    "worker::tests::incoming_verification_routes_through_account_worker",
    "persistence::recovery_integration::recovery_key_restores_cross_signing_on_a_new_device",
]
parser = argparse.ArgumentParser()
parser.add_argument("--binary", type=Path, required=True)
parser.add_argument("--runtime", type=Path, required=True)
parser.add_argument("--fixture", type=Path, required=True)
parser.add_argument("--ca", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
if os.name != "nt":
    raise SystemExit("This runner verifies the Windows executable on Windows.")
if not args.binary.is_file():
    raise SystemExit("Select the compiled messenger-tests.exe file.")
if not (args.runtime / "Shadow Messenger.exe").is_file():
    raise SystemExit("Select the runtime folder containing Shadow Messenger.exe, not the ZIP's outer directory.")
account = json.loads(args.fixture.read_text())
if account.get("server") != "https://localhost:18448":
    raise SystemExit("Only the disposable localhost fixture is allowed.")
if not all(str(account.get(key, "")).startswith("qa_") for key in ["username", "bob_username", "recovery_username"]):
    raise SystemExit("Use disposable qa_ accounts created by the local fixture setup.")
ssl_context = ssl.create_default_context(cafile=str(args.ca.resolve()))
with urllib.request.urlopen("https://localhost:18448/_matrix/client/versions", context=ssl_context, timeout=10) as response:
    json.load(response)
args.output.mkdir(parents=True, exist_ok=True)
# Recovery setup intentionally refuses to replace an existing backup. Give
# every suite its own account so rerunning tests exercises a fresh setup.
registration={"username":"qa_recovery_"+uuid.uuid4().hex,"password":secrets.token_urlsafe(24),"inhibit_login":True}
def register_recovery(payload):
    request=urllib.request.Request("https://localhost:18448/_matrix/client/v3/register",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(request,context=ssl_context,timeout=20) as response:return json.load(response)
try:
    register_recovery(registration)
except urllib.error.HTTPError as error:
    if error.code!=401:raise
    challenge=json.load(error)
    if not any(flow.get("stages")==["m.login.dummy"] for flow in challenge.get("flows",[])):
        raise SystemExit("The disposable fixture must allow dummy registration.")
    registration["auth"]={"type":"m.login.dummy","session":challenge["session"]}
    register_recovery(registration)
account["recovery_username"]=registration["username"]
account["recovery_password"]=registration["password"]
suite_fixture=args.output/"fixture.json"
suite_fixture.write_text(json.dumps(account))
runtime_env=dict(os.environ)
runtime_env["PATH"]=str(args.runtime.resolve())+os.pathsep+runtime_env.get("PATH", "")
cleanup_case="vault::windows_tests::cleanup_isolated_account"
available=subprocess.check_output([str(args.binary.resolve()), "--list"], cwd=args.runtime, env=runtime_env, text=True)
cleanup_supported=cleanup_case+":" in available
results = []
for case in CASES:
    namespace = "acceptance-" + uuid.uuid4().hex
    case_root = Path(tempfile.mkdtemp(prefix="profile-", dir=args.output))
    env = dict(os.environ)
    env.update({
        "LOCALAPPDATA": str(case_root.resolve()),
        "SHADOW_MESSENGER_ISOLATED_KEYRING_TEST": "1",
        "SHADOW_MESSENGER_TEST_NAMESPACE": namespace,
        "SHADOW_MESSENGER_MATRIX_FIXTURE": str(suite_fixture.resolve()),
        "SHADOW_MESSENGER_TEST_CA": str(args.ca.resolve()),
        "SHADOW_MESSENGER_TEST_PALETTES": str((args.runtime / "share/messenger/appearance-modes.json").resolve()),
        "GSETTINGS_SCHEMA_DIR": str((args.runtime / "share/glib-2.0/schemas").resolve()),
        "PATH": str(args.runtime.resolve()) + os.pathsep + os.environ.get("PATH", ""),
    })
    cleaned=None
    try:
        with (case_root / "result.log").open("wb") as log:
            result = subprocess.run([str(args.binary.resolve()), "--ignored", "--exact", case, "--nocapture"],
                                    cwd=args.runtime, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=180)
            passed = result.returncode == 0
    except subprocess.TimeoutExpired:
        passed = False
    finally:
        if cleanup_supported:
            with (case_root / "cleanup.log").open("wb") as log:
                result=subprocess.run([str(args.binary.resolve()), "--ignored", "--exact", cleanup_case],
                                      cwd=args.runtime, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=30)
            cleaned=result.returncode==0 and "1 passed; 0 failed" in (case_root / "cleanup.log").read_text(encoding="utf-8", errors="replace")
            passed=passed and cleaned
    if passed and "1 passed; 0 failed" not in (case_root / "result.log").read_text(encoding="utf-8", errors="replace"):
        passed = False
    results.append({"test": case, "passed": passed, "credential_namespace":namespace, "credential_cleanup":cleaned, "private_log": str(case_root / "result.log")})
    print(("PASS " if passed else "FAIL ") + case, flush=True)
    (args.output / "results.json").write_text(json.dumps(results, indent=2) + "\n")
raise SystemExit(0 if all(item["passed"] for item in results) else 1)
