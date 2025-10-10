from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
import os
from document_qa_backend import (
    load_all_documents_from_folder, get_embeddings_model,
    create_and_save_faiss_db, answer_query_with_generation,
    FAISS_DB_PATH, DOCUMENTS_FOLDER, EMBEDDING_MODEL_NAME, save_metadata
)
from langchain_community.vectorstores import FAISS

app = FastAPI()

# 允许跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境要改成特定域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("[INFO] 启动中，初始化向量数据库...")

chunks = load_all_documents_from_folder(DOCUMENTS_FOLDER)
embeddings = get_embeddings_model(EMBEDDING_MODEL_NAME)

if os.path.exists(FAISS_DB_PATH):
    print("[INFO] 加载已有向量库...")
    db = FAISS.load_local(FAISS_DB_PATH, embeddings, allow_dangerous_deserialization=True)
else:
    print("[INFO] 未发现向量库，创建新的...")
    db = create_and_save_faiss_db(chunks, embeddings, FAISS_DB_PATH)
    save_metadata(chunks, FAISS_DB_PATH, "documents_metadata.json")

class QueryRequest(BaseModel):
    question: str

@app.post("/api/ask")
async def ask(request: QueryRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="问题不能为空")

    try:
        answer, sources = answer_query_with_generation(question, db)
        return {"answer": answer, "sources": sources}
    except Exception as e:
        print(f"[ERROR] 处理请求时异常: {e}")
        raise HTTPException(status_code=500, detail="服务器内部错误")
