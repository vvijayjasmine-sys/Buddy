import os
from dotenv import load_dotenv
from google import genai
from starlette.applications import Starlette
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

# Load environment variables from .env for local development
load_dotenv()

MODEL_NAME = "gemini-3.5-flash-lite"


def get_genai_client() -> genai.Client:
    """Create a Gemini client using GEMINI_API_KEY from environment variables."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not set. Add it to your .env file locally or to Vercel Environment Variables."
        )
    return genai.Client(api_key=api_key)


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>My AI Chatbot</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #0f172a;
      --panel: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --user-bg: #2563eb;
      --bot-bg: #1e293b;
      --error-bg: #7f1d1d;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      display: flex;
      flex-direction: column;
      height: 100dvh;
    }
    header {
      padding: 16px 20px;
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      max-width: 860px;
      width: 100%;
      margin: 0 auto;
    }
    header h1 {
      margin: 0;
      font-size: 1.25rem;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    header p {
      margin: 2px 0 0;
      font-size: 0.82rem;
      color: var(--muted);
    }
    #clear-btn {
      background: transparent;
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 6px 12px;
      cursor: pointer;
      font-size: 0.85rem;
    }
    #clear-btn:hover { color: var(--text); border-color: var(--muted); }
    #chat {
      flex: 1;
      overflow-y: auto;
      padding: 20px;
      max-width: 860px;
      width: 100%;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .empty {
      margin: auto;
      text-align: center;
      color: var(--muted);
      font-size: 0.95rem;
    }
    .msg {
      max-width: 82%;
      padding: 12px 16px;
      border-radius: 14px;
      line-height: 1.5;
      white-space: pre-wrap;
      word-wrap: break-word;
    }
    .msg.user {
      align-self: flex-end;
      background: var(--user-bg);
      border-bottom-right-radius: 4px;
    }
    .msg.assistant {
      align-self: flex-start;
      background: var(--bot-bg);
      border: 1px solid var(--border);
      border-bottom-left-radius: 4px;
    }
    .msg.error {
      align-self: flex-start;
      background: var(--error-bg);
      border: 1px solid #ef4444;
    }
    form {
      border-top: 1px solid var(--border);
      padding: 14px 20px;
      max-width: 860px;
      width: 100%;
      margin: 0 auto;
      display: flex;
      gap: 10px;
    }
    textarea {
      flex: 1;
      resize: none;
      background: var(--panel);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
      font: inherit;
      min-height: 46px;
      max-height: 140px;
      outline: none;
    }
    textarea:focus { border-color: #3b82f6; }
    button[type="submit"] {
      background: #2563eb;
      color: #fff;
      border: none;
      border-radius: 10px;
      padding: 0 18px;
      font: inherit;
      font-weight: 600;
      cursor: pointer;
    }
    button[type="submit"]:disabled {
      opacity: 0.55;
      cursor: not-allowed;
    }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>🤖 My AI Chatbot</h1>
      <p>Powered by Gemini LLM</p>
    </div>
    <button id="clear-btn" type="button">Clear chat</button>
  </header>

  <main id="chat">
    <div class="empty" id="empty-state">Ask me anything to start a conversation.</div>
  </main>

  <form id="chat-form">
    <textarea id="prompt" rows="1" placeholder="Ask me anything..." required></textarea>
    <button id="send-btn" type="submit">Send</button>
  </form>

  <script>
    const chatEl = document.getElementById("chat");
    const emptyEl = document.getElementById("empty-state");
    const formEl = document.getElementById("chat-form");
    const promptEl = document.getElementById("prompt");
    const sendBtn = document.getElementById("send-btn");
    const clearBtn = document.getElementById("clear-btn");

    let messages = [];

    function appendMessage(role, text) {
      if (emptyEl) emptyEl.style.display = "none";
      const div = document.createElement("div");
      div.className = "msg " + role;
      div.textContent = text;
      chatEl.appendChild(div);
      chatEl.scrollTop = chatEl.scrollHeight;
      return div;
    }

    clearBtn.addEventListener("click", () => {
      messages = [];
      chatEl.innerHTML = "";
      chatEl.appendChild(emptyEl);
      emptyEl.style.display = "block";
    });

    promptEl.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        formEl.requestSubmit();
      }
    });

    formEl.addEventListener("submit", async (e) => {
      e.preventDefault();
      const text = promptEl.value.trim();
      if (!text) return;

      messages.push({ role: "user", content: text });
      appendMessage("user", text);
      promptEl.value = "";
      sendBtn.disabled = true;

      const thinkingEl = appendMessage("assistant", "AI is thinking...");

      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ messages }),
        });
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.error || "Request failed");
        }
        thinkingEl.textContent = data.reply;
        messages.push({ role: "assistant", content: data.reply });
      } catch (err) {
        thinkingEl.className = "msg error";
        thinkingEl.textContent = "Error: " + err.message;
        messages.pop();
      } finally {
        sendBtn.disabled = false;
        promptEl.focus();
      }
    });
  </script>
</body>
</html>
"""


async def home(request):
    return HTMLResponse(HTML_PAGE)


async def health(request):
    return JSONResponse({"status": "ok"})


async def chat(request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON body."}, status_code=400)

    raw_messages = payload.get("messages")
    if not isinstance(raw_messages, list) or not raw_messages:
        return JSONResponse(
            {"error": "Request must include a non-empty 'messages' list."},
            status_code=400,
        )

    contents = []
    for message in raw_messages:
        if not isinstance(message, dict):
            continue
        content = str(message.get("content", "")).strip()
        if not content:
            continue
        role = "user" if message.get("role") == "user" else "model"
        contents.append({"role": role, "parts": [{"text": content}]})

    if not contents:
        return JSONResponse({"error": "No valid messages provided."}, status_code=400)

    try:
        client = get_genai_client()
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
        )
        answer = response.text or ""
        return JSONResponse({"reply": answer})
    except ValueError as err:
        return JSONResponse({"error": str(err)}, status_code=500)
    except Exception as err:
        return JSONResponse({"error": str(err)}, status_code=500)


app = Starlette(
    routes=[
        Route("/", home, methods=["GET"]),
        Route("/health", health, methods=["GET"]),
        Route("/api/chat", chat, methods=["POST"]),
    ]
)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
