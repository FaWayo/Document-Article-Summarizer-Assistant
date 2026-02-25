import logging
import os
import uuid
from logging.handlers import RotatingFileHandler

import anthropic
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

from services.eit_chat import chat
from services.pdf_loader import load_pdf
from services.url_loader import load_url

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB

os.makedirs("logs", exist_ok=True)
formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(name)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
)
file_handler = RotatingFileHandler("logs/eit.log", maxBytes=5_000_000, backupCount=3)
file_handler.setFormatter(formatter)
stream_handler = logging.StreamHandler()
stream_handler.setFormatter(formatter)
logging.basicConfig(level=logging.INFO, handlers=[file_handler, stream_handler])
logger = logging.getLogger(__name__)

api_key = os.getenv("ANTHROPIC_API_KEY")
if not api_key:
    logger.critical("ANTHROPIC_API_KEY is not set.")
    raise EnvironmentError("Missing ANTHROPIC_API_KEY")

client = anthropic.Anthropic(api_key=api_key)

# Stores { session_id: { "document": {...}, "history": [...] } }
STORE: dict[str, dict] = {}


def get_session_id() -> str:
    """Get or create a unique session ID stored in the browser cookie."""
    if "sid" not in session:
        session["sid"] = str(uuid.uuid4())
    return session["sid"]


def get_store() -> dict:
    """Return the server-side store entry for the current session."""
    sid = get_session_id()
    if sid not in STORE:
        STORE[sid] = {"document": None, "history": []}
    return STORE[sid]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/load/url", methods=["POST"])
def load_url_route():
    """Load a URL into the session as the active document."""
    data = request.get_json()
    url = (data or {}).get("url", "").strip()

    if not url:
        return jsonify({"error": "Please provide a URL."}), 400
    if not url.startswith(("http://", "https://")):
        return jsonify({"error": "URL must start with http:// or https://"}), 400

    try:
        doc = load_url(url)
        store = get_store()
        store["document"] = doc
        store["history"] = []  # Reset chat history on new document
        logger.info(f"Session document loaded (URL): {url}")
        return jsonify(
            {
                "message": f'✅ Loaded: "{doc["title"]}"',
                "title": doc["title"],
                "type": "url",
            }
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 422
    except Exception as e:
        logger.error(f"Error loading URL: {e}", exc_info=True)
        return jsonify({"error": "Failed to load the article."}), 500


@app.route("/load/pdf", methods=["POST"])
def load_pdf_route():
    """Load a PDF into the session as the active document."""
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "No file selected."}), 400
    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files are supported."}), 400

    try:
        pdf_bytes = file.read()
        doc = load_pdf(pdf_bytes, file.filename)
        store = get_store()
        store["document"] = doc
        store["history"] = []
        logger.info(f"Session document loaded (PDF): {file.filename}")
        return jsonify(
            {
                "message": f'✅ Loaded: "{doc["title"]}"',
                "title": doc["title"],
                "type": "pdf",
            }
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 422
    except Exception as e:
        logger.error(f"Error loading PDF: {e}", exc_info=True)
        return jsonify({"error": "Failed to read the PDF."}), 500


@app.route("/chat", methods=["POST"])
def chat_route():
    """Answer a question about the loaded document."""
    store = get_store()
    doc = store.get("document")

    if not doc:
        return jsonify(
            {"error": "No document loaded. Please load a URL or PDF first."}
        ), 400

    data = request.get_json()
    user_message = (data or {}).get("message", "").strip()

    if not user_message:
        return jsonify({"error": "Please type a message."}), 400

    history = store.get("history", [])

    try:
        reply = chat(client, doc, history, user_message)

        # Update conversation history — keep last 20 messages (10 turns)
        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": reply})
        store["history"] = history[-20:]

        return jsonify({"reply": reply})

    except anthropic.APIError as e:
        logger.error(f"Anthropic API error: {e}")
        return jsonify(
            {"error": "AI service temporarily unavailable. Try again shortly."}
        ), 503
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        return jsonify({"error": "Something went wrong. Please try again."}), 500


@app.route("/reset", methods=["POST"])
def reset():
    """Clear the session to start fresh."""
    sid = session.get("sid")
    if sid and sid in STORE:
        del STORE[sid]
    session.clear()
    logger.info("Session cleared")
    return jsonify({"message": "Session cleared."})


@app.errorhandler(413)
def file_too_large(e):
    return jsonify({"error": "File too large. Maximum size is 10MB."}), 413


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Route not found."}), 404


@app.errorhandler(500)
def internal_error(e):
    logger.error(f"Internal server error: {e}")
    return jsonify({"error": "Internal server error."}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5005))
    debug = os.getenv("FLASK_ENV") == "development"
    logger.info(f"Fawayo Assistant starting on port {port}")
    app.run(host="0.0.0.0", port=port, debug=debug)
