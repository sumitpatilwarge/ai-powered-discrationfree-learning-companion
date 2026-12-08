# AI-Powered Distraction-Free Learning Companion

An AI-powered learning assistant designed to help students study more effectively through an interactive chatbot and personalized learning support.

## Features

- **AI Chatbot:** Ask questions and receive AI-generated explanations.
- **PDF Upload:** Upload study materials in PDF format.
- **RAG-Based Question Answering:** Retrieve relevant information from uploaded PDFs using vector search.
- **Conversation History:** Create, access, and manage previous conversations.
- **Streaming Responses:** Receive AI-generated answers in real time.
- **Long-Term Memory:** Store useful user preferences, learning interests, and career goals.

## Tech Stack

| Component | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | FastAPI |
| AI Workflow | LangGraph |
| LLM | Groq (GPT-OSS 20B) |
| Vector Database | ChromaDB |
| Embeddings | all-MiniLM-L6-v2 |
| Database | PostgreSQL |
| Language | Python |

## How It Works

Users interact with the chatbot through a Streamlit interface. The FastAPI backend processes messages and uses LangGraph to manage the AI workflow. Users can upload PDF study materials, which are divided into smaller chunks and stored in ChromaDB. When a user asks a question, the system retrieves relevant information from the uploaded documents and uses the language model to generate a response.

The application also maintains conversation history and stores useful user information to support a more personalized learning experience.

## Project Structure

```text
FastapiPractice/
│
├── backend/
│   ├── main.py
│   ├── vector_store.py
│   └── ...
│
├── frontend/
│   └── ...
│
├── vector_store/
├── README.md
└── pyproject.toml
```

*Note: The project structure above is illustrative.*

## Future Improvements

- Webcam-based attention tracking using OpenCV and MediaPipe.
- Study session analytics and attention reports.
- Personalized quizzes and learning insights.

## Project Status

Currently under development. New features and improvements are being added as the project evolves.