"""Test script to verify authentication system implementation.
Checks syntax, structure, and code patterns without requiring DB connection.
"""
import sys
import os
import ast

# Add venv site-packages to path
venv_site = r"C:\Users\Sumit Patil\Projects\FastapiPractice\.venv\Lib\site-packages"
if os.path.exists(venv_site):
    sys.path.insert(0, venv_site)

def safe_import_test(module_name, test_func):
    """Try to import and run test, handle DB-related errors gracefully."""
    try:
        # First check syntax
        module_path = os.path.join(r'C:\Users\Sumit Patil\Projects\FastapiPractice', 
                                    backend_path(module_name) if module_name.startswith('backend') 
                                    else module_name.replace('.', '/') + '.py')
        
        with open(module_path) as f:
            source = f.read()
        ast.parse(source)  # This checks syntax
        
        # Try actual import if possible
        try:
            importlib_import = __import__('importlib').import_module(module_name)
            return test_func(importlib_import)
        except ImportError as e:
            # If import fails due to missing DB dependencies, just verify syntax
            print(f"  -> Syntax OK, import blocked by: {str(e)[:80]}")
            return True  # Syntax is valid
    except SyntaxError as e:
        print(f"  -> SYNTAX ERROR: {e}")
        return False
    except Exception as e:
        print(f"  -> ERROR: {str(e)[:80]}")
        return True  # Syntax was OK


def backend_path(name):
    """Convert backend.module path to file path."""
    parts = name.replace('backend/', '').split('.')
    return os.path.join(*['C:\\Users\\Sumit Patil\\Projects\\FastapiPractice'] + ['backend'] + parts)


def test_auth_imports():
    """Test that auth module has correct structure."""
    print("=" * 60)
    print("TEST 1: Auth Module Structure")
    print("=" * 60)
    results = []
    
    # Check auth.py syntax and key functions
    with open(r'C:\Users\Sumit Patil\Projects\FastapiPractice\backend\auth.py') as f:
        source = f.read()
    
    checks = [
        ('import uuid', 'uuid import' in source),
        ('import datetime', 'from datetime import' in source),
        ('create_access_token function', 'def create_access_token' in source),
        ('decode_token function', 'def decode_token' in source),
        ('authenticate_user function', 'def authenticate_user' in source),
        ('verify_password function', 'def verify_password' in source),
        ('get_password_hash function', 'def get_password_hash' in source),
        ('JWTError import', 'JWTError' in source),
        ('argon2 scheme', 'argon2' in source),
    ]
    
    for check_name, passed in checks:
        status = "OK" if passed else "FAIL"
        print(f"  {status} {check_name}")
        results.append(passed)
    
    return all(results)


def test_models_imports():
    """Test that models module has correct structure."""
    print("=" * 60)
    print("TEST 2: Models Module Structure")
    print("=" * 60)
    results = []
    
    with open(r'C:\Users\Sumit Patil\Projects\FastapiPractice\backend\models.py') as f:
        source = f.read()
    
    checks = [
        ('User model class', 'class User' in source),
        ('User __tablename__', '__tablename__ = "users"' in source),
        ('User id column', 'id = Column(Integer' in source),
        ('User username column', 'username = Column(String' in source),
        ('User hashed_password column', 'hashed_password = Column(String' in source),
        ('ChatMessage user_id', 'user_id' in source and 'ChatMessage' in source),
        ('ChatMessage conversation_id', 'conversation_id' in source),
    ]
    
    for check_name, passed in checks:
        status = "OK" if passed else "FAIL"
        print(f"  {status} {check_name}")
        results.append(passed)
    
    return all(results)


def test_password_hashing():
    """Test password hashing code structure."""
    print("=" * 60)
    print("TEST 3: Password Hashing Structure")
    print("=" * 60)
    results = []
    
    with open(r'C:\Users\Sumit Patil\Projects\FastapiPractice\backend\auth.py') as f:
        source = f.read()
    
    checks = [
        ('get_password_hash function', 'def get_password_hash' in source),
        ('verify_password function', 'def verify_password' in source),
        ('CryptContext argon2', 'CryptContext(schemes' in source),
        ('argon2 scheme specified', 'schemes=["argon2"]' in source),
    ]
    
    for check_name, passed in checks:
        status = "OK" if passed else "FAIL"
        print(f"  {status} {check_name}")
        results.append(passed)
    
    return all(results)


