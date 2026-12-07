
from backend.database import SessionLocal
from backend.models import UserMemory
from backend.ai.memory import save_extracted_memories

db = SessionLocal()

TEST_USER_ID = "memory_update_test_user"

try:
    # Clean previous test data
    db.query(UserMemory).filter(
        UserMemory.user_id == TEST_USER_ID
    ).delete()
    db.commit()

    # ---------------------------------
    # INITIAL MEMORY
    # ---------------------------------

    old_memory = UserMemory(
        user_id=TEST_USER_ID,
        category="career_goal",
        content="Preparing for Python developer interviews."
    )

    db.add(old_memory)
    db.commit()

    print("\nINITIAL MEMORY CREATED:")
    print(old_memory.content)

    # ---------------------------------
    # TEST 1: UPDATE
    # ---------------------------------

    print("\n========== TEST 1: UPDATE ==========")

    update_memory = [{
        "category": "career_goal",
        "content": "I am now preparing for Generative AI developer interviews."
    }]

    save_extracted_memories(
        db, TEST_USER_ID, update_memory
    )

    # ---------------------------------
    # TEST 2: ADD
    # ---------------------------------

    print("\n========== TEST 2: ADD ==========")

    add_memory = [{
        "category": "learning_preference",
        "content": "I learn best through hands-on coding practice."
    }]

    save_extracted_memories(
        db, TEST_USER_ID, add_memory
    )

    # ---------------------------------
    # TEST 3: IGNORE
    # ---------------------------------

    print("\n========== TEST 3: IGNORE ==========")

    duplicate_memory = [{
        "category": "learning_preference",
        "content": "I learn best through hands-on coding practice."
    }]

    save_extracted_memories(
        db, TEST_USER_ID, duplicate_memory
    )

    # ---------------------------------
    # TEST 4: MULTIPLE MEMORIES
    # SAME CATEGORY
    # ---------------------------------

    print("\n========== TEST 4: MULTIPLE MEMORIES ==========")

    multiple_memories = [
        {
            "category": "learning_goal",
            "content": "I am learning Python."
        },
        {
            "category": "learning_goal",
            "content": "I am learning SQL."
        }
    ]

    save_extracted_memories(
        db, TEST_USER_ID, multiple_memories
    )

    # ---------------------------------
    # TEST 5: MEMORY CORRECTION
    # ---------------------------------

    print("\n========== TEST 5: MEMORY CORRECTION ==========")

    correction_memory = [{
        "category": "learning_goal",
        "content": "I have stopped learning Python and started learning Java."
    }]

    save_extracted_memories(
        db, TEST_USER_ID, correction_memory
    )

    # ---------------------------------
    # FINAL MEMORY RESULTS
    # ---------------------------------

    db.expire_all()

    final_memories = db.query(UserMemory).filter(
        UserMemory.user_id == TEST_USER_ID
    ).order_by(UserMemory.id).all()

    print("\n========== FINAL MEMORIES ==========")

    for memory in final_memories:
        print("\nID:", memory.id)
        print("Category:", memory.category)
        print("Content:", memory.content)

    print("\nTotal memories:", len(final_memories))

finally:
    # Remove temporary test records
    db.query(UserMemory).filter(
        UserMemory.user_id == TEST_USER_ID
    ).delete()

    db.commit()
    db.close()

    print("\nTemporary test records cleaned up.")
