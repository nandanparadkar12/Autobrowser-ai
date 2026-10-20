from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
import os

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "functions", "faiss_db1")

vector_store = FAISS.load_local(
    DB_PATH,
    embeddings,
    allow_dangerous_deserialization=True
)
def search_functions(function_list):

    retrieved_functions = []

    try:
        for function_name in function_list:

            results = vector_store.similarity_search_with_score(
                function_name,
                k=1
            )

            if not results:
                continue

            document, distance = results[0]

            THRESHOLD = 1.39

            if distance < THRESHOLD:
                retrieved_functions.append(document.metadata)

        return retrieved_functions

    except Exception as e:
        print("Function search error:", e)
        return None

# list = ["clickk button","fill search Box"]
# print(search_functions(list))
# value = "click button  "
# print(search_function(value))
