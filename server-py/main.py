from typing import AsyncIterator

from fastapi import FastAPI, Query
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from yt_dlp import YoutubeDL

app = FastAPI()

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# --- Resolve a playable MP4/HLS URL from YouTube ---
def best_mp4_url(yt_url: str) -> str:
    ydl_opts = {
        "quiet": True,
        "skip_download": True,
        "noplaylist": True,
        "format": "best[ext=mp4]/best",
    }
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(yt_url, download=False)
        return info.get("url") or info["formats"][-1]["url"]

# --- Pass-through proxy so the browser <video> can play from your origin ---
CHUNK = 1024 * 1024

@app.get("/api/videos/stream")
def stream_video(url: str = Query(..., description="YouTube URL")):
    direct = best_mp4_url(url)

    async def generate_video_stream() -> AsyncIterator[bytes]:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(direct) as resp:
                resp.raise_for_status()
                while True:
                    chunk = await resp.content.read(CHUNK)
                    if not chunk:
                        break
                    yield chunk

    return StreamingResponse(generate_video_stream(), media_type="video/mp4")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)