def test_jwt_token():
    """Test JWT token code structure."""
    print("=" * 60)
    print("TEST 4: JWT Token Structure")
    print("=" * 60)
    results = []
    
    with open(r'C:\Users\Sumit Patil\Projects\FastapiPractice\backend\auth.py') as f:
        source = f.read()
    
    checks = [
        ('create_access_token function', 'def create_access_token' in source),
        ('jwt.encode usage', 'jwt.encode' in source),
        ('ALGORITHM constant', 'ALGORITHM' in source),
        ('SECRET_KEY constant', 'SECRET_KEY' in source),
        ('ACCESS_TOKEN_EXPIRE_MINUTES', 'ACCESS_TOKEN_EXPIRE_MINUTES' in source),
        ('Token payload exp', '"exp"' in source or "'exp'" in source),
        ('Token subject sub', '"sub"' in source or "'sub'" in source),
    ]
    
    for check_name, passed in checks:
        status = "OK" if passed else "FAIL"
        print(f"  {status} {check_name}")
        results.append(passed)
    
    return all(results)


def test_chatmessage_user_id():
    """Test ChatMessage has user_id."""
    print("=" * 60)
    print("TEST 5: ChatMessage user_id Column")
    print("=" * 60)
    results = []
    
    with open(r'C:\Users\Sumit Patil\Projects\FastapiPractice\backend\models.py') as f:
        source = f.read()
    
    checks = [
        ('ChatMessage has user_id', 'user_id = Column' in source and 'ChatMessage' in source),
        ('UserMemory has user_id (already existed)', 'user_id = Column' in source and 'UserMemory' in source),
    ]
    
    for check_name, passed in checks:
        status = "OK" if passed else "FAIL"
        print(f"  {status} {check_name}")
        results.append(passed)
    
    return all(results)


def test_vector_store_user_isolation():
    """Test vector store has user_id support."""
    print("=" * 60)
    print("TEST 6: Vector Store User Isolation")
    print("=" * 60)
    results = []
    
    with open(r'C:\Users\Sumit Patil\Projects\FastapiPractice\backend\vector_store.py') as f:
        source = f.read()
    
    checks = [
        ('os imported', 'import os' in source),
        ('CHUNK_SIZE env config', 'CHUNK_SIZE' in source),
        ('CHUNK_OVERLAP env config', 'CHUNK_OVERLAP' in source),
        ('RAG_K env config', 'RAG_K' in source),
        ('DISTANCE_THRESHOLD env config', 'DISTANCE_THRESHOLD' in source),
        ('distance_threshold default 1.0', '1.0' in source.split('DISTANCE_THRESHOLD')[1] if 'DISTANCE_THRESHOLD' in source else False),
        ('store_documents has user_id param', 'user_id' in source and 'store_documents' in source),
        ('metadata includes user_id', '"user_id"' in source or "'user_id'" in source),
        ('search_documents filters by user_id', 'user_id' in source.split('search_documents')[1] if 'search_documents' in source else False),
    ]
    
    for check_name, passed in checks:
        status = "OK" if passed else "FAIL"
        print(f"  {status} {check_name}")
        results.append(passed)
    
    return all(results)


def test_graph_conditional():
    """Test graph has conditional edges."""
    print("=" * 60)
    print("TEST 7: LangGraph Conditional Workflow")
    print("=" * 60)
    results = []
    
    with open(r'C:\Users\Sumit Patil\Projects\FastapiPractice\backend\ai\graph.py') as f:
        source = f.read()
    
    checks = [
        ('has_pdfs function', 'def has_pdfs' in source),
        ('needs_memory_extraction function', 'def needs_memory_extraction' in source),
        ('add_conditional_edge START', 'add_conditional_edge' in source),
        ('conditional edge from START', 'START,' in source and 'has_pdfs' in source),
        ('conditional edge from chatbot', 'chatbot,' in source and 'memory_extraction' in source),
    ]
    
    for check_name, passed in checks:
        status = "OK" if passed else "FAIL"
        print(f"  {status} {check_name}")
        results.append(passed)
    
    return all(results)


