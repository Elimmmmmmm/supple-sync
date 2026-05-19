# supple-sync

영양제 성분 상호작용을 고려한 개인 복용 시간표 자동 생성 서비스.

## 스택

- **Frontend**: Next.js 14 (App Router) + TypeScript + Tailwind + shadcn/ui
- **Backend**: FastAPI + SQLAlchemy 2.0 + Alembic
- **DB**: PostgreSQL 15 (with pg_trgm)
- **Auth**: argon2 + JWT (NextAuth on the client)
- **Deployment**: Railway (dev/main 두 서비스)

## 폴더 구조

```
supple-sync/
├── backend/        # FastAPI
├── frontend/       # Next.js
├── docker-compose.yml
└── docs/           # 추가 문서 (와이어프레임, 알고리즘 등)
```

상세 기획은 `hwajeong-dev/docs/supple-sync/` 참고.

## 로컬 개발

### 1) 사전 준비

- Python 3.11+
- Node 20+
- Docker (선택, Postgres 로컬 띄울 때)

### 2) 백엔드

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
# .env 편집

# DB 띄우기 (docker compose 사용)
docker compose -f ../docker-compose.yml up -d db

# 마이그레이션 + 시드
alembic upgrade head
python -m app.scripts.seed_ingredients

# 개발 서버
uvicorn app.main:app --reload --port 8000
```

### 3) 프론트

```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

http://localhost:3000

## 배포

`main` 브랜치는 Railway production 서비스에, `dev` 브랜치는 Railway dev 서비스에 자동 배포됩니다.
환경 변수는 Railway 콘솔에서 관리.

## 라이선스

비공개. 개발 단계.
