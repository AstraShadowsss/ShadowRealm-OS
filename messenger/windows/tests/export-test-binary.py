"""Export Cargo's native Windows test runner alongside its portable runtime."""
import json
from pathlib import Path
import shutil
import subprocess

root = Path(__file__).resolve().parents[3]
result = subprocess.run(
    ["cargo", "test", "--release", "--locked", "--no-run", "--message-format=json",
     "--manifest-path", str(root / "messenger/native/Cargo.toml")],
    check=True, text=True, stdout=subprocess.PIPE,
)
executables = []
for line in result.stdout.splitlines():
    try:
        item = json.loads(line)
    except ValueError:
        continue
    if item.get("reason") == "compiler-artifact" and item.get("profile", {}).get("test") and item.get("executable"):
        executables.append(Path(item["executable"]))
if len(executables) != 1:
    raise SystemExit(f"Expected one Messenger test executable, found {len(executables)}")
output = root / "outputs/Messenger-Windows-tests"
output.mkdir(parents=True, exist_ok=True)
shutil.copy2(executables[0], output / "messenger-tests.exe")
print("Exported native Windows test executable.")
