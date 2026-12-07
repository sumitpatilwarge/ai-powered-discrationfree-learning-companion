from backend.database import SessionLocal
from backend.ai.memory import save_extracted_memories, get_user_memories


db = SessionLocal()

USER_ID = "local_user"


test_memories = [
    {
        "category": "learning_preference",
        "content": "I prefer learning through hands-on coding exercises."
    },
    {
        "category": "learning_preference",
        "content": "I like practical coding exercises."
    }
]


try:

    saved_count = save_extracted_memories(
        db,
        USER_ID,
        test_memories
    )

    print("New memories saved:", saved_count)

    print("\nCurrent user memories:")

    memories = get_user_memories(db, USER_ID)

    for memory in memories:
        print(memory)

finally:
    db.close()