import ast
import os

path = r"C:\Users\Sumit Patil\Projects\FastapiPractice\frontend\app.py"

try:
    with open(path) as f:
        ast.parse(f.read())
    print("SUCCESS: frontend/app.py has valid Python syntax")
except SyntaxError as e:
    print(f"ERROR: Syntax error in frontend/app.py: {e}")