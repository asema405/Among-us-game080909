# Shadow Station — этап 1 (лобби)

Запуск (3 терминала):

1. База:      docker compose up -d
2. Backend:   cd backend && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
3. Frontend:  cd frontend && npm install && npm run dev

Откройте http://localhost:5173
