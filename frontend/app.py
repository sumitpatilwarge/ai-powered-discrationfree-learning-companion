import streamlit as st
import requests
import uuid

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
# AUTH STATE MANAGEMENT
# -----------------------------

def init_auth_state():
    """Initialize authentication-related session state variables."""
    if "auth_token" not in st.session_state:
        st.session_state.auth_token = None
    if "user_id" not in st.session_state:
        st.session_state.user_id = None
    if "username" not in st.session_state:
        st.session_state.username = None
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False


init_auth_state()


# -----------------------------
# AUTH FUNCTIONS
# -----------------------------


def set_auth_token(token, user_id, username):
    """Store JWT token and user info in session state."""
    st.session_state.auth_token = token
    st.session_state.user_id = user_id
    st.session_state.username = username
    st.session_state.authenticated = True


def clear_auth_token():
    """Clear authentication session state."""
    st.session_state.auth_token = None
    st.session_state.user_id = None
    st.session_state.username = None
    st.session_state.authenticated = False


def is_authenticated():
    """Check if user is authenticated."""
    return st.session_state.authenticated and st.session_state.auth_token is not None


def get_auth_headers():
    """Get authorization headers for API requests."""
    if st.session_state.auth_token:
        return {"Authorization": f"Bearer {st.session_state.auth_token}"}
    return {}


# -----------------------------
# AUTH FORMS
# -----------------------------


def show_login_form():
    """Display login form in sidebar."""
    st.sidebar.title("🔑 Login")
    with st.sidebar.form(key="login_form", clear_on_submit=True):
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        login_button = st.form_submit_button("Login", use_container_width=True)

        if login_button and username and password:
            try:
                response = requests.post(
                    f"{API_URL}/auth/login",
                    data={"username": username, "password": password},
                    timeout=10
                )

                if response.status_code == 422:
                    st.sidebar.error("Invalid username or password")
                elif response.status_code == 200:
                    data = response.json()
                    set_auth_token(
                        data["access_token"],
                        data["user"]["id"],
                        data["user"]["username"]
                    )
                    st.sidebar.success(f"Welcome back, {username}!")
                    st.rerun()
                else:
                    st.sidebar.error(response.json().get("detail", "Login failed"))

            except requests.exceptions.ConnectionError:
                st.sidebar.error("Cannot connect to backend. Is FastAPI running?")
            except requests.exceptions.RequestException as e:
                st.sidebar.error(f"Login error: {e}")


def show_register_form():
    """Display register form in sidebar."""
    st.sidebar.title("📝 Register")
    with st.sidebar.form(key="register_form", clear_on_submit=True):
        new_username = st.text_input("Choose a username", key="reg_username")
        new_password = st.text_input("Choose a password", type="password", key="reg_password")
        register_button = st.form_submit_button("Register", use_container_width=True)

        if register_button and new_username and new_password:
            try:
                response = requests.post(
                    f"{API_URL}/auth/register",
                    data={"username": new_username, "password": new_password},
                    timeout=10
                )

                if response.status_code == 200:
                    data = response.json()
                    set_auth_token(
                        data["access_token"],
                        data["user"]["id"],
                        data["user"]["username"]
                    )
                    st.sidebar.success(f"Account created! Welcome, {new_username}!")
                    st.rerun()
                elif response.status_code == 400:
                    st.sidebar.error("Username already registered")
                else:
                    st.sidebar.error(response.json().get("detail", "Registration failed"))

            except requests.exceptions.ConnectionError:
                st.sidebar.error("Cannot connect to backend. Is FastAPI running?")
            except requests.exceptions.RequestException as e:
                st.sidebar.error(f"Registration error: {e}")


def show_logout_button():
    """Display logout button in sidebar when authenticated."""
    if st.sidebar.button("👋 Logout", use_container_width=True):
        clear_auth_token()
        st.rerun()


# -----------------------------
# API FUNCTIONS (with auth)
# -----------------------------


def safe_api_call(method, endpoint, **kwargs):
    """Make API request with auth headers, handling 401 errors."""
    headers = get_auth_headers()
    headers.update(kwargs.pop("headers", {}))

    try:
        response = requests.request(
            method,
            f"{API_URL}{endpoint}",
            timeout=kwargs.pop("timeout", 30),
            headers=headers,
            **{k: v for k, v in kwargs.items() if k not in ["headers"]}
        )

        # Handle token expiration (401)
        if response.status_code == 401:
            clear_auth_token()
            st.error("Your session has expired. Please log in again.")
            st.rerun()
            return None

        response.raise_for_status()
        return response

    except requests.exceptions.HTTPError as e:
        if response.status_code == 401:
            clear_auth_token()
            st.error("Your session has expired. Please log in again.")
            st.rerun()
        else:
            # Show actual validation error body for 422
            try:
                error_detail = response.json()
                st.error(f"API error ({response.status_code}): {error_detail}")
            except:
                st.error(f"API error: {e}")
        return None

    except requests.exceptions.ConnectionError:
        st.error("Cannot connect to the backend. Is FastAPI running?")
        return None

    except requests.exceptions.Timeout:
        st.error("The request timed out. Please try again.")
        return None

    except requests.exceptions.RequestException as e:
        st.error(f"Request failed: {e}")
        return None


def get_conversations():
    """Fetch conversation history with auth."""
    return safe_api_call("GET", "/conversations").json() if safe_api_call("GET", "/conversations") else []


