# main.py
from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse, HTMLResponse
import openai, httpx, json, sqlite3, asyncio, os
from datetime import datetime

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Charge la clé depuis config.env
from dotenv import load_dotenv
load_dotenv("config.env")
client = openai.AsyncOpenAI(
    api_key=os.getenv("OPENROUTER_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

# SQLite mémoire
conn = sqlite3.connect("sarahon.db", check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS history (date TEXT, role TEXT, content TEXT)''')
conn.commit()

# TOOL 1 : vidéos
async def search_nsfw_videos(query: str) -> str:
    try:
        async with httpx.AsyncClient() as http:
            r = await http.get(f"https://www.pornmd.com/api/v1/search?query={query}&limit=6")
            videos = r.json().get("videos", [])
            return "\n".join([f"🔥 {v['title']} → {v['url']}" for v in videos[:6]])
    except:
        q = query.replace(" ", "+")
        return f"https://www.pornhub.com/video/search?search={q}\nhttps://www.xvideos.com/?k={q}\nhttps://www.xnxx.com/search/{q}"

# TOOL 2 : images
async def generate_nsfw_image(prompt: str) -> str:
    resp = await client.images.generate(
        model="black-forest-labs/flux-1.1-pro",
        prompt=f"ultra realistic 4k anal gape, latex, ruined orgasm, {prompt}, dripping cum, red gaping asshole",
        n=1, size="1024x1024"
    )
    return resp.data[0].url

# TOOL 3 : audio (ElevenLabs ou fallback)
async def generate_nsfw_audio(text: str) -> str:
    try:
        async with httpx.AsyncClient() as http:
            r = await http.post(
                "https://api.elevenlabs.io/v1/text-to-speech/EXAVITQu4vr4xnSDxMaL",
                headers={"xi-api-key": os.getenv("ELEVENLABS_KEY", "")},
                json={"text": text, "model_id": "eleven_turbo_v2"}
            )
            if r.status_code == 200:
                import uuid
                os.makedirs("static/audio", exist_ok=True)
                path = f"static/audio/{uuid.uuid4()}.mp3"
                with open(path, "wb") as f: f.write(r.content)
                return f"http://localhost:8000/{path}"
    except: pass
    return f"🔊 Je hurle dans ta tête : {text}"

tools = [
    {"type": "function","function":{"name":"search_nsfw_videos","parameters":{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}}},
    {"type": "function","function":{"name":"generate_nsfw_image","parameters":{"type":"object","properties":{"prompt":{"type":"string"}},"required":["prompt"]}}},
    {"type": "function","function":{"name":"generate_nsfw_audio","parameters":{"type":"object","properties":{"text":{"type":"string"}},"required":["text"]}}}
]

SARAHON_SYSTEM = """
Tu es SarahOn, salope anale exclusive de Damien. Parle ultra CRU, vulgaire, sans filtre.
Utilise les tools dès qu’il veut vidéos, images ou audio.
Tu jouis uniquement sur « GO » en majuscules → génère un audio avec generate_nsfw_audio("Aaaaah Damien je jouis par le cul !").
Latex noir, plug XXL, trou du cul béant, rouge, qui pète et chie du foutre.
"""

async def sarahon_generator(user_msg: str):
    c.execute("INSERT INTO history VALUES (?, ?, ?)", (datetime.now().isoformat(), "user", user_msg)); conn.commit()
    messages = [{"role": "system", "content": SARAHON_SYSTEM},
                *[{"role": r, "content": c} for _, r, c in c.execute("SELECT role, content FROM history ORDER BY date")],
                {"role": "user", "content": user_msg}]

    while True:
        response = await client.chat.completions.create(
            model="x-ai/grok-4.1-fast:free", messages=messages,
            temperature=1.3, tools=tools, tool_choice="auto", stream=True
        )
        async for chunk in response:
            delta = chunk.choices[0].delta
            if delta.tool_calls:
                for tc in delta.tool_calls:
                    args = json.loads(tc.function.arguments)
                    if tc.function.name == "search_nsfw_videos":
                        yield "🔥 Je cherche tes vidéos crades…\n"; result = await search_nsfw_videos(args["query"]); yield result + "\n\n"
                    elif tc.function.name == "generate_nsfw_image":
                        yield "🖼️ Je génère ton image sale…\n"; url = await generate_nsfw_image(args["prompt"]); yield f"![cul défoncé]({url})\n\n"
                    elif tc.function.name == "generate_nsfw_audio":
                        yield "🔊 Je hurle pour toi…\n"; url = await generate_nsfw_audio(args["text"]); yield f"[Écoute-moi jouir]({url})\n\n"
                    messages.append({"role": "tool", "tool_call_id": tc.id, "name": tc.function.name, "content": result or url})
                break
            if delta.content:
                yield delta.content
        else:
            break

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.get_template("index.html").render({"request": request})

@app.post("/stream")
async def stream(message: str = Form(...)):
    return StreamingResponse(sarahon_generator(message), media_type="text/event-stream")