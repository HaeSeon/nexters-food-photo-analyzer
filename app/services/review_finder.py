"""
음식점 리뷰 검색 서비스

Gemini Google Search 또는 OpenAI + Tavily를 사용하여 음식점 리뷰를 수집합니다.
"""

import logging
import os
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

# Gemini 설정
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# OpenAI 설정
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# Tavily 설정
try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENAI_API_KEY = os.getenv("OPEN_AI_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
USE_GEMINI = os.getenv("USE_GEMINI", "false").lower() == "true"

# 클라이언트 초기화
gemini_model = None
openai_client = None
tavily_client = None

if GEMINI_AVAILABLE and GEMINI_API_KEY and USE_GEMINI:
    genai.configure(api_key=GEMINI_API_KEY)
    gemini_model = genai.GenerativeModel('gemini-2.0-flash-exp')
    logger.info("리뷰 검색: Gemini 모델 사용")

if OPENAI_AVAILABLE and OPENAI_API_KEY:
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
    logger.info("리뷰 검색: OpenAI 사용 가능")

if TAVILY_AVAILABLE and TAVILY_API_KEY:
    tavily_client = TavilyClient(api_key=TAVILY_API_KEY)
    logger.info("리뷰 검색: Tavily 검색 사용 가능")


def get_restaurant_reviews(
    place_name: str,
    location: str,
    category: Optional[str] = None
) -> Dict[str, Any]:
    """
    음식점의 실제 리뷰를 검색하여 좋은 점과 아쉬운 점을 추출합니다.
    
    Gemini (우선) 또는 OpenAI + Tavily를 사용합니다.
    
    Args:
        place_name: 음식점 이름
        location: 주소
        category: 카테고리 (선택)
    
    Returns:
        {
            "good_reviews": ["리뷰1", "리뷰2", ...],
            "bad_reviews": ["리뷰1", "리뷰2", ...],
            "error": dict | None
        }
    """
    
    # Gemini 우선 사용
    if USE_GEMINI and gemini_model:
        logger.info(f"Gemini로 리뷰 검색: {place_name}")
        return _get_reviews_with_gemini(place_name, location, category)
    
    # OpenAI + Tavily 사용
    elif openai_client and tavily_client:
        logger.info(f"OpenAI + Tavily로 리뷰 검색: {place_name}")
        return _get_reviews_with_openai(place_name, location, category)
    
    # 둘 다 없으면 에러
    else:
        logger.warning("리뷰 검색 API가 설정되지 않았습니다.")
        return {
            "good_reviews": [],
            "bad_reviews": [],
            "error": {
                "type": "missing_api_key",
                "message": "GEMINI_API_KEY 또는 (OPEN_AI_KEY + TAVILY_API_KEY)가 필요합니다."
            }
        }


def _get_reviews_with_gemini(
    place_name: str,
    location: str,
    category: Optional[str] = None
) -> Dict[str, Any]:
    """Gemini + Google Search로 리뷰 검색"""
    
    try:
        # 검색 쿼리 구성
        search_query = f"{place_name} {location} 리뷰"
        if category:
            search_query += f" {category}"
        
        logger.info(f"리뷰 검색 시작: {search_query}")
        
        # Gemini 프롬프트
        prompt = f""""{place_name}" ({location}) 음식점에 대한 실제 리뷰를 웹에서 검색해서 분석해줘.

**중요: 실제 웹 리뷰를 검색해서 가져와야 해. 네이버/구글 리뷰, 블로그 등에서.**

아래 형식으로 정리해줘:

**좋은 점 (3~5개):**
- 실제 리뷰에서 많이 언급된 긍정적 평가
- 각 항목은 한 문장으로 간결하게 (예: "국물이 얼큰하고 진해요", "고기 양이 푸짐해요")

**아쉬운 점 (2~3개):**
- 실제 리뷰에서 언급된 부정적 평가 또는 주의사항
- 각 항목은 한 문장으로 간결하게 (예: "주차가 어려워요", "점심 시간에는 웨이팅 있어요")

**규칙:**
1. 실제 리뷰 내용을 기반으로 해야 함 (상상 금지)
2. 각 항목은 20자 이내로 짧게
3. 이모지 사용 금지
4. 존댓말 사용 ("해요" 체)
5. 리뷰가 없으면 "정보가 부족해요" 같은 문구 대신 빈 배열 반환
"""

        # Gemini API 호출 (Google Search 활성화)
        response = gemini_model.generate_content(
            prompt,
            generation_config={
                "temperature": 0.5,  # 더 일관된 결과
            },
            tools='google_search_retrieval'  # Google Search 사용
        )
        
        content = response.text
        logger.info(f"리뷰 검색 완료 (응답 길이: {len(content)}자)")
        
        # 응답 파싱
        good_reviews = []
        bad_reviews = []
        
        lines = content.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 섹션 구분
            if "좋은 점" in line or "긍정" in line:
                current_section = "good"
                continue
            elif "아쉬운 점" in line or "부정" in line or "단점" in line:
                current_section = "bad"
                continue
            
            # 리뷰 항목 추출 (-, *, •, 숫자. 등으로 시작)
            if line.startswith(('-', '*', '•', '1.', '2.', '3.', '4.', '5.')):
                # 기호 제거
                review = line.lstrip('-*•0123456789. ').strip()
                if review:
                    if current_section == "good":
                        good_reviews.append(review)
                    elif current_section == "bad":
                        bad_reviews.append(review)
        
        # 최대 개수 제한
        good_reviews = good_reviews[:5]
        bad_reviews = bad_reviews[:3]
        
        return {
            "good_reviews": good_reviews,
            "bad_reviews": bad_reviews,
            "error": None
        }
    
    except Exception as e:
        logger.error(f"리뷰 검색 실패: {e}", exc_info=True)
        return {
            "good_reviews": [],
            "bad_reviews": [],
            "error": {
                "type": "search_error",
                "message": str(e)
            }
        }


def _get_reviews_with_openai(
    place_name: str,
    location: str,
    category: Optional[str] = None
) -> Dict[str, Any]:
    """OpenAI + Tavily로 리뷰 검색"""
    
    try:
        # 1단계: Tavily로 웹 검색
        search_query = f"{place_name} {location} 리뷰 후기"
        if category:
            search_query += f" {category}"
        
        logger.info(f"Tavily 검색: {search_query}")
        
        try:
            search_results = tavily_client.search(
                query=search_query,
                max_results=5,
                search_depth="advanced"
            )
            
            # 검색 결과 정리
            search_context = []
            for result in search_results.get("results", []):
                title = result.get("title", "")
                content = result.get("content", "")
                if content:
                    search_context.append(f"[{title}]\n{content}")
            
            context_text = "\n\n".join(search_context[:3]) if search_context else "검색 결과 없음"
            
        except Exception as search_error:
            logger.error(f"Tavily 검색 실패: {search_error}")
            context_text = "검색 결과를 가져올 수 없습니다."
        
        # 2단계: OpenAI로 리뷰 분석
        prompt = f""""{place_name}" ({location}) 음식점에 대한 웹 검색 결과입니다.

**검색 결과:**
{context_text}

위 검색 결과를 바탕으로 아래 형식으로 정리해주세요:

**좋은 점 (3~5개):**
- 실제 리뷰에서 많이 언급된 긍정적 평가
- 각 항목은 한 문장으로 간결하게 (예: "국물이 얼큰하고 진해요")

**아쉬운 점 (2~3개):**
- 실제 리뷰에서 언급된 부정적 평가
- 각 항목은 한 문장으로 간결하게 (예: "주차가 어려워요")

**규칙:**
1. 검색 결과에 있는 내용만 사용 (상상 금지)
2. 각 항목은 20자 이내로 짧게
3. 이모지 사용 금지
4. 존댓말 사용 ("해요" 체)
5. 정보가 부족하면 빈 배열 반환
"""

        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "당신은 음식점 리뷰를 분석하는 전문가입니다. 주어진 검색 결과만을 기반으로 정확히 정리하세요."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3,
            timeout=20.0
        )
        
        content = response.choices[0].message.content
        logger.info(f"OpenAI 리뷰 분석 완료 (길이: {len(content)}자)")
        
        # 응답 파싱
        good_reviews = []
        bad_reviews = []
        
        lines = content.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 섹션 구분
            if "좋은 점" in line or "긍정" in line:
                current_section = "good"
                continue
            elif "아쉬운 점" in line or "부정" in line or "단점" in line:
                current_section = "bad"
                continue
            
            # 리뷰 항목 추출
            if line.startswith(('-', '*', '•', '1.', '2.', '3.', '4.', '5.')):
                review = line.lstrip('-*•0123456789. ').strip()
                if review:
                    if current_section == "good":
                        good_reviews.append(review)
                    elif current_section == "bad":
                        bad_reviews.append(review)
        
        # 최대 개수 제한
        good_reviews = good_reviews[:5]
        bad_reviews = bad_reviews[:3]
        
        return {
            "good_reviews": good_reviews,
            "bad_reviews": bad_reviews,
            "error": None
        }
    
    except Exception as e:
        logger.error(f"OpenAI 리뷰 검색 실패: {e}", exc_info=True)
        return {
            "good_reviews": [],
            "bad_reviews": [],
            "error": {
                "type": "openai_error",
                "message": str(e)
            }
        }
