# PoE Crafting Engine

Optimal crafting path solver for Path of Exile using Markov Decision Processes.

## Structure

```
poe-crafting/
├── backend/             # FastAPI backend
│   ├── app/             # API routes and schemas
│   └── poe_engine/      # MDP solver
├── frontend/            # Next.js frontend
│   └── src/
│       ├── app/         # Pages
│       ├── components/  # React components
│       └── lib/         # API client, types
├── docker-compose.yml       # Production
└── docker-compose.dev.yml   # Development (hot reload)
```

## Quick Start

### Development (with hot reload)

```bash
docker-compose -f docker-compose.dev.yml up
```

- Frontend: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Production

```bash
docker-compose up --build
```

## API Endpoints

- `GET /api/craft/mods/{item_base_id}` - List available modifiers
- `POST /api/craft/solve` - Solve for optimal crafting path

### Example Request

```bash
curl -X POST http://localhost:8000/api/craft/solve \
  -H "Content-Type: application/json" \
  -d '{
    "item_base_id": "20",
    "wanted_mods": [120, 27, 67]
  }'
```

## Running without Docker

### API

```bash
cd api
pip install fastapi uvicorn
uvicorn app.main:app --reload
```

### Frontend

```bash
cd web
npm install
npm run dev
```
