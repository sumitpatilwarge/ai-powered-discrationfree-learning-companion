
import streamlit as st
import requests


# -----------------------------
# CUSTOM CSS
# -----------------------------

st.markdown("""
<style>

/* Chat input blue border and shadow */
.stChatInput > div {
    border: 1.5px solid #2684FF !important;
    border-radius: 12px !important;
    box-shadow: 0 0 8px rgba(38, 132, 255, 0.25) !important;
}

/* Chat input focus effect */
.stChatInput > div:focus-within {
    border: 1.5px solid #0066FF !important;
    box-shadow: 0 0 12px rgba(0, 102, 255, 0.4) !important;
}

/* Chat history sidebar border */
[data-testid="stSidebar"] {
    border-right: 1px solid rgba(38, 132, 255, 0.35);
}

/* Sidebar buttons */
[data-testid="stSidebar"] button {
    border: 1px solid #2684FF !important;
    border-radius: 8px !important;
    box-shadow: 0 0 6px rgba(38, 132, 255, 0.20) !important;
}

/* Sidebar button hover */
[data-testid="stSidebar"] button:hover {
    border-color: #0066FF !important;
    box-shadow: 0 0 10px rgba(0, 102, 255, 0.35) !important;
}

/* Blue text selection */
::selection {
    background: rgba(38, 132, 255, 0.25);
}

</style>
""", unsafe_allow_html=True)


API_URL = "http://127.0.0.1:8000"


# -----------------------------
# BACKEND FUNCTIONS
# -----------------------------

