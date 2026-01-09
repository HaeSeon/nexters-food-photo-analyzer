"""
Kakao Local API 클라이언트
"""
import os
import httpx
import logging
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

# Kakao API 설정
KAKAO_API_BASE = "https://dapi.kakao.com"
KAKAO_API_KEY = os.getenv("KAKAO_REST_API_KEY")


def get_kakao_headers() -> Dict[str, str]:
    """Kakao API 요청 헤더 생성"""
    if not KAKAO_API_KEY:
        raise ValueError("KAKAO_REST_API_KEY 환경변수가 설정되지 않았습니다.")
    
    return {
        "Authorization": f"KakaoAK {KAKAO_API_KEY}"
    }


async def coord_to_address(lat: float, lng: float) -> Optional[Dict[str, Any]]:
    """
    GPS 좌표를 주소로 변환
    
    Args:
        lat: 위도
        lng: 경도
        
    Returns:
        주소 정보 딕셔너리 또는 None
        {
            "address_name": str,
            "road_address_name": str | null,
            "region_1depth": str,
            "region_2depth": str,
            "region_3depth": str
        }
    """
    try:
        headers = get_kakao_headers()
        
        url = f"{KAKAO_API_BASE}/v2/local/geo/coord2address.json"
        params = {
            "x": lng,  # 경도
            "y": lat   # 위도
        }
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=headers, params=params)
            
            if response.status_code != 200:
                logger.error(f"Kakao coord2address API 실패: {response.status_code} - {response.text}")
                return None
            
            data = response.json()
            documents = data.get("documents", [])
            
            if not documents:
                logger.warning(f"좌표에 대한 주소를 찾을 수 없습니다: lat={lat}, lng={lng}")
                return None
            
            # 첫 번째 결과 사용
            doc = documents[0]
            
            # 지번 주소
            address = doc.get("address", {})
            # 도로명 주소
            road_address = doc.get("road_address", {})
            
            result = {
                "address_name": address.get("address_name", ""),
                "road_address_name": road_address.get("address_name") if road_address else None,
                "region_1depth": address.get("region_1depth_name", ""),
                "region_2depth": address.get("region_2depth_name", ""),
                "region_3depth": address.get("region_3depth_name", "")
            }
            
            return result
            
    except ValueError:
        # API 키 없음 - 상위로 전파
        raise
    except Exception:
        logger.error("coord_to_address 오류", exc_info=True)
        return None


async def nearby_restaurants(
    lat: float,
    lng: float,
    radius_m: int = 150,
    size: int = 5
) -> tuple[Optional[List[Dict[str, Any]]], Optional[Dict[str, Any]]]:
    """
    주변 음식점 검색
    
    Args:
        lat: 위도
        lng: 경도
        radius_m: 검색 반경(미터), 기본 150m
        size: 결과 개수, 기본 5개
        
    Returns:
        (식당 리스트, 에러 정보) 튜플
        - 성공 시: ([{...}], None)
        - 실패 시: (None, {"status": int, "message": str, "body": str})
    """
    try:
        headers = get_kakao_headers()
        
        url = f"{KAKAO_API_BASE}/v2/local/search/category.json"
        params = {
            "category_group_code": "FD6",  # 음식점
            "x": lng,  # 경도
            "y": lat,  # 위도
            "radius": radius_m,
            "sort": "distance",
            "size": min(size, 15)  # 최대 15개
        }
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=headers, params=params)
            
            # 에러 처리
            if response.status_code != 200:
                error_message = "Kakao 카테고리 검색 API 실패"
                error_body = response.text[:500]  # 최대 500자
                
                if response.status_code == 401:
                    error_message = "Kakao API 인증 실패 (잘못된 API 키)"
                elif response.status_code == 403:
                    error_message = "Kakao API 권한 없음"
                elif response.status_code == 429:
                    error_message = "Kakao API 할당량 초과"
                elif response.status_code >= 500:
                    error_message = "Kakao API 서버 오류"
                
                logger.error(f"{error_message}: {response.status_code} - {error_body}")
                
                return None, {
                    "status": response.status_code,
                    "message": error_message,
                    "body": error_body
                }
            
            data = response.json()
            documents = data.get("documents", [])
            
            # 식당 정보 정리
            restaurants = []
            for doc in documents:
                restaurant = {
                    "id": doc.get("id"),
                    "place_url": doc.get("place_url"),
                    "name": doc.get("place_name"),
                    "category_name": doc.get("category_name"),
                    "distance": int(doc.get("distance", 0)),  # 미터 단위
                    "address_name": doc.get("address_name"),
                    "road_address_name": doc.get("road_address_name", ""),
                    "phone": doc.get("phone", "")
                }
                restaurants.append(restaurant)
            
            logger.info(f"주변 음식점 {len(restaurants)}개 검색 완료: lat={lat}, lng={lng}, radius={radius_m}m")
            
            return restaurants, None
            
    except ValueError:
        # API 키 없음 - 상위로 전파
        raise
    except Exception as e:
        logger.error(f"nearby_restaurants 오류: {e}", exc_info=True)
        return None, {
            "status": 500,
            "message": f"음식점 검색 중 예외 발생: {str(e)}",
            "body": ""
        }

