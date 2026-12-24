# CommentMap

유튜브 댓글에서 서로 반박하는 의견을 찾아 보여주는 서비스. FastAPI + PostgreSQL + 워커 + Next.js.

- 전체 실행: `docker compose up --build` → http://localhost:3000
- 백엔드 검사(`backend/`): `ruff check app evals tests && pytest -q && python -m evals.structure`. 테스트에는 `commentmap_test` DB가 필요하다.
- 프론트 검사(`frontend/`): `npm run lint && npm run typecheck && npm test && npm run build`

## 규칙
- API 스키마를 바꾸면 `python scripts/export_openapi.py > ../frontend/openapi.json` 뒤에 `npm run gen:api`.
- 모델을 바꾸면 `alembic revision --autogenerate`로 마이그레이션을 만든다.
- LLM 호출은 `analyzer/claude_client.py`의 `ask_claude`만 쓴다. 비용 기록과 상한이 여기에 걸려 있다.
- `app/`의 API 경로에서 `analyzer`, `collector`를 import하지 않는다. API 이미지에는 그 의존성이 없다.
- `evals/baseline.json`은 품질이 좋아졌을 때만 갱신한다.
- 화면을 고치기 전에 docs/decisions.md 6~8번을 읽는다. 색은 입장을 나타낼 때만 쓴다.
- 화면 테스트는 앱을 띄운 뒤 `npm run e2e`.
- 입장 색은 `frontend/lib/palette.ts`에서만 정한다. 화면에 색 값을 직접 적지 않는다.