def get_messages(conversation_id):
    """Fetch messages from a conversation with auth."""
    return safe_api_call("GET", f"/conversations/{conversation_id}/messages").json() if safe_api_call("GET", f"/conversations/{conversation_id}/messages") else []


def get_memories():
    """Fetch saved user memories with auth."""
    return safe_api_call("GET", "/memories").json() if safe_api_call("GET", "/memories") else []


def delete_memory(memory_id):
    """Delete a saved memory with auth."""
    return safe_api_call("DELETE", f"/memories/{memory_id}").ok if safe_api_call("DELETE", f"/memories/{memory_id}") else False


def upload_pdf(uploaded_file, conversation_id):
    """Upload PDF to FastAPI with auth."""
    files = {
        "file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")
    }
    data = {"conversation_id": conversation_id}
    return safe_api_call("POST", "/upload-pdf", files=files, data=data)


def delete_conversation(conversation_id):
    """Delete a conversation with auth."""
    return safe_api_call("DELETE", f"/conversations/{conversation_id}").ok if safe_api_call("DELETE", f"/conversations/{conversation_id}") else False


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


# Show auth or user UI based on state
if is_authenticated():
    # Authenticated user UI
    st.sidebar.success(f"Logged in as: {st.session_state.username}")
    show_logout_button()

    # New Chat button - generate a fresh conversation_id
    # so a new conversation starts without PDF context from previous chat
    if st.sidebar.button("➕ New Chat", use_container_width=True):
        st.session_state.conversation_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()

else:
    # Unauthenticated user UI - show auth forms
    st.sidebar.title("AI Learning Companion")
    st.sidebar.caption("Distraction-free study assistant")

    auth_mode = st.sidebar.radio(
        "Authentication",
        ["Login", "Register"],
        index=0,
        label_visibility="collapsed"
    )

    if auth_mode == "Login":
        show_login_form()
    else:
        show_register_form()

    # Disabled features note
    st.sidebar.info(
        "Login or register to access your conversations, "
        "memories, and PDFs."
    )


# -----------------------------
# SAVED MEMORIES SECTION
# -----------------------------

with st.sidebar.expander("🧠 Saved Memories", expanded=False):

    if is_authenticated():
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
    else:
        st.info("Log in to view your memories.")


# -----------------------------
# CHAT HISTORY
# -----------------------------

if is_authenticated():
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

    # Confirm conversation deletion
    if "pending_delete_id" in st.session_state:
        st.sidebar.warning("Are you sure you want to delete this conversation?")

        col1, col2 = st.sidebar.columns(2)

        with col1:
            if st.button("Yes, Delete", key="confirm_delete"):
                conversation_id = st.session_state.pending_delete_id

                if delete_conversation(conversation_id):
                    if st.session_state.conversation_id == conversation_id:
                        st.session_state.conversation_id = None
                        st.session_state.messages = []
                    del st.session_state.pending_delete_id
                    st.rerun()

        with col2:
            if st.button("Cancel", key="cancel_delete"):
                del st.session_state.pending_delete_id
                st.rerun()

else:
    # Show placeholder when not authenticated
    st.sidebar.info(
        "Log in to access your conversation history."
    )


# -----------------------------
# DISPLAY PREVIOUS MESSAGES
# -----------------------------

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])


# -----------------------------
# CHAT INPUT (text + PDF upload)
# -----------------------------

chat_input = st.chat_input(
    "Ask me anything about your studies...",
    accept_file="multiple",
    file_type=["pdf"]
)


if chat_input:

    # Extract text message and uploaded files from chat_input
    # In Streamlit 1.68+, chat_input is an object with .text and .files attributes
    user_message = chat_input.text if hasattr(chat_input, 'text') else chat_input
    uploaded_files = chat_input.files if hasattr(chat_input, 'files') else []

    # Process uploaded PDF files first
    if uploaded_files:
        for uploaded_file in uploaded_files:
            if uploaded_file.type == "application/pdf" or uploaded_file.name.lower().endswith('.pdf'):
                with st.spinner(f"Processing {uploaded_file.name}..."):
                    result = upload_pdf(uploaded_file, st.session_state.conversation_id)

                if result:
                    st.success(f"{uploaded_file.name} uploaded successfully!")
                    # Update conversation_id from upload response JSON so subsequent chats use the same conversation
                    try:
                        upload_data = result.json()
                        new_conv_id = upload_data.get("conversation_id")
                        if new_conv_id:
                            st.session_state.conversation_id = new_conv_id
                    except Exception:
                        pass
                else:
                    st.error(f"Failed to upload {uploaded_file.name}")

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

            # Connect to streaming endpoint with auth headers
            response = safe_api_call("POST", "/chat/stream", json={
                "message": user_message,
                "conversation_id": st.session_state.conversation_id
            }, stream=True, timeout=120)

            if response is None:
                # 401 was already handled - user was logged out
                st.stop()

            # Get conversation ID from response header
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

        except Exception as e:
            # If we get here without the 401 handler redirecting us,
            # show the error
            st.error(f"Request failed: {e}")

else:
    # When not authenticated, show welcome message if no conversation
    if not is_authenticated() and not st.session_state.messages:
        st.markdown(
            "<div style='text-align: center; margin: 100px 0; color: #666;'>"
            "Login to start chatting with your AI learning companion!</div>"
            "</div>",
            unsafe_allow_html=True
        )