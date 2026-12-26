from django.shortcuts import get_object_or_404, render, redirect
from .models import Application, Program, UserProfile, NotificationSetting
from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
import json

# Create your views here.

# views.py 내의 home 함수 최종 보정본

def home(request):
    # 1. 1번 유저 프로필 확보 (닉네임, 자녀 이름, 자녀 나이, 주소 등 포함)
    user_profile = UserProfile.objects.filter(id=1).first()
    
    recommended_programs = []
    sub_title = "지우와 함께 즐거운 예술 여정을 떠나보세요!"

    if user_profile:
        # 기본 쿼리셋 준비 (사용자의 현재 로드맵 단계와 일치하는 전체 프로그램)
        program_queryset = Program.objects.filter(roadmap_stage=user_profile.roadmap_stage)
        
        # 2. 🔥 자녀 연령 맞춤 필터링 조건 추가
        # 자녀 나이(child_age)가 입력되어 있는 경우에만 연령 필터를 작동시킵니다.
        if user_profile.child_age is not None:
            child_age = user_profile.child_age
            
            # 최소 연령(min_age)은 자녀 나이보다 작거나 같아야 하고 (min_age <= child_age)
            # 최대 연령(max_age)은 자녀 나이보다 크거나 같아야 함 (max_age >= child_age)
            program_queryset = program_queryset.filter(
                min_age__lte=child_age,
                max_age__gte=child_age
            )
        
        # 3. 필터링된 상품들을 최신 등록 순으로 최종 확보
        recommended_programs = program_queryset.order_by('-id')
        
        # 4. 단계별 배너 서브타이틀 멘트 튜닝
        stage_ment_map = {
            1: f"이번 주말, {user_profile.child_name}와 함께 감수성을 깨우는 전시회 어떠세요?",
            2: f"차근차근 탄탄하게! {user_profile.child_name}의 미술적 깊이를 더해줄 이론 교육이에요.",
            3: f"손으로 직접 느끼는 감각! {user_profile.child_name}와 유화/미술 체험을 즐겨봐요.",
            4: f"자신감을 키울 기회! {user_profile.child_name}가 부담 없이 도전하기 좋은 공모전이에요.",
            5: f"최종 마스터 피스! {user_profile.child_name}만의 독창적인 심화 프로젝트를 시작합니다."
        }
        sub_title = stage_ment_map.get(user_profile.roadmap_stage, sub_title)

    context = {
        'user_profile': user_profile,
        'recommended_programs': recommended_programs,
        'sub_title': sub_title,
    }
    return render(request, 'main/home.html', context)

def category_list(request):
    category_slug = request.GET.get('category', 'exhibit')
    # 💡 항상 안전하게 1번 기준 프로필을 로드합니다.
    user_profile = UserProfile.objects.filter(id=1).first()
    
    category_map = {
        'exhibit': '전시',
        'education': '교육',
        'experience': '체험',
        'contest': '공모전'
    }
    category_name = category_map.get(category_slug, '전시')
    programs = Program.objects.filter(category=category_slug)
    
    context = {
        'programs': programs,
        'category_name': category_name,
        'user_profile': user_profile,
    }
    return render(request, 'main/category_list.html', context)

# 🛠️ 1. 마이페이지 뷰 보완 (id=1 데이터로 확실하게 세팅)
# def mypage(request):
#     # 💡 무조건 id=1로 고정하여 가져옵니다.
#     profile, created = UserProfile.objects.get_or_create(
#         id=1, 
#         defaults={'nickname': '마이프렌드', 'child_name': '지우'}
#     )
    
#     if request.method == "POST":
#         profile.nickname = request.POST.get("nickname", "마이프렌드")
#         profile.child_age = request.POST.get("child_age") or None
#         profile.address = request.POST.get("address", "").strip()
#         profile.save()
#         return redirect('mypage')
        
