from backend.ai.graph import chatbot_graph

initial_state = {
    "message": "Explain machine learning in simple words"
}

result = chatbot_graph.invoke(initial_state)

print(result)