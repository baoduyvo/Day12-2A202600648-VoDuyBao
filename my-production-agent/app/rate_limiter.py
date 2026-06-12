import time
import redis
from fastapi import HTTPException
from app.config import settings

# Khởi tạo kết nối Redis
r = redis.from_url(settings.redis_url)

def check_rate_limit(user_id: str):
    """
    TODO: Implement sliding window rate limit
    Raise HTTPException(429) if exceeded
    """
    now = time.time()
    # Dùng 1 key riêng cho mỗi user để track rate limit
    key = f"rate_limit:{user_id}"
    
    # Kỹ thuật: dùng List trong Redis để lưu timestamp của mỗi request
    # Xoá các request cũ hơn 60 giây (1 phút)
    pipe = r.pipeline()
    
    # Lấy toàn bộ các request
    timestamps = r.lrange(key, 0, -1)
    
    # Lọc các timestamp hợp lệ trong vòng 60 giây qua
    valid_timestamps = [ts for ts in timestamps if float(ts) > now - 60]
    
    # Kiểm tra xem đã vượt ngưỡng chưa
    if len(valid_timestamps) >= settings.rate_limit_per_minute:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: Tối đa {settings.rate_limit_per_minute} request/phút.",
            headers={"Retry-After": "60"},
        )
    
    # Cập nhật danh sách mới vào Redis
    r.delete(key)
    if valid_timestamps:
        r.rpush(key, *valid_timestamps)
    
    # Thêm timestamp của request hiện tại
    r.rpush(key, now)
    r.expire(key, 60) # Tự động dọn dẹp key sau 60s
    
    return True
