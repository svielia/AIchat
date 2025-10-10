import gradio as gr
import requests

API_URL = "http://127.0.0.1:8000/api/ask"


def query_backend(question, chat_history):
    if not question.strip():
        return chat_history, gr.update(visible=True, value="⚠️ 请输入问题"), ""

    # 先显示用户问题
    chat_history = chat_history + [(question, None)]

    try:
        res = requests.post(API_URL, json={"question": question}, timeout=60)
        res.raise_for_status()
        data = res.json()
        answer = data.get("answer", "未返回回答")
        sources = data.get("sources", [])

        # 优化源文档显示格式
        if sources:
            sources_text = ""
            for i, s in enumerate(sources, 1):
                sources_text += f"📄 **文档片段 {i}**  \n"
                sources_text += f"**来源:** {s['source']}  \n"
                sources_text += f"**内容:** {s['snippet']}...\n\n"
        else:
            sources_text = "📭 未找到相关文档片段"

        # 添加助手回答
        chat_history[-1] = (question, answer)  # 更新最后一条对话的回答

        return chat_history, gr.update(visible=False), sources_text
    except Exception as e:
        error_msg = f"❌ 请求失败: {str(e)}"
        return chat_history, gr.update(visible=True, value=error_msg), ""


def clear_chat():
    return [], "", ""


def clear_error():
    return gr.update(visible=False, value="")


# 自定义CSS样式
custom_css = """
/* 全局样式 */
.gradio-container {
    max-width: 1200px !important;
    margin: 0 auto !important;
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif !important;
}

/* 标题样式 */
.main-title {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    text-align: center;
    font-size: 2.5rem;
    font-weight: 700;
    margin: 20px 0;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
}

/* 聊天界面样式 */
.chat-container {
    border-radius: 12px;
    border: 2px solid #e1e8ed;
    background: linear-gradient(145deg, #f8fafc, #ffffff);
    box-shadow: 0 8px 32px rgba(0,0,0,0.1);
    overflow: hidden;
}

/* 输入框样式 */
.input-container {
    background: #ffffff;
    border-radius: 8px;
    border: 2px solid #e1e8ed;
    transition: all 0.3s ease;
}

.input-container:focus-within {
    border-color: #667eea;
    box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

/* 按钮样式 */
.primary-button {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border: none;
    border-radius: 8px;
    color: white;
    font-weight: 600;
    padding: 12px 24px;
    transition: all 0.3s ease;
    box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
}

.primary-button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
}

.secondary-button {
    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    border: none;
    border-radius: 8px;
    color: white;
    font-weight: 600;
    padding: 8px 16px;
    transition: all 0.3s ease;
    box-shadow: 0 4px 15px rgba(245, 87, 108, 0.3);
}

.secondary-button:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 20px rgba(245, 87, 108, 0.4);
}

/* 源文档面板样式 */
.sources-panel {
    background: linear-gradient(145deg, #f8fafc, #ffffff);
    border-radius: 12px;
    border: 2px solid #e1e8ed;
    box-shadow: 0 8px 32px rgba(0,0,0,0.1);
}

/* 滚动条样式，限制高度并自动滚动 */
.scrollable-sources {
    max-height: 400px;
    overflow-y: auto;
    padding: 10px;
    box-sizing: border-box;
    white-space: pre-wrap;
}

/* 错误信息样式 */
.error-message {
    background: linear-gradient(135deg, #ff6b6b, #feca57);
    color: white;
    border-radius: 8px;
    padding: 12px;
    border: none;
    font-weight: 500;
}

/* 卡片样式 */
.info-card {
    background: linear-gradient(145deg, #ffffff, #f8fafc);
    border-radius: 12px;
    padding: 20px;
    border: 1px solid #e1e8ed;
    box-shadow: 0 4px 12px rgba(0,0,0,0.05);
    margin: 10px 0;
}

/* 动画效果 */
@keyframes fadeIn {
    from { opacity: 0; transform: translateY(20px); }
    to { opacity: 1; transform: translateY(0); }
}

.fade-in {
    animation: fadeIn 0.5s ease-out;
}

/* 响应式设计 */
@media (max-width: 768px) {
    .main-title {
        font-size: 2rem;
    }

    .gradio-container {
        padding: 10px;
    }
}
"""

