import ast, os, sys

venv_site = r"C:\Users\Sumit Patil\Projects\FastapiPractice\.venv\Lib\site-packages"
if os.path.exists(venv_site):
    sys.path.insert(0, venv_site)

base = r"C:\Users\Sumit Patil\Projects\FastapiPractice"
print("STRUCTURAL VERIFICATION")
print("=" * 70)

all_ok = True

# TEST 1: All files have valid syntax
print("\n1. Syntax validation:")
files = [
    "backend/auth.py",
    "backend/models.py", 
    "backend/database.py",
    "backend/main.py",
    "backend/vector_store.py",
    "backend/ai/memory.py",
    "backend/ai/graph.py",
]
for f in files:
    path = os.path.join(base, f)
    try:
        with open(path) as fh:
            ast.parse(fh.read())
        print("   OK: " + f)
    except SyntaxError as e:
        print("   FAIL: " + f + " - " + str(e))
        all_ok = False

# TEST 2: Auth module structure
print("\n2. Auth module:")
with open(os.path.join(base, "backend/auth.py")) as f:
    source = f.read()
checks = [
    ("uuid import", "import uuid" in source),
    ("datetime import", "from datetime import" in source),
    ("JWTError", "JWTError" in source),
    ("jwt.encode", "jwt.encode" in source),
    ("argon2 scheme", "argon2" in source),
    ("verify_password", "def verify_password" in source),
    ("get_password_hash", "def get_password_hash" in source),
    ("create_access_token", "def create_access_token" in source),
    ("decode_token", "def decode_token" in source),
    ("authenticate_user", "def authenticate_user" in source),
    ("SECRET_KEY", "SECRET_KEY" in source),
    ("ALGORITHM", "ALGORITHM" in source),
    ("ACCESS_TOKEN_EXPIRE_MINUTES", "ACCESS_TOKEN_EXPIRE_MINUTES" in source),
]
for name, passed in checks:
    status = "OK" if passed else "FAIL"
    print("   " + status + ": " + name)
    if not passed:
        all_ok = False

# TEST 3: Models structure
print("\n3. Models module:")
with open(os.path.join(base, "backend/models.py")) as f:
    source = f.read()
checks = [
    ("User class", "class User" in source),
    ("User __tablename__", '__tablename__ = "users"' in source),
    ("User id", "id = Column(Integer" in source),
    ("User username", "username = Column(String" in source),
    ("User hashed_password", "hashed_password = Column(String" in source),
    ("ChatMessage user_id", "user_id" in source and "ChatMessage" in source),
    ("UserMemory user_id", "UserMemory" in source and "user_id" in source),
]
for name, passed in checks:
    status = "OK" if passed else "FAIL"
    print("   " + status + ": " + name)
    if not passed:
        all_ok = False

# TEST 4: Vector store user isolation
print("\n4. Vector store:")
with open(os.path.join(base, "backend/vector_store.py")) as f:
    source = f.read()
checks = [
    ("os imported", "import os" in source),
    ("CHUNK_SIZE config", "CHUNK_SIZE" in source),
    ("CHUNK_OVERLAP config", "CHUNK_OVERLAP" in source),
    ("RAG_K config", "RAG_K" in source),
    ("DISTANCE_THRESHOLD config", "DISTANCE_THRESHOLD" in source),
    ("store_documents user_id", "user_id" in source and "store_documents" in source),
    ("metadata user_id", '"user_id"' in source or "'user_id'" in source),
]
for name, passed in checks:
    status = "OK" if passed else "FAIL"
    print("   " + status + ": " + name)
    if not passed:
        all_ok = False

# TEST 5: Graph conditional edges
print("\n5. Graph module:")
with open(os.path.join(base, "backend/ai/graph.py")) as f:
    source = f.read()
checks = [
    ("has_pdfs function", "def has_pdfs" in source),
    ("needs_memory_extraction", "def needs_memory_extraction" in source),
    ("add_conditional_edge", "add_conditional_edge" in source),
    ("START edge", "START" in source and "add_conditional_edge" in source),
    ("chatbot edge", "chatbot" in source and "memory_extraction" in source),
]
for name, passed in checks:
    status = "OK" if passed else "FAIL"
    print("   " + status + ": " + name)
    if not passed:
        all_ok = False

# TEST 6: Memory cross-category
print("\n6. Memory module:")
with open(os.path.join(base, "backend/ai/memory.py")) as f:
    source = f.read()
checks = [
    ("decide_memory_action", "def decide_memory_action" in source),
    ("cross-category logic", "Compare memories across categories" in source),
    ("old filter removed", "if memory.category != new_memory" not in source or "# OLD FILTER" in source),
    ("NOTE marker", "[NOTE: Different category from new memory]" in source),
]
for name, passed in checks:
    status = "OK" if passed else "FAIL"
    print("   " + status + ": " + name)
    if not passed:
        all_ok = False

# TEST 7: Main.py structure
print("\n7. Main module:")
with open(os.path.join(base, "backend/main.py")) as f:
    source = f.read()
checks = [
    ("FastAPI init", "app = FastAPI" in source),
    ("create_tables", "create_tables()" in source),
    ("register endpoint", "@app.post(\"/auth/register\")" in source),
    ("login endpoint", "@app.post(\"/auth/login\")" in source),
    ("logout endpoint", "@app.post(\"/auth/logout\")" in source),
    ("me endpoint", "@app.get(\"/auth/me\")" in source),
    ("current_user in chat", "current_user" in source),
    ("user_id filter conversations", "ChatMessage.user_id == current_user.id" in source),
    ("PDF sanitization", "safe_name" in source),
    ("no raw filename path", 'file_path = f"uploads/{file.filename}"' not in source),
    ("uuid4 prefix", "uuid4()" in source),
    ("os_path.basename", "os_path.basename" in source),
    ("store_documents user_id call", "current_user.id" in source and "store_documents" in source),
    ("memories user_id filter", "UserMemory.user_id == current_user.id" in source),
]
for name, passed in checks:
    status = "OK" if passed else "FAIL"
    print("   " + status + ": " + name)
    if not passed:
        all_ok = False

print("\n" + "=" * 70)
if all_ok:
    print("ALL STRUCTURAL CHECKS PASSED OK")
else:
    print("SOME CHECKS FAILED - review above")
sys.exit(0 if all_ok else 1)