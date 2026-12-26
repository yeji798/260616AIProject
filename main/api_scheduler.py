# main/api_scheduler.py
import requests
from django.conf import settings
from datetime import datetime
from django.utils import timezone
from .models import Program


def fetch_and_filter_art_programs():
    """ 
    공공 API 서버에서 데이터를 호출하여 
    [미술] 분야이면서 [아동] 대상인 정밀 타겟 데이터만 필터링해 DB에 적재합니다.
    """
    # 💡 다운로드 받으신 공공데이터의 오픈 API 상세정보에 적힌 '오픈API 호출 URL' 주소를 적어줍니다.
    url = "https://api.odcloud.kr/api/15156832/v1/uddi:68e3921d-dca1-4d0e-8357-d239c02a41d0" 
    
    params = {
        'serviceKey': settings.PUBLIC_DATA_API_KEY,
        'pageNo': '1',
        'numOfRows': '100',  # 한 번에 100개씩 넉넉하게 긁어와서 필터링합니다.
        'type': 'json'
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            # API 스펙에 맞춰 데이터 리스트 추출 (보통 response -> body -> items 구조입니다)
            items = data.get('response', {}).get('body', {}).get('items', [])
            
            if not items:
                print("⚠️ 수집된 API 원본 데이터가 비어있습니다.")
                return

            success_count = 0
            
            for item in items:
                # 1️⃣ API JSON 데이터에서 엑셀 필드 매칭하여 값 추출
                program_field = item.get('programCategory', '')  # 엑셀의 '프로그램분야'
                target_field = item.get('programTarget', '')    # 엑셀의 '프로그램대상'
                
                # 2️⃣ [핵심 요구사항] 정밀 필터링 가동!
                # 프로그램 분야에 '미술'이 무조건 들어가야 하고, 대상에 '아동' 혹은 '어린이'가 있어야 함
                is_art = '미술' in program_field
                is_child = ('아동' in target_field or '어린이' in target_field or '초등' in target_field)
                
                if not (is_art and is_child):
                    continue # 두 조건 중 하나라도 만족하지 못하면 다음 데이터로 패스!

                # 3️⃣ 필터 통과 시 필요한 정보 추출
                title = item.get('programNm')        # 엑셀의 '프로그램명'
                place_name = item.get('operInsttNm') # 엑셀의 '운영장소명'
                address = item.get('operRoadnmadr')  # 엑셀의 '운영주소'
                
                # 날짜 처리 ('2026-07-01' 또는 '20260701' 포맷에 맞춤 가공)
                start_date_str = item.get('operPntBeginDe') # 엑셀의 '운영기간시작'
                end_date_str = item.get('operPntEndDe')     # 엑셀의 '운영기간종료'
                
                start_date = None
                end_date = None
                
                try:
                    if start_date_str:
                        start_date = datetime.strptime(start_date_str.replace('-', '').strip(), '%Y%m%d').date()
                    if end_date_str:
                        end_date = datetime.strptime(end_date_str.replace('-', '').strip(), '%Y%m%d').date()
                except Exception as date_err:
                    print(f"날짜 변환 오류 발생 ({title}): {date_err}")

                # 4️⃣ 장고 DB에 중복 방지 저장 연동 (동일 제목 + 동일 장소면 기존 데이터 업데이트)
                program, created = Program.objects.update_or_create(
                    title=title,
                    place_name=place_name,
                    defaults={
                        'category': 'experience',       # 🎨 유화/미술 체험이므로 '체험' 카테고리 매핑
                        'roadmap_stage': 3,             # 📈 로드맵 3단계: 체험 활동으로 지정!
                        'address': address if address else "주소 정보 없음",
                        'min_age': 4,                   # 아동용 기본 나이 최소값
                        'max_age': 10,                  # 아동용 기본 나이 최대값
                        'start_date': start_date,
                        'end_date': end_date,
                        'is_always_open': False
                        # 💡 꿀팁: Program 모델의 save() 오버라이딩 덕분에,
                        # 여기서 'address'가 들어가면서 카카오 API를 타고 위경도(latitude, longitude)가 자동 생성됩니다!
                    }
                )
                
                if created:
                    success_count += 1
            
            print(f"✅ 필터링 수집 완료! 총 {success_count}개의 [어린이 미술 체험] 프로그램이 장고 DB에 새롭게 탑재되었습니다.")
            
    except Exception as e:
        print(f"🚨 공공 데이터 API 수집 실패 오류: {e}")