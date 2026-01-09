"""
이미지 분석 API
"""
import uuid
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from typing import Dict, Any
import logging

from app.services.exif import extract_exif
from app.services.kakao_local import coord_to_address, nearby_restaurants
from app.services.openai_vision import infer_food_signals
from app.services.rerank import rerank_places
from app.services.meal_time import classify_meal_time
from app.services.openai_menu import infer_menu_candidates
from app.services.review_finder import get_restaurant_reviews

router = APIRouter()
logger = logging.getLogger(__name__)

# 업로드 디렉토리 설정
UPLOAD_DIR = Path("static/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# 허용할 이미지 확장자
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}


def is_allowed_file(filename: str) -> bool:
    """파일 확장자 검증"""
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


@router.post("/exif")
async def analyze_exif(image: UploadFile = File(...)) -> Dict[str, Any]:
    """
    이미지 파일에서 EXIF 메타데이터 추출
    
    Args:
        image: 업로드할 이미지 파일
        
    Returns:
        업로드된 파일 정보 및 EXIF 데이터:
        {
            "filename": str,
            "url": str,
            "original_filename": str,
            "exif": {
                "taken_at": str | null,
                "lat": float | null,
                "lng": float | null,
                "raw": dict
            }
        }
    """
    # 파일 검증
    if not image.filename:
        raise HTTPException(status_code=400, detail="파일명이 없습니다.")
    
    if not is_allowed_file(image.filename):
        raise HTTPException(
            status_code=400,
            detail=f"허용되지 않은 파일 형식입니다. 허용 형식: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Content-Type 검증
    if image.content_type and not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="이미지 파일만 업로드 가능합니다."
        )
    
    # UUID를 이용한 고유 파일명 생성
    file_extension = Path(image.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = UPLOAD_DIR / unique_filename
    
    # 파일 저장
    try:
        contents = await image.read()
        with open(file_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"파일 저장 중 오류 발생: {str(e)}")
    
    # EXIF 추출
    exif_data = extract_exif(str(file_path))
    
    # 응답
    return {
        "filename": unique_filename,
        "url": f"/static/uploads/{unique_filename}",
        "original_filename": image.filename,
        "exif": exif_data
    }


@router.post("/place")
async def analyze_place(
    image: UploadFile = File(...),
    radius_m: int = Query(default=150, ge=10, le=20000, description="검색 반경(미터)"),
    size: int = Query(default=15, ge=1, le=15, description="식당 후보 개수"),
    rerank_threshold: int = Query(default=5, ge=1, le=15, description="AI 재정렬 최소 후보 개수"),
    force_rerank: bool = Query(default=False, description="강제로 AI 재정렬 실행"),
    skip_ai: bool = Query(default=False, description="AI 분석 생략 (비용 절감)"),
    enable_menu: bool = Query(default=False, description="메뉴 추론 활성화 (비용 발생)"),
    menu_top_k: int = Query(default=5, ge=1, le=10, description="메뉴 후보 개수")
) -> Dict[str, Any]:
    """
    이미지 파일에서 EXIF 추출 + Kakao API로 주소/주변 식당 조회 + AI 재정렬
    
    Args:
        image: 업로드할 이미지 파일
        radius_m: 검색 반경(미터), 기본 150m
        size: 식당 후보 개수, 기본 5개
        rerank_threshold: AI 재정렬 최소 후보 개수, 기본 5개
        force_rerank: 강제로 AI 재정렬 실행, 기본 False
        
    Returns:
        업로드된 파일 정보, EXIF 데이터, 주소, 주변 식당 정보, AI 분석 결과:
        {
            "filename": str,
            "url": str,
            "original_filename": str,
            "exif": {...},
            "kakao": {...},
            "food_inference": {...} | null,
            "prediction": {
                "predicted_place": {...} | null,
                "restaurant_candidates_reranked": [...]
            }
        }
    """
    # 파일 검증
    if not image.filename:
        raise HTTPException(status_code=400, detail="파일명이 없습니다.")
    
    if not is_allowed_file(image.filename):
        raise HTTPException(
            status_code=400,
            detail=f"허용되지 않은 파일 형식입니다. 허용 형식: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Content-Type 검증
    if image.content_type and not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="이미지 파일만 업로드 가능합니다."
        )
    
    # UUID를 이용한 고유 파일명 생성
    file_extension = Path(image.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = UPLOAD_DIR / unique_filename
    
    # 파일 저장
    try:
        contents = await image.read()
        with open(file_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"파일 저장 중 오류 발생: {str(e)}")
    
    # EXIF 추출
    exif_data = extract_exif(str(file_path))
    
    # meal_time 분류 (taken_at이 있을 때만)
    meal_time_data = None
    if exif_data.get("taken_at"):
        try:
            meal_time_data = classify_meal_time(exif_data["taken_at"])
        except Exception as e:
            logger.warning(f"meal_time 분류 실패: {e}")
            meal_time_data = None
    
    # Kakao API 연동
    kakao_data = {
        "address": None,
        "restaurant_candidates": [],
        "kakao_error": None
    }
    
    # GPS 좌표가 있으면 Kakao API 호출
    lat = exif_data.get("lat")
    lng = exif_data.get("lng")
    
    if lat is not None and lng is not None:
        try:
            # 1. 좌표 → 주소 변환
            address = await coord_to_address(lat, lng)
            kakao_data["address"] = address
            
            # 2. 주변 식당 검색
            restaurants, error = await nearby_restaurants(lat, lng, radius_m, size)
            
            if error:
                kakao_data["kakao_error"] = error
            else:
                kakao_data["restaurant_candidates"] = restaurants or []
                
        except ValueError:
            # API 키 없음
            raise HTTPException(
                status_code=503,
                detail="Kakao API 키가 설정되지 않았습니다. .env 파일에 KAKAO_REST_API_KEY를 설정해주세요."
            )
        except Exception as e:
            # 기타 예외
            logger.error(f"Kakao API 호출 중 예외 발생: {e}", exc_info=True)
            kakao_data["kakao_error"] = {
                "status": 500,
                "message": f"Kakao API 호출 중 예외 발생: {str(e)}",
                "body": ""
            }
    
    # AI 음식 분석 및 재정렬
    food_inference = None
    prediction_data = {
        "predicted_place": None,
        "restaurant_candidates_reranked": []
    }
    
    candidates = kakao_data.get("restaurant_candidates", [])
    
    # AI 재정렬 조건: skip_ai=False이고 (후보가 threshold 이상이거나 force_rerank=True)
    should_rerank = not skip_ai and (len(candidates) >= rerank_threshold or force_rerank)
    
    if should_rerank and candidates:
        logger.info(f"AI 재정렬 시작: 후보 {len(candidates)}개")
        
        # 1. OpenAI Vision으로 음식 분석
        food_inference = infer_food_signals(str(file_path))
        
        # 2. 재정렬 수행
        if food_inference and not food_inference.get("error"):
            rerank_result = rerank_places(candidates, food_inference)
            prediction_data["restaurant_candidates_reranked"] = rerank_result["reranked"]
            prediction_data["predicted_place"] = rerank_result["predicted"]
            logger.info(f"AI 재정렬 완료: 최종 추천 {prediction_data['predicted_place']['name'] if prediction_data['predicted_place'] else 'None'}")
        else:
            # OpenAI 실패 시 거리 기반 재정렬
            logger.warning("OpenAI 분석 실패, 거리 기반 정렬 사용")
            rerank_result = rerank_places(candidates, None)
            prediction_data["restaurant_candidates_reranked"] = rerank_result["reranked"]
            prediction_data["predicted_place"] = rerank_result["predicted"]
    else:
        # 재정렬 생략: 후보가 적거나 force_rerank=False
        if candidates:
            logger.info(f"AI 재정렬 생략: 후보 {len(candidates)}개 (threshold: {rerank_threshold})")
            # 거리 기반으로만 정렬
            rerank_result = rerank_places(candidates, None)
            prediction_data["restaurant_candidates_reranked"] = rerank_result["reranked"]
            prediction_data["predicted_place"] = candidates[0] if candidates else None
    
    # 메뉴 추론 (enable_menu=true일 때만)
    menu_inference = None
    if enable_menu:
        logger.info("메뉴 추론 시작")
        try:
            # 컨텍스트 준비
            context = {
                "place": prediction_data.get("predicted_place"),
                "food_inference": food_inference,
                "meal_time": meal_time_data
            }
            menu_inference = infer_menu_candidates(str(file_path), context=context, top_k=menu_top_k)
        except Exception as e:
            logger.error(f"메뉴 추론 중 예외 발생: {e}", exc_info=True)
            menu_inference = {
                "menu_candidates": [],
                "detected_items": [],
                "confidence_overall": 0.0,
                "note": "메뉴 추론 실패",
                "error": {"type": "unknown_error", "message": str(e)}
            }
    
    # 응답
    return {
        "filename": unique_filename,
        "url": f"/static/uploads/{unique_filename}",
        "original_filename": image.filename,
        "exif": exif_data,
        "meal_time": meal_time_data,
        "kakao": kakao_data,
        "food_inference": food_inference,
        "prediction": prediction_data,
        "menu_inference": menu_inference
    }


@router.post("/ai_rerank")
async def ai_rerank(
    filename: str = Query(..., description="분석할 파일명"),
    rerank_threshold: int = Query(default=5, ge=1, le=15, description="AI 재정렬 최소 후보 개수")
) -> Dict[str, Any]:
    """
    저장된 이미지 파일로 AI 재정렬만 수행
    
    Args:
        filename: 이미 업로드된 파일명
        rerank_threshold: AI 재정렬 최소 후보 개수
        
    Returns:
        AI 분석 결과 및 재정렬 데이터
    """
    file_path = UPLOAD_DIR / filename
    
    # 파일 존재 확인
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="파일을 찾을 수 없습니다.")
    
    # EXIF 추출 (GPS 좌표 필요)
    exif_data = extract_exif(str(file_path))
    lat = exif_data.get("lat")
    lng = exif_data.get("lng")
    
    if lat is None or lng is None:
        raise HTTPException(status_code=400, detail="GPS 정보가 없습니다.")
    
    # Kakao API로 식당 목록 다시 조회
    try:
        restaurants, error = await nearby_restaurants(lat, lng, radius_m=150, size=15)
        
        if error:
            raise HTTPException(status_code=503, detail=f"Kakao API 오류: {error['message']}")
        
        candidates = restaurants or []
        
    except ValueError:
        raise HTTPException(
            status_code=503,
            detail="Kakao API 키가 설정되지 않았습니다."
        )
    
    # AI 분석
    food_inference = infer_food_signals(str(file_path))
    
    # 재정렬
    if len(candidates) >= rerank_threshold and not food_inference.get("error"):
        rerank_result = rerank_places(candidates, food_inference)
        prediction_data = {
            "restaurant_candidates_reranked": rerank_result["reranked"],
            "predicted_place": rerank_result["predicted"]
        }
    else:
        # 재정렬 생략
        rerank_result = rerank_places(candidates, None)
        prediction_data = {
            "restaurant_candidates_reranked": rerank_result["reranked"],
            "predicted_place": candidates[0] if candidates else None
        }
    
    return {
        "food_inference": food_inference,
        "prediction": prediction_data
    }


@router.get("/reviews")
async def get_reviews(
    place_name: str = Query(..., description="음식점 이름"),
    location: str = Query(..., description="음식점 주소"),
    category: str = Query(None, description="음식점 카테고리")
) -> Dict[str, Any]:
    """
    음식점에 대한 실제 리뷰를 검색하여 반환합니다.
    
    Gemini Google Search를 사용하여 웹에서 실제 리뷰를 수집합니다.
    
    Returns:
        {
            "good_reviews": ["좋은 점1", "좋은 점2", ...],
            "bad_reviews": ["아쉬운 점1", "아쉬운 점2", ...],
            "error": null | {...}
        }
    """
    logger.info(f"리뷰 검색 요청: {place_name} ({location})")
    
    result = get_restaurant_reviews(
        place_name=place_name,
        location=location,
        category=category
    )
    
    return result

