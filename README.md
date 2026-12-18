<div align="center">

<img src="assets/banner.svg" alt="AgentHub" width="100%">

# 🤖 AgentHub

### One dashboard to run your whole AI team.

**Create agents. Give them jobs. Let them hand work to each other — on a schedule, while you sleep.**

[![License: MIT](https://img.shields.io/badge/License-MIT-f59e0b.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-22d3ee.svg)](CONTRIBUTING.md)
[![Good first issues](https://img.shields.io/badge/good%20first%20issues-ready-30a46c.svg)](#-roadmap--good-first-issues)

</div>

---

You've got ChatGPT in one tab, Claude in another, a local Llama in a terminal, and a Telegram bot somewhere. Each one is smart. **None of them work together.**

**AgentHub turns scattered AI tools into a team.** Give each agent a name, a role, a model, and instructions. Then assign tasks on a board, chain agents together (writer → editor, analyst → reviewer), and set jobs to repeat. Results land in your dashboard — and in Telegram if you like.

> 🏠 Self-hosted. Your keys and data stay in one SQLite file on your machine.

## 🚀 Features

| | |
|---|---|
| 🤖 **Agents** | Any model: OpenAI, Anthropic Claude, OpenRouter, Groq, DeepSeek, local **Ollama**, [FreAI](https://github.com/Ironwitchh/Fre.AI), or any OpenAI-compatible API |
| 📋 **Task board** | To Do → Running → Scheduled → Done, with full logs of every step |
| 🔗 **Hand-offs** | Agent A does the work, Agent B reviews and improves it — automatically |
| 🔁 **Schedules** | Repeat any task every N minutes (daily reports, monitoring, digests) |
| 📨 **Telegram** | Each agent can post finished results to a Telegram chat |
| 🧠 **Shared memory** | Connect [Agent Memory](https://github.com/Ironwitchh/Agent-Memory): agents recall your notes before working and save their results for the whole team |
| 💬 **Quick chat** | Talk to any agent directly from the dashboard |
| 🔒 **Private** | API keys are masked in the UI and never leave your server |

## ⚡ Quick start

**With Docker**
```bash
git clone https://github.com/Ironwitchh/Agent.Hub.git
cd Agent.Hub
docker compose up -d
```

**Or with Python 3.10+**
```bash
pip install -r requirements.txt
uvicorn app:app --port 8000
```

Open **http://localhost:8000**, create your first agent, and give it a task.

> 💡 Running Ollama or FreAI on the same machine while AgentHub is in Docker? Set the agent's Base URL to `http://host.docker.internal:11434/v1` (Ollama) or `http://host.docker.internal:8080/api/v1` (FreAI).

## 🧠 Give your team a memory

1. Run [Agent Memory](https://github.com/Ironwitchh/Agent-Memory) (default `http://localhost:8001`)
2. Click **🧠 Memory** in the AgentHub header and check the URL (in Docker: `http://host.docker.internal:8001`)
3. In an agent's settings, tick **Read relevant memories** and/or **Save finished results to memory**

Now your Writer remembers the brand guide, your Analyst remembers last month's numbers, and every finished task becomes knowledge the next agent can use.

## ✨ Ready-made team

Click **✨ Templates** to add a full marketing & content crew in one click:

| Agent | Role |
|---|---|
| 🔭 **Nova** | Influencer Scout — finds, vets and shortlists creators |
| 📊 **Atlas** | Data Analyst — turns campaign numbers into decisions |
| 💻 **Byte** | Developer — builds tools, scripts and automations |
| 🎬 **Reel** | Video Creator — hooks, scripts and storyboards for short video |
| 🔍 **Lens** | Quality Checker — reviews work before it reaches the client |

Try a chain: **Reel** writes a video script → hand off to **Lens** for review. Templates live in `templates.json` — adding a new one is a great first PR!

## 🧠 Example team

| Agent | Model | Job |
|---|---|---|
| ✍️ Writer | Claude | Drafts the weekly newsletter |
| 🔍 Editor | GPT | Reviews the draft (hand-off from Writer) |
| 📊 Analyst | Llama via Ollama (free) | Summarizes yesterday's numbers every 24h → Telegram |

## 🧩 How it works

```
 Browser UI ──▶ FastAPI (app.py) ──▶ Agent A ──hand-off──▶ Agent B ──▶ Telegram
                   │  SQLite                  ▲
                   └─ scheduler (every 20 s) ─┘
```

The whole project is **two files**: `app.py` (~250 lines of Python) and `static/index.html` (vanilla JS, no build step). You can read all of it in one sitting.

## 🗺️ Roadmap & good first issues

AgentHub is brand new — **the perfect moment to shape it.** Comment on an issue (or open one) to claim a task.

**🟢 Good first issues**
- [ ] Cron-style schedules ("every weekday at 08:00")
- [ ] Export a task's logs as Markdown
- [ ] More agent templates in `templates.json` (Researcher, Copywriter, SEO, Support…)
- [ ] Dark/light theme toggle
- [ ] UI translations (i18n)

**🟡 Intermediate**
- [ ] Tools for agents: web search, read URL, run Python
- [ ] Multi-step pipelines (A → B → C → …) with a visual editor
- [ ] Discord, Slack, and WhatsApp notifications
- [ ] Login & multi-user support

**🔴 Big ideas**
- [ ] **Manager agent** that splits a goal into tasks and assigns them to the team
- [ ] MCP server support, so agents can use any MCP tool
- [ ] Cost & token tracking per agent
- [ ] Desktop app and mobile PWA

Got a better idea? [Open an issue](https://github.com/Ironwitchh/Agent.Hub/issues/new).

## 🤝 Contributing

Code, docs, bug reports, translations, design, or a ⭐ — it all helps.

1. Fork & clone
2. `pip install -r requirements.txt && uvicorn app:app --reload`
3. Edit `app.py` or `static/index.html`, refresh, open a PR

See **[CONTRIBUTING.md](CONTRIBUTING.md)**.

## ⚠️ Security note

AgentHub has no login yet. By default Docker binds it to `127.0.0.1` only — don't expose it to the internet until auth lands (it's on the roadmap — want to build it?).

## 📄 License

MIT © 2026 Roni Setiyawan

<div align="center">

**If AgentHub makes your AI tools work as a team, give it a ⭐**

</div>