#     return render(request, 'main/mypage.html', {'profile': profile})
def mypage(request):
    # 💡 [기존 유지] 무조건 id=1로 고정하여 가져옵니다.
    profile, created = UserProfile.objects.get_or_create(
        id=1, 
        defaults={'nickname': '마이프렌드', 'child_name': '지우'}
    )
    
    # [기존 유지] 프로필 수정 처리 (POST)
    if request.method == "POST":
        profile.nickname = request.POST.get("nickname", "마이프렌드")
        profile.child_age = request.POST.get("child_age") or None
        profile.address = request.POST.get("address", "").strip()
        profile.save()
        return redirect('mypage')
        
    # 💡 [신규 추가] 1번 유저의 신청 내역을 최신순으로 가져옵니다.
    applications = Application.objects.filter(user_profile=profile).select_related('program')
        
    # 💡 context에 applications를 추가해서 보냅니다.
    return render(request, 'main/mypage.html', {
        'profile': profile,
        'applications': applications  # 이제 html에서 {% for %}나 .count를 쓸 수 있어요!
    })

def roadmap(request):
    # 로드맵 전체 페이지용 데이터 연동
    user_profile = UserProfile.objects.filter(id=1).first()
    return render(request, 'main/roadmap.html', {'user_profile': user_profile})

def search_view(request):
    query = request.GET.get('q', '').strip()
    results = []
    user_profile = UserProfile.objects.filter(id=1).first()

    if query:
        results = Program.objects.filter(
            Q(title__icontains=query) | Q(location__icontains=query)
        ).distinct()

    context = {
        'query': query,
        'results': results,
        'results_count': len(results) if results else 0,
        'user_profile': user_profile,
    }
    return render(request, 'main/search.html', context)

def program_detail(request, program_id):
    program = get_object_or_404(Program, id=program_id)
    user_profile = UserProfile.objects.filter(id=1).first() 
    
    # 💡 [신규 추가] 1번 유저가 이 프로그램을 이미 신청했는지 체크 (True 또는 False 반환)
    is_applied = Application.objects.filter(user_profile=user_profile, program=program).exists()
    
    context = {
        'program': program,
        'user_profile': user_profile,
        'is_applied': is_applied, # 💡 템플릿으로 True/False 여부를 보냅니다.
    }
    return render(request, 'main/program_detail.html', context)

# 🛠️ 2. 정보 관리 수정 뷰 보완 (id=1 매칭 및 싱크 완료)
def profile_edit_view(request):
    profile, created = UserProfile.objects.get_or_create(
        id=1, 
        defaults={'nickname': '마이프렌드', 'child_name': '지우'}
    )

    if request.method == "POST":
        profile.nickname = request.POST.get("nickname", "").strip() or "마이프렌드"
        profile.child_name = request.POST.get("child_name", "").strip() or "지우"
        
        child_age = request.POST.get("child_age", "")
        profile.child_age = int(child_age) if child_age.isdigit() else None
        profile.address = request.POST.get("address", "").strip()
        
        # 💡 선택 폼에서 입력된 숫자를 낚아채서 저장합니다.
        profile.roadmap_stage = int(request.POST.get("roadmap_stage", 1))
        
        profile.save()
        return redirect("mypage")

    context = {
        'profile': profile,
        'roadmap_choices': UserProfile.ROADMAP_CHOICES # 수정 화면 select 박스 생성용 옵션
    }
    return render(request, 'main/profile_edit.html', context)


def toggle_wishlist(request, program_id):
    profile = UserProfile.objects.filter(id=1).first()
    program = get_object_or_404(Program, id=program_id)
    
    if profile and profile.wishlist.filter(id=program.id).exists():
        profile.wishlist.remove(program)
        wished = False
    elif profile:
        profile.wishlist.add(program)
        wished = True
    else:
        wished = False
        
    return JsonResponse({'wished': wished})


def wishlist_view(request):
    profile = UserProfile.objects.filter(id=1).first()
    wishlist_programs = profile.wishlist.all() if profile else []
    
    context = {
        'profile': profile,
        'programs': wishlist_programs
    }
    return render(request, 'main/wishlist.html', context)


