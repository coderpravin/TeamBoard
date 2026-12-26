from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RegisterViewSet, LoginViewSet, KBQueryViewSet, UsageSummaryViewSet

router  = DefaultRouter()
router.register('auth/register', RegisterViewSet, basename='register'),
router.register('auth/login', LoginViewSet, basename='login'),
router.register('kb/query', KBQueryViewSet, basename='kb-query'),
router.register('admin/usage-summary', UsageSummaryViewSet, basename='usage-summary')

urlpatterns = [
    path('', include(router.urls)),
]