# Fetch conversation history
def get_conversations():

    try:
        response = requests.get(
            f"{API_URL}/conversations",
            timeout=10
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException:
        return []


# Fetch messages from a conversation
def get_messages(conversation_id):

    try:
        response = requests.get(
            f"{API_URL}/conversations/{conversation_id}/messages",
            timeout=10
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException:
        return []


# Fetch saved user memories
def get_memories():

    try:
        response = requests.get(
            f"{API_URL}/memories",
            timeout=10
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException:
        return []


# Delete a saved memory
def delete_memory(memory_id):

    try:
        response = requests.delete(
            f"{API_URL}/memories/{memory_id}",
            timeout=10
        )

        response.raise_for_status()

        return True

    except requests.exceptions.RequestException as e:
        st.sidebar.error(f"Memory deletion failed: {e}")
        return False


# Upload PDF to FastAPI

# Upload PDF to FastAPI
def upload_pdf(uploaded_file):

    try:
        response = requests.post(
            f"{API_URL}/upload-pdf",
            files={
                "file": (
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                    "application/pdf"
                )
            },
            data={
                "conversation_id": st.session_state.conversation_id
            },
            timeout=120
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.RequestException as e:
        st.error(f"PDF upload failed: {e}")
        return None

# -----------------------------
# SESSION STATE
# -----------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None


# -----------------------------
# MAIN PAGE
# -----------------------------

st.title("AI Learning Companion")
st.caption("Your personal AI-powered study assistant")


# -----------------------------
# SIDEBAR
# -----------------------------

st.sidebar.title("Chat History")


# New Chat button
if st.sidebar.button("➕ New Chat", use_container_width=True):

    st.session_state.conversation_id = None
    st.session_state.messages = []

    st.rerun()


# -----------------------------
# SAVED MEMORIES SECTION
# -----------------------------

with st.sidebar.expander("🧠 Saved Memories", expanded=False):

    memories = get_memories()

    if memories:

        st.caption(f"{len(memories)} memories saved")

        for memory in memories:

            st.markdown(
                f"**{memory['category'].replace('_', ' ').title()}**"
            )

            st.write(memory["content"])

            if st.button(
                "🗑️ Delete",
                key=f"delete_memory_{memory['id']}",
                use_container_width=True
            ):

                if delete_memory(memory["id"]):
                    st.success("Memory deleted!")
                    st.rerun()

            st.divider()

    else:

        st.info("No saved memories yet.")


# -----------------------------
# CHAT HISTORY
# -----------------------------

conversations = get_conversations()

for conversation in conversations:

    title = conversation["title"]
    conversation_id = conversation["conversation_id"]

    col1, col2 = st.sidebar.columns([5, 1])

    with col1:

        if st.button(
            title,
            key=conversation_id,
            use_container_width=True
        ):

            st.session_state.conversation_id = conversation_id
            st.session_state.messages = get_messages(conversation_id)

            st.rerun()

    with col2:

        if st.button(
            "🗑️",
            key=f"delete_{conversation_id}"
        ):

            st.session_state.pending_delete_id = conversation_id
            st.rerun()


# -----------------------------
# CONFIRM CONVERSATION DELETION
# -----------------------------

if "pending_delete_id" in st.session_state:

    st.sidebar.warning(
        "Are you sure you want to delete this conversation?"
    )

    col1, col2 = st.sidebar.columns(2)

    with col1:

        if st.button("Yes, Delete", key="confirm_delete"):

            conversation_id = st.session_state.pending_delete_id

            try:

                response = requests.delete(
                    f"{API_URL}/conversations/{conversation_id}",
                    timeout=10
                )

                response.raise_for_status()

                if st.session_state.conversation_id == conversation_id:

                    st.session_state.conversation_id = None
                    st.session_state.messages = []

                del st.session_state.pending_delete_id

                st.rerun()

            except requests.exceptions.RequestException as e:

                st.sidebar.error(f"Deletion failed: {e}")

    with col2:

        if st.button("Cancel", key="cancel_delete"):

            del st.session_state.pending_delete_id
            st.rerun()


# -----------------------------
# DISPLAY PREVIOUS MESSAGES
# -----------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.write(message["content"])


# -----------------------------
# CHAT INPUT WITH PDF ATTACHMENT
# -----------------------------

chat_input = st.chat_input(
    "Ask me anything about your studies...",
    accept_file="multiple",
    file_type=["pdf"]
)


if chat_input:

    user_message = chat_input.text
    uploaded_files = chat_input.files

    # Upload attached PDFs first
    if uploaded_files:

        for uploaded_file in uploaded_files:

            with st.spinner(
                f"Processing {uploaded_file.name}..."
            ):

                result = upload_pdf(uploaded_file)

            if result:

                st.success(
                    f"{uploaded_file.name} uploaded successfully!"
                )

    # Process user's text message
    if user_message:

        # Display user message
        with st.chat_message("user"):
            st.write(user_message)

        st.session_state.messages.append({
            "role": "user",
            "content": user_message
        })

        try:

            # Connect to streaming endpoint
            response = requests.post(
                f"{API_URL}/chat/stream",
                json={
                    "message": user_message,
                    "conversation_id": st.session_state.conversation_id
                },
                stream=True,
                timeout=120
            )

            response.raise_for_status()

            # Get conversation ID
            st.session_state.conversation_id = response.headers.get(
                "X-Conversation-ID"
            )

            # Display streaming AI response
            with st.chat_message("assistant"):

                thinking_placeholder = st.empty()

                thinking_placeholder.markdown(
                    """
                    <span style="color:#2684FF; font-weight:600;">
                        ● Thinking...
                    </span>
                    """,
                    unsafe_allow_html=True
                )

                response_stream = response.iter_content(
                    chunk_size=None,
                    decode_unicode=True
                )

                def generate():

                    first_chunk = True

                    for chunk in response_stream:

                        if chunk:

                            if first_chunk:
                                thinking_placeholder.empty()
                                first_chunk = False

                            yield chunk

                # Stream response
                ai_reply = st.write_stream(generate())

                thinking_placeholder.empty()

            # Save completed assistant response
            st.session_state.messages.append({
                "role": "assistant",
                "content": ai_reply
            })

            response.close()

        except requests.exceptions.ConnectionError:

            st.error(
                "Cannot connect to the backend. Is FastAPI running?"
            )

        except requests.exceptions.Timeout:

            st.error(
                "The request timed out. Please try again."
            )

        except requests.exceptions.RequestException as e:

            st.error(f"Request failed: {e}")
