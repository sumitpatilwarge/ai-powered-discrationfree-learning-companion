import subprocess, sys

venv_python = r"C:\Users\Sumit Patil\Projects\FastapiPractice\.venv\Scripts\python.exe"
result = subprocess.run(
    [venv_python, "-m", "pip", "install", "passlib[bcrypt]", "--quiet"],
    capture_output=True, text=True, timeout=120
)
print("STDOUT:", result.stdout[-300:] if len(result.stdout) > 300 else result.stdout)
print("STDERR:", result.stderr[:300] if result.stderr else "none")
print("Return code:", result.returncode)