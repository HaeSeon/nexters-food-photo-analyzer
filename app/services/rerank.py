"""
식당 후보 재정렬 로직 (결정론적)
"""
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


def rerank_places(
    candidates: List[Dict[str, Any]],
    food_inference: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    식당 후보를 재정렬하고 최종 1순위 추천
    
    Args:
        candidates: 카카오 API에서 받은 식당 후보 리스트
        food_inference: OpenAI Vision으로 추론한 음식 정보
        
    Returns:
        {
            "reranked": 점수가 포함된 재정렬된 후보 리스트,
            "predicted": 최종 1순위 추천 (또는 null)
        }
    """
    if not candidates:
        return {
            "reranked": [],
            "predicted": None
        }
    
    # 각 후보에 점수 부여
    scored_candidates = []
    
    for candidate in candidates:
        distance = candidate.get("distance", 0)
        category_name = candidate.get("category_name", "").lower()
        name = candidate.get("name", "").lower()
        
        # 기본 점수: 거리 기반 (가까울수록 높음)
        base_score = max(0, 200 - distance)
        score = base_score
        
        # food_inference가 있으면 추가 점수 부여
        if food_inference and not food_inference.get("error"):
            food_category = food_inference.get("food_category", "").lower()
            dish_keywords = [kw.lower() for kw in food_inference.get("dish_keywords", [])]
            is_drink_or_bar = food_inference.get("is_drink_or_bar", False)
            confidence = food_inference.get("confidence", 0.0)
            
            # 1. 키워드 매칭 (가장 강력한 신호)
            keyword_match = False
            for keyword in dish_keywords:
                if keyword in category_name or keyword in name:
                    score += 180
                    keyword_match = True
                    logger.debug(f"{candidate['name']}: 키워드 매칭 '{keyword}' +180")
                    break
            
            # 2. 카테고리 매칭
            if food_category in ["카페", "디저트"]:
                if "카페" in category_name or "디저트" in category_name or "베이커리" in category_name:
                    score += 160
                    logger.debug(f"{candidate['name']}: 카페/디저트 매칭 +160")
            
            elif food_category == "술집" or is_drink_or_bar:
                if any(word in category_name for word in ["술집", "포차", "호프", "바", "주점", "이자카야"]):
                    score += 160
                    logger.debug(f"{candidate['name']}: 술집 매칭 +160")
            
            elif food_category in ["한식", "중식", "일식", "양식", "분식"]:
                if food_category in category_name:
                    score += 120
                    logger.debug(f"{candidate['name']}: {food_category} 매칭 +120")
            
            # 3. Penalty: 음식이 술집 아닌데 술집으로 분류된 경우
            if not is_drink_or_bar and food_category not in ["술집", "기타"]:
                if any(word in category_name for word in ["술집", "포차", "호프", "주점"]):
                    score -= 120
                    logger.debug(f"{candidate['name']}: 술집 페널티 -120")
            
            # 4. Confidence 반영 (신뢰도가 높을수록 가중치 증가)
            if confidence > 0.7 and keyword_match:
                score += 50
                logger.debug(f"{candidate['name']}: 높은 신뢰도 보너스 +50")
        
        # 후보에 점수 추가
        scored_candidate = candidate.copy()
        scored_candidate["rerank_score"] = round(score, 2)
        scored_candidates.append(scored_candidate)
    
    # 점수 내림차순 정렬 (동점이면 거리 오름차순)
    reranked = sorted(
        scored_candidates,
        key=lambda x: (-x["rerank_score"], x.get("distance", 0))
    )
    
    # 최종 1순위 선택
    predicted = reranked[0] if reranked else None
    
    if predicted:
        logger.info(
            f"최종 추천: {predicted['name']} "
            f"(점수: {predicted['rerank_score']}, 거리: {predicted['distance']}m)"
        )
    
    return {
        "reranked": reranked,
        "predicted": predicted
    }

