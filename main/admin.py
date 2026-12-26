from django.conf import settings
from django.contrib import admin
from django.shortcuts import render, redirect
from django.urls import path
from django import forms
from django.contrib import messages
from .models import Application, Program, UserProfile
import openpyxl
from datetime import datetime
import requests


class ExcelImportForm(forms.Form):
    excel_file = forms.FileField(label="엑셀 파일 (.xlsx)")


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_category_display', 'title', 'place_name', 'roadmap_stage', 'age_display', 'd_day', 'distance_display')
    list_filter = ('category', 'roadmap_stage')
    search_fields = ('title', 'place_name', 'address')

    # 🚨 액션(actions)은 깔끔하게 제거하고, 템플릿만 연동합니다.
    change_list_template = "admin/program_changelist.html"

    def get_urls(self):
        urls = super().get_urls()
        # 💡 URL 경로에 엑셀 임포트와 API 수집 경로를 나란히 등록합니다.
        custom_urls = [
            path('import-excel/', self.admin_site.admin_view(self.import_excel), name='program_import_excel'),
            path('fetch-api/', self.admin_site.admin_view(self.fetch_api_data), name='program_fetch_api'),
        ]
        return custom_urls + urls

    # [1] 공공 API 데이터 수집 뷰 함수 (독립 버튼과 연결됨)
    def fetch_api_data(self, request):
        url = "https://api.odcloud.kr/api/15156832/v1/uddi:68e3921d-dca1-4d0e-8357-d239c02a41d0"
        params = {
            'serviceKey': settings.PUBLIC_DATA_API_KEY,
            'page': 1,
            'perPage': 100,
            'returnType': 'JSON'
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                api_data = response.json()
                items = api_data.get('data', [])
                
                if not items:
                    messages.warning(request, "공공 API 원본 데이터 풀이 비어있습니다.")
                    return redirect("..")

                success_count = 0
                # main/admin.py의 fetch_api_data 내부 데이터 가공 루프 영역
                for item in items:
                    program_category = item.get('프로그램분야', item.get('programCategory', ''))
                    program_target = item.get('프로그램대상', item.get('programTarget', ''))

                    # 🎯 [필터 조건 1] 미술 분야 + 아동 대상 체크
                    if '미술' not in str(program_category) or '아동' not in str(program_target):
                        continue

                    # 데이터 가져오기 및 공백 제거
                    title = str(item.get('프로그램명', item.get('programNm', ''))).strip()
                    place_name = str(item.get('운영장소명', item.get('operInsttNm', ''))).strip()
                    address = str(item.get('운영주소', item.get('operRoadnmadr', ''))).strip()

                    # 🚨 [필터 조건 2] 필수 데이터가 비어있으면(?) 그냥 쿨하게 넘겨버리기!
                    # 'None', 'nan', 빈 문자열 등 유효하지 않은 데이터 가차없이 컷!
                    if not title or title in ['None', 'nan', '']:
                        continue
                    if not place_name or place_name in ['None', 'nan', '']:
                        continue
                    if not address or address in ['None', 'nan', '']:
                        continue # 💡 주소가 없으면 카카오 API 거리 계산도 안 되니 넘기는 게 이득입니다.

                    # --------------------------------------------------------
                    # 날짜 가공 처리 (이하 코드는 기존과 동일합니다)
                    start_date_raw = item.get('운영기간시작', item.get('operPntBeginDe', None))
                    end_date_raw = item.get('운영기간종료', item.get('operPntEndDe', None))
                    
                    start_date, end_date = None, None
                    try:
                        if start_date_raw:
                            start_date = datetime.strptime(str(start_date_raw).replace('-', '').strip()[:8], '%Y%m%d').date()
                        if end_date_raw:
                            end_date = datetime.strptime(str(end_date_raw).replace('-', '').strip()[:8], '%Y%m%d').date()
                    except Exception:
                        pass

                    # 완벽한 데이터만 중복 방지 저장
                    program, created = Program.objects.update_or_create(
                        title=title, place_name=place_name,
                        defaults={
                            'category': 'experience',
                            'roadmap_stage': 3,
                            'address': address,
                            'min_age': 4, 'max_age': 10,
                            'start_date': start_date, 'end_date': end_date,
                            'is_always_open': False
                        }
                    )
                    if created:
                        success_count += 1
                
                messages.success(request, f"🎯 공공 API 동기화 완료! [미술+아동] 조건에 맞는 신규 데이터 {success_count}건이 추가되었습니다.")
            else:
                messages.error(request, f"공공 API 서버 응답 실패 (코드: {response.status_code})")
        except Exception as e:
            messages.error(request, f"🚨 API 연동 오류 발생: {e}")
            
        return redirect("..")

    # [2] 기존 엑셀 파일 일괄 등록 로직 유지
    def import_excel(self, request):
        if request.method == "POST":
            form = ExcelImportForm(request.POST, request.FILES)
            if form.is_valid():
                excel_file = request.FILES['excel_file']
                try:
                    wb = openpyxl.load_workbook(excel_file, data_only=True)
                    sheet = wb.active
                    success_count = 0
                    error_count = 0
                    category_map = {'전시': 'exhibit', '교육': 'education', '체험': 'experience', '공모전': 'contest'}

                    for row in sheet.iter_rows(min_row=2, values_only=True):
                        if not row or row[0] is None:
                            continue
                        try:
                            title = str(row[0]).strip()
                            category_kor = str(row[1]).strip()
                            category = category_map.get(category_kor, 'exhibit')
                            roadmap_stage = int(str(row[2]).replace('단계', '').strip())
                            place_name = str(row[3]).strip()
                            address = str(row[4]).strip() if row[4] else ""
                            min_age = int(row[5]) if row[5] is not None else 0
                            max_age = int(row[6]) if row[6] is not None else 99
                            
                            start_date = row[7]
                            if isinstance(start_date, str):
                                start_date = datetime.strptime(start_date.strip(), "%Y-%m-%d").date()
                            elif isinstance(start_date, datetime):
                                start_date = start_date.date()
                                
                            end_date = row[8]
                            if isinstance(end_date, str):
                                end_date = datetime.strptime(end_date.strip(), "%Y-%m-%d").date()
                            elif isinstance(end_date, datetime):
                                end_date = end_date.date()

                            link_url = str(row[9]).strip() if row[9] else None

                            Program.objects.create(
                                title=title, category=category, roadmap_stage=roadmap_stage,
                                place_name=place_name, address=address, min_age=min_age, max_age=max_age,
                                start_date=start_date, end_date=end_date, link_url=link_url
                            )
                            success_count += 1
                        except Exception as e:
                            print(f"행 데이터 파싱 에러: {e}")
                            error_count += 1
                            continue

                    messages.success(request, f"엑셀 업로드 완료! 성공: {success_count}건 / 실패: {error_count}건")
                    return redirect("..")
                except Exception as e:
                    messages.error(request, f"엑셀 파일 처리 중 오류가 발생했습니다: {e}")
                    return redirect("..")
        else:
            form = ExcelImportForm()

        context = {
            **self.admin_site.each_context(request),
            'form': form,
            'title': "프로그램 엑셀 일괄 등록"
        }
        return render(request, "admin/excel_import.py.html", context)


admin.site.register(UserProfile)

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user_profile', 'program', 'status', 'applied_at')
    list_display_links = ('id', 'program')
    list_filter = ('status', 'applied_at')
    search_fields = ('user_profile__nickname', 'program__title')