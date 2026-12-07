
from backend.database import SessionLocal
from backend.models import UserMemory
from backend.ai.memory import (
    get_user_memories,
    format_user_memories
)

db = SessionLocal()

TEST_USER_ID = "memory_retrieval_test_user"

try:

    # Clean previous test records
    db.query(UserMemory).filter(
        UserMemory.user_id == TEST_USER_ID
    ).delete()

    db.commit()

    # Create sample memories
    test_memories = [
        UserMemory(
            user_id=TEST_USER_ID,
            category="career_goal",
            content="Preparing for Generative AI developer interviews."
        ),
        UserMemory(
            user_id=TEST_USER_ID,
            category="learning_goal",
            content="I am learning Python."
        ),
        UserMemory(
            user_id=TEST_USER_ID,
            category="learning_goal",
            content="I am learning SQL."
        ),
        UserMemory(
            user_id=TEST_USER_ID,
            category="learning_preference",
            content="I prefer hands-on coding practice."
        )
    ]

    db.add_all(test_memories)
    db.commit()

    # ---------------------------------
    # TEST 1: RETRIEVE ALL MEMORIES
    # ---------------------------------

    print("\n========== TEST 1: ALL MEMORIES ==========")

    memories = get_user_memories(
        db,
        TEST_USER_ID
    )

    for memory in memories:
        print(memory)

    print("\nTotal memories:", len(memories))

    # ---------------------------------
    # TEST 2: CATEGORY FILTER
    # ---------------------------------

    print("\n========== TEST 2: CATEGORY FILTER ==========")

    learning_memories = get_user_memories(
        db,
        TEST_USER_ID,
        category="learning_goal"
    )

    for memory in learning_memories:
        print(memory)

    print("\nLearning goals:", len(learning_memories))

    # ---------------------------------
    # TEST 3: CHATBOT CONTEXT
    # ---------------------------------

    print("\n========== TEST 3: FORMATTED CHATBOT CONTEXT ==========")

    chatbot_context = format_user_memories(memories)

    print(chatbot_context)

finally:

    # Remove temporary records
    db.query(UserMemory).filter(
        UserMemory.user_id == TEST_USER_ID
    ).delete()

    db.commit()
    db.close()

    print("\nTemporary test records cleaned up.")
