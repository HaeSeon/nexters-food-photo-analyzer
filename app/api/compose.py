"""
Compose API

질문 2개로 기록 카드를 생성하는 엔드포인트
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.record_composer import compose_record

logger = logging.getLogger(__name__)

router = APIRouter()


class UserAnswers(BaseModel):
    """사용자 답변"""
    good: str = Field(..., description="좋았던 점 (필수)")
    bad: str = Field(default="", description="아쉬운 점 (선택)")


class ComposeRequest(BaseModel):
    """기록 생성 요청"""
    place: Dict[str, Any] | None = Field(default=None, description="선택된 식당 정보")
    address: Dict[str, Any] | None = Field(default=None, description="주소 정보")
    taken_at: str | None = Field(default=None, description="촬영 시간 (ISO 8601)")
    meal_time: Dict[str, Any] | None = Field(default=None, description="식사 시간대 정보")
    food_inference: Dict[str, Any] | None = Field(default=None, description="AI 음식 추론 결과")
    menu_name: str | None = Field(default=None, description="선택된 메뉴명 (선택)")
    user_answers: UserAnswers = Field(..., description="사용자 답변 (질문 2개)")


@router.post("/record")
async def create_record(request: ComposeRequest) -> Dict[str, Any]:
    """
    질문 2개 답변을 기반으로 기록 카드를 생성합니다.
    
    Args:
        request: 기록 생성 요청 데이터
        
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
        
    Examples:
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
    """
    
    try:
        # 요청 데이터를 dict로 변환
        payload = {
            "place": request.place,
            "address": request.address,
            "taken_at": request.taken_at,
            "meal_time": request.meal_time,
            "food_inference": request.food_inference,
            "menu_name": request.menu_name,
            "user_answers": {
                "good": request.user_answers.good,
                "bad": request.user_answers.bad
            }
        }
        
        # 기록 생성
        result = compose_record(payload)
        
        # 검증 에러가 있으면 400 반환
        if result.get("error") and result["error"].get("type") == "validation_error":
            raise HTTPException(status_code=400, detail=result["error"]["message"])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"기록 생성 중 예외 발생: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"기록 생성 실패: {str(e)}"
        )

