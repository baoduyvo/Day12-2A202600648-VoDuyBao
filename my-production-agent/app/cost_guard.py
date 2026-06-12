from datetime import datetime
from fastapi import HTTPException
from app.rate_limiter import r  # Dùng lại kết nối Redis từ rate_limiter
from app.config import settings

def check_budget(user_id: str, estimated_cost: float = 0.0) -> bool:
    """
    TODO: Check monthly/daily spending
    Raise HTTPException(402) if exceeded
    """
    # Ta sẽ dùng budget theo tháng (YYYY-MM)
    month_key = datetime.now().strftime("%Y-%m")
    key = f"budget:{user_id}:{month_key}"
    
    # Lấy tổng số tiền đã tiêu (nếu chưa có thì trả về 0)
    current_spent = float(r.get(key) or 0)
    
    # Nếu cộng chi phí ước tính vào vượt ngưỡng
    if current_spent + estimated_cost > settings.daily_budget_usd:
        raise HTTPException(
            status_code=402, # Payment Required
            detail=f"Budget exhausted. Ngân sách tối đa: ${settings.daily_budget_usd}/tháng. "
                   f"Bạn đã tiêu: ${current_spent:.4f}.",
        )
    
    # Nếu thoả mãn, cộng thêm tiền vào Redis
    if estimated_cost > 0:
        r.incrbyfloat(key, estimated_cost)
        r.expire(key, 32 * 24 * 3600)  # Lưu key khoảng 32 ngày
        
    return True
