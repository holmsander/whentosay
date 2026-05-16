import os
import asyncpg
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI()

# Allow same-origin requests from the served frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # safe because frontend is same origin
    allow_methods=["GET"],
    allow_headers=["*"],
)

pool = None

@app.on_event("startup")
async def startup():
    global pool
    pool = await asyncpg.create_pool(
        dsn=os.environ["DATABASE_URL"],
        min_size=1,
        max_size=5
    )

@app.on_event("shutdown")
async def shutdown():
    await pool.close()

# -------------------------------------------------------------------
# Serve the frontend static files
# -------------------------------------------------------------------
app.mount("/static", StaticFiles(directory="."), name="static")

@app.get("/")
async def serve_frontend():
    return FileResponse("index.html")

@app.get("/rankexplanation")
async def serve_frontend():
    return FileResponse("rankexplanation.html")

# -------------------------------------------------------------------
# API endpoints
# -------------------------------------------------------------------

# Word profile (no sentences) – fast initial load
@app.get("/api/word/{word_id}")
async def word_profile(word_id: int):
    async with pool.acquire() as conn:
        query = """
        SELECT
            w.id, w.simplified, w.traditional, w.usage_note,
            w.hsk, w.new_hsk, w.tocfl, w.freq,
            w.senses, w.trad_map, w.contexts,
            (SELECT json_agg(json_build_object(
                'id', r.id, 'simplified', r.simplified, 'traditional', r.traditional
            )) FROM words r WHERE r.id = ANY(w.relations)) AS relations,
            (SELECT json_agg(json_build_object(
                'id', r.id, 'simplified', r.simplified, 'traditional', r.traditional
            )) FROM words r WHERE r.id = ANY(w.relations_d)) AS relations_d
        FROM words w
        WHERE w.id = $1
        """
        row = await conn.fetchrow(query, word_id)
        if not row:
            raise HTTPException(status_code=404, detail="Word not found")
        return dict(row)

# Sentences for a word – loaded later
@app.get("/api/word/{word_id}/sentences")
async def word_sentences(word_id: int):
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, contexts_index, complexity, simp, trad, translation "
            "FROM sentences WHERE word_id = $1 ORDER BY complexity",
            word_id
        )
        return [dict(r) for r in rows]

# Search – returns minimal data for the side panel
@app.get("/api/search")
async def search(q: str = Query(..., min_length=1)):
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, simplified, traditional, hsk, new_hsk, tocfl, freq "
            "FROM words "
            "WHERE simplified ILIKE '%' || $1 || '%' OR traditional ILIKE '%' || $1 || '%' "
            "ORDER BY freq DESC LIMIT 75",
            q
        )
        return [dict(r) for r in rows]

# Light profile (kept for completeness)
@app.get("/api/word/{word_id}/light")
async def light_word(word_id: int):
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT simplified, traditional, freq, hsk, new_hsk, tocfl FROM words WHERE id = $1",
            word_id
        )
        if not row:
            raise HTTPException(404)
        return dict(row)