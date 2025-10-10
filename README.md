#  基于 RAG 的智能文档问答系统

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Framework-green)
![Gradio](https://img.shields.io/badge/Gradio-UI-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)
![Status](https://img.shields.io/badge/Status-Completed-success)

本项目是一个轻量化的 **RAG（Retrieval-Augmented Generation）智能问答系统**，能够在本地文档（PDF / DOCX / TXT）中进行语义检索与智能回答。  
系统从文档加载、向量化存储到语义搜索与生成式回答，完整展示了我在 **AI 应用开发与系统工程化落地** 方面的能力。


##  项目亮点

- **多格式文档解析**：支持 PDF、Word、TXT 等多种文件格式，自动切分语义片段并向量化存储。  
- **语义检索 + 生成式回答**：结合向量数据库（FAISS）与大模型生成，实现“有依据”的精准回答。  
- **高性能 FastAPI 后端**：提供标准 RESTful 接口（`/api/ask`），支持跨域访问与异常处理。  
- **可交互 Gradio 前端**：构建简洁直观的网页界面，实现实时问答与知识来源展示。  
- **模块化架构设计**：文档处理、嵌入生成、语义检索、接口服务、前端展示全部独立封装，便于后期扩展与维护。

##  系统架构

├── document_qa_backend.py # 文档加载、分块、向量化与检索逻辑

├── main_api.py # FastAPI 后端接口

├── app_ui.py # Gradio 前端交互界面

**核心流程：**
1. 从本地 `documents/` 目录读取文档，并自动预处理。  
2. 调用嵌入模型生成语义向量，构建或加载 FAISS 向量数据库。  
3. 用户通过 Gradio 前端或 API 输入问题。  
4. 系统检索最相关的文档片段，结合大模型生成最终回答。  
5. 返回回答结果及引用来源。

## 技术栈

| 模块 | 技术 |
|------|------|
| 前端 | Gradio |
| 后端 | FastAPI |
| 向量化 | LangChain + SentenceTransformer |
| 检索引擎 | FAISS |
| 大模型接口 | SiliconFlow / OpenAI API 兼容 |
| 部署 | 本地运行 / 可扩展至 Docker |

License

License This project is licensed under the MIT License.

© 2025 svielia. All rights reserved.

  
