from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from dotenv import load_dotenv
import os

# 환경변수 로드
load_dotenv()

from app.api import upload, analyze, compose

app = FastAPI(title="Food Diary API", version="1.0.0")

# 시작 시 환경변수 확인 (경고만, 에러는 아님)
import logging
if not os.getenv("KAKAO_REST_API_KEY"):
    logging.warning("⚠️  KAKAO_REST_API_KEY 환경변수가 설정되지 않았습니다. Kakao API 기능이 제한됩니다.")
if not os.getenv("OPEN_AI_KEY"):
    logging.warning("⚠️  OPEN_AI_KEY 환경변수가 설정되지 않았습니다. AI 음식 분석 기능이 제한됩니다.")

# CORS 설정 (개발용 - 전체 허용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 정적 파일 서빙 설정
app.mount("/static", StaticFiles(directory="static"), name="static")

# 라우터 등록
app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(analyze.router, prefix="/api/analyze", tags=["analyze"])
app.include_router(compose.router, prefix="/api/compose", tags=["compose"])


@app.get("/")
async def read_root():
    """루트 경로 - 테스트 페이지 반환"""
    return FileResponse("templates/index.html")


@app.get("/health")
async def health_check():
    """헬스 체크 엔드포인트"""
    return {"status": "ok"}

