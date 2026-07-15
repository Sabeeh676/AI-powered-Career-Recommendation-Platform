from .auth import router as auth_router
from .chat import router as chat_router
from .recommendation import router as recommendation_router

__all__ = ["auth_router", "chat_router", "recommendation_router"]