# views.py 맨 아래에 추가

def application_list(request):
    # 무조건 id=1인 유저의 프로필을 가져옴
    profile = UserProfile.objects.filter(id=1).first()
    
    # 해당 유저의 신청 내역을 최신순으로 가져옴
    applications = Application.objects.filter(user_profile=profile).select_related('program')
    
    # 💡 마이페이지 폴더 구조(main/)에 맞춰 렌더링 경로 설정
    return render(request, 'main/application_list.html', {
        'applications': applications
    })

def apply_program(request, program_id):
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        # 테스트 기준인 id=1 유저를 가져옵니다.
        user_profile = get_object_or_404(UserProfile, id=1)
        program = get_object_or_404(Program, id=program_id)
        
        # 이미 신청한 내역이 있는지 확인
        application, created = Application.objects.get_or_create(
            user_profile=user_profile,
            program=program,
            defaults={'status': 'pending'} # 기본값: 신청 완료
        )
        
        # created가 True면 새로 신청된 것, False면 이미 신청했던 것
        return JsonResponse({
            'success': True,
            'created': created,
            'status_display': application.get_status_display()
        })
        
    return JsonResponse({'success': False}, status=400)

# views.py에서 수정

def cancel_application(request, app_id):
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        # 💡 안전하게 id=1 유저의 해당 신청 내역을 가져옵니다.
        application = get_object_or_404(Application, id=app_id, user_profile__id=1)
        
        # 💡 DB에서 데이터를 아예 삭제합니다!
        application.delete() 
        
        return JsonResponse({'success': True})
            
    return JsonResponse({'success': False}, status=400)

def update_roadmap(request):
    if request.method == "POST":
        # 예제 기준 id=1 유저를 트래킹하여 단계를 교체합니다.
        user_profile = get_object_or_404(UserProfile, id=1)
        new_stage = request.POST.get('roadmap_stage')
        
        if new_stage:
            user_profile.roadmap_stage = int(new_stage)
            user_profile.save()
            
    return redirect('roadmap') # 수정 완료 후 다시 로드맵 페이지로 복귀

def notification_setting_view(request):
    # 시스템 기준 1번 유저의 프로필을 가져옵니다.
    user_profile = UserProfile.objects.filter(id=1).first()
    
    # 1번 유저의 알림 설정 정보가 없으면 기본값으로 자동 생성
    setting, created = NotificationSetting.objects.get_or_create(user_profile=user_profile)
    
    # [확인용 보너스 로직] 현재 유저가 찜(wishlist)해놓은 프로그램 중 마감 임박(예: 3일 이내)한 프로그램 개수 파악
    wishlist_programs = user_profile.wishlist.all()
    today = timezone.now().date()
    deadline_imminent_count = 0
    
    for program in wishlist_programs:
        if program.end_date and not program.is_always_open:
            days_left = (program.end_date - today).days
            if 0 <= days_left <= 7: # 마감이 0일~7일 남은 프로그램들
                deadline_imminent_count += 1
    
    context = {
        'setting': setting,
        'wishlist_count': wishlist_programs.count(),              # 총 찜한 개수
        'deadline_imminent_count': deadline_imminent_count,      # 마감 임박 개수
    }
    return render(request, 'main/notification_setting.html', context)

def toggle_notification_api(request):
    """ 사용자가 토글 스위치를 On/Off 할 때 호출되는 비동기 API """
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            alert_type = data.get('alert_type') # 'wishlist_deadline' 또는 'new_program'
            is_active = data.get('is_active')   # True 또는 False
            
            user_profile = UserProfile.objects.filter(id=1).first()
            setting = user_profile.notification_setting
            
            if alert_type == 'wishlist_deadline':
                setting.wishlist_deadline_alert = is_active
            elif alert_type == 'new_program':
                setting.new_program_alert = is_active
                
            setting.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
            
    return JsonResponse({'success': False}, status=400)