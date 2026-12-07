from sklearn.metrics.pairwise import cosine_similarity

from backend.embeddings import embedding_model


old_memory = "Preparing for Python developer interviews."

new_memory = "Now preparing for Generative AI developer interviews."

unrelated_memory = "I enjoy playing cricket."


embeddings = embedding_model.embed_documents([
    old_memory,
    new_memory,
    unrelated_memory
])


update_score = cosine_similarity(
    [embeddings[0]],
    [embeddings[1]]
)[0][0]

unrelated_score = cosine_similarity(
    [embeddings[0]],
    [embeddings[2]]
)[0][0]


print("Old vs new career goal:", update_score)

print("Career goal vs unrelated fact:", unrelated_score)