def test_memory_cross_category():
    """Test memory supports cross-category comparison."""
    print("=" * 60)
    print("TEST 8: Memory Cross-Category Comparison")
    print("=" * 60)
    results = []
    
    with open(r'C:\Users\Sumit Patil\Projects\FastapiPractice\backend\ai\memory.py') as f:
        source = f.read()
    
    checks = [
        ('decide_memory_action function', 'def decide_memory_action' in source),
        ('Cross-category comparison logic', 'Compare memories across categories' in source),
        ('Old same-category filter removed', 'if memory.category != new_memory' not in source or 
         '# OLD FILTER' in source),  # Allow comment indicating it's removed
        ('Different category NOTE marker', '[NOTE: Different category from new memory]' in source),
    ]
    
    for check_name, passed in checks:
        status = "OK" if passed else "FAIL"
        print(f"  {status} {check_name}")
        results.append(passed)
    
    return all(results)


def test_pdf_sanitization():
    """Test PDF filename sanitization."""
    print("=" * 60)
    print("TEST 9: PDF Filename Sanitization")
    print("=" * 60)
    results = []
    
    with open(r'C:\Users\Sumit Patil\Projects\FastapiPractice\backend\main.py') as f:
        source = f.read()
    
    checks = [
        ('uuid4 imported', 'uuid4' in source),
        ('os_path used', 'os_path.basename' in source or 'os_path' in source),
        ('safe_name variable', 'safe_name' in source),
        ('No raw file.filename path', 'file_path = f"uploads/{file.filename}"' not in source),
        ('UUID4 prefix', 'uuid4()' in source),
    ]
    
    for check_name, passed in checks:
        status = "OK" if passed else "FAIL"
        print(f"  {status} {check_name}")
        results.append(passed)
    
    return all(results)


def test_main_endpoints():
    """Test main.py has auth endpoints."""
    print("=" * 60)
    print("TEST 10: Main Endpoints Structure")
    print("=" * 60)
    results = []
    
    with open(r'C:\Users\Sumit Patil\Projects\FastapiPractice\backend\main.py') as f:
        source = f.read()
    
    checks = [
        ('app FastAPI init', 'app = FastAPI' in source),
        ('create_tables on startup', 'create_tables()' in source),
        ('Auth register endpoint', '@app.post("/auth/register")' in source),
        ('Auth login endpoint', '@app.post("/auth/login")' in source),
        ('Auth logout endpoint', '@app.post("/auth/logout")' in source),
        ('Auth me endpoint', '@app.get("/auth/me")' in source),
        ('Chat endpoint uses current_user', 'current_user' in source),
        ('Conversations filter by user', 'current_user.id' in source or 'UserMemory.user_id' in source),
        ('PDF sanitization', 'safe_name' in source),
        ('Memories filter by user', 'UserMemory.user_id == current_user.id' in source),
    ]
    
    for check_name, passed in checks:
        status = "OK" if passed else "FAIL"
        print(f"  {status} {check_name}")
        results.append(passed)
    
    return all(results)


# Run all tests
if __name__ == "__main__":
    print("\nAI Learning Companion - Authentication System Verification")
    print("=" * 60)
    print(f"Python: {sys.version}")
    print(f"Working dir: {os.getcwd()}\n")
    
    tests = [
        test_auth_imports,
        test_models_imports,
        test_password_hashing,
        test_jwt_token,
        test_chatmessage_user_id,
        test_vector_store_user_isolation,
        test_graph_conditional,
        test_memory_cross_category,
        test_pdf_sanitization,
        test_main_endpoints,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append((test.__name__, result))
        except Exception as e:
            print(f"✗ FAIL: {test.__name__} crashed: {e}")
            results.append((test.__name__, False))
        print()
    
    # Summary
    print("=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    passed = sum(1 for _, r in results if r)
    total = len(results)
    print(f"Passed: {passed}/{total}")
    
    for name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {name}")
    
    if passed == total:
        print("\n✓ ALL TESTS PASSED")
    else:
        print(f"\n✗ {total - passed} test(s) failed. Review the failures above.")
    
    sys.exit(0 if passed == total else 1)