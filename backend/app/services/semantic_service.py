"""Semantic similarity with Sentence Transformers; TF-IDF cosine fallback offline."""
from functools import lru_cache
import re

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("all-MiniLM-L6-v2")

def cosine_similarity_scores(query: str, documents: list[str]):
    if not documents:
        return [], "none"
    # Preferred path: dense contextual sentence embeddings.
    try:
        from sentence_transformers import util
        model = _model()
        q_emb = model.encode(query, convert_to_tensor=True, normalize_embeddings=True)
        d_emb = model.encode(documents, convert_to_tensor=True, normalize_embeddings=True)
        vals = util.cos_sim(q_emb, d_emb)[0].tolist()
        return [round(max(0.0, min(1.0, float(v))), 4) for v in vals], "Sentence Transformers (all-MiniLM-L6-v2) embeddings + cosine similarity"
    except Exception as exc:
        # Deterministic fallback so the app still works if model weights/network are unavailable.
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.metrics.pairwise import cosine_similarity
            vect = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
            matrix = vect.fit_transform([query] + documents)
            vals = cosine_similarity(matrix[0:1], matrix[1:]).flatten().tolist()
            return [round(max(0.0, min(1.0, float(v))), 4) for v in vals], "TF-IDF vectorization + cosine similarity fallback (Sentence Transformers unavailable)"
        except Exception:
            q = set(re.findall(r"[a-z0-9+#.]+", query.lower()))
            vals=[]
            for doc in documents:
                d=set(re.findall(r"[a-z0-9+#.]+", doc.lower()))
                vals.append(len(q & d)/max(1, len(q | d)))
            return [round(v,4) for v in vals], "token-overlap fallback"
