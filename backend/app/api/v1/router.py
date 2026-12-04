"""Version 1 API router aggregation."""

from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.events.router import router as events_router
from app.modules.admin.router import router as admin_router
from app.modules.ai.router import router as ai_router
from app.modules.auth.router import router as auth_router
from app.modules.business.router import router as business_router
from app.modules.expenses.router import router as expenses_router
from app.modules.finance.router import router as finance_router
from app.modules.inclusion.router import router as inclusion_router
from app.modules.notifications.router import router as notifications_router
from app.modules.organizations.router import router as organizations_router
from app.modules.payments.router import router as payments_router
from app.modules.payments.webhooks import router as webhooks_router
from app.modules.users.router import router as users_router
from app.realtime.router import router as realtime_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(organizations_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(payments_router)
api_v1_router.include_router(webhooks_router)
api_v1_router.include_router(finance_router)
api_v1_router.include_router(expenses_router)
api_v1_router.include_router(business_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(inclusion_router)
api_v1_router.include_router(events_router)
api_v1_router.include_router(realtime_router)
api_v1_router.include_router(ai_router)

