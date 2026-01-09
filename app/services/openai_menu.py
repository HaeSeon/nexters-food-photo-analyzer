"""
AI Menu Inference 서비스

이미지에서 보이는 메뉴(요리/음료)를 추론합니다.
OpenAI GPT-4o 또는 Google Gemini 2.0 사용 가능
"""

import logging
import os
import base64
import json
from typing import Dict, Any, Optional
from openai import OpenAI
import openai

logger = logging.getLogger(__name__)

# Gemini 임포트
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    logger.warning("google-generativeai 패키지가 설치되지 않았습니다.")

# Tavily 임포트
try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False

# 환경변수
OPENAI_API_KEY = os.getenv("OPEN_AI_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
USE_GEMINI = os.getenv("USE_GEMINI", "true").lower() == "true"  # 기본값: Gemini 사용

# OpenAI 클라이언트
if OPENAI_API_KEY:
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
else:
    openai_client = None

# Gemini 클라이언트
if GEMINI_AVAILABLE and GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    gemini_model = genai.GenerativeModel('gemini-2.0-flash-exp')
    logger.info("Gemini 2.0 Flash 모델 초기화 완료 (Google Search 내장)")
else:
    gemini_model = None
    if USE_GEMINI:
        logger.warning("GEMINI_API_KEY가 설정되지 않았습니다. OpenAI로 폴백합니다.")

# Tavily 클라이언트
if TAVILY_AVAILABLE and TAVILY_API_KEY:
    tavily_client = TavilyClient(api_key=TAVILY_API_KEY)
else:
    tavily_client = None


def encode_image_to_base64(image_path: str) -> str:
    """이미지 파일을 base64로 인코딩"""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')


def web_search(query: str) -> str:
    """
    Tavily API를 사용해서 웹 검색을 수행합니다.
    
    Args:
        query: 검색 쿼리
    
    Returns:
        검색 결과 요약 문자열
    """
    if not tavily_client:
        return "웹 검색 API가 설정되지 않았습니다."
    
    try:
        # Tavily 검색 실행
        results = tavily_client.search(query=query, max_results=3)
        
        # 검색 결과 정리
        search_summary = []
        for i, result in enumerate(results.get("results", []), 1):
            title = result.get("title", "")
            content = result.get("content", "")
            url = result.get("url", "")
            search_summary.append(f"{i}. {title}\n{content}\n출처: {url}\n")
        
        return "\n".join(search_summary) if search_summary else "검색 결과가 없습니다."
    except Exception as e:
        logger.error(f"웹 검색 실패: {e}", exc_info=True)
        return f"웹 검색 중 오류 발생: {str(e)}"


def infer_menu_candidates(
    image_path: str,
    context: Optional[Dict[str, Any]] = None,
    top_k: int = 5
) -> Dict[str, Any]:
    """
    이미지에서 보이는 메뉴를 추론합니다.
    
    Args:
        image_path: 분석할 이미지 파일 경로
        context: 추가 컨텍스트 (place, food_inference, meal_time 등)
        top_k: 추론할 메뉴 후보 개수 (기본 5개)
        
    Returns:
        {
            "menu_candidates": [
                {"name": str, "confidence": float},
                ...
            ],
            "detected_items": [str],  # 이미지에서 보이는 항목들
            "confidence_overall": float,  # 전체 확신도
            "note": str,  # 주의사항
            "error": dict | None
        }
    """
    
    # API 키 확인
    if USE_GEMINI and not gemini_model:
        if not GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY가 설정되지 않았습니다.")
            return {
                "menu_candidates": [],
                "detected_items": [],
                "confidence_overall": 0.0,
                "note": "Gemini API 키가 설정되지 않았습니다.",
                "error": {
                    "type": "missing_api_key",
                    "message": "GEMINI_API_KEY 환경변수를 설정하세요."
                }
            }
    elif not USE_GEMINI and not openai_client:
        logger.warning("OPEN_AI_KEY가 설정되지 않았습니다.")
        return {
            "menu_candidates": [],
            "detected_items": [],
            "confidence_overall": 0.0,
            "note": "OpenAI API 키가 설정되지 않았습니다.",
            "error": {
                "type": "missing_api_key",
                "message": "OPEN_AI_KEY 환경변수를 설정하세요."
            }
        }
    
    try:
        # 이미지 인코딩
        base64_image = encode_image_to_base64(image_path)
        
        # 음식점 정보 추출
        place_name = context.get("place", {}).get("name") if context else None
        
        # 주소 정보 추출 (도로명 우선, 없으면 지번)
        address_info = context.get("address", {}) if context else {}
        location = address_info.get("road_address_name") or address_info.get("address_name") or "서울"
        
        # 프롬프트 구성 - 실제 촬영 장소 활용
        if place_name:
            prompt = f"""이거 내가 {location} "{place_name}" 에서 먹은거거든? 이 가게 메뉴중에 내가 먹은 메뉴 이름 추론해줘"""
        else:
            prompt = "이 사진에 나온 음식이 뭔지 추론해줘."
        
        # ========== Gemini 사용 ==========
        if USE_GEMINI and gemini_model:
            logger.info("Gemini 2.0 Flash 모델 사용 (Google Search 내장)")
            
            # 이미지 파일 직접 사용 (Gemini는 파일 경로 지원)
            with open(image_path, 'rb') as img_file:
                image_data = img_file.read()
            
            # Gemini에 전달할 프롬프트 (Google Search grounding 활성화)
            full_prompt = f"""{prompt}

해당 음식점의 메뉴명과 특징을 설명해줘. 필요하면 웹에서 "{place_name} 메뉴" 정보를 검색해서 정확한 메뉴명을 알려줘."""
            
            # Gemini API 호출
            response = gemini_model.generate_content(
                [
                    full_prompt,
                    {"mime_type": "image/jpeg", "data": image_data}
                ],
                generation_config={
                    "temperature": 0.7,
                },
                # Google Search grounding 활성화 (Gemini 2.0 기능)
                tools='google_search_retrieval'  # 자동으로 Google Search 사용
            )
            
            content = response.text
            logger.info(f"Gemini 응답 완료 (길이: {len(content)}자)")
        
        # ========== OpenAI 사용 ==========
        else:
            logger.info("OpenAI GPT-4o 모델 사용")
            
            # 이미지 인코딩 (OpenAI는 base64 필요)
            base64_image = encode_image_to_base64(image_path)
            
            # OpenAI 호출 - Function Calling으로 웹 검색 지원
            system_msg = "당신은 음식 메뉴를 추론하는 전문가입니다. 해당 음식점의 실제 메뉴를 파악해서 사용자가 먹은 메뉴명과 특징을 설명해주세요. 필요하면 웹 검색을 사용하세요."
            
            # Function 정의 (웹 검색 도구)
            tools = []
            if tavily_client:  # Tavily API가 설정되어 있으면 웹 검색 도구 제공
                tools.append({
                    "type": "function",
                    "function": {
                        "name": "web_search",
                        "description": "음식점의 메뉴 정보를 웹에서 검색합니다. 해당 음식점의 메뉴를 잘 모르거나 확실하지 않을 때 사용하세요.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {
                                    "type": "string",
                                    "description": "검색 쿼리 (예: '또순이네 양평동점 메뉴')"
                                }
                            },
                            "required": ["query"]
                        }
                    }
                })
            
            messages = [
                {
                    "role": "system",
                    "content": system_msg
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                        }
                    ]
                }
            ]
            
            # 첫 번째 API 호출
            api_params = {
                "model": "gpt-4o",
                "messages": messages,
                "temperature": 0.7,
                "timeout": 30.0
            }
            if tools:
                api_params["tools"] = tools
                api_params["tool_choice"] = "auto"  # GPT가 자동으로 도구 사용 결정
            
            response = openai_client.chat.completions.create(**api_params)
            response_message = response.choices[0].message
            
            # Function calling 처리
            if response_message.tool_calls:
                # 도구 호출이 있으면 실행
                messages.append(response_message)
                
                for tool_call in response_message.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)
                    
                    if function_name == "web_search":
                        logger.info(f"웹 검색 실행: {function_args['query']}")
                        search_result = web_search(function_args["query"])
                        
                        # 검색 결과를 메시지에 추가
                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": function_name,
                            "content": search_result
                        })
                
                # 검색 결과를 포함해서 다시 API 호출
                second_response = openai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=messages,
                    temperature=0.7,
                    timeout=30.0
                )
                content = second_response.choices[0].message.content
            else:
                # 도구 호출 없이 바로 답변
                content = response_message.content
        
        # 기존 JSON 구조 유지하되, raw_response 추가
        result = {
            "menu_candidates": [],
            "detected_items": [],
            "confidence_overall": 0.0,
            "note": content,  # GPT 응답 전체를 note에
            "raw_response": content  # 원문도 별도로
        }
        
        # 후보 개수 제한
        if "menu_candidates" in result and len(result["menu_candidates"]) > top_k:
            result["menu_candidates"] = result["menu_candidates"][:top_k]
        
        # error 필드 추가
        result["error"] = None
        
        return result
        
    except openai.APIStatusError as e:
        logger.error(f"OpenAI API Status Error: {e.status_code} - {e.response}", exc_info=True)
        return {
            "menu_candidates": [],
            "detected_items": [],
            "confidence_overall": 0.0,
            "note": "OpenAI API 호출 실패",
            "error": {
                "type": "api_status_error",
                "status": e.status_code,
                "message": str(e),
                "body": str(e.response)
            }
        }
    except openai.APITimeoutError as e:
        logger.error(f"OpenAI API Timeout Error: {e}", exc_info=True)
        return {
            "menu_candidates": [],
            "detected_items": [],
            "confidence_overall": 0.0,
            "note": "OpenAI API 요청 시간 초과",
            "error": {
                "type": "timeout_error",
                "message": "OpenAI API 요청 시간 초과"
            }
        }
    except Exception as e:
        logger.error(f"메뉴 추론 실패: {e}", exc_info=True)
        return {
            "menu_candidates": [],
            "detected_items": [],
            "confidence_overall": 0.0,
            "note": "메뉴 추론 실패",
            "error": {
                "type": "unknown_error",
                "message": str(e)
            }
        }



