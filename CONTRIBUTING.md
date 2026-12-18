# Contributing to AgentHub

Thanks for helping build the open-source home for AI teams! 🎉

## Ways to help
- 🐛 **Report bugs:** steps to reproduce, OS, Python version, and which provider.
- 💡 **Suggest features:** describe the problem it solves.
- 🧑‍💻 **Write code:** pick something from the [roadmap](README.md#-roadmap--good-first-issues).
- 🌍 **Translate**, 📝 **improve docs**, 🎨 **design** — all welcome.

## Dev setup
```bash
git clone https://github.com/<your-username>/Agent.Hub.git
cd Agent.Hub
pip install -r requirements.txt
uvicorn app:app --reload
```
Backend: `app.py` (FastAPI + SQLite). Frontend: `static/index.html` (vanilla JS, no build step).

## Pull request checklist
- [ ] One feature or fix per PR
- [ ] No frontend frameworks or build tools — keep it hackable
- [ ] Tested locally (a free Ollama model is fine for testing)
- [ ] Screenshot for UI changes
- [ ] Never commit API keys or `.db` files

## Before something big
Open an issue first so we agree on the approach.

## Code of conduct
Be kind, be constructive, assume good intent.
