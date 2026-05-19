# supple-sync 배포 가이드 (개인용 · main 단일 운영)

> 개인 사용 기준. main 브랜치 하나에 그대로 푸시 → Railway 자동 배포.

---

## 1. GitHub 저장소 만들기 (5분)

### 1-1. 로컬에서 git 초기화

터미널에서:

```bash
cd ~/Documents/Claude/Projects/supple-sync
git init
git add .
git commit -m "initial: supple-sync Phase 1 scaffold"
git branch -M main
```

### 1-2. GitHub에 빈 저장소 생성

1. https://github.com/new
2. Owner: **Elimmmmmmm**
3. Repository name: **supple-sync**
4. Private 선택
5. "Add a README" 등은 **모두 체크 해제**
6. Create repository

### 1-3. 원격 추가 + 푸시

```bash
git remote add origin https://github.com/Elimmmmmmm/supple-sync.git
git push -u origin main
```

---

## 2. Railway 프로젝트 생성 (10분)

> 개인용이라 단일 환경. 한 프로젝트에 컴포넌트 3개 (Postgres + 백엔드 + 프론트엔드).

### 2-1. 프로젝트 만들기

1. https://railway.com → **New Project** → **Deploy from GitHub repo**
2. `Elimmmmmmm/supple-sync` 선택
3. 프로젝트 이름: `supple-sync`
4. Railway가 자동 생성하는 첫 서비스를 **백엔드** 로 사용
   - **Settings → Service → Source → Root Directory**: `backend`
   - Branch는 `main` 그대로

### 2-2. Postgres 추가

같은 프로젝트 화면에서:
- **+ New** → **Database** → **Add PostgreSQL**

### 2-3. 프론트엔드 서비스 추가

같은 프로젝트 화면에서:
- **+ New** → **GitHub Repo** → `supple-sync` 다시 선택
- **Settings → Service → Source → Root Directory**: `frontend`

### 2-4. 환경 변수 (백엔드 서비스)

백엔드 서비스의 **Variables** 탭에서 입력:

| Key | Value | 비고 |
| --- | --- | --- |
| `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` | Railway 변수 참조 문법 그대로 입력 |
| `JWT_SECRET` | (랜덤 64자) | 터미널에서 `openssl rand -hex 32` 로 생성 |
| `APP_ENV` | `production` | |
| `CORS_ORIGINS` | 프론트엔드 URL | 2-6 끝나면 입력 (예: `https://supple-sync-frontend-production-xxxx.up.railway.app`) |

### 2-5. 환경 변수 (프론트엔드 서비스)

프론트엔드 서비스의 **Variables** 탭에서 입력:

| Key | Value |
| --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | 백엔드 서비스 URL (2-6에서 발급) |

### 2-6. 도메인 발급

백엔드와 프론트엔드 각 서비스의 **Settings → Networking → Public Networking → Generate Domain** 클릭.
- 백엔드 URL 받아서 → 프론트엔드 `NEXT_PUBLIC_API_BASE_URL` 에 입력
- 프론트엔드 URL 받아서 → 백엔드 `CORS_ORIGINS` 에 입력
- 두 서비스 모두 **Redeploy** (Variables 변경 후 재배포 필요)

---

## 3. 첫 검증 시나리오

배포 끝나면 (Build 로그에서 `Application startup complete` 확인):

### 3-1. 백엔드 health check

브라우저에서:

```
https://<backend-url>/health
```

→ `{"status":"ok","version":"0.1.0","env":"production"}` 가 보이면 OK

### 3-2. 시드 임포트 확인

```
https://<backend-url>/ingredients/search?q=비타민D
```

→ `{"items":[{"slug":"vit_d", ...}]}` 가 나오면 성분 시드 임포트 성공

### 3-3. 프론트엔드 진입

```
https://<frontend-url>/
```

→ 랜딩 → 가입 → 온보딩 → 영양제 추가 → 시간표 확인

---

## 4. 자주 막히는 지점 & 해결

### Q1. `DATABASE_URL` psycopg 인식 오류

자동 변환 코드가 `app/core/config.py` 에 들어 있어 일반적으로 그대로 동작합니다.
혹시 안 되면 Railway 변수에서 `DATABASE_URL` 값 앞부분을 `postgresql://` → `postgresql+psycopg://` 로 직접 수정.

### Q2. `pg_trgm` 확장 권한 오류

증상: 마이그레이션이 `CREATE EXTENSION pg_trgm` 에서 실패.

Railway Postgres는 슈퍼유저 권한 기본 제공이라 보통 OK. 안 되면 Railway 의 Postgres → **Data** 탭의 Query 콘솔에서:
```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS citext;
```

### Q3. CORS 오류

증상: 프론트엔드에서 API 호출 시 브라우저 콘솔에 `CORS policy` 에러.

해결: 백엔드 `CORS_ORIGINS` 환경변수에 프론트엔드 URL을 정확히 (https 포함, 끝 슬래시 없이) 입력. 콤마로 여러 개 가능 (`https://aaa.up.railway.app,http://localhost:3000`).

### Q4. 시드가 다시 안 도는 것 같을 때

시드 스크립트는 멱등(upsert)이므로 매 배포마다 다시 돌아도 데이터는 동일. 만약 새 성분/제품을 `seeds/` 파일에 추가하고 푸시했는데 반영이 안 되면, 그건 빌드 캐시일 가능성. **Railway → Deployments → Redeploy** 로 강제 재배포.

---

## 5. 평소 운영 흐름

개인용 단순 흐름:

```
코드 수정 → git add . && git commit -m "..." → git push
→ Railway 가 main 푸시 감지 → 자동 빌드 & 배포 → 끝
```

---

## 6. 체크리스트

- [ ] 1-3 완료 (GitHub 푸시)
- [ ] 2-1 완료 (Railway 프로젝트 생성 + 백엔드 root directory 지정)
- [ ] 2-2 완료 (Postgres 추가)
- [ ] 2-3 완료 (프론트엔드 서비스 추가 + root directory 지정)
- [ ] 2-4 완료 (백엔드 환경변수)
- [ ] 2-5 완료 (프론트엔드 환경변수)
- [ ] 2-6 완료 (도메인 발급 + CORS_ORIGINS 입력 후 재배포)
- [ ] 3-1 health 확인
- [ ] 3-2 시드 확인
- [ ] 3-3 첫 가입 + 시간표 생성 확인
