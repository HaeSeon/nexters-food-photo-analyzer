"""
meal_time 분류 서비스

촬영 시간(taken_at)을 기반으로 식사 시간대를 규칙 기반으로 분류합니다.
"""

import logging
from datetime import datetime
from typing import Dict, Any, Optional
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)


def classify_meal_time(taken_at_iso: str, tz: str = "Asia/Seoul") -> Dict[str, Any]:
    """
    촬영 시간을 기반으로 식사 시간대를 분류합니다.
    
    Args:
        taken_at_iso: ISO 8601 형식의 촬영 시간 (예: "2026-01-09T13:01:07")
        tz: 타임존 (기본값: "Asia/Seoul")
        
    Returns:
        {
            "meal_time": str,  # breakfast|brunch|lunch|snack|dinner|late_night
            "label_ko": str,   # 아침|브런치|점심|간식|저녁|야식
            "confidence": float,  # 0.0~1.0
            "rule": str,       # 적용된 규칙 설명
            "local_time": str  # 로컬 시간 (ISO 8601)
        }
    """
    try:
        # ISO 8601 파싱
        dt_utc = datetime.fromisoformat(taken_at_iso.replace('Z', '+00:00'))
        
        # 타임존 변환
        timezone = ZoneInfo(tz)
        dt_local = dt_utc.astimezone(timezone)
        
        # 시간 추출 (0-23)
        hour = dt_local.hour
        minute = dt_local.minute
        
        # 시간을 분 단위로 변환 (계산 편의)
        time_minutes = hour * 60 + minute
        
        # 규칙 기반 분류
        meal_time, label_ko, rule, confidence = _classify_by_rules(hour, minute, time_minutes)
        
        return {
            "meal_time": meal_time,
            "label_ko": label_ko,
            "confidence": confidence,
            "rule": rule,
            "local_time": dt_local.isoformat()
        }
        
    except Exception as e:
        logger.error(f"meal_time 분류 실패: {e}", exc_info=True)
        return {
            "meal_time": "unknown",
            "label_ko": "알 수 없음",
            "confidence": 0.0,
            "rule": "분류 실패",
            "local_time": None,
            "error": str(e)
        }


def _classify_by_rules(hour: int, minute: int, time_minutes: int) -> tuple[str, str, str, float]:
    """
    시간 기반 규칙으로 식사 시간대 분류
    
    Returns:
        (meal_time, label_ko, rule, confidence)
    """
    
    # 규칙 정의 (시작분, 끝분, meal_time, label_ko, rule)
    # 분 단위: 00:00 = 0, 23:59 = 1439
    rules = [
        (300, 659, "breakfast", "아침", "05:00–10:59 => 아침"),      # 05:00–10:59
        (660, 899, "lunch", "점심", "11:00–14:59 => 점심"),          # 11:00–14:59
        (900, 1049, "snack", "간식", "15:00–17:29 => 간식"),         # 15:00–17:29
        (1050, 1319, "dinner", "저녁", "17:30–21:59 => 저녁"),      # 17:30–21:59
        (1320, 1439, "late_night", "야식", "22:00–23:59 => 야식"),  # 22:00–23:59
        (0, 299, "late_night", "야식", "00:00–04:59 => 야식"),       # 00:00–04:59
    ]
    
    # 매칭되는 규칙 찾기
    for start_min, end_min, meal_time, label_ko, rule in rules:
        if start_min <= time_minutes <= end_min:
            # 구간 중앙에서의 거리로 confidence 계산
            range_size = end_min - start_min
            center = start_min + range_size / 2
            distance_from_center = abs(time_minutes - center)
            normalized_distance = distance_from_center / (range_size / 2)  # 0.0(중앙) ~ 1.0(끝)
            
            # confidence: 중앙에 가까울수록 높음 (0.7 ~ 1.0)
            confidence = 1.0 - (normalized_distance * 0.3)
            confidence = max(0.7, min(1.0, confidence))  # 0.7~1.0 범위로 제한
            
            return meal_time, label_ko, rule, round(confidence, 2)
    
    # 매칭되지 않으면 (논리적으로는 발생하지 않지만)
    return "unknown", "알 수 없음", "규칙 없음", 0.5

