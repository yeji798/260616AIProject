# 어린이 예술 성장 로드맵 서비스

*2026년 1학기 생성형AI활용 수업 팀프로젝트 - 빈센트 반 지우*

아이의 나이와 성장 단계에 맞는 미술 전시·교육·체험·공모전을 추천하는 Django 웹 서비스입니다.

## 주요 기능

- **맞춤 추천**: 자녀 나이와 현재 로드맵 단계에 맞는 프로그램을 홈 화면에 표시
- **성장 로드맵**: 5단계(전시 관람 → 이론 학습 → 체험 활동 → 공모전 도전 → 심화 프로젝트)
- **카테고리 및 검색**: 전시·교육·체험·공모전별 목록, 프로그램명·장소 검색
- **프로그램 상세**: 대상 연령, D-day, 집에서의 거리, 공식 사이트 링크 확인
- **찜과 신청**: 관심 프로그램 저장, 신청 및 취소
- **마이페이지**: 프로필 수정, 신청 내역, 알림 설정
- **관리자 기능**: 엑셀 파일 일괄 등록, 공공데이터 API로 어린이 미술 프로그램 수집

## 기술 스택

- Python 3.14, Django 6
- SQLite
- Django 템플릿, Pretendard, Font Awesome
- 카카오 로컬 API(주소 → 좌표 변환), 공공데이터포털 API
- 패키지 관리: [uv](https://docs.astral.sh/uv/)

## 실행 방법

`.env.example`을 복사해 `.env` 파일을 만들고 값을 채웁니다. `.env`는 저장소에 올리지 않습니다.

- `SECRET_KEY`: Django 비밀 키 (긴 임의의 문자열)
- `KAKAO_REST_API_KEY`: 카카오 로컬 API 키 (없으면 거리 계산용 좌표를 만들지 않음)
- `PUBLIC_DATA_API_KEY`: 공공데이터포털 인증키 (없으면 API 수집 불가)

DB는 저장소에 없으며, 아래 `migrate` 명령으로 빈 DB가 만들어집니다.

```bash
uv sync
uv run --with requests --with openpyxl python manage.py migrate
uv run --with requests --with openpyxl python manage.py runserver
```

브라우저에서 http://127.0.0.1:8000/ 에 접속합니다.

관리자 페이지(http://127.0.0.1:8000/admin/)를 사용하려면 계정을 먼저 만듭니다.

```bash
uv run --with requests --with openpyxl python manage.py createsuperuser
```

## 프로젝트 구조

```
config/      Django 설정, URL 매핑
main/        모델, 뷰, 관리자 기능
templates/   화면 템플릿
static/      정적 이미지
media/       업로드한 프로그램 이미지
```

## 참고

- 로그인 기능은 없으며, 1번 사용자 프로필(`id=1`)을 기준으로 동작합니다.
- 개발용 설정(`DEBUG = True`)이므로 그대로 배포하면 안 됩니다.
