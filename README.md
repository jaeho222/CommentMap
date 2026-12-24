# CommentMap

유튜브 댓글을 요약하지 않고, **어떤 의견이 어떤 의견과 부딪치는지** 보여주는 서비스입니다.

![홈 화면](docs/images/home.png)

![분석 결과 화면](docs/images/detail.png)

## 실행

### 필요한 것

| | 예시 화면만 보기 | 새 영상 분석과 예시 자동 갱신 |
|---|---|---|
| Docker Desktop (Windows는 WSL 2) | 필요 | 필요 |
| `YOUTUBE_API_KEY` | | 필요. Google Cloud에서 YouTube Data API v3를 켜고 발급 |
| `ANTHROPIC_API_KEY` | | 필요. Claude 구독과 별개로 API 요금이 나감 |
| 워커 실행 | | 필요. 계속 켜 두어야 갱신됨 |

### 예시 화면만 보기

```bash
docker compose up --build web
```

http://localhost:3000 을 엽니다. 처음 들어 있는 예시 8개는 2026년 8~9월 댓글을 분석한 샘플이고, 이 상태에서는 바뀌지 않습니다.

### 전체 기능 실행

```bash
cp .env.example .env      # Windows 명령 프롬프트: copy .env.example .env
# .env에 키 두 개를 입력
docker compose up --build
```

- 워커가 6시간마다 급상승 검색어에서 최대 2개를 분석해 관심도가 낮은 예시와 바꿉니다. 간격은 `TREND_EVERY_HOURS`로 바꿉니다.
- 하루 LLM 비용이 `DAILY_BUDGET_USD`(기본 1달러)에 닿으면 새 분석을 멈춥니다.
- 워커 이미지에는 PyTorch가 들어 있어 첫 빌드가 오래 걸립니다.
- 갱신 상태는 `docker compose logs worker`로 확인합니다.

실제 API 키를 쓰는 전체 분석은 아직 검증하지 않았습니다. 자동 테스트는 가짜 LLM 응답을 씁니다.

### 공개 배포 전에

- `CLIENT_HASH_SALT`를 무작위 값으로 바꿉니다.
- 30일이 지난 샘플 댓글을 모두 새 분석으로 바꿉니다. ([이유](docs/decisions.md))
- 웹 서버 앞에 `X-Forwarded-For`를 직접 설정하는 프록시를 둡니다. 없으면 사용자별 요청 제한을 우회할 수 있습니다.

## 구조

```mermaid
flowchart LR
  U[브라우저] --> W[Next.js]
  W -->|내부 통신| A[FastAPI]
  A -->|작업 접수 202| P[(PostgreSQL)]
  K[분석 워커] -->|SKIP LOCKED로 작업 집기| P
  K --> T[구글 트렌드]
  K --> Y[YouTube API]
  K --> C[Claude]
  K -->|결과, 호출별 비용| P
```

분석 순서: 댓글 수집 → 의견 추출 → 같은 의견 병합 → 입장 분류 → 관계 판정 → 근거 검증

## 공모전 버전에서 바뀐 점

| | 전 | 지금 |
|---|---|---|
| 분석 요청 | HTTP 요청이 1~2분 대기 | 접수 후 워커가 처리, 재시도와 이어받기 |
| 저장 | 브라우저 localStorage, JSON 파일 | PostgreSQL, Alembic 마이그레이션 |
| LLM 비용 | 제한과 기록 없음 | 호출별 기록, 하루 상한, 같은 요청 재사용 |
| 품질 | 눈으로 확인 | 분석 지표 4개, 화면 동작, 접근성(라이트·다크)을 CI에서 검사 |
| 화면 | 위치가 무작위인 그래프 | 왼쪽 부정, 오른쪽 긍정, 선은 반박 |
| 예시 | 손으로 고른 파일 9개 | 화제를 찾아 분석하고 관심도가 낮은 것부터 자동 교체 |
| 공유 | 없음 | 결과마다 고유 주소와 미리보기 그림 |

## 한계

**의견 병합이 약합니다.** 주장의 81.5%가 댓글 하나에서만 나왔습니다. 의견 병합이 약하다는 신호라서 [평가 문서](docs/evaluation.md)에 원인 가설과 다음 실험을 적어 두었습니다. 설계 이유는 [결정 문서](docs/decisions.md)에 있습니다.

**로그인이 없고, 내 분석은 보완이 필요합니다.** 분석 결과는 DB에 있지만 "내 분석" 목록은 브라우저(localStorage)에만 저장됩니다. 다른 기기에서는 보이지 않고, 브라우저 데이터를 지우면 목록도 사라집니다.

## 만든 사람

공모전 버전(2026년 9월): 김지윤(댓글 수집), 박소연(AI 분석), 전재호(프론트엔드·시각화)

2.0(2026년 12월): 전재호. API·워커·DB 구조, 평가, 화면을 다시 만들었습니다. 개발에 Claude Code를 사용했습니다.
