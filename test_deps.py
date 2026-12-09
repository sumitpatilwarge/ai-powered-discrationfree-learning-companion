import subprocess, sys, os

# Use the venv python directly
venv_python = r"C:\Users\Sumit Patil\Projects\FastapiPractice\.venv\Scripts\python.exe"

# First try to bootstrap pip
result = subprocess.run(
    [venv_python, "-c", "ensurepip.bootstrap()"],
    capture_output=True, text=True
)
print("Bootstrap stdout:", result.stdout)
print("Bootstrap stderr:", result.stderr[:200] if result.stderr else "none")

# Now try installing
result = subprocess.run(
    [venv_python, "-m", "pip", "install", "pyjwt", "--quiet"],
    capture_output=True, text=True, timeout=60
)
print("Install stdout:", result.stdout[-300:] if len(result.stdout) > 300 else result.stdout)
print("Install stderr:", result.stderr[:300] if result.stderr else "none")
print("Return code:", result.returncode)