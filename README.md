# 🌿 Grassy

A personal garden management app for tracking plants, care events, and groups.  
Built for plant lovers who want a simple, local-first tool — no cloud accounts, no subscriptions.

---

## Features

- 🌱 **Plant catalog** — add plants with custom care info (watering schedule, soil type, notes, etc.)
- 📅 **Event log** — track care history per plant: watered, repotted, sprouted, bloomed, died, and more
- 🗂️ **Groups** — organize plants into labeled, color-coded groups
- 📤 **CSV import** — bulk-import plants from spreadsheets; supports both Russian and English column headers (`культура` / `name`, `группа` / `group`)
- 🖼️ **Media upload** — attach photos to plants
- 📈 **Charts** — care activity visualized over time (Chart.js + Luxon)
- 🐳 **Docker Compose** — one command to run the full stack locally

---

## Tech Stack

| Layer | Stack |
|---|---|
| Backend | Python, FastAPI, SQLModel, async SQLAlchemy |
| Database | SQLite (dev) |
| Frontend | Alpine.js, Tailwind CSS, Chart.js, Luxon, Lucide icons |
| Agent | Python |
| Infrastructure | Docker, Docker Compose, Nginx |

---

## Getting Started

```bash
git clone https://github.com/ChimuckEz/grassy.git
cd grassy
docker compose up --build
```

App will be available at `http://localhost`.  
API docs (Swagger) at `http://localhost/api/docs`.

---

## Roadmap

**UI & UX**
- [ ] Add plants manually via UI form (currently import via CSV only)
- [ ] Dark / light theme toggle
- [ ] Plant search and filtering by group, status, or care type
- [ ] Mobile-friendly responsive layout

**Data & Sharing**
- [ ] Export collection in multiple formats (JSON, CSV, PDF)
- [ ] Shareable plant cards — generate a link to share a plant profile with other users
- [ ] User authentication — multi-user support with personal collections

**Notifications & Integrations**
- [ ] Care reminders / notifications (watering schedule alerts)
- [ ] Messenger integrations — receive reminders and interact with your garden via Telegram, WhatsApp, or other messaging platforms

**Internationalization**
- [ ] i18n support — localization for multiple languages (EN, RU, and more)

---

## Project Status

🚧 Work in progress. Core backend is functional; frontend and agent modules are in active development.
