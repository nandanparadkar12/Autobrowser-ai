import json
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
import os

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
file_path = os.path.join(BASE_DIR, "Memo", "memory.json")
with open(file_path, "r", encoding="utf-8") as f:
    data = json.load(f)

actions = data["actions"]

functions = ", ".join([
    action["function"]
    for action in actions
])

workflow = "\n".join([
    f"""
Step:
{action['step']}

Function:
{action['function']}

Target:
{action['target']}

Arguments:
{json.dumps(action['arguments'])}
"""
    for action in actions
])

text = f"""
Task:
{data['task']}

Domain:
{data['domain']}

Functions:
{functions}

Workflow:
{workflow}
"""
vector_store = FAISS.from_texts(
    [text],
    embedding=embeddings,
    metadatas=[data]
)
vector_store.save_local("Memo/faiss_db")
print("Workflow Memory Database Created")
print("Total Workflows:", vector_store.index.ntotal)
