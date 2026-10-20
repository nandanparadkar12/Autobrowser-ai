from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
import os

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "Memo", "faiss_db")

vector_store = FAISS.load_local(
    DB_PATH, embeddings, allow_dangerous_deserialization=True
)

THRESHOLD = 1.39   # आधीचा; distances बघून नंतर ठरवा


def search_memory(subtasks, kind="workflow", site=None, k=1):
    """परत: प्रत्येक subtask साठी metadata किंवा None (त्याच क्रमाने)."""
    if isinstance(subtasks, str):
        subtasks = [subtasks]            # चुकून string दिली तरी चालेल

    results_out = []
    try:
        for subtask in subtasks:
            # जुना index (type metadata नाही) असेल तर filter वापरू नका
            hits = vector_store.similarity_search_with_score(subtask, k=k)

            if not hits:
                results_out.append(None)
                continue

            doc, distance = hits[0]
            print(f"[{kind}] '{subtask}' -> distance {distance:.3f}")

            results_out.append(doc.metadata if distance < THRESHOLD else None)

        return results_out
    except Exception as e:
        print("Memory search error:", e)
        return None


# if __name__ == "__main__":
#     print(search_memory(["open youtube and search XYZ"]))