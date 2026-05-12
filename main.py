import os
import asyncpg
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI()

# CORS – allow your GitHub Pages domain (replace with your actual domain)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://github.com/holmsander/whentosay"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

# Database pool
pool = None
app.mount("/static", StaticFiles(directory="."), name="static")

@app.get("/")
async def serve_frontend():
    return FileResponse("index.html")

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

# ----- Full word profile -----
@app.get("/api/word/{word_id}")
async def full_word(word_id: int):
    async with pool.acquire() as conn:
        # Single query that returns everything as JSON
        query = """
        SELECT
            w.*,
            (SELECT json_agg(s.* ORDER BY complexity)
             FROM sentences s
             WHERE s.word_id = w.id) AS sentences,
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

# ----- Light word profile -----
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

# ----- Search -----
@app.get("/api/search")
async def search(q: str = Query(..., min_length=1)):
    async with pool.acquire() as conn:
        # Simple ILIKE search on both simplified and traditional
        rows = await conn.fetch(
            "SELECT id, simplified, traditional, freq, hsk, new_hsk, tocfl FROM words "
            "WHERE simplified ILIKE '%' || $1 || '%' OR traditional ILIKE '%' || $1 || '%' "
            "ORDER BY freq DESC LIMIT 30",
            q
        )
        return [dict(r) for r in rows]