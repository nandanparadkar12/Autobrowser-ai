import os
import json
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings


embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
file_path = os.path.join(BASE_DIR, "functions", "funct.json")

with open(file_path, "r", encoding="utf-8") as f:
    data = json.load(f)


texts = []
metadatas = []


for function in data:

    text = f"""
Function:
{function['name']}


Description:
{function['description']}


Syntax:
{function['syntax']}


Parameters:
{json.dumps(function['parameters'])}


Example:
{function['example']}


Use When:
{function['use_when']}


Related Tasks:
{", ".join(function['related_tasks'])}
"""

    texts.append(text)
    metadatas.append(function)


vector_store = FAISS.from_texts(
    texts,
    embedding=embeddings,
    metadatas=metadatas
)


vector_store.save_local("functions/faiss_db1")


print("Function Vector Database Created")
print("Total Functions:", vector_store.index.ntotal)