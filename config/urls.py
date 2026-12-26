"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from main import views

##### 이미지처리
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='index'),
    path('category/', views.category_list, name='category_list'),
    path('mypage/', views.mypage, name='mypage'),
    path('roadmap/', views.roadmap, name='roadmap'),
    path('search/', views.search_view, name='search'), # 하단 탭 검색용 매핑
    path('program/<int:program_id>/', views.program_detail, name='program_detail'),
    path('mypage/edit/', views.profile_edit_view, name='profile_edit'),
    path('program/<int:program_id>/wish/', views.toggle_wishlist, name='toggle_wishlist'),
    path('mypage/wishlist/', views.wishlist_view, name='wishlist'),
    path('mypage/applications/', views.application_list, name='application_list'),
    path('program/<int:program_id>/apply/', views.apply_program, name='apply_program'),
    # urls.py에 경로 매핑 추가
    path('mypage/applications/<int:app_id>/cancel/', views.cancel_application, name='cancel_application'),
    path('mypage/roadmap/', views.update_roadmap, name='update_roadmap'),
    path('mypage/notification/', views.notification_setting_view, name='notification_setting'),
    path('mypage/notification/toggle-api/', views.toggle_notification_api, name='toggle_notification_api'),
]

# 🚨 핵심: 개발 환경에서 미디어 파일 주소를 연결해주는 설정
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
