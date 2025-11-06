from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware  # Add for frontend cross-origin WS
import openai
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI()

# Add CORS to allow Vercel frontend (adjust origins as needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For dev; restrict to your Vercel URL in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Your OpenAI key from .env
openai.api_key = os.getenv("OPENAI_API_KEY")

# Conversation memory (per-session; in prod, use DB for multi-user)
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
    while True:
        user_msg = await websocket.receive_text()
        conversation.append({"role": "user", "content": user_msg})

        response = openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=conversation
        )

        reply = response.choices[0].message.content.strip()
        conversation.append({"role": "assistant", "content": reply})

        await websocket.send_text(reply)

# Optional: Health check endpoint
@app.get("/health")
async def health():
    return {"status": "healthy"}