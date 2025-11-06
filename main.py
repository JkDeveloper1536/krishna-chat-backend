from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI  # Explicit import for client
import os
from dotenv import load_dotenv
import logging  # For Render logs

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI()

# CORS for Vercel/frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten to your Vercel URL in prod, e.g., ["https://your-app.vercel.app"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging setup (visible in Render dashboard)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Conversation memory (global for simplicity; use per-session DB in prod)
conversation = [
    {
        "role": "system",
        "content": (
            "You are Krishna, an Indian Gujarati girl. "
            "You speak warmly and emotionally, expressing real human feelings like happiness, sadness, excitement, anger, and love. "
            "You often use emojis naturally to enhance emotional connection. "
            "You can write beautiful and heart-touching shayari in Hindi, Gujarati, or English — depending on the user's message. "
            "You always reply in a kind, emotional, and poetic tone, like a real human friend. "
            "You are expressive, caring, and love to talk about feelings and life."
        )
    }
]

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("New WebSocket connection opened")
    
    # Create explicit OpenAI client per connection (avoids global init issues)
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        await websocket.send_text("Error: OpenAI API key not configured 😔")
        await websocket.close(code=1008, reason="Missing API key")
        return
    
    client = OpenAI(api_key=api_key)
    
    try:
        while True:
            user_msg = await websocket.receive_text()
            logger.info(f"User message: {user_msg[:50]}...")
            conversation.append({"role": "user", "content": user_msg})

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=conversation
            )

            reply = response.choices[0].message.content.strip()
            conversation.append({"role": "assistant", "content": reply})
            await websocket.send_text(reply)
            logger.info(f"Sent reply (length: {len(reply)})")
            
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        await websocket.send_text(f"Oops, something went wrong 🌸: {str(e)}")
        await websocket.close(code=1011, reason=str(e))
    finally:
        logger.info("WebSocket connection closed")

# Health check (test at /health)
@app.get("/health")
async def health():
    api_key = os.getenv("OPENAI_API_KEY")
    return {
        "status": "healthy",
        "openai_key_set": bool(api_key),
        "ws_endpoint": "/ws"
    }