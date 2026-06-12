from fastapi import Security, HTTPException
from fastapi.security.api_key import APIKeyHeader
from app.config import settings

# Khai báo Header mong đợi nhận được
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def verify_api_key(x_api_key: str = Security(api_key_header)) -> str:
    """
    TODO: Verify against settings.AGENT_API_KEY
    Return user_id if valid
    Raise HTTPException(401) if invalid
    """
    if not x_api_key:
        raise HTTPException(
            status_code=401,
            detail="Thiếu API Key. Vui lòng gửi kèm header X-API-Key.",
        )
    
    if x_api_key != settings.agent_api_key:
        raise HTTPException(
            status_code=403, # Dùng 403 Forbidden nếu API Key không hợp lệ
            detail="API Key không hợp lệ.",
        )
    
    # Trả về một mã định danh giả lập cho user dựa vào API Key (ở đây lấy 8 ký tự đầu)
    return f"user_{x_api_key[:8]}"
