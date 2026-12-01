"""Run the compiled Windows acceptance tests against a disposable local fixture.

Requires the test-only credential namespace support. Never point this runner at
production credentials or change the fixture URL. Logs remain in the private
output directory and are not included in portable release artifacts.
"""
import argparse
import json
import os
from pathlib import Path
import ssl
import subprocess
import tempfile
import urllib.request
import uuid

CASES = [
    "vault::tests::secret_service_round_trip",
    "persistence::matrix_integration::login_restore_and_sign_out",
    "persistence::matrix_integration::registration_creates_and_restores_a_fresh_account",
    "conversations::tests::encrypted_creation_and_invitation_accept_decline",
    "persistence::encrypted_message_integration::encrypted_message_reaches_sdk_timeline",
    "persistence::device_verification_integration::matching_numbers_verify_the_other_device",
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
account = json.loads(args.fixture.read_text())
if account.get("server") != "https://localhost:18448":
    raise SystemExit("Only the disposable localhost fixture is allowed.")
ssl_context = ssl.create_default_context(cafile=str(args.ca.resolve()))
with urllib.request.urlopen("https://localhost:18448/_matrix/client/versions", context=ssl_context, timeout=10) as response:
    json.load(response)
args.output.mkdir(parents=True, exist_ok=True)
results = []
for case in CASES:
    namespace = "acceptance-" + uuid.uuid4().hex
    case_root = Path(tempfile.mkdtemp(prefix="profile-", dir=args.output))
    env = dict(os.environ)
    env.update({
        "LOCALAPPDATA": str(case_root.resolve()),
        "SHADOW_MESSENGER_ISOLATED_KEYRING_TEST": "1",
        "SHADOW_MESSENGER_TEST_NAMESPACE": namespace,
        "SHADOW_MESSENGER_MATRIX_FIXTURE": str(args.fixture.resolve()),
        "SHADOW_MESSENGER_TEST_CA": str(args.ca.resolve()),
        "PATH": str(args.runtime.resolve()) + os.pathsep + os.environ.get("PATH", ""),
    })
    with (case_root / "result.log").open("wb") as log:
        try:
            result = subprocess.run([str(args.binary.resolve()), "--ignored", "--exact", case, "--nocapture"],
                                    cwd=args.runtime, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=180)
            passed = result.returncode == 0
        except subprocess.TimeoutExpired:
            passed = False
    results.append({"test": case, "passed": passed, "private_log": str(case_root / "result.log")})
    print(("PASS " if passed else "FAIL ") + case, flush=True)
    (args.output / "results.json").write_text(json.dumps(results, indent=2) + "\n")
raise SystemExit(0 if all(item["passed"] for item in results) else 1)
