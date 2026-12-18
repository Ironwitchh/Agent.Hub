"""AgentHub — one dashboard to run and coordinate all your AI agents."""
import asyncio, json, os, sqlite3, time
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

DB = os.environ.get("AGENTHUB_DB", "agenthub.db")
# Agent Memory server (https://github.com/Ironwitchh/Agent-Memory); can be changed in the UI
MEMORY_URL = os.environ.get("AGENTHUB_MEMORY_URL", "http://localhost:8001")
HERE = os.path.dirname(os.path.abspath(__file__))

PROVIDERS = {
    "openai": "https://api.openai.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "anthropic": "https://api.anthropic.com/v1",
    "groq": "https://api.groq.com/openai/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "ollama": "http://localhost:11434/v1",
    "freai": "http://localhost:8080/api/v1",
    "custom": "",
}


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS agents(
          id INTEGER PRIMARY KEY, name TEXT, role TEXT, provider TEXT, base_url TEXT,
          api_key TEXT, model TEXT, system_prompt TEXT, telegram_token TEXT, telegram_chat TEXT);
        CREATE TABLE IF NOT EXISTS tasks(
          id INTEGER PRIMARY KEY, title TEXT, prompt TEXT, agent_id INTEGER, next_agent_id INTEGER,
          status TEXT DEFAULT 'todo', every_minutes INTEGER DEFAULT 0, next_run REAL DEFAULT 0,
          output TEXT DEFAULT '', created REAL, updated REAL);
        CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY, task_id INTEGER, agent TEXT, text TEXT, ts REAL);
        CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
        """)
        cols = {r[1] for r in c.execute("PRAGMA table_info(agents)")}
        for col in ("use_memory", "save_memory"):
            if col not in cols:
                c.execute(f"ALTER TABLE agents ADD COLUMN {col} INTEGER DEFAULT 0")


def memory_url():
    with db() as c:
        r = c.execute("SELECT v FROM settings WHERE k='memory_url'").fetchone()
    return (r["v"] if r else MEMORY_URL).rstrip("/")


async def recall(query: str, k: int = 6) -> str:
    """Fetch relevant memories from Agent Memory; empty string if unavailable."""
    try:
        async with httpx.AsyncClient(timeout=15) as h:
            r = await h.get(f"{memory_url()}/api/search", params={"q": query[:500], "k": k})
            r.raise_for_status()
            hits = r.json()
    except Exception:
        return ""
    return "\n\n".join(f"- ({x['title']}) {x['text']}" for x in hits)


async def memorize(title: str, content: str, tags: str):
    try:
        async with httpx.AsyncClient(timeout=15) as h:
            await h.post(f"{memory_url()}/api/memories", json={"title": title, "content": content, "tags": tags})
        return True
    except Exception:
        return False


class Agent(BaseModel):
    name: str
    role: str = ""
    provider: str = "openai"
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    system_prompt: str = ""
    telegram_token: str = ""
    telegram_chat: str = ""
    use_memory: bool = False
    save_memory: bool = False


class Task(BaseModel):
    title: str
    prompt: str
    agent_id: int
    next_agent_id: int | None = None
    every_minutes: int = 0


def public(row):
    d = dict(row)
    for k in ("api_key", "telegram_token"):
        if k in d:
            d[k] = "••••" + d[k][-4:] if d[k] else ""
    return d


def log(task_id, agent, text):
    with db() as c:
        c.execute("INSERT INTO logs(task_id,agent,text,ts) VALUES(?,?,?,?)", (task_id, agent, text, time.time()))


async def ask(agent: dict, prompt: str, log_to=None) -> str:
    """Send a prompt to an agent's model and return its reply."""
    if agent.get("use_memory"):
        mem = await recall(prompt)
        if mem:
            if log_to:
                log(log_to, agent["name"], f"🧠 recalled {mem.count(chr(10) + '- ') + 1} memories")
            prompt = f"Relevant memories (from the user's Agent Memory):\n{mem}\n\n---\n\n{prompt}"
    base = (agent["base_url"] or PROVIDERS.get(agent["provider"], "")).rstrip("/")
    if not base:
        raise RuntimeError("Agent has no base URL")
    async with httpx.AsyncClient(timeout=600) as h:
        if agent["provider"] == "anthropic":
            r = await h.post(f"{base}/messages", headers={
                "x-api-key": agent["api_key"], "anthropic-version": "2023-06-01"}, json={
                "model": agent["model"], "max_tokens": 4096, "system": agent["system_prompt"],
                "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            return "".join(b.get("text", "") for b in r.json()["content"])
        msgs = ([{"role": "system", "content": agent["system_prompt"]}] if agent["system_prompt"] else []) + \
               [{"role": "user", "content": prompt}]
        hdr = {"Authorization": f"Bearer {agent['api_key']}"} if agent["api_key"] else {}
        r = await h.post(f"{base}/chat/completions", headers=hdr, json={"model": agent["model"], "messages": msgs})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


async def notify(agent: dict, text: str):
    if agent.get("telegram_token") and agent.get("telegram_chat"):
        try:
            async with httpx.AsyncClient(timeout=30) as h:
                await h.post(f"https://api.telegram.org/bot{agent['telegram_token']}/sendMessage",
                             json={"chat_id": agent["telegram_chat"], "text": text[:4000]})
        except Exception:
            pass


def get_agent(aid):
    with db() as c:
        r = c.execute("SELECT * FROM agents WHERE id=?", (aid,)).fetchone()
    return dict(r) if r else None


def set_task(tid, **kw):
    kw["updated"] = time.time()
    with db() as c:
        c.execute(f"UPDATE tasks SET {','.join(k + '=?' for k in kw)} WHERE id=?", (*kw.values(), tid))


async def run_task(tid: int):
    with db() as c:
        t = dict(c.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone())
    set_task(tid, status="running")
    try:
        a = get_agent(t["agent_id"])
        if not a:
            raise RuntimeError("Agent not found")
        log(tid, a["name"], "▶ started")
        out = await ask(a, t["prompt"], tid)
        log(tid, a["name"], out)
        # Hand-off: a second agent reviews/continues the first agent's work.
        if t["next_agent_id"]:
            b = get_agent(t["next_agent_id"])
            if b:
                log(tid, b["name"], "▶ received hand-off")
                out = await ask(b, f"Task: {t['prompt']}\n\nWork from {a['name']}:\n{out}\n\nReview and improve it.", tid)
                log(tid, b["name"], out)
                a = b
        if a.get("save_memory") and await memorize(f"{t['title']} ({a['name']})", out, "agenthub"):
            log(tid, a["name"], "💾 saved result to memory")
        await notify(a, f"✅ {t['title']}\n\n{out}")
        nxt = time.time() + t["every_minutes"] * 60 if t["every_minutes"] else 0
        set_task(tid, status="scheduled" if nxt else "done", output=out, next_run=nxt)
    except Exception as e:
        log(tid, "system", f"❌ {e}")
        set_task(tid, status="failed", output=str(e))


async def scheduler():
    while True:
        with db() as c:
            due = [r["id"] for r in c.execute(
                "SELECT id FROM tasks WHERE status='scheduled' AND next_run>0 AND next_run<=?", (time.time(),))]
        for tid in due:
            asyncio.create_task(run_task(tid))
        await asyncio.sleep(20)


@asynccontextmanager
async def lifespan(_):
    init_db()
    s = asyncio.create_task(scheduler())
    yield
    s.cancel()


app = FastAPI(title="AgentHub", lifespan=lifespan)


@app.get("/api/providers")
def providers():
    return PROVIDERS


@app.get("/api/agents")
def list_agents():
    with db() as c:
        return [public(r) for r in c.execute("SELECT * FROM agents ORDER BY id")]


@app.post("/api/agents")
def create_agent(a: Agent):
    with db() as c:
        d = a.model_dump()
        cur = c.execute(f"INSERT INTO agents({','.join(d)}) VALUES({','.join('?' * len(d))})", tuple(d.values()))
        return {"id": cur.lastrowid}


@app.put("/api/agents/{aid}")
def update_agent(aid: int, a: Agent):
    d = a.model_dump()
    for k in ("api_key", "telegram_token"):  # keep stored secret when the masked value comes back
        if d[k].startswith("••••"):
            d.pop(k)
    with db() as c:
        c.execute(f"UPDATE agents SET {','.join(k + '=?' for k in d)} WHERE id=?", (*d.values(), aid))
    return {"ok": True}


@app.delete("/api/agents/{aid}")
def delete_agent(aid: int):
    with db() as c:
        c.execute("DELETE FROM agents WHERE id=?", (aid,))
    return {"ok": True}


@app.post("/api/agents/{aid}/chat")
async def chat(aid: int, body: dict):
    a = get_agent(aid)
    if not a:
        raise HTTPException(404, "Agent not found")
    try:
        return {"reply": await ask(a, body.get("message", ""))}
    except Exception as e:
        raise HTTPException(502, str(e))


@app.get("/api/settings")
async def get_settings():
    ok = False
    try:
        async with httpx.AsyncClient(timeout=3) as h:
            ok = (await h.get(f"{memory_url()}/api/stats")).is_success
    except Exception:
        pass
    return {"memory_url": memory_url(), "memory_online": ok}


@app.put("/api/settings")
def put_settings(body: dict):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('memory_url',?)", (body.get("memory_url", MEMORY_URL),))
    return {"ok": True}


@app.get("/api/templates")
def templates():
    with open(os.path.join(HERE, "templates.json"), encoding="utf-8") as f:
        return json.load(f)


@app.get("/api/tasks")
def list_tasks():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM tasks ORDER BY id DESC")]


@app.post("/api/tasks")
async def create_task(t: Task):
    now = time.time()
    with db() as c:
        cur = c.execute("INSERT INTO tasks(title,prompt,agent_id,next_agent_id,every_minutes,created,updated) "
                        "VALUES(?,?,?,?,?,?,?)", (t.title, t.prompt, t.agent_id, t.next_agent_id,
                                                  t.every_minutes, now, now))
    return {"id": cur.lastrowid}


@app.post("/api/tasks/{tid}/run")
async def run(tid: int):
    asyncio.create_task(run_task(tid))
    return {"ok": True}


@app.post("/api/tasks/{tid}/stop")
def stop(tid: int):
    set_task(tid, status="done", next_run=0)
    return {"ok": True}


@app.delete("/api/tasks/{tid}")
def delete_task(tid: int):
    with db() as c:
        c.execute("DELETE FROM tasks WHERE id=?", (tid,))
        c.execute("DELETE FROM logs WHERE task_id=?", (tid,))
    return {"ok": True}


@app.get("/api/tasks/{tid}/logs")
def logs(tid: int):
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM logs WHERE task_id=? ORDER BY id", (tid,))]


app.mount("/static", StaticFiles(directory=os.path.join(HERE, "static")), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(HERE, "static", "index.html"))
