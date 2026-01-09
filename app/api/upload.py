import uuid
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import Dict

router = APIRouter()

# 업로드 디렉토리 설정
UPLOAD_DIR = Path("static/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# 허용할 이미지 확장자
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}


def is_allowed_file(filename: str) -> bool:
    """파일 확장자 검증"""
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


@router.post("/upload")
async def upload_image(image: UploadFile = File(...)) -> Dict[str, str]:
    """
    이미지 파일 업로드 엔드포인트
    
    Args:
        image: 업로드할 이미지 파일
        
    Returns:
        업로드된 파일 정보 (filename, url)
    """
    # 파일 검증
    if not image.filename:
        raise HTTPException(status_code=400, detail="파일명이 없습니다.")
    
    if not is_allowed_file(image.filename):
        raise HTTPException(
            status_code=400,
            detail=f"허용되지 않은 파일 형식입니다. 허용 형식: {', '.join(ALLOWED_EXTENSIONS)}"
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
    
    # 응답
    return {
        "filename": unique_filename,
        "url": f"/static/uploads/{unique_filename}",
        "original_filename": image.filename
    }

