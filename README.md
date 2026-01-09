# 🍽️ Food Diary API

> **⚠️ 완전 테스트용 + 바이브코딩 주의 ⚠️**

FastAPI 기반의 음식 사진 업로드 및 분석 API 서버입니다.

## 📋 프로젝트 구조

```
food-diary-api/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 애플리케이션 메인
│   ├── api/
│   │   ├── __init__.py
│   │   ├── upload.py        # 이미지 업로드 API
│   │   ├── analyze.py       # EXIF + Kakao + AI 분석 API
│   │   └── compose.py       # 기록 생성 API
│   └── services/
│       ├── __init__.py
│       ├── exif.py          # EXIF 메타데이터 추출
│       ├── kakao_local.py   # Kakao Local API 클라이언트
│       ├── openai_vision.py # OpenAI Vision API 클라이언트
│       ├── openai_menu.py   # OpenAI/Gemini 메뉴 추론
│       ├── rerank.py        # 식당 재정렬 로직
│       ├── meal_time.py     # 식사 시간대 분류
│       ├── record_composer.py # 기록 생성 로직
│       └── review_finder.py # 음식점 리뷰 검색 (Gemini/OpenAI+Tavily)
├── static/
│   └── uploads/             # 업로드된 파일 저장소
├── templates/
│   └── index.html           # 테스트용 웹 페이지
├── .env                     # 환경변수 (git에 포함 안 됨)
├── requirements.txt         # Python 패키지 의존성
├── .gitignore
└── README.md
```

## 🚀 빠른 시작

### 1. 사전 요구사항

