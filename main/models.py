from django.conf import settings
from django.db import models
from django.utils import timezone
import math
import requests


def get_coords_from_address(address):
    """
    텍스트 주소를 읽어 카카오 API를 통해 (위도, 경도)를 반환하는 헬퍼 함수
    💡 한글 인코딩 오류(latin-1) 방지를 위해 params 옵션으로 쿼리를 전달합니다.
    """
    if not address:
        return None, None
        
    url = "https://dapi.kakao.com/v2/local/search/address.json"
    headers = {"Authorization": f"KakaoAK {settings.KAKAO_REST_API_KEY}"}
    params = {"query": address} # 🔍 안전한 자동 한글 인코딩 처리
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=5)
        if response.status_code == 200:
            result = response.json()
            if result.get('documents'):
                lon = float(result['documents'][0]['x'])
                lat = float(result['documents'][0]['y'])
                return lat, lon
    except Exception as e:
        print(f"카카오 주소 변환 중 오류 발생: {e}")
        
    return None, None


class Program(models.Model):
    CATEGORY_CHOICES = [
        ('exhibit', '전시'),
        ('education', '교육'),
        ('experience', '체험'),
        ('contest', '공모전'),
    ]
    # 💡 프로그램이 속하는 로드맵 단계 정의 (공통 사용)
    ROADMAP_CHOICES = [
        (1, '전시 관람'),
        (2, '이론 학습'),
        (3, '체험 활동'),
        (4, '공모전 도전'),
        (5, '심화 프로젝트'),
    ]
    title = models.CharField(max_length=200, verbose_name="프로그램명")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)

    # 💡 [신규 필수 속성] 이 프로그램이 어느 로드맵 단계용 추천인지 분류합니다.
    roadmap_stage = models.IntegerField(
        choices=ROADMAP_CHOICES, 
        default=1, 
        verbose_name="적정 로드맵 단계"
    )
    
    place_name = models.CharField(max_length=100, verbose_name="장소명(사용자 표시용)", default="미술관") 
    address = models.CharField(max_length=200, verbose_name="실제 주소(거리 계산용)", default="") 
    location = models.CharField(max_length=100, verbose_name="기존 장소 필드(참고용)", blank=True) 

    min_age = models.IntegerField(verbose_name="최소 연령")
    max_age = models.IntegerField(verbose_name="최대 연령")
    image = models.ImageField(upload_to='programs/', blank=True)

    is_always_open = models.BooleanField(default=False, verbose_name="상시운영 여부")
    start_date = models.DateField(null=True, blank=True, verbose_name="시작일")
    end_date = models.DateField(null=True, blank=True, verbose_name="종료일(마감일)")

    latitude = models.FloatField(null=True, blank=True, verbose_name="장소 위도")
    longitude = models.FloatField(null=True, blank=True, verbose_name="장소 경도")

    link_url = models.URLField(max_length=500, blank=True, null=True, verbose_name="공식 사이트 링크")

    @property
    def d_day(self):
        if self.is_always_open:
            return "상시운영"
        if self.end_date:
            today = timezone.now().date()
            time_to_end = self.end_date - today
            days_left = time_to_end.days
            
            if days_left < 0:
                return "종료됨"
            elif days_left == 0:
                return "D-Day"
            else:
                return f"D-{days_left}"
        return "기간미정"

    @property
    def age_display(self):
        if self.min_age == 0 and self.max_age == 99:
            return "전연령"
        return f"{self.min_age}~{self.max_age}세"
    
    # 🚨 [수정 완료] 이제 뷰와 똑같이 무조건 1번 유저의 위치를 기준으로 거리를 계산합니다!
    @property
    def distance_display(self):
        try:
            from .models import UserProfile
            home_profile = UserProfile.objects.filter(id=1).first()
            
            # 🔍 어디서 데이터가 누락되었는지 터미널에 실시간 출력을 해줍니다.
            if not home_profile:
                print("🚨 [거리계산 에러] 데이터베이스에 id=1번 유저 프로필이 아예 존재하지 않습니다!")
                return "거리미정"
            if not home_profile.latitude or not home_profile.longitude:
                print(f"🚨 [거리계산 에러] 유저 프로필(id=1)은 있으나, 위경도 값이 비어있습니다! (현재 주소: {home_profile.address})")
                return "거리미정"
            if not self.latitude or not self.longitude:
                print(f"🚨 [거리계산 에러] 프로그램 '{self.title}'의 위경도 좌표가 비어있습니다! (현재 주소: {self.address})")
                return "거리미정"
                
            lat1, lon1 = home_profile.latitude, home_profile.longitude
            lat2, lon2 = self.latitude, self.longitude
            
            R = 6371.0
            dlat = math.radians(lat2 - lat1)
            dlon = math.radians(lon2 - lon1)
            
            a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
            distance = R * c
            
            return f"{distance:.1f}km"
        except Exception as e:
            print(f"🚨 [거리계산 시스템 에러] 예상치 못한 오류: {e}")
            return "거리미정"

    def save(self, *args, **kwargs):
        if self.place_name and not self.location:
            self.location = self.place_name
            
        if self.address:
            lat, lon = get_coords_from_address(self.address)
            if lat and lon:
                self.latitude = lat
                self.longitude = lon
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.get_category_display()}] {self.title} ({self.place_name})"
    

