import time
import signal
import sys
import json
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Request, HTTPException
from pydantic import BaseModel

# Import mock LLM từ thư mục ngoài utils (tương đối theo cấu trúc bài lab gốc)
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from utils.mock_llm import ask as mock_llm_ask

from app.config import settings
from app.auth import verify_api_key
from app.rate_limiter import check_rate_limit, r as redis_client
from app.cost_guard import check_budget

# -------------------------------------------------------------------
# Structured JSON Logging
# -------------------------------------------------------------------
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format='{"timestamp":"%(asctime)s", "level":"%(levelname)s", "message":"%(message)s"}'
)
logger = logging.getLogger("agent")

_is_ready = False
_in_flight_requests = 0

# -------------------------------------------------------------------
# Graceful Shutdown Signal Handler
# -------------------------------------------------------------------
def shutdown_handler(signum, frame):
    """
    Bắt tín hiệu SIGTERM từ Docker/Platform.
    TODO:
    1. Stop accepting new requests (thông qua lifespan _is_ready)
    2. Finish current requests (uvicorn tự xử lý nhờ timeout_graceful_shutdown)
    3. Close connections (Redis, Database...)
    4. Exit
    """
    logger.info(json.dumps({"event": "graceful_shutdown", "signum": signum}))

signal.signal(signal.SIGTERM, shutdown_handler)

# -------------------------------------------------------------------
# Lifespan
# -------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    global _is_ready
    logger.info(json.dumps({"event": "startup", "app": settings.app_name}))
    # Giả lập thời gian load LLM model
    time.sleep(0.5) 
    _is_ready = True
    yield
    # Bắt đầu quá trình tắt
    _is_ready = False
    logger.info(json.dumps({"event": "shutdown_started", "in_flight": _in_flight_requests}))

app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)

# -------------------------------------------------------------------
# Middleware
# -------------------------------------------------------------------
@app.middleware("http")
async def track_requests(request: Request, call_next):
    global _in_flight_requests
    _in_flight_requests += 1
    start_time = time.time()
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        logger.info(json.dumps({
            "event": "request",
            "path": request.url.path,
            "status": response.status_code,
            "latency": process_time
        }))
        return response
    finally:
        _in_flight_requests -= 1

# -------------------------------------------------------------------
# Models
# -------------------------------------------------------------------
class AskRequest(BaseModel):
    question: str
    user_id: str = "guest"

# -------------------------------------------------------------------
# Endpoints
# -------------------------------------------------------------------
@app.get("/health")
def health():
    """Liveness probe"""
    # TODO: Return 200 nếu process OK
    return {"status": "ok", "version": settings.app_version}

@app.get("/ready")
def ready():
    """Readiness probe"""
    # TODO: Check database connection, Redis, v.v.
    if not _is_ready:
        raise HTTPException(status_code=503, detail="Service not ready")
        
    try:
        redis_client.ping()
        redis_ok = True
    except Exception:
        redis_ok = False
        raise HTTPException(status_code=503, detail="Redis not connected")
        
    return {"ready": True, "redis": redis_ok}

@app.post("/ask")
def ask(
    body: AskRequest,
    user_id: str = Depends(verify_api_key) # Cần truyền Auth Header (auth.py)
):
    """
    Xử lý câu hỏi với Rate limit và Cost guard.
    (TODO: Implement dependencies)
    """
    # 1. Rate Limiting Check
    check_rate_limit(user_id)
    
    # 2. Tính toán chi phí ước tính (ví dụ: $0.001 mỗi chữ)
    estimated_cost = len(body.question.split()) * 0.001
    
    # 3. Cost Guard Check
    check_budget(user_id, estimated_cost)
    
    # 4. Trả lời từ LLM (sử dụng mock)
    # Lấy lịch sử giao tiếp từ Redis
    history_key = f"history:{user_id}"
    history = [h.decode('utf-8') for h in redis_client.lrange(history_key, 0, -1)]
    
    answer = mock_llm_ask(body.question)
    
    # Lưu lại câu trả lời vào memory (Redis) -> Stateless Design
    redis_client.rpush(history_key, f"Q: {body.question}")
    redis_client.rpush(history_key, f"A: {answer}")
    redis_client.expire(history_key, 3600) # Expire lịch sử sau 1 tiếng
    
    return {
        "question": body.question,
        "answer": answer,
        "history_count": len(history) // 2
    }

if __name__ == "__main__":
    import uvicorn
    # Phải chạy bằng uvicorn.run mới bắt được graceful shutdown đầy đủ
    uvicorn.run(
        "app.main:app", 
        host=settings.host, 
        port=settings.port,
        timeout_graceful_shutdown=15 # Chờ tối đa 15s cho request xử lý xong
    )