- Python 3.8 이상
- pip
- Kakao REST API 키 ([Kakao Developers](https://developers.kakao.com/console) 에서 발급)
- OpenAI API 키 또는 Gemini API 키 (선택)
  - OpenAI: [OpenAI Platform](https://platform.openai.com/api-keys)
  - Gemini: [Google AI Studio](https://aistudio.google.com/apikey)
  - Tavily API 키 (리뷰 검색용, 선택): [Tavily](https://tavily.com)

### 2. 환경변수 설정

프로젝트 루트에 `.env` 파일을 생성하고 다음 내용을 입력하세요:

```bash
# Kakao REST API Key (필수)
KAKAO_REST_API_KEY=your_kakao_rest_api_key_here

# AI 모델 선택 (OpenAI 또는 Gemini)
# OpenAI 사용 시
OPEN_AI_KEY=sk-your_openai_api_key_here
USE_GEMINI=false

# Gemini 사용 시
GEMINI_API_KEY=AIzaSy-your_gemini_api_key_here
USE_GEMINI=true

# 리뷰 검색용 (선택, Gemini 사용 시 불필요)
# OpenAI + Tavily 조합으로 리뷰 검색하려면 필요
TAVILY_API_KEY=tvly-your_tavily_api_key_here
```

**Kakao API 키 발급 방법:**

1. https://developers.kakao.com/console 접속
2. 애플리케이션 추가 (또는 기존 앱 선택)
3. 앱 설정 > 앱 키 > REST API 키 복사
4. `.env` 파일에 붙여넣기

**OpenAI API 키 발급 방법:**

1. https://platform.openai.com/api-keys 접속
2. "Create new secret key" 클릭
3. 생성된 키 복사 (한 번만 표시됨)
4. `.env` 파일에 붙여넣기

**Gemini API 키 발급 방법:**

1. https://aistudio.google.com/apikey 접속
2. "Create API Key" 클릭
3. 생성된 키 복사
4. `.env` 파일에 붙여넣기
5. `USE_GEMINI=true` 설정

**Tavily API 키 발급 방법 (리뷰 검색용, 선택):**

1. https://tavily.com 접속
2. "Get API Key" 클릭
3. 이메일로 가입 (무료 플랜: 월 1,000회)
4. API 키 복사
5. `.env` 파일에 붙여넣기

**모델 선택 가이드:**

- **Gemini 추천**: Google Search 내장, 비용 저렴, 리뷰 검색 자동 지원
- **OpenAI**: 더 정확한 분석, Tavily와 조합 시 리뷰 검색 가능

### 3. 설치 및 실행

#### (1) 가상환경 생성 및 활성화

**macOS/Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

#### (2) 의존성 패키지 설치

```bash
pip install -r requirements.txt
```

#### (3) 환경변수 확인

`.env` 파일이 제대로 설정되었는지 확인:

```bash
cat .env
# KAKAO_REST_API_KEY=your_key_here
```

#### (4) 서버 실행

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

서버가 실행되면 다음 주소로 접속할 수 있습니다:

- **테스트 페이지**: http://localhost:8000
- **API 문서 (Swagger)**: http://localhost:8000/docs
- **API 문서 (ReDoc)**: http://localhost:8000/redoc

**⚠️ 주의:**

- Kakao API 키가 없으면 주소/식당 정보는 조회되지 않지만, EXIF 추출은 정상 작동합니다.
- AI API 키(OpenAI 또는 Gemini)가 없으면 AI 음식 분석/메뉴 추론은 생략되지만, 거리 기반 식당 추천은 정상 작동합니다.
- 리뷰 검색 기능:
  - Gemini 사용 시: 자동 지원 (Google Search 내장)
  - OpenAI 사용 시: Tavily API 키 필요

## 📡 API 엔드포인트

### 1. GET `/`

- **설명**: 이미지 업로드 & EXIF 분석 테스트 페이지 반환
- **응답**: HTML 페이지

### 2. POST `/api/upload`

- **설명**: 이미지 파일 업로드 (EXIF 분석 없음)
- **Content-Type**: `multipart/form-data`
- **파라미터**:
  - `image` (file, required): 업로드할 이미지 파일
- **허용 형식**: jpg, jpeg, png, gif, bmp, webp
- **응답 예시**:

```json
{
  "filename": "a1b2c3d4-e5f6-7890-abcd-ef1234567890.jpg",
  "url": "/static/uploads/a1b2c3d4-e5f6-7890-abcd-ef1234567890.jpg",
  "original_filename": "my_photo.jpg"
}
```

### 3. POST `/api/analyze/exif`

- **설명**: 이미지 파일 업로드 및 EXIF 메타데이터 추출
- **Content-Type**: `multipart/form-data`
- **파라미터**:
  - `image` (file, required): 업로드할 이미지 파일
- **허용 형식**: jpg, jpeg, png, gif, bmp, webp
- **응답 예시**:

```json
{
  "filename": "a1b2c3d4-e5f6-7890-abcd-ef1234567890.jpg",
  "url": "/static/uploads/a1b2c3d4-e5f6-7890-abcd-ef1234567890.jpg",
  "original_filename": "IMG_1234.jpg",
  "exif": {
    "taken_at": "2024-01-15T14:30:25",
    "lat": 37.5665,
    "lng": 126.978,
    "raw": {
      "Make": "Apple",
      "Model": "iPhone 15 Pro",
      "DateTimeOriginal": "2024:01:15 14:30:25",
      "FocalLength": 24.0,
      "ISO": 100
    }
  }
}
```

**EXIF 필드 설명**:

- `taken_at`: 촬영 시간 (ISO8601 형식), EXIF 없으면 `null`
- `lat`: 위도 (십진수), GPS 데이터 없으면 `null`
- `lng`: 경도 (십진수), GPS 데이터 없으면 `null`
- `raw`: 주요 EXIF 태그 정보 (디버깅용)

### 4. POST `/api/analyze/place` ⭐ 메인 기능

- **설명**: 이미지 파일 업로드 + EXIF 추출 + Kakao API로 주소 및 주변 음식점 조회 + AI 기반 재정렬
- **Content-Type**: `multipart/form-data`
- **파라미터**:
  - `image` (file, required): 업로드할 이미지 파일
  - `radius_m` (query, optional): 검색 반경(미터), 기본 150m, 범위 10~20000
  - `size` (query, optional): 음식점 결과 개수, 기본 15개, 범위 1~15
  - `rerank_threshold` (query, optional): AI 재정렬 최소 후보 개수, 기본 5개, 범위 1~15
  - `force_rerank` (query, optional): 강제로 AI 재정렬 실행, 기본 false
  - `skip_ai` (query, optional): AI 분석 생략 (비용 절감), 기본 false
  - `enable_menu` (query, optional): 메뉴 추론 활성화 (비용 발생), 기본 false
  - `menu_top_k` (query, optional): 메뉴 후보 개수, 기본 5개, 범위 1~10
- **허용 형식**: jpg, jpeg, png, gif, bmp, webp
- **응답 예시**:

```json
{
  "filename": "uuid.jpg",
  "url": "/static/uploads/uuid.jpg",
  "original_filename": "IMG_1234.jpg",
  "exif": {
    "taken_at": "2024-01-15T14:30:25",
    "lat": 37.5665,
    "lng": 126.9780,
    "raw": {...}
  },
  "meal_time": {
    "meal_time": "lunch",
    "label_ko": "점심",
    "confidence": 0.95,
    "rule": "11:00–14:59 => 점심",
    "local_time": "2024-01-15T14:30:25+09:00"
  },
  "kakao": {
    "address": {
      "address_name": "서울 중구 명동2가 54-33",
      "road_address_name": "서울 중구 명동8길 27",
      "region_1depth": "서울",
      "region_2depth": "중구",
      "region_3depth": "명동2가"
    },
    "restaurant_candidates": [...],
    "kakao_error": null
  },
  "food_inference": {
    "food_category": "한식",
    "dish_keywords": ["국밥", "해장국", "뚝배기"],
    "is_drink_or_bar": false,
    "confidence": 0.85,
    "short_summary": "얼큰한 국물 요리",
    "error": null
  },
  "prediction": {
    "predicted_place": {
      "id": "12345678",
      "place_url": "https://place.map.kakao.com/12345678",
      "name": "맛있는 국밥집",
      "category_name": "음식점 > 한식 > 국밥",
      "distance": 45,
      "address_name": "서울 중구 명동2가 54-33",
      "road_address_name": "서울 중구 명동8길 27",
      "phone": "02-1234-5678",
      "rerank_score": 365.0
    },
    "restaurant_candidates_reranked": [
      {
        "name": "맛있는 국밥집",
        "rerank_score": 365.0,
        "distance": 45,
        ...
      },
      {
        "name": "다른 식당",
        "rerank_score": 150.0,
        "distance": 50,
        ...
      }
    ]
  },
  "menu_inference": {
    "menu_candidates": [
      {"name": "해장국", "confidence": 0.75},
      {"name": "선지국밥", "confidence": 0.65},
      {"name": "순대국", "confidence": 0.58}
    ],
    "detected_items": ["국밥", "반찬", "김치"],
    "confidence_overall": 0.70,
    "note": "이미지 기반 추정이며 확실치 않을 수 있음",
    "error": null
  }
}
```

**필드 설명**:

- `meal_time`: 촬영 시간 기반 식사 시간대 분류 (taken_at 없으면 `null`)
  - `meal_time`: 시간대 코드 (breakfast|lunch|snack|dinner|late_night)
  - `label_ko`: 한글 라벨 (아침|점심|간식|저녁|야식)
  - `confidence`: 분류 확신도 (0.7-1.0, 중앙에 가까울수록 높음)
  - `rule`: 적용된 규칙 (예: "11:00–14:59 => 점심")
  - `local_time`: 로컬 시간 (ISO 8601)
- `kakao.address`: 촬영 장소의 주소 정보 (GPS 없으면 `null`)
- `kakao.restaurant_candidates`: 주변 음식점 원본 리스트 (거리순)
- `food_inference`: OpenAI Vision으로 분석한 음식 정보 (skip_ai=false 시)
- `menu_inference`: OpenAI Vision으로 추론한 메뉴 정보 (enable_menu=true 시, 없으면 `null`)
  - `menu_candidates`: 메뉴 후보 리스트 (name, confidence)
  - `detected_items`: 사진에서 보이는 음식/음료 항목들
  - `confidence_overall`: 전체 추론 확신도 (0.0-1.0)
  - `note`: 주의사항 (예: "이미지 기반 추정이며 확실치 않을 수 있음")
  - `error`: 메뉴 추론 오류 정보 (`null`이면 정상)
  - `food_category`: 음식 카테고리 (한식|중식|일식|양식|카페|디저트|술집|분식|기타)
  - `dish_keywords`: 음식 특징 키워드 3-8개
  - `is_drink_or_bar`: 술/주류 관련 여부
  - `confidence`: 분석 확신도 (0.0-1.0)
  - `short_summary`: 한 문장 요약
  - `error`: AI 분석 오류 정보 (`null`이면 정상)
- `prediction.predicted_place`: **최종 추천 식당** (AI+거리 기반 1순위)
- `prediction.restaurant_candidates_reranked`: 재정렬된 전체 리스트 (점수 포함)
  - `rerank_score`: 재정렬 점수 (높을수록 추천도 높음)

**케이스별 동작**:

1. **GPS 없음 (스크린샷 등)**:

```json
{
  "exif": { "lat": null, "lng": null },
  "kakao": { "address": null, "restaurant_candidates": [] },
  "food_inference": null,
  "prediction": {
    "predicted_place": null,
    "restaurant_candidates_reranked": []
  }
}
```

2. **후보 적음 (< rerank_threshold)**:

```json
{
  "kakao": { "restaurant_candidates": [3개] },
  "food_inference": null,
  "prediction": {
    "predicted_place": {...},  // 거리 기준 1순위
    "restaurant_candidates_reranked": [...]  // 거리순 정렬
  }
}
```

3. **AI 재정렬 성공** (후보 많음 + OpenAI 정상):

```json
{
  "food_inference": { "food_category": "한식", ... },
  "prediction": {
    "predicted_place": {...},  // AI+거리 기준 1순위 (rerank_score 포함)
    "restaurant_candidates_reranked": [...]  // 점수순 정렬
  }
}
```

4. **OpenAI 오류** (후보 많지만 AI 실패):

```json
{
  "food_inference": {
    "error": { "type": "missing_api_key", "message": "..." }
  },
  "prediction": {
    "predicted_place": {...},  // 거리 기준 1순위로 폴백
    "restaurant_candidates_reranked": [...]
  }
}
```

### 5. POST `/api/analyze/ai_rerank` ⭐ 비용 절감 기능

- **설명**: 이미 업로드된 이미지에 대해 AI 재정렬만 수행 (업로드 없이 AI 분석만)
- **파라미터**:
  - `filename` (query, required): 이미 업로드된 파일명 (UUID 포함)
  - `rerank_threshold` (query, optional): AI 재정렬 최소 후보 개수, 기본 5개
- **응답 예시**:

```json
{
  "food_inference": {
    "food_category": "한식",
    "dish_keywords": ["국밥", "해장국"],
    "confidence": 0.85,
    "short_summary": "얼큰한 국물 요리"
  },
  "prediction": {
    "predicted_place": {...},
    "restaurant_candidates_reranked": [...]
  }
}
```

**사용 시나리오**:

- 첫 업로드 시 `skip_ai=true`로 빠르게 거리순 결과만 받음
- "AI 추천" 탭 클릭 시 이 엔드포인트로 AI 분석만 추가 수행
- 업로드 없이 AI 분석만 하므로 빠르고 효율적

### 6. GET `/static/uploads/{filename}`

- **설명**: 업로드된 이미지 파일 조회
- **응답**: 이미지 파일

### 7. GET `/api/analyze/reviews` ⭐ 신규

- **설명**: 음식점에 대한 실제 리뷰를 검색하여 좋은 점/아쉬운 점 추출
- **파라미터**:
  - `place_name` (query, required): 음식점 이름
  - `location` (query, required): 음식점 주소
  - `category` (query, optional): 음식점 카테고리
- **응답 예시**:

```json
{
  "good_reviews": [
    "국물이 얼큰하고 진해요",
    "고기 양이 푸짐해요",
    "뚝배기로 나와서 따뜻해요"
  ],
  "bad_reviews": ["주차가 어려워요", "점심 시간에는 웨이팅 있어요"],
  "error": null
}
```

**작동 방식:**

- `USE_GEMINI=true`: Gemini 2.0 Flash + Google Search (자동)
- `USE_GEMINI=false`: OpenAI + Tavily (TAVILY_API_KEY 필요)

### 8. GET `/health`

- **설명**: 서버 상태 확인
- **응답**: `{"status": "ok"}`

### 9. POST `/api/compose/record` ⭐ 기록 생성

- **설명**: 질문 2개 답변으로 기록 카드 생성
- **Content-Type**: `application/json`
- **파라미터**:
  - `place` (object, optional): 선택된 식당 정보
  - `address` (object, optional): 주소 정보
  - `taken_at` (string, optional): 촬영 시간 (ISO 8601)
  - `meal_time` (object, optional): 식사 시간대 정보
  - `food_inference` (object, optional): AI 음식 추론 결과
  - `user_answers` (object, required):
    - `good` (string, required): 좋았던 점 (한 줄)
    - `bad` (string, optional): 아쉬운 점/메모 (한 줄, 선택)
- **요청 예시**:

```json
{
  "place": {
    "name": "또순이네 양평동점",
    "category_name": "음식점 > 한식 > 국밥"
  },
  "address": {
    "road_address_name": "서울 영등포구 국회대로 10"
  },
  "meal_time": {
    "meal_time": "lunch",
    "label_ko": "점심"
  },
  "user_answers": {
    "good": "얼큰한 국물에 고기가 실했어요",
    "bad": "좀 짰어요"
  }
}
```

- **응답 예시**:

```json
{
  "record": {
    "title": "점심 - 또순이네 양평동점",
    "one_line": "얼큰한 국물과 넉넉한 고기가 든 든든한 점심 한 끼",
    "tags": ["점심", "국밥", "한식", "혼밥", "재방문의사"],
    "good": "얼큰한 국물에 고기가 실해서 든든하고 맛있었습니다.",
    "bad": "국물이 조금 짠 편이었지만 밥 말아먹기엔 괜찮았어요.",
    "summary_bullets": [
      "얼큰한 국물이 해장에 딱",
      "고기가 실하고 양이 넉넉함",
      "국물이 약간 짠 편"
    ],
    "share_caption": "점심으로 또순이네에 다녀왔어요. 얼큰한 국물에 고기가 실해서 든든한 한 끼였습니다. 다음에 또 올게요!"
  },
  "error": null
}
```

**필드 설명**:

- `record.title`: 기록 제목 (식사 시간대 + 장소명)
- `record.one_line`: 한 줄 요약 (감정/느낌 중심)
- `record.tags`: 재사용 가능한 짧은 키워드 3-8개
- `record.good`: 좋았던 점 (사용자 답변을 다듬어서 자연스럽게)
- `record.bad`: 아쉬운 점 (사용자 답변을 다듬어서 완곡하게)
- `record.summary_bullets`: 핵심 요약 3개 이내
- `record.share_caption`: 인스타/카톡 공유용 2~3문장

**OpenAI 키가 없을 때**:

- 룰 기반으로 최소 기록 생성
- `error` 필드에 AI 실패 메시지 포함

## 🧪 테스트 방법

### 1. 웹 브라우저로 테스트 (추천)

1. 브라우저에서 http://localhost:8000 접속
2. **음식 사진** (GPS 정보 포함) 업로드 - 스마트폰으로 찍은 사진 추천
3. "업로드" 버튼 클릭
4. 결과 확인

**표시 정보**:

- 📍 **촬영 장소**: 도로명 주소, 지번 주소, GPS 좌표
- ⏰ **식사 시간대**: 촬영 시간 기반 자동 분류 (아침/브런치/점심/간식/저녁/야식)
- 🍴 **주변 음식점**: 거리순 정렬 (기본 탭)
- 🤖 **AI 추천**: AI+거리 기반 재정렬 (AI 추천 탭 클릭 시)
  - 음식 분석: 카테고리, 키워드, 요약, 확신도
  - 최종 추천 식당: AI+거리 기반 1순위 (점수 포함)
  - 재정렬 리스트: 점수순 정렬
- 🍔 **메뉴 추론** (체크박스 ON 시):
  - 사진에서 보이는 메뉴 후보 3~5개 (버튼 클릭 선택)
  - 직접 입력 옵션
  - 선택된 메뉴는 기록 생성 시 자동 반영
  - Gemini 사용 시: 음식점 정보 기반 정확한 메뉴 추론
  - OpenAI 사용 시: 이미지 기반 메뉴 추론
- 💬 **다른 사람들의 평가** (신규):
  - 음식점 클릭 시 자동으로 리뷰 검색
  - 좋은 점 / 아쉬운 점 자동 추출
  - 클릭하면 입력창에 자동 입력
- 📸 **EXIF 데이터**: 촬영 시간, GPS 좌표, 카메라 정보 등
- ✍️ **질문 2개로 기록 완성**:
  - Q1: 좋았던 점은? (필수)
  - Q2: 아쉬운 점/메모 (선택)
  - "요약 생성" 클릭 → 예쁜 기록 카드 자동 생성

**비용 절감 전략**:

- 업로드 시 AI 호출 안 함 (거리순 탭 먼저 표시)
- AI 추천 탭 클릭 시에만 AI Vision 호출
- 메뉴 추론은 기본 OFF (체크박스로 필요할 때만 ON)
- 리뷰 검색은 음식점 클릭 시에만 실행
- Gemini 사용 시: Google Search 내장으로 별도 검색 API 비용 없음
- 개발 중 약 70~80% 비용 절감 효과

**meal_time 분류 규칙** (규칙 기반, LLM 사용 안 함):

- 05:00–10:59 → 아침 (breakfast)
- 11:00–14:59 → 점심 (lunch)
- 15:00–17:29 → 간식 (snack)
- 17:30–21:59 → 저녁 (dinner)
- 22:00–04:59 → 야식 (late_night)
- **confidence**: 구간 중앙에 가까울수록 높음 (0.7~1.0)

### 2. curl로 테스트

#### 기본 업로드 (EXIF 없음)

```bash
curl -X POST "http://localhost:8000/api/upload" \
  -F "image=@/path/to/your/image.jpg"
```

#### EXIF만 분석

```bash
curl -X POST "http://localhost:8000/api/analyze/exif" \
  -F "image=@/path/to/your/image.jpg"
```

#### 장소 분석 (EXIF + Kakao) ⭐ 추천

```bash
# 기본 설정 (반경 150m, 최대 15개, AI 생략으로 빠른 응답)
curl -X POST "http://localhost:8000/api/analyze/place?skip_ai=true" \
  -F "image=@/path/to/your/photo.jpg"

# 반경 500m, 최대 10개
curl -X POST "http://localhost:8000/api/analyze/place?radius_m=500&size=10&skip_ai=true" \
  -F "image=@/path/to/your/photo.jpg"

# AI 재정렬 포함 (비용 발생, 후보 5개 이상일 때만)
curl -X POST "http://localhost:8000/api/analyze/place?rerank_threshold=5" \
  -F "image=@/path/to/your/photo.jpg"

# 강제로 AI 재정렬 (후보가 적어도 실행)
curl -X POST "http://localhost:8000/api/analyze/place?force_rerank=true" \
  -F "image=@/path/to/your/photo.jpg"

# 메뉴 추론 포함 (비용 발생)
curl -X POST "http://localhost:8000/api/analyze/place?enable_menu=true&menu_top_k=5" \
  -F "image=@/path/to/your/photo.jpg"
```

#### AI 재정렬만 수행 (업로드된 파일에 대해)

```bash
# 이미 업로드된 파일에 대해 AI 분석만 수행
curl -X POST "http://localhost:8000/api/analyze/ai_rerank?filename=abc123-uuid.jpg&rerank_threshold=5"
```

**파라미터 설명**:

- `radius_m`: 검색 반경(미터), 기본 150m, 범위 10~20000
- `size`: 음식점 후보 개수, 기본 15개, 범위 1~15
- `rerank_threshold`: AI 재정렬 최소 후보 개수, 기본 5개, 범위 1~15 (비용 절약)
- `skip_ai`: AI 분석 생략 (기본 false, true 시 비용 절감)
- `force_rerank`: 강제로 AI 재정렬 (기본 false, true 시 후보 적어도 실행)
- `enable_menu`: 메뉴 추론 활성화 (기본 false, true 시 비용 발생)
- `menu_top_k`: 메뉴 후보 개수, 기본 5개, 범위 1~10

#### 기록 생성 (질문 2개로 예쁜 카드 만들기) ⭐ 신규

```bash
curl -X POST "http://localhost:8000/api/compose/record" \
  -H "Content-Type: application/json" \
  -d '{
    "place": {
      "name": "또순이네 양평동점",
      "category_name": "음식점 > 한식 > 국밥"
    },
    "address": {
      "road_address_name": "서울 영등포구 국회대로 10"
    },
    "meal_time": {
      "meal_time": "lunch",
      "label_ko": "점심"
    },
    "menu_name": "선지국밥",
    "user_answers": {
      "good": "얼큰한 국물에 고기가 실했어요",
      "bad": "좀 짰어요"
    }
  }'
```

**응답 예시**:

- `record.title`: "점심 - 또순이네 양평동점 (선지국밥)"
- `record.one_line`: "얼큰한 선지국밥으로 든든한 점심 한 끼"
- `record.tags`: ["점심", "국밥", "한식", "혼밥", "재방문의사"]
- `record.share_caption`: 인스타/카톡 공유용 캡션
- `force_rerank`: 강제로 AI 재정렬, 기본 false

**응답 예시** (AI 재정렬 성공):

```json
{
  "filename": "uuid.jpg",
  "exif": { "lat": 37.5665, "lng": 126.9780, ... },
  "kakao": {
    "address": { "address_name": "서울 중구 명동2가 54-33", ... },
    "restaurant_candidates": [...]
  },
  "food_inference": {
    "food_category": "한식",
    "dish_keywords": ["국밥", "해장국", "뚝배기"],
    "confidence": 0.85,
    "short_summary": "얼큰한 국물 요리"
  },
  "prediction": {
    "predicted_place": {
      "name": "맛있는 국밥집",
      "distance": 45,
      "category_name": "음식점 > 한식 > 국밥",
      "rerank_score": 365.0,
      "place_url": "https://place.map.kakao.com/12345678"
    },
    "restaurant_candidates_reranked": [...]
  }
}
```

**GPS가 없는 경우**:

```json
{
  "exif": { "lat": null, "lng": null },
  "kakao": {
    "address": null,
    "restaurant_candidates": []
  }
}
```

## 🛠️ 개발 정보

### 주요 기능

- ✅ 이미지 파일 업로드 (UUID 기반 고유 파일명 생성)
- ✅ 업로드된 파일 정적 서빙
- ✅ **EXIF 메타데이터 추출** (촬영시간, GPS 좌표)
- ✅ **Kakao Local API 연동**
  - GPS 좌표 → 주소 변환 (지번/도로명)
  - 주변 음식점 검색 (거리순, 카테고리별)
- ✅ **OpenAI Vision API 음식 분석** ⭐ NEW
  - 음식 카테고리 자동 판별 (한식/중식/일식 등)
  - 음식 특징 키워드 추출 (국밥, 파스타 등)
  - 확신도 기반 분석
- ✅ **AI 기반 식당 재정렬** ⭐ NEW
  - 음식 분석 결과 + 거리를 결합한 점수 시스템
  - 키워드 매칭 우선 (+180점)
  - 카테고리 매칭 (+120~160점)
  - 결정론적 재정렬 (일관된 결과)
- ✅ **AI 재정렬 최적화** ⭐ NEW
  - `POST /api/analyze/ai_rerank` 엔드포인트로 업로드 없이 AI 분석만 수행
  - 첫 로드는 빠르게, AI는 필요할 때만
  - 약 70~80% 비용 절감
- ✅ DMS 좌표를 십진수로 자동 변환
- ✅ iPhone/Android 호환 (DateTimeOriginal, GPSInfo 등)
- ✅ 우아한 예외 처리 (EXIF/Kakao/OpenAI 없어도 서버 안정성 유지)
- ✅ 비용 최적화 (후보 적으면 OpenAI 호출 생략)
- ✅ 검색 반경/개수 커스터마이징 (쿼리 파라미터)
- ✅ CORS 전체 허용 (개발용)
- ✅ Hot Reload 지원
- ✅ 드래그 앤 드롭 지원 테스트 페이지

### 기술 스택

- **FastAPI**: 고성능 웹 프레임워크
- **Uvicorn**: ASGI 서버
- **Python-multipart**: 파일 업로드 처리
- **Pillow (PIL)**: 이미지 처리 및 EXIF 추출
- **httpx**: 비동기 HTTP 클라이언트 (Kakao API 호출)
- **OpenAI**: GPT-4o / GPT-4o-mini Vision API 연동
- **Google Gemini**: Gemini 2.0 Flash (Google Search 내장)
- **Tavily**: AI 검색 API (리뷰 검색용, 선택)
- **python-dotenv**: 환경변수 관리

### EXIF 지원 정보

- **촬영 시간 태그**: DateTimeOriginal, DateTimeDigitized, DateTime
- **GPS 태그**: GPSLatitude, GPSLongitude, GPSLatitudeRef, GPSLongitudeRef
- **DMS → Decimal 변환**: 자동 처리
- **기타 메타데이터**: Make, Model, ISO, FocalLength, Flash 등

### Kakao API 연동

- **좌표 → 주소 변환**: [Kakao 지오코딩 API](https://developers.kakao.com/docs/latest/ko/local/dev-guide#coord-to-address)
- **주변 음식점 검색**: [Kakao 카테고리 검색 API](https://developers.kakao.com/docs/latest/ko/local/dev-guide#search-by-category)
- **카테고리**: FD6 (음식점)
- **에러 처리**: 401/403/429/5xx 등 모든 케이스 우아하게 처리

### AI 모델 연동

#### OpenAI Vision

- **모델**: gpt-4o / gpt-4o-mini (비용 효율적)
- **기능**: 음식 이미지 → 카테고리/키워드 추출
- **메뉴 추론**: 이미지 기반 메뉴 후보 추출
- **리뷰 검색**: Tavily + OpenAI 조합
- **프롬프트**: 식당명 추측 금지, 음식 자체만 분석
- **폴백**: API 실패 시 거리 기반 정렬로 자동 전환

#### Google Gemini 2.0 Flash

- **모델**: gemini-2.0-flash-exp
- **기능**:
  - 음식 이미지 → 카테고리/키워드 추출
  - 메뉴 추론 (음식점 정보 기반 정확한 추론)
  - 리뷰 검색 (Google Search 자동 활용)
- **장점**: Google Search 내장, 별도 검색 API 불필요
- **비용**: 무료 티어 관대, 저렴

### AI 재정렬 점수 시스템

결정론적 룰 기반 점수 계산:

- **Base Score**: `200 - distance_m` (가까울수록 높음)
- **키워드 매칭**: +180점 (category_name에 dish_keywords 포함)
- **카테고리 매칭**:
  - 카페/디저트: +160점
  - 술집/바: +160점
  - 한식/중식/일식/양식/분식: +120점
- **Penalty**: 음식이 술집 아닌데 술집으로 분류된 경우 -120점
- **신뢰도 보너스**: confidence > 0.7 && 키워드 매칭 시 +50점

## 📝 향후 계획

- [x] EXIF 데이터 추출
- [x] Kakao Local API 연동 (GPS → 주소 + 주변 음식점)
- [x] OpenAI Vision 기반 음식 분석
- [x] AI 기반 식당 재정렬 (결정론적 점수 시스템)
- [x] Gemini 모델 지원 (메뉴 추론, 리뷰 검색)
- [x] 음식점 리뷰 자동 검색 및 추천
- [x] 메뉴 추론 (음식점 정보 기반)
- [ ] 이미지 리사이징/최적화 (AI 비용 절감)
- [ ] 데이터베이스 연동 (PostgreSQL + SQLAlchemy)
- [ ] 사용자 인증/인가 (OAuth2)
- [ ] 음식 일기 CRUD API
- [ ] 통계 및 리포트 기능
- [ ] 추천 정확도 피드백 시스템

## ⚠️ 주의사항

1. **API 키 필수**:

   - `KAKAO_REST_API_KEY`: 주소/식당 조회에 필수
   - AI 모델 선택 (둘 중 하나):
     - `OPEN_AI_KEY`: OpenAI 사용 시
     - `GEMINI_API_KEY`: Gemini 사용 시 (추천)
   - `TAVILY_API_KEY`: OpenAI 사용 시 리뷰 검색용 (선택, Gemini 사용 시 불필요)
   - `USE_GEMINI`: 모델 선택 (true: Gemini, false: OpenAI)

2. **GPS 정보 필요**: EXIF에 GPS 좌표가 없는 이미지(스크린샷, 편집된 사진 등)는 장소 정보가 조회되지 않습니다.

3. **API 비용**:

   - **Kakao API**: 무료 할당량 제한 (개발/테스트 용도)
   - **OpenAI API**: 사용량에 따라 과금
     - gpt-4o / gpt-4o-mini 사용 (저렴)
     - `rerank_threshold` 설정으로 호출 최소화 (기본 5개 미만이면 생략)
     - 이미지 크기 주의 (>5MB는 경고)
   - **Gemini API**: 무료 티어 관대, 저렴
     - Google Search 내장으로 별도 검색 API 비용 없음
   - **Tavily API**: 무료 플랜 월 1,000회 (충분)

4. **테스트 데이터**: 실제 스마트폰으로 찍은 음식 사진을 사용하면 가장 좋은 결과를 얻을 수 있습니다.

5. **AI 재정렬 조건**:

   - 후보 식당 ≥ `rerank_threshold` (기본 5개) 또는 `force_rerank=true`일 때만 AI 호출
   - `skip_ai=true`로 첫 업로드 시 AI 생략 가능
   - `/api/analyze/ai_rerank`로 나중에 AI 분석만 추가 가능
   - 비용 절약을 위한 자동 최적화

6. **프론트엔드 최적화**:
   - 기본 탭: 거리순 (AI 없음, 빠른 응답)
   - AI 추천 탭: 클릭 시에만 AI 호출 (`/api/analyze/ai_rerank` 사용)
   - 메뉴 추론: 체크박스로 선택 시에만 활성화
   - 리뷰 검색: 음식점 클릭 시에만 실행

## 📄 라이선스

이 프로젝트는 개발 중입니다.
