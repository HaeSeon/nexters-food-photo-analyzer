"""
EXIF 메타데이터 추출 유틸리티
"""
from typing import Optional, Dict, Any
from datetime import datetime
from pathlib import Path
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from PIL.TiffImagePlugin import IFDRational
import logging

logger = logging.getLogger(__name__)


def _convert_to_degrees(value: tuple) -> float:
    """
    GPS 좌표를 DMS(도/분/초) 형식에서 십진수 형식으로 변환
    
    Args:
        value: (degrees, minutes, seconds) 튜플
        
    Returns:
        십진수 형식의 좌표
    """
    try:
        d = float(value[0])
        m = float(value[1])
        s = float(value[2])
        return d + (m / 60.0) + (s / 3600.0)
    except (TypeError, IndexError, ValueError) as e:
        logger.warning(f"GPS 좌표 변환 실패: {e}")
        return 0.0


def _parse_gps_info(gps_info: dict) -> tuple[Optional[float], Optional[float]]:
    """
    GPS 정보에서 위도/경도 추출
    
    Args:
        gps_info: GPS EXIF 데이터
        
    Returns:
        (latitude, longitude) 튜플
    """
    try:
        # GPS 정보 파싱
        gps_latitude = gps_info.get("GPSLatitude")
        gps_latitude_ref = gps_info.get("GPSLatitudeRef")
        gps_longitude = gps_info.get("GPSLongitude")
        gps_longitude_ref = gps_info.get("GPSLongitudeRef")
        
        if not all([gps_latitude, gps_latitude_ref, gps_longitude, gps_longitude_ref]):
            return None, None
        
        # 위도 변환
        lat = _convert_to_degrees(gps_latitude)
        if gps_latitude_ref == "S":
            lat = -lat
        
        # 경도 변환
        lng = _convert_to_degrees(gps_longitude)
        if gps_longitude_ref == "W":
            lng = -lng
        
        return lat, lng
    except Exception as e:
        logger.warning(f"GPS 정보 파싱 실패: {e}")
        return None, None


def _parse_datetime(dt_str: str) -> Optional[str]:
    """
    EXIF datetime을 ISO8601 형식으로 변환
    
    Args:
        dt_str: EXIF datetime 문자열 (예: "2024:01:15 14:30:25")
        
    Returns:
        ISO8601 형식 문자열 또는 None
    """
    try:
        # EXIF datetime 형식: "YYYY:MM:DD HH:MM:SS"
        dt = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
        return dt.isoformat()
    except (ValueError, TypeError) as e:
        logger.warning(f"DateTime 파싱 실패: {e}")
        return None


def _serialize_exif_value(value: Any) -> Any:
    """
    EXIF 값을 JSON 직렬화 가능한 형태로 변환
    
    Args:
        value: EXIF 값
        
    Returns:
        JSON 직렬화 가능한 값
    """
    # IFDRational을 float로 변환
    if isinstance(value, IFDRational):
        return float(value)
    
    # 튜플을 리스트로 변환 (내부 값도 재귀적으로 처리)
    if isinstance(value, tuple):
        return [_serialize_exif_value(v) for v in value]
    
    # 리스트 내부 값들도 재귀적으로 처리
    if isinstance(value, list):
        return [_serialize_exif_value(v) for v in value]
    
    # bytes를 문자열로 변환
    if isinstance(value, (bytes, bytearray)):
        try:
            return value.decode('utf-8', errors='ignore')[:100]
        except:
            return str(value)[:100]
    
    # 딕셔너리 내부 값들도 재귀적으로 처리
    if isinstance(value, dict):
        return {k: _serialize_exif_value(v) for k, v in value.items()}
    
    # 기본 타입 (int, float, str, bool, None)은 그대로 반환
    if isinstance(value, (int, float, str, bool, type(None))):
        return value
    
    # 그 외의 타입은 문자열로 변환
    return str(value)[:200]


def extract_exif(file_path: str) -> Dict[str, Any]:
    """
    이미지 파일에서 EXIF 메타데이터 추출
    
    Args:
        file_path: 이미지 파일 경로
        
    Returns:
        EXIF 정보를 담은 딕셔너리:
        {
            "taken_at": ISO8601 문자열 또는 null,
            "lat": float 또는 null,
            "lng": float 또는 null,
            "raw": 주요 EXIF 태그 정보 (디버깅용)
        }
    """
    result = {
        "taken_at": None,
        "lat": None,
        "lng": None,
        "raw": {}
    }
    
    try:
        # 이미지 파일 열기
        with Image.open(file_path) as img:
            # EXIF 데이터 추출
            exif_data = img._getexif()
            
            if not exif_data:
                logger.info(f"EXIF 데이터가 없습니다: {file_path}")
                return result
            
            # EXIF 태그 파싱
            exif = {}
            gps_info = {}
            
            for tag_id, value in exif_data.items():
                tag = TAGS.get(tag_id, tag_id)
                
                # GPS 정보 별도 처리
                if tag == "GPSInfo":
                    for gps_tag_id, gps_value in value.items():
                        gps_tag = GPSTAGS.get(gps_tag_id, gps_tag_id)
                        gps_info[gps_tag] = gps_value
                else:
                    exif[tag] = value
            
            # 촬영 시간 추출 (우선순위: DateTimeOriginal > CreateDate > DateTime)
            for dt_tag in ["DateTimeOriginal", "DateTimeDigitized", "DateTime"]:
                if dt_tag in exif:
                    taken_at = _parse_datetime(str(exif[dt_tag]))
                    if taken_at:
                        result["taken_at"] = taken_at
                        break
            
            # GPS 정보 추출
            if gps_info:
                lat, lng = _parse_gps_info(gps_info)
                result["lat"] = lat
                result["lng"] = lng
            
            # raw 데이터 (디버깅용 - 주요 태그만)
            important_tags = [
                "Make", "Model", "Software",
                "DateTimeOriginal", "CreateDate", "DateTime",
                "ImageWidth", "ImageLength",
                "Orientation", "XResolution", "YResolution",
                "Flash", "FocalLength", "ExposureTime", "FNumber", "ISO"
            ]
            
            for tag in important_tags:
                if tag in exif:
                    value = exif[tag]
                    # JSON 직렬화 가능한 형태로 변환
                    result["raw"][tag] = _serialize_exif_value(value)
            
            # GPS raw 정보 추가
            if gps_info:
                result["raw"]["GPS"] = {
                    k: _serialize_exif_value(v)
                    for k, v in gps_info.items()
                }
    
    except Exception as e:
        logger.error(f"EXIF 추출 중 오류 발생: {e}", exc_info=True)
        # 오류 발생해도 빈 결과 반환 (서버 크래시 방지)
    
    return result