# 创建界面
with gr.Blocks(css=custom_css, title="智能文档问答系统", theme=gr.themes.Soft()) as demo:
    # 标题
    gr.Markdown("""
    <div class="main-title">
        🤖 智能文档问答系统
    </div>
    <div style="text-align: center; color: #64748b; margin-bottom: 30px;">
        基于AI的智能文档检索与问答平台
    </div>
    """)

    # 主要内容区域
    with gr.Row(equal_height=True):
        # 左侧聊天区域
        with gr.Column(scale=3):
            with gr.Group(elem_classes="chat-container"):
                chat_history = gr.Chatbot(
                    label="💬 对话历史",
                    height=450,
                    elem_classes="",  # 默认即可
                    show_copy_button=True,
                )

            # 输入区域
            with gr.Group(elem_classes="input-container"):
                question_input = gr.Textbox(
                    placeholder="💡 请输入您的问题，我会基于文档为您提供准确的答案...",
                    label="",
                    lines=2,
                    show_label=False,
                    container=False
                )

            # 按钮区域
            with gr.Row():
                ask_btn = gr.Button(
                    "🚀 提问",
                    variant="primary",
                    elem_classes="primary-button",
                    scale=2
                )
                clear_btn = gr.Button(
                    "🗑️ 清空对话",
                    variant="secondary",
                    elem_classes="secondary-button",
                    scale=1
                )

            # 错误信息
            error_msg = gr.Textbox(
                label="",
                interactive=False,
                visible=False,
                elem_classes="error-message",
                show_label=False
            )

        # 右侧源文档区域
        with gr.Column(scale=2):
            with gr.Group(elem_classes="sources-panel"):
                gr.Markdown("### 📚 相关文档片段")
                sources_output = gr.Markdown(
                    value="📭 暂无相关文档片段",
                    elem_classes="info-card scrollable-sources"
                )

    # 底部信息
    with gr.Row():
        gr.Markdown("""
        <div style="text-align: center; color: #94a3b8; margin-top: 30px; padding: 20px; border-top: 1px solid #e1e8ed;">
            <p>💡 <strong>使用提示:</strong> 请用自然语言描述您的问题，系统会自动检索相关文档并为您提供准确答案</p>
            <p>🔍 支持多种文档格式 | 📊 智能语义检索 | ⚡ 实时问答</p>
        </div>
        """)

    # 交互逻辑
    # 提问按钮点击事件
    def handle_submit(question, chat_history):
        if not question.strip():
            return chat_history, gr.update(visible=True, value="⚠️ 请输入问题"), "", question

        new_chat_history, error_update, sources_text = query_backend(question, chat_history)
        return new_chat_history, error_update, sources_text, ""

    ask_btn.click(
        fn=handle_submit,
        inputs=[question_input, chat_history],
        outputs=[chat_history, error_msg, sources_output, question_input]
    )

    # 回车提问
    question_input.submit(
        fn=handle_submit,
        inputs=[question_input, chat_history],
        outputs=[chat_history, error_msg, sources_output, question_input]
    )

    # 清空对话
    clear_btn.click(
        fn=clear_chat,
        outputs=[chat_history, question_input, sources_output]
    ).then(
        fn=clear_error,
        outputs=[error_msg]
    )

    # 点击输入框时清除错误信息
    question_input.focus(
        fn=clear_error,
        outputs=[error_msg]
    )

# 启动应用
if __name__ == "__main__":
    # 尝试多个端口，避免端口冲突
    import socket

    def find_free_port():
        """找到一个可用的端口"""
        for port in range(7860, 7870):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.bind(('localhost', port))
                    return port
            except OSError:
                continue
        return 7860  # 如果都不可用，返回默认端口

    try:
        free_port = find_free_port()
        print(f"🚀 启动智能文档问答系统，端口: {free_port}")
        demo.launch(
            server_name="127.0.0.1",
            server_port=free_port,
            share=False,
            show_error=True,
            quiet=False,
            debug=True
        )
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        print("🔧 尝试使用默认设置启动...")
        try:
            demo.launch(
                share=False,
                show_error=True,
                inbrowser=True
            )
        except Exception as e2:
            print(f"❌ 默认启动也失败: {e2}")
            print("💡 请检查网络设置或尝试重启程序")
