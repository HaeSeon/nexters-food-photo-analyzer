"""
OpenAI Vision API를 사용한 음식 이미지 분석
"""
import os
import base64
import logging
from typing import Optional, Dict, Any
from pathlib import Path
from openai import OpenAI

logger = logging.getLogger(__name__)

# OpenAI 클라이언트
OPENAI_API_KEY = os.getenv("OPEN_AI_KEY")


def encode_image_to_base64(image_path: str) -> str:
    """이미지 파일을 base64로 인코딩"""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')


def infer_food_signals(image_path: str) -> Dict[str, Any]:
    """
    OpenAI Vision API로 음식 이미지 분석
    
    Args:
        image_path: 분석할 이미지 파일 경로
        
    Returns:
        음식 신호 정보:
        {
            "food_category": str,
            "dish_keywords": list[str],
            "is_drink_or_bar": bool,
            "confidence": float,
            "short_summary": str,
            "error": dict | null
        }
    """
    # API 키 확인
    if not OPENAI_API_KEY:
        logger.warning("OPEN_AI_KEY 환경변수가 설정되지 않았습니다.")
        return {
            "food_category": None,
            "dish_keywords": [],
            "is_drink_or_bar": False,
            "confidence": 0.0,
            "short_summary": "",
            "error": {
                "type": "missing_api_key",
                "message": "OpenAI API 키가 설정되지 않았습니다."
            }
        }
    
    # 파일 크기 확인 (경고만)
    file_size = Path(image_path).stat().st_size
    if file_size > 5 * 1024 * 1024:  # 5MB
        logger.warning(f"이미지 파일이 큽니다: {file_size / 1024 / 1024:.2f}MB")
    
    try:
        # 이미지를 base64로 인코딩
        base64_image = encode_image_to_base64(image_path)
        
        # OpenAI 클라이언트 생성
        client = OpenAI(api_key=OPENAI_API_KEY)
        
        # Vision API 호출
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": """당신은 음식 이미지 분석 전문가입니다. 
주어진 음식 사진을 보고 다음 정보만 JSON 형식으로 반환하세요:
1. food_category: 음식 종류 (한식|중식|일식|양식|카페|디저트|술집|분식|기타 중 하나)
2. dish_keywords: 음식 특징을 나타내는 키워드 3-8개 (예: ["국밥", "뚝배기", "해장국"])
3. is_drink_or_bar: 술/주류/바 관련 여부 (true/false)
4. confidence: 분석 확신도 (0.0-1.0)
5. short_summary: 한 문장 요약 (20자 이내)

중요 규칙:
- 식당명, 상호, 위치는 절대 추측하지 마세요
- 사진에 보이는 음식 자체만 분석하세요
- 확신이 없으면 confidence를 낮게 설정하세요
- 반드시 JSON만 반환하세요 (추가 설명 금지)"""
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "이 음식 이미지를 분석해주세요."
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=500,
            temperature=0.3  # 낮은 temperature로 일관성 있는 결과
        )
        
        # 응답 파싱
        content = response.choices[0].message.content
        logger.info(f"OpenAI Vision 응답: {content}")
        
        # JSON 파싱 시도
        import json
        
        # 코드 블록 제거 (```json ... ```)
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        result = json.loads(content)
        
        # 필수 필드 검증 및 기본값 설정
        parsed_result = {
            "food_category": result.get("food_category", "기타"),
            "dish_keywords": result.get("dish_keywords", []),
            "is_drink_or_bar": result.get("is_drink_or_bar", False),
            "confidence": float(result.get("confidence", 0.5)),
            "short_summary": result.get("short_summary", ""),
            "error": None
        }
        
        logger.info(f"음식 신호 추출 성공: category={parsed_result['food_category']}, keywords={parsed_result['dish_keywords']}")
        
        return parsed_result
        
    except json.JSONDecodeError as e:
        logger.error(f"OpenAI 응답 JSON 파싱 실패: {e}", exc_info=True)
        return {
            "food_category": None,
            "dish_keywords": [],
            "is_drink_or_bar": False,
            "confidence": 0.0,
            "short_summary": "",
            "error": {
                "type": "json_parse_error",
                "message": f"OpenAI 응답을 파싱할 수 없습니다: {str(e)}"
            }
        }
    except Exception as e:
        logger.error(f"OpenAI Vision API 호출 실패: {e}", exc_info=True)
        return {
            "food_category": None,
            "dish_keywords": [],
            "is_drink_or_bar": False,
            "confidence": 0.0,
            "short_summary": "",
            "error": {
                "type": "api_error",
                "message": f"OpenAI API 오류: {str(e)}"
            }
        }

