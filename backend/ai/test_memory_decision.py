from backend.database import SessionLocal
from backend.ai.memory import decide_memory_action


db = SessionLocal()

USER_ID = "local_user"


try:

    existing_memories = db.query(
        __import__("backend.models", fromlist=["UserMemory"]).UserMemory
    ).filter(
        __import__("backend.models", fromlist=["UserMemory"]).UserMemory.user_id == USER_ID
    ).all()

    new_memory = {
        "category": "career_goal",
        "content": "I am now preparing for Generative AI developer interviews."
    }

    decision = decide_memory_action(
        new_memory,
        existing_memories
    )

    print("\nLLM MEMORY DECISION")
    print("-------------------")
    print("Action:", decision.action)
    print("Memory ID:", decision.memory_id)
    print("Updated Content:", decision.updated_content)

finally:
    db.close()