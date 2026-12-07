from sentence_transformers import SentenceTransformer
from langchain_core.embeddings import Embeddings


class LocalEmbeddings(Embeddings):

    def __init__(self):

        self.model = SentenceTransformer(
            "all-MiniLM-L6-v2"
        )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:

        embeddings = self.model.encode(texts)

        return embeddings.tolist()

    def embed_query(self, text: str) -> list[float]:

        embedding = self.model.encode(text)

        return embedding.tolist()


embedding_model = LocalEmbeddings() 