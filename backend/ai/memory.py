
from typing import Literal

from sqlalchemy.orm import Session
from pydantic import BaseModel
from langchain_groq import ChatGroq
from dotenv import load_dotenv

from backend.models import UserMemory


# -----------------------------
# LLM CONFIGURATION
# -----------------------------

load_dotenv()


class MemoryDecision(BaseModel):
    action: Literal["ADD", "UPDATE", "IGNORE"]
    memory_id: int | None = None
    updated_content: str | None = None


memory_llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0
)

memory_decision_llm = memory_llm.with_structured_output(
    MemoryDecision,
    method="function_calling"
)


# -----------------------------
# MEMORY DECISION FUNCTION
# -----------------------------

def decide_memory_action(
    new_memory: dict,
    existing_memories: list
):

    existing_context = ""

    for memory in existing_memories:

        # Compare memories across categories (not just same category)
        # This allows related facts like "skill" and "interest" to influence each other
        category_match = memory.category == new_memory["category"]

        if not category_match:
            # Still include in context but note different category
            existing_context += (
                f"ID: {memory.id} (category: {memory.category})\n"
                f"Category: {memory.category}\n"
                f"Content: {memory.content}\n\n"
            )
            existing_context += "[NOTE: Different category from new memory]\n\n"
            continue

        existing_context += (
            f"ID: {memory.id}\n"
            f"Category: {memory.category}\n"
            f"Content: {memory.content}\n\n"
        )

    response = memory_decision_llm.invoke([
        (
            "system",
            """
You are an intelligent long-term memory management system.

Choose exactly one action: ADD, UPDATE, or IGNORE.

ADD:
The information is genuinely new and does not replace an existing fact.

UPDATE:
The new information changes, corrects, or replaces an existing fact.

IGNORE:
The new information has already been stored with the same meaning.

IMPORTANT RULES:

1. Compare only memories belonging to the same category.

2. Understand the meaning and context, not just matching words.

3. A correction or replacement should UPDATE the existing memory.

4. If someone says they stopped learning one technology
   and started learning another, UPDATE the existing learning
   memory if it represents the same learning goal.

5. If someone adds a genuinely different skill, goal, or interest,
   ADD it instead of replacing unrelated information.

6. Different wording alone does not mean UPDATE.

7. A paraphrase of an existing memory should be IGNORE.

8. Never update a memory from another category.

9. For UPDATE:
   - Return the exact ID of the existing memory.
   - Return the complete updated memory content.
   - Preserve relevant information from the old memory.
   - Apply the new correction.
   - Do not invent information.

10. For ADD:
    - Do not return a memory ID.

11. For IGNORE:
    - Do not return a memory ID.

Choose the most appropriate action based on the available context.
"""
        ),
        (
            "human",
            f"""
NEW MEMORY:

Category: {new_memory['category']}
Content: {new_memory['content']}

EXISTING MEMORIES:

{existing_context}

Choose ADD, UPDATE, or IGNORE.
"""
        )
    ])

    return response


# -----------------------------
# RETRIEVE USER MEMORIES
# -----------------------------

def get_user_memories(
    db: Session,
    user_id: str,
    category: str | None = None
):

    query = db.query(UserMemory).filter(
        UserMemory.user_id == user_id
    )

    if category is not None:
        query = query.filter(
            UserMemory.category == category
        )

    memories = query.order_by(
        UserMemory.created_at.desc()
    ).all()

    return [
        {
            "id": memory.id,
            "category": memory.category,
            "content": memory.content
        }
        for memory in memories
    ]


# -----------------------------
# FORMAT MEMORIES FOR CHATBOT
# -----------------------------

def format_user_memories(memories: list[dict]):

    if not memories:
        return "No saved memories available."

    return "\n".join(
        f"- [{memory['category']}] {memory['content']}"
        for memory in memories
    )


# -----------------------------
# SAVE A NEW MEMORY
# -----------------------------

def save_user_memory(
    db: Session,
    user_id: str,
    category: str,
    content: str
):

    memory = UserMemory(
        user_id=user_id,
        category=category,
        content=content
    )

    db.add(memory)
    db.commit()
    db.refresh(memory)

    return memory


# -----------------------------
# UPDATE AN EXISTING MEMORY
# -----------------------------

def update_user_memory(
    db: Session,
    user_id: str,
    memory_id: int,
    new_content: str
):

    memory = db.query(UserMemory).filter(
        UserMemory.id == memory_id,
        UserMemory.user_id == user_id
    ).first()

    if memory is None:
        return None

    memory.content = new_content

    db.commit()
    db.refresh(memory)

    return memory


# -----------------------------
# INTELLIGENT MEMORY SAVING
# -----------------------------

def save_extracted_memories(
    db: Session,
    user_id: str,
    memories: list[dict]
):

    saved_count = 0
    updated_count = 0
    ignored_count = 0

    # Retrieve existing memories for this user
    existing_memories = db.query(UserMemory).filter(
        UserMemory.user_id == user_id
    ).all()

    for memory in memories:

        new_content = memory.get("content", "").strip()
        new_category = memory.get("category", "").strip()

        # Ignore incomplete extracted memories
        if not new_content or not new_category:
            print("Invalid memory ignored:", memory)
            ignored_count += 1
            continue

        # Ask LLM to decide what to do
        decision = decide_memory_action(
            {
                "category": new_category,
                "content": new_content
            },
            existing_memories
        )

        print("\nMEMORY DECISION DEBUG")
        print("New Memory:", new_content)
        print("Category:", new_category)
        print("Action:", decision.action)
        print("Memory ID:", decision.memory_id)
        print("Updated Content:", decision.updated_content)

        # -----------------------------
        # ADD NEW MEMORY
        # -----------------------------

        if decision.action == "ADD":

            new_memory = UserMemory(
                user_id=user_id,
                category=new_category,
                content=new_content
            )

            db.add(new_memory)
            db.flush()

            # Make it available for subsequent decisions
            existing_memories.append(new_memory)

            saved_count += 1

        # -----------------------------
        # UPDATE EXISTING MEMORY
        # -----------------------------

        elif decision.action == "UPDATE":

            target_memory = next(
                (
                    item for item in existing_memories
                    if item.id == decision.memory_id
                    and item.user_id == user_id
                    and item.category == new_category
                ),
                None
            )

            if target_memory and decision.updated_content:

                target_memory.content = (
                    decision.updated_content.strip()
                )

                db.flush()

                updated_count += 1

                print(
                    f"Memory {target_memory.id} updated successfully."
                )

            else:

                print(
                    "WARNING: Invalid UPDATE decision. "
                    "Memory was not modified."
                )

                # Do not silently create a duplicate when
                # the LLM returns an invalid update decision.
                ignored_count += 1

        # -----------------------------
        # IGNORE EXISTING MEMORY
        # -----------------------------

        elif decision.action == "IGNORE":

            print("Memory ignored by LLM.")
            ignored_count += 1

    # Save all changes
    db.commit()

    # -----------------------------
    # SUMMARY
    # -----------------------------

    print("\nMEMORY SAVING SUMMARY")
    print("New memories saved:", saved_count)
    print("Existing memories updated:", updated_count)
    print("Memories ignored:", ignored_count)

    return saved_count
