import os
import torch
import json
import requests
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

load_dotenv()
os.environ['HF_HOME'] = 'D:/my_models_cache'

SILICONFLOW_API_KEY = os.getenv("SILICONFLOW_API_KEY", "sk-ccaraucyedoyaorjialgdofesbxzxkbqztnnriljfqrtqcdu")
DOCUMENTS_FOLDER = r"D:\系统默认\桌面\数据"
EMBEDDING_MODEL_NAME = "BAAI/bge-small-zh-v1.5"
CHUNK_SIZE = 200
CHUNK_OVERLAP = 50
FAISS_DB_PATH = "./faiss_index_bge_m3"
METADATA_FILE_NAME = "documents_metadata.json"
RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"
SILICONFLOW_CHAT_URL = "https://api.siliconflow.cn/v1/chat/completions"
SILICONFLOW_RERANK_URL = "https://api.siliconflow.cn/v1/rerank"

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"[INFO] Using device: {device}")

def load_all_documents_from_folder(folder_path):
    if not os.path.isdir(folder_path):
        raise NotADirectoryError(f"找不到目录: {folder_path}")

    all_chunks = []
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
        add_start_index=True
    )

    for file_name in os.listdir(folder_path):
        full_path = os.path.join(folder_path, file_name)
        if file_name.lower().endswith(".pdf"):
            print(f"[INFO] 加载 PDF: {file_name}")
            loader = PyPDFLoader(full_path)
        elif file_name.lower().endswith(".docx"):
            print(f"[INFO] 加载 DOCX: {file_name}")
            loader = Docx2txtLoader(full_path)
        else:
            print(f"[WARN] 跳过不支持的文件: {file_name}")
            continue

        docs = loader.load()
        for doc in docs:
            doc.metadata["source"] = file_name
        chunks = splitter.split_documents(docs)
        print(f"[INFO] {file_name} 切分为 {len(chunks)} 个文本块。")
        all_chunks.extend(chunks)

    print(f"[INFO] 总共提取文本块数量: {len(all_chunks)}")
    return all_chunks

def get_embeddings_model(model_name):
    print(f"[INFO] 加载嵌入模型: {model_name}")
    return HuggingFaceEmbeddings(model_name=model_name, model_kwargs={'device': device})

def create_and_save_faiss_db(chunks, embeddings, db_path):
    print("[INFO] 构建 FAISS 向量库...")
    db = FAISS.from_documents(chunks, embeddings)
    db.save_local(db_path)
    print(f"[INFO] FAISS 向量库已保存至: {db_path}")
    return db

def save_metadata(chunks, output_dir, metadata_filename):
    os.makedirs(output_dir, exist_ok=True)
    metadata = [
        {
            "chunk_id": f"chunk_{i}",
            "page_content_preview": chunk.page_content[:200] + "...",
            "source": chunk.metadata.get('source', '未知'),
            "page": chunk.metadata.get('page', '未知'),
            "start_index": chunk.metadata.get('start_index', '未知')
        }
        for i, chunk in enumerate(chunks)
    ]
    with open(os.path.join(output_dir, metadata_filename), 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=4)
    print(f"[INFO] 元数据保存至: {os.path.join(output_dir, metadata_filename)}")

def rerank_documents_siliconflow(query, documents, model=RERANKER_MODEL, api_key=SILICONFLOW_API_KEY, top_n=5):
    if not api_key:
        print("[WARN] 未设置 API Key")
        return []
    payload = {
        "model": model,
        "query": query,
        "documents": [doc.page_content for doc in documents]
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    try:
        res = requests.post(SILICONFLOW_RERANK_URL, headers=headers, json=payload, timeout=30)
        res.raise_for_status()
        results = res.json().get("results", [])
        if not results:
            return []
        reranked = sorted(zip(documents, results), key=lambda x: x[1]['relevance_score'], reverse=True)
        return [doc for doc, _ in reranked[:top_n]]
    except Exception as e:
        print(f"[ERROR] 重排失败: {e}")
        return []

def generate_answer_siliconflow(query, contexts, api_key=SILICONFLOW_API_KEY):
    if not api_key:
        print("[WARN] 未设置 API Key")
        return "无法生成回答，API Key 缺失。"

    context_text = "\n\n".join(contexts)
    prompt = f"根据以下内容，简洁准确回答用户的问题：\n{context_text}\n\n用户问：{query}\n答："

    payload = {
        "model": "Qwen/Qwen2.5-VL-72B-Instruct",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 512,
        "temperature": 0.7,
        "top_p": 0.7,
        "top_k": 50,
        "frequency_penalty": 0.5,
        "stream": False,
        "enable_thinking": True,
        "thinking_budget": 4096,
        "min_p": 0.05,
        "n": 1,
        "stop": []
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    try:
        res = requests.post(SILICONFLOW_CHAT_URL, headers=headers, json=payload, timeout=60)
        res.raise_for_status()
        answer = res.json().get("choices", [{}])[0].get("message", {}).get("content", "")
        return answer.strip() if answer else "抱歉，未生成有效回答。"
    except Exception as e:
        print(f"[ERROR] 生成回答失败: {e}")
        return "抱歉，回答生成失败。"

def answer_query_with_generation(query, db, top_k=5):
    retrieved = db.as_retriever(search_kwargs={"k": top_k}).invoke(query)
    if not retrieved:
        return "未找到相关内容。", []

    reranked = rerank_documents_siliconflow(query, retrieved, top_n=top_k)
    contexts = [doc.page_content for doc in reranked]

    answer = generate_answer_siliconflow(query, contexts)
    sources = [{"source": doc.metadata.get("source", "未知"), "snippet": doc.page_content[:200]} for doc in reranked]

    return answer, sources

def main():
    try:
        print("[INFO] 开始加载文档...")
        chunks = load_all_documents_from_folder(DOCUMENTS_FOLDER)
        embeddings = get_embeddings_model(EMBEDDING_MODEL_NAME)

        if os.path.exists(FAISS_DB_PATH):
            print("[INFO] 发现已有向量库，尝试加载...")
            db = FAISS.load_local(FAISS_DB_PATH, embeddings, allow_dangerous_deserialization=True)
            print("[INFO] 向量库加载完成")
        else:
            db = create_and_save_faiss_db(chunks, embeddings, FAISS_DB_PATH)

        save_metadata(chunks, FAISS_DB_PATH, METADATA_FILE_NAME)

        test_query = "你好"
        print(f"\n[INFO] 测试查询: {test_query}")
        answer, sources = answer_query_with_generation(test_query, db)

        print("\n--- 问答示例 ---")
        print("问题：", test_query)
        print("回答：", answer)
        print("相关文档片段：")
        for s in sources:
            print(f"【{s['source']}】 {s['snippet']}...\n")

    except Exception as e:
        import traceback
        print("[ERROR] 发生异常:")
        traceback.print_exc()

if __name__ == "__main__":
    main()
