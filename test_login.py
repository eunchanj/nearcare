import requests

# Flask 앱이 실행 중인 URL
BASE_URL = "http://localhost:8082"

# 세션 객체 생성 (쿠키 유지)
session = requests.Session()

# 의료진 로그인 테스트
login_data = {
    'username': 'doctor',
    'password': 'doctor123',
    'user_type': 'doctor'
}

print("🔍 의료진 로그인 테스트...")
response = session.post(f"{BASE_URL}/login", data=login_data)
print(f"로그인 응답 상태: {response.status_code}")
print(f"리다이렉트 URL: {response.url}")

# 대시보드 접근
if '/dashboard' in response.url or response.status_code == 302:
    print("\n🏥 대시보드 페이지 접근...")
    dashboard_response = session.get(f"{BASE_URL}/dashboard")
    print(f"대시보드 응답 상태: {dashboard_response.status_code}")

    if dashboard_response.status_code == 200:
        # 페이지 내용 확인
        content = dashboard_response.text
        if '대상 환자 리스트업' in content:
            print("✅ 대시보드 페이지 로드 성공!")

            # 환자 수 확인
            import re
            patient_count = len(re.findall(r'patient\d+', content))
            print(f"📊 표시된 환자 수: {patient_count}명")
        else:
            print("❌ 대시보드 페이지 내용이 올바르지 않습니다.")
            if '로그인' in content:
                print("⚠️ 로그인 페이지로 리다이렉트되었습니다.")
    else:
        print(f"❌ 대시보드 접근 실패: {dashboard_response.status_code}")
else:
    print("❌ 로그인 실패 또는 리다이렉트 실패")

print("\n✅ 테스트 완료!")