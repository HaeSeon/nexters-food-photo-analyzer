"""
기록 생성(Record Composer) 서비스

질문 2개 답변을 받아서 AI로 예쁜 기록 카드를 생성합니다.
"""

import logging
import os
import json
from typing import Dict, Any, Optional
from openai import OpenAI

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.getenv("OPEN_AI_KEY")

if OPENAI_API_KEY:
    client = OpenAI(api_key=OPENAI_API_KEY)
else:
    client = None
    logger.warning("OPEN_AI_KEY 환경변수가 설정되지 않았습니다. record composition이 제한됩니다.")


def compose_record(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    질문 2개 답변을 기반으로 기록 카드를 생성합니다.
    
    Args:
        payload: {
            "place": {...} | null,
            "address": {...} | null,
            "taken_at": "ISO str" | null,
            "meal_time": {...} | null,
            "food_inference": {...} | null,
            "user_answers": {
                "good": "좋았던 점",
                "bad": "아쉬운 점 (optional)"
            }
        }
        
    Returns:
        {
            "record": {
                "title": str,
                "one_line": str,
                "tags": [str],
                "good": str,
                "bad": str,
                "summary_bullets": [str],
                "share_caption": str
            },
            "error": {...} | null
        }
    """
    
    # 입력 데이터 추출
    place = payload.get("place")
    address = payload.get("address")
    meal_time = payload.get("meal_time")
    food_inference = payload.get("food_inference")
    user_answers = payload.get("user_answers", {})
    
    user_good = user_answers.get("good", "").strip()
    user_bad = user_answers.get("bad", "").strip()
    
    # 필수 데이터 검증
    if not user_good:
        return {
            "record": None,
            "error": {
                "type": "validation_error",
                "message": "좋았던 점(good)은 필수입니다."
            }
        }
    
    # menu_name 추출
    menu_name = payload.get("menu_name")
    
    # OpenAI 키가 없으면 룰 기반으로 최소 생성
    if not OPENAI_API_KEY or not client:
        return _create_fallback_record(place, meal_time, menu_name, user_good, user_bad)
    
    # menu_name 추출
    menu_name = payload.get("menu_name")
    
    # AI로 기록 생성
    try:
        record = _create_ai_record(place, address, meal_time, food_inference, menu_name, user_good, user_bad)
        return {
            "record": record,
            "error": None
        }
    except Exception as e:
        logger.error(f"AI 기록 생성 실패: {e}", exc_info=True)
        # 실패 시 폴백
        fallback = _create_fallback_record(place, meal_time, menu_name, user_good, user_bad)
        fallback["error"] = {
            "type": "ai_error",
            "message": f"AI 생성 실패, 기본 기록 반환: {str(e)}"
        }
        return fallback


def _create_ai_record(
    place: Optional[Dict],
    address: Optional[Dict],
    meal_time: Optional[Dict],
    food_inference: Optional[Dict],
    menu_name: Optional[str],
    user_good: str,
    user_bad: str
) -> Dict[str, Any]:
    """
    OpenAI를 사용해서 기록 생성
    """
    
    # 컨텍스트 준비
    place_name = place.get("name") if place else "어딘가"
    place_category = place.get("category_name") if place else ""
    address_str = address.get("road_address_name") or address.get("address_name") if address else ""
    meal_label = meal_time.get("label_ko") if meal_time else "식사"
    
    food_category = food_inference.get("food_category") if food_inference else ""
    dish_keywords = food_inference.get("dish_keywords", []) if food_inference else []
    
    # 프롬프트 구성
    menu_info = f"- 메뉴명: {menu_name}" if menu_name else ""
    
    prompt = f"""당신은 음식 기록을 예쁘게 정리하는 편집자입니다.

사용자가 다녀온 장소와 느낌을 2개 질문에 답했습니다. 이를 바탕으로 완성도 높은 기록 카드를 만들어주세요.

**주어진 정보:**
- 장소명: {place_name}
- 카테고리: {place_category}
- 주소: {address_str}
- 식사 시간대: {meal_label}
{menu_info}
- 음식 종류: {food_category}
- 음식 키워드: {', '.join(dish_keywords)}

**사용자 답변:**
- 좋았던 점: {user_good}
- 아쉬운 점: {user_bad if user_bad else "(없음)"}

**생성 규칙:**
1. **절대 금지**: 위에 없는 사실(가격, 식당 특징 등)을 상상해서 만들지 마세요.
2. 사용자가 쓴 내용의 의미와 톤을 유지하세요.
3. title은 "{meal_label} - {place_name}" 형태로 작성하세요. 메뉴명이 있으면 자연스럽게 포함할 수 있습니다.
4. one_line은 감정/느낌 중심으로 한 문장 요약하세요. 메뉴명을 자연스럽게 언급할 수 있습니다.
5. tags는 재사용 가능한 짧은 키워드 3~8개로 구성하세요 (예: "점심", "국밥", "혼밥", "재방문의사").
6. good/bad는 사용자 답변을 자연스럽게 다듬되, 의미를 바꾸지 마세요.
7. summary_bullets는 핵심만 3개 이내로 정리하세요.
8. share_caption은 인스타/카톡 공유용으로 자연스럽고 짧게 2~3문장으로 작성하세요.

**출력 형식 (JSON만):**
{{
  "title": "string",
  "one_line": "string",
  "tags": ["string"],
  "good": "string",
  "bad": "string",
  "summary_bullets": ["string"],
  "share_caption": "string"
}}
"""
    
    # OpenAI 호출
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "당신은 음식 기록을 예쁘게 정리하는 편집자입니다. 주어진 사실만 사용하고, 없는 내용은 절대 만들지 마세요."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
        timeout=30.0
    )
    
    content = response.choices[0].message.content
    record = json.loads(content)
    
    return record


def _create_fallback_record(
    place: Optional[Dict],
    meal_time: Optional[Dict],
    menu_name: Optional[str],
    user_good: str,
    user_bad: str
) -> Dict[str, Any]:
    """
    AI 없이 룰 기반으로 최소 기록 생성
    """
    
    place_name = place.get("name") if place else "어딘가"
    place_category = place.get("category_name", "") if place else ""
    meal_label = meal_time.get("label_ko") if meal_time else "식사"
    
    # 기본 title (메뉴명 포함)
    if menu_name:
        title = f"{meal_label} - {place_name} ({menu_name})"
    else:
        title = f"{meal_label} - {place_name}"
    
    # 기본 one_line
    one_line = user_good if user_good else "기억에 남는 한 끼"
    
    # 기본 tags
    tags = [meal_label]
    if place_category:
        # 카테고리에서 키워드 추출
        category_parts = place_category.split(">")
        for part in category_parts:
            part = part.strip()
            if part and part not in tags:
                tags.append(part)
    
    # 기본 summary
    summary_bullets = []
    if user_good:
        summary_bullets.append(f"👍 {user_good}")
    if user_bad:
        summary_bullets.append(f"👎 {user_bad}")
    
    # 기본 share_caption
    share_caption = f"{meal_label}으로 다녀온 {place_name}. {user_good}"
    
    return {
        "record": {
            "title": title,
            "one_line": one_line,
            "tags": tags[:8],  # 최대 8개
            "good": user_good,
            "bad": user_bad if user_bad else "",
            "summary_bullets": summary_bullets[:3],
            "share_caption": share_caption
        },
        "error": None
    }

