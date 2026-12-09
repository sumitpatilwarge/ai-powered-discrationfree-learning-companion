import subprocess
venv_python = r"C:\Users\Sumit Patil\Projects\FastapiPractice\.venv\Scripts\python.exe"
result = subprocess.run([
    venv_python, '-m', 'pip', 'install', 'passlib[bcrypt]', '--quiet'
], capture_output=True, text=True, timeout=120)
print('STDOUT:', result.stdout)
print('STDERR:', result.stderr[:500] if result.stderr else 'none')
print('Return code:', result.returncode)