class UserProfile(models.Model):
    # 💡 로드맵 상수 정의 (1단계 ~ 5단계 순서쌍 정렬)
    ROADMAP_CHOICES = [
        (1, '전시 관람'),
        (2, '이론 학습'),
        (3, '체험 활동'),
        (4, '공모전 도전'),
        (5, '심화 프로젝트'),
    ]

    nickname = models.CharField(max_length=50, default="마이프렌드", verbose_name="닉네임")
    child_age = models.IntegerField(null=True, blank=True, verbose_name="자녀 나이")
    child_name = models.CharField(max_length=100, verbose_name="자녀 이름")
    
    address = models.CharField(max_length=200, blank=True, verbose_name="집 주소(텍스트)")
    latitude = models.FloatField(null=True, blank=True, verbose_name="집 위도")
    longitude = models.FloatField(null=True, blank=True, verbose_name="집 경도")

    # 💡 숫자로 단계를 비교하기 쉽게 IntegerField로 처리하며 기본값은 1단계입니다.
    roadmap_stage = models.IntegerField(
        choices=ROADMAP_CHOICES,
        default=1,
        verbose_name="예술 성장 로드맵 단계"
    )

    wishlist = models.ManyToManyField('Program', blank=True, related_name='wished_by', verbose_name="찜한 목록")

    def save(self, *args, **kwargs):
        if self.address:
            lat, lon = get_coords_from_address(self.address)
            if lat and lon:
                self.latitude = lat
                self.longitude = lon
        super().save(*args, **kwargs)

    def __str__(self):
        return f"내 위치 설정 ({self.nickname})"

# models.py 맨 아래에 추가해 주세요!

class Application(models.Model):
    STATUS_CHOICES = [
        ('pending', '신청 완료'),
        ('approved', '참가 확정'),
        ('canceled', '신청 취소'),
        ('completed', '체험 완료'),
    ]

    # ForeignKey로 UserProfile과 Program을 연결합니다.
    user_profile = models.ForeignKey(
        UserProfile, 
        on_delete=models.CASCADE, 
        related_name='applications', 
        verbose_name="신청 회원"
    )
    program = models.ForeignKey(
        Program, 
        on_delete=models.CASCADE, 
        related_name='applications', 
        verbose_name="신청 프로그램"
    )
    
    # 신청한 날짜 및 상태
    applied_at = models.DateTimeField(auto_now_add=True, verbose_name="신청 일시")
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='pending', 
        verbose_name="진행 상태"
    )

    class Meta:
        verbose_name = "프로그램 신청 내역"
        verbose_name_plural = "프로그램 신청 내역 목록"
        ordering = ['-applied_at']  # 최신 신청 내역이 먼저 나오도록 정렬

    def __str__(self):
        return f"{self.user_profile.nickname} - {self.program.title} ({self.get_status_display()})"  
    

# main/models.py 맨 아래에 추가 (NotificationSetting)

class NotificationSetting(models.Model):
    user_profile = models.OneToOneField(
        UserProfile, 
        on_delete=models.CASCADE, 
        related_name='notification_setting',
        verbose_name="사용자 프로필"
    )
    # 💡 유저의 wishlist에 담긴 프로그램들의 마감일을 계산해서 알려줄지 결정하는 토글 스위치용 필드
    wishlist_deadline_alert = models.BooleanField(default=True, verbose_name="찜한 프로젝트 마감일 알림")
    new_program_alert = models.BooleanField(default=True, verbose_name="새로운 추천 프로그램 알림")

    def __str__(self):
        return f"{self.user_profile.nickname}의 알림 설정"