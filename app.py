from flask import Flask, render_template, request, session, redirect, url_for, jsonify, send_file, make_response
import random
import json
from datetime import datetime
import os
from dotenv import load_dotenv
import sqlite3
import io
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib import colors
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

# 환경 변수 로드
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'nearcare_secret_key_2025')

# GEMINI API 설정
print(f"🔍 GEMINI 디버깅: GEMINI_AVAILABLE = {GEMINI_AVAILABLE}")
print(f"🔍 GEMINI 디버깅: API KEY 존재 = {'있음' if os.getenv('GEMINI_API_KEY') else '없음'}")

if GEMINI_AVAILABLE and os.getenv('GEMINI_API_KEY'):
    try:
        genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
        gemini_model = genai.GenerativeModel('gemini-1.5-flash')
        print("✅ GEMINI 모델 초기화 성공!")
    except Exception as e:
        print(f"❌ GEMINI 모델 초기화 실패: {e}")
        gemini_model = None
else:
    print("❌ GEMINI API 사용 불가 (패키지 미설치 또는 API 키 없음)")
    gemini_model = None

print(f"🔍 최종 gemini_model 상태: {'로드됨' if gemini_model else '없음'}")

# GEMINI API 테스트
def test_gemini_api():
    """GEMINI API 작동 테스트"""
    if gemini_model:
        try:
            test_response = gemini_model.generate_content("안녕하세요")
            if test_response and hasattr(test_response, 'text') and test_response.text:
                print(f"✅ GEMINI API 테스트 성공: {test_response.text[:50]}...")
                return True
            else:
                print("❌ GEMINI API 테스트 실패: 응답이 비어있음")
                return False
        except Exception as e:
            print(f"❌ GEMINI API 테스트 실패: {e}")
            return False
    else:
        print("❌ GEMINI 모델이 로드되지 않음")
        return False

# 앱 시작 시 GEMINI API 테스트
gemini_working = test_gemini_api()

# 데이터베이스 경로
DB_PATH = 'nearcare.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# 샘플 사용자 데이터 (호환성을 위해 유지)
users = {
    'patient': {'password': 'patient123', 'type': 'patient'},
    'doctor': {'password': 'doctor123', 'type': 'doctor'}
}

# 환자 데이터 저장소 (메모리 캐시)
patient_data = {}

@app.route('/')
def index():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    try:
        username = request.form['username']
        password = request.form['password']
        user_type = request.form['user_type']

        print(f"🔍 로그인 시도: {username} / {'*' * len(password)} (타입: {user_type})")

        # 먼저 데이터베이스에서 확인
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password))
            user = cursor.fetchone()
            conn.close()

            if user:
                print(f"✅ 데이터베이스 인증 성공: {user['username']} ({user['user_type']})")
                session['username'] = username
                session['user_type'] = user['user_type']

                if user['user_type'] == 'doctor':
                    print(f"🏥 의료진 로그인 - 대시보드로 리디렉션")
                    return redirect(url_for('dashboard'))
                else:
                    print(f"👤 환자 로그인 - 소변 검사로 리디렉션")
                    return redirect(url_for('urine_test'))
        except Exception as db_error:
            print(f"❌ 데이터베이스 오류: {db_error}")
            # 데이터베이스 오류 시 메모리 데이터 사용
            pass

        # 메모리 데이터에서 확인 (폴백)
        if username in users and users[username]['password'] == password:
            print(f"✅ 메모리 데이터 인증 성공: {username}")
            session['username'] = username
            session['user_type'] = users[username]['type']

            if users[username]['type'] == 'doctor':
                print(f"🏥 의료진 로그인 (메모리) - 대시보드로 리디렉션")
                return redirect(url_for('dashboard'))
            else:
                print(f"👤 환자 로그인 (메모리) - 소변 검사로 리디렉션")
                return redirect(url_for('urine_test'))

        print(f"❌ 인증 실패: {username}")
        return render_template('login.html', error='잘못된 로그인 정보입니다.')

    except Exception as e:
        print(f"❌ 로그인 처리 중 오류: {e}")
        return render_template('login.html', error='로그인 처리 중 오류가 발생했습니다.')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/urine_test')
def urine_test():
    if 'username' not in session:
        return redirect(url_for('index'))
    return render_template('urine_test.html')

@app.route('/submit_test', methods=['POST'])
def submit_test():
    if 'username' not in session:
        return redirect(url_for('index'))

    # 소변 검사 데이터 수집
    test_data = {
        'timestamp': datetime.now().isoformat(),
        'basic_info': {
            'age': request.form.get('age'),
            'gender': request.form.get('gender'),
            'height': request.form.get('height'),
            'weight': request.form.get('weight')
        },
        'urine_test': {
            'specific_gravity': request.form.get('specific_gravity'),
            'ph': request.form.get('ph'),
            'leukocytes': request.form.get('leukocytes'),
            'protein': request.form.get('protein'),
            'glucose': request.form.get('glucose'),
            'ketones': request.form.get('ketones'),
            'bilirubin': request.form.get('bilirubin')
        },
        'lifestyle': {
            'smoking': request.form.get('smoking'),
            'drinking': request.form.get('drinking'),
            'exercise': request.form.get('exercise')
        }
    }

    # AI 분석 시뮬레이션
    ai_results = simulate_ai_analysis(test_data)

    # 사용자 데이터 저장
    username = session['username']
    if username not in patient_data:
        patient_data[username] = []
    patient_data[username].append({
        'test_data': test_data,
        'ai_results': ai_results
    })

    session['latest_results'] = ai_results
    return redirect(url_for('results'))

@app.route('/results')
def results():
    if 'username' not in session or 'latest_results' not in session:
        return redirect(url_for('index'))

    results = session['latest_results']
    return render_template('results.html', results=results)

@app.route('/dashboard')
def dashboard():
    try:
        print(f"🏥 대시보드 접근 시도 - 세션: {dict(session)}")

        if 'username' not in session or session.get('user_type') != 'doctor':
            print(f"❌ 대시보드 접근 거부 - 권한 없음")
            return redirect(url_for('index'))

        print(f"✅ 의료진 권한 확인 완료: {session.get('username')}")

        # 모든 환자 데이터 수집
        all_patients = []

        # SQLite에서 데이터 가져오기
        try:
            print(f"🔍 데이터베이스에서 환자 데이터 조회 중...")
            conn = get_db_connection()
            cursor = conn.cursor()

            # 각 환자의 최신 데이터만 가져오기
            cursor.execute('''
                SELECT p1.* FROM patient_data p1
                INNER JOIN (
                    SELECT username, MAX(test_date) as max_date
                    FROM patient_data
                    GROUP BY username
                ) p2 ON p1.username = p2.username AND p1.test_date = p2.max_date
                ORDER BY p1.risk_level DESC, p1.test_date DESC
            ''')

            db_patients = cursor.fetchall()
            conn.close()

            print(f"✅ 데이터베이스에서 {len(db_patients)}명 환자 데이터 조회 완료")

            for patient in db_patients:
                try:
                    # AI 결과 재구성
                    ai_results = {
                        'blood_indicators': {
                            'eGFR': patient['egfr'] or 0,
                            'Creatinine': patient['creatinine'] or 0,
                            'HbA1c': patient['hba1c'] or 0,
                            'Glucose': patient['blood_glucose'] or 0,
                            'CRP': patient['crp'] or 0,
                            'WBC': patient['wbc'] or 0,
                            'PSA': patient['psa']
                        },
                        'bmi': patient['bmi'] or 0,
                        'health_report': [],
                        'recommendations': []
                    }

                    # JSON 파싱 안전하게 처리
                    try:
                        if patient['health_report']:
                            ai_results['health_report'] = json.loads(patient['health_report'])
                    except (json.JSONDecodeError, TypeError) as json_error:
                        print(f"⚠️ 건강 리포트 JSON 파싱 오류 ({patient['username']}): {json_error}")
                        ai_results['health_report'] = ["건강 리포트 데이터 오류"]

                    try:
                        if patient['recommendations']:
                            ai_results['recommendations'] = json.loads(patient['recommendations'])
                    except (json.JSONDecodeError, TypeError) as json_error:
                        print(f"⚠️ 권장사항 JSON 파싱 오류 ({patient['username']}): {json_error}")
                        ai_results['recommendations'] = ["권장사항 데이터 오류"]

                    patient_info = {
                        'username': patient['username'],
                        'last_test': patient['test_date'],
                        'ai_results': ai_results,
                        'risk_level': patient['risk_level'] or 'low',
                        'urine_protein': patient['protein']  # 소변 단백질 데이터 추가
                    }
                    all_patients.append(patient_info)

                except Exception as patient_error:
                    print(f"⚠️ 환자 데이터 처리 오류 ({patient['username']}): {patient_error}")
                    continue

        except Exception as db_error:
            print(f"❌ 데이터베이스 오류: {db_error}")
            # 메모리 데이터 폴백
            print(f"🔄 메모리 데이터로 폴백...")
            for username, records in patient_data.items():
                if records:
                    try:
                        latest_record = records[-1]
                        patient_info = {
                            'username': username,
                            'last_test': latest_record['test_data']['timestamp'],
                            'ai_results': latest_record['ai_results'],
                            'risk_level': calculate_risk_level(latest_record['ai_results'])
                        }
                        all_patients.append(patient_info)
                    except Exception as memory_error:
                        print(f"⚠️ 메모리 데이터 처리 오류 ({username}): {memory_error}")
                        continue

        print(f"✅ 대시보드 데이터 준비 완료: {len(all_patients)}명 환자")
        return render_template('dashboard.html', patients=all_patients)

    except Exception as e:
        print(f"❌ 대시보드 렌더링 오류: {e}")
        import traceback
        traceback.print_exc()
        return render_template('login.html', error='대시보드 로딩 중 오류가 발생했습니다.')

def generate_personalized_questions(latest_results):
    """건강 결과를 기반으로 개인화된 추천 질문 생성"""
    if not latest_results:
        return [
            "건강 검사는 어떻게 받나요?",
            "소변 검사로 무엇을 알 수 있나요?",
            "정기 검진은 왜 중요한가요?",
            "건강한 생활습관은 무엇인가요?"
        ]

    questions = []
    blood_indicators = latest_results.get('blood_indicators', {})

    # eGFR 기반 질문
    egfr = blood_indicators.get('eGFR', 0)
    if egfr < 60:
        questions.append("신장 기능이 걱정되는데 어떻게 관리해야 하나요?")
    elif egfr < 90:
        questions.append("신장 건강을 개선하려면 어떤 생활습관이 필요한가요?")
    else:
        questions.append("신장 건강을 유지하는 좋은 방법이 있나요?")

    # HbA1c 기반 질문
    hba1c = blood_indicators.get('HbA1c', 0)
    if hba1c >= 6.5:
        questions.append("혈당 조절이 잘 안되는데 식단 관리 방법을 알려주세요")
    elif hba1c >= 5.7:
        questions.append("당뇨 전단계라는데 예방 방법이 궁금해요")
    else:
        questions.append("혈당을 건강하게 유지하는 방법이 궁금해요")

    # CRP 기반 질문
    crp = blood_indicators.get('CRP', 0)
    if crp > 3.0:
        questions.append("염증 수치가 높은데 어떻게 낮출 수 있나요?")
    else:
        questions.append("염증을 예방하는 생활습관은 무엇인가요?")

    # BMI 기반 질문
    bmi = latest_results.get('bmi', 0)
    if bmi >= 25:
        questions.append("체중 관리를 위한 효과적인 운동법을 추천해주세요")
    elif bmi < 18.5:
        questions.append("건강한 체중 증가를 위한 방법이 궁금해요")
    else:
        questions.append("현재 체중을 유지하는 좋은 방법이 있나요?")

    return questions[:4]  # 최대 4개 질문 반환

@app.route('/chatbot')
def chatbot():
    if 'username' not in session:
        return redirect(url_for('index'))

    # 최근 검사 결과 가져오기
    latest_results = session.get('latest_results')
    personalized_questions = generate_personalized_questions(latest_results)
    return render_template('chatbot.html', latest_results=latest_results, personalized_questions=personalized_questions)

@app.route('/chat_message', methods=['POST'])
def chat_message():
    if 'username' not in session:
        return jsonify({'error': '로그인이 필요합니다.'})

    user_message = request.json.get('message', '')
    latest_results = session.get('latest_results')

    if not user_message:
        return jsonify({'error': '메시지를 입력해주세요.'})

    try:
        # GEMINI API를 활용한 건강 상담 챗봇
        response = generate_chatbot_response(user_message, latest_results)
        return jsonify({'response': response})
    except Exception as e:
        return jsonify({'error': f'챗봇 응답 생성 중 오류가 발생했습니다: {str(e)}'})

@app.route('/medical_consultation')
def medical_consultation():
    if 'username' not in session:
        return redirect(url_for('index'))

    latest_results = session.get('latest_results')
    return render_template('medical_consultation.html', latest_results=latest_results)

@app.route('/download_pdf')
def download_pdf():
    if 'username' not in session or 'latest_results' not in session:
        return redirect(url_for('index'))

    latest_results = session.get('latest_results')
    username = session.get('username')

    try:
        pdf_buffer = generate_health_report_pdf(latest_results, username)

        response = make_response(pdf_buffer.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=니어케어_건강리포트_{username}_{datetime.now().strftime("%Y%m%d")}.pdf'

        return response
    except Exception as e:
        return jsonify({'error': f'PDF 생성 중 오류가 발생했습니다: {str(e)}'}), 500

def simulate_ai_analysis(test_data):
    """AI 분석 시뮬레이션 함수 - 확장된 혈액 지표 포함"""
    # 실제 앱에서는 실제 AI 모델을 사용하거나 GEMINI API 호출

    # 기본 BMI 계산
    try:
        height = float(test_data['basic_info']['height']) / 100  # cm to m
        weight = float(test_data['basic_info']['weight'])
        bmi = weight / (height ** 2)
    except:
        bmi = 22.0

    # 소변 검사 값들을 기반으로 혈액 지표 추정 (시뮬레이션)
    protein_level = test_data['urine_test'].get('protein', '정상')
    glucose_level = test_data['urine_test'].get('glucose', '정상')
    leukocytes_level = test_data['urine_test'].get('leukocytes', 'negative')

    # eGFR 및 Creatinine 추정 (신장기능)
    if protein_level in ['3+', '4+']:
        egfr = random.uniform(30, 60)
        creatinine = random.uniform(1.5, 3.0)  # 높은 크레아티닌
    elif protein_level in ['1+', '2+']:
        egfr = random.uniform(60, 90)
        creatinine = random.uniform(1.1, 1.5)  # 경미한 상승
    else:
        egfr = random.uniform(90, 120)
        creatinine = random.uniform(0.6, 1.1)  # 정상

    # HbA1c 및 Glucose 추정
    if glucose_level in ['3+', '4+']:
        hba1c = random.uniform(8.0, 12.0)
        glucose = random.uniform(200, 400)  # mg/dL
    elif glucose_level in ['1+', '2+']:
        hba1c = random.uniform(6.5, 8.0)
        glucose = random.uniform(140, 200)
    else:
        hba1c = random.uniform(4.5, 6.0)
        glucose = random.uniform(70, 126)

    # CRP (염증 지표)
    if leukocytes_level in ['2+', '3+']:
        crp = random.uniform(5.0, 20.0)  # 염증 상승
    elif leukocytes_level == '1+':
        crp = random.uniform(3.0, 8.0)
    else:
        crp = random.uniform(0.1, 3.0)

    # WBC (백혈구 수치)
    if leukocytes_level in ['2+', '3+']:
        wbc = random.uniform(10000, 15000)  # 상승
    elif leukocytes_level == '1+':
        wbc = random.uniform(8000, 12000)
    else:
        wbc = random.uniform(4000, 10000)  # 정상

    # PSA (전립선, 남성만)
    if test_data['basic_info']['gender'] == 'male':
        age = int(test_data['basic_info'].get('age', 50))
        if age > 60:
            psa = random.uniform(1.0, 6.0)
        else:
            psa = random.uniform(0.5, 4.0)
    else:
        psa = None

    # urine_data를 적절한 타입으로 변환 (모든 소변 검사 항목 포함)
    urine_data_processed = test_data['urine_test'].copy()

    # 숫자형 값들 변환
    try:
        if 'specific_gravity' in urine_data_processed:
            urine_data_processed['specific_gravity'] = float(urine_data_processed['specific_gravity'])
        if 'ph' in urine_data_processed:
            urine_data_processed['ph'] = float(urine_data_processed['ph'])
    except (ValueError, TypeError):
        pass  # 변환 실패시 원본값 유지

    results = {
        'blood_indicators': {
            'eGFR': round(egfr, 1),
            'Creatinine': round(creatinine, 2),
            'HbA1c': round(hba1c, 1),
            'Glucose': round(glucose, 0),
            'CRP': round(crp, 2),
            'WBC': round(wbc, 0),
            'PSA': round(psa, 1) if psa else None
        },
        'urine_data': urine_data_processed,
        'bmi': round(bmi, 1),
        'health_report': generate_gemini_health_report(test_data, {
            'eGFR': egfr, 'Creatinine': creatinine, 'HbA1c': hba1c,
            'Glucose': glucose, 'CRP': crp, 'WBC': wbc, 'PSA': psa, 'BMI': bmi
        }),
        'recommendations': generate_personal_checklist(egfr, hba1c, crp, bmi, test_data)
    }

    return results

def generate_gemini_health_report(test_data, blood_results):
    """GEMINI API를 활용한 의료법 준수 건강 리포트 생성"""

    # 기본 정보 추출
    age = test_data['basic_info'].get('age', '미상')
    gender = '남성' if test_data['basic_info'].get('gender') == 'male' else '여성'

    # 의료법 준수 프롬프트 구성
    prompt = f"""
    다음은 {age}세 {gender} 환자의 소변 검사 기반 AI 추정 건강 지표입니다.
    의료법을 준수하여 진단이 아닌 건강 정보 제공 목적으로 리포트를 작성해주세요.

    **검사 결과:**
    - 신장기능 (eGFR): {blood_results['eGFR']:.1f} mL/min/1.73m²
    - 크레아티닌 (Creatinine): {blood_results['Creatinine']:.2f} mg/dL
    - 당화혈색소 (HbA1c): {blood_results['HbA1c']:.1f}%
    - 혈당 (Glucose): {blood_results['Glucose']:.0f} mg/dL
    - 염증지표 (CRP): {blood_results['CRP']:.2f} mg/L
    - 백혈구 (WBC): {blood_results['WBC']:.0f} /μL
    - BMI: {blood_results['BMI']:.1f}
    """ + (f"- 전립선 특이항원 (PSA): {blood_results['PSA']:.1f} ng/mL" if blood_results['PSA'] else "")

    prompt += """

    **작성 지침:**
    1. 정확히 5줄로 임상적 건강 정보 요약 작성
    2. 각 지표별 정상/주의/위험 범위와 임상적 의미 설명
    3. 이 결과는 AI 추정치이며 실제 진단이 아님을 명시
    4. 전문의 상담 권유 및 응급상황시 119 연락 안내
    5. 의료 취약계층도 이해할 수 있는 쉬운 용어 사용

    반드시 5줄로 구성하되, 각 줄은 한 가지 주요 건강 정보를 담아주세요.
    """

    try:
        if gemini_model:
            response = gemini_model.generate_content(prompt)
            if response and hasattr(response, 'text') and response.text:
                gemini_report = response.text.strip().split('\n')
                # 빈 줄 제거하고 실제 내용만 반환
                filtered_report = [line.strip() for line in gemini_report if line.strip()]
                if filtered_report:
                    return filtered_report
            # GEMINI 응답이 없거나 빈 경우 기본 리포트로 대체
            print("GEMINI API 응답이 비어있음, 기본 리포트 사용")
            return generate_health_report(
                blood_results['eGFR'], blood_results['HbA1c'],
                blood_results['CRP'], blood_results['BMI'], test_data
            )
        else:
            # GEMINI API 사용 불가시 기본 리포트 생성
            print("GEMINI API 사용 불가, 기본 리포트 사용")
            return generate_health_report(
                blood_results['eGFR'], blood_results['HbA1c'],
                blood_results['CRP'], blood_results['BMI'], test_data
            )
    except Exception as e:
        print(f"GEMINI API 오류: {e}")
        # 오류 시 기본 리포트로 대체
        return generate_health_report(
            blood_results['eGFR'], blood_results['HbA1c'],
            blood_results['CRP'], blood_results['BMI'], test_data
        )

def generate_chatbot_response(user_message, latest_results):
    """GEMINI API를 활용한 건강 상담 챗봇 응답 생성"""

    print(f"🤖 챗봇 요청: '{user_message}'")
    print(f"🤖 gemini_model 상태: {'있음' if gemini_model else '없음'}")
    print(f"🤖 latest_results 상태: {'있음' if latest_results else '없음'}")

    if not latest_results:
        print("❌ 검사 결과 없음")
        return "먼저 건강 검사를 받으신 후 상담을 받으실 수 있습니다."

    # 검사 결과 요약
    blood_indicators = latest_results.get('blood_indicators', {})
    bmi = latest_results.get('bmi', 0)

    context = f"""
    사용자의 최근 건강 검사 결과:
    - 신장기능 (eGFR): {blood_indicators.get('eGFR', 'N/A')} mL/min/1.73m²
    - 크레아티닌: {blood_indicators.get('Creatinine', 'N/A')} mg/dL
    - 당화혈색소 (HbA1c): {blood_indicators.get('HbA1c', 'N/A')}%
    - 혈당: {blood_indicators.get('Glucose', 'N/A')} mg/dL
    - 염증지표 (CRP): {blood_indicators.get('CRP', 'N/A')} mg/L
    - 백혈구 (WBC): {blood_indicators.get('WBC', 'N/A')} /μL
    - BMI: {bmi}
    """
    if blood_indicators.get('PSA'):
        context += f"- 전립선 특이항원 (PSA): {blood_indicators.get('PSA')} ng/mL"

    prompt = f"""
    당신은 의료 취약계층을 위한 니어케어 AI 건강 상담 도우미입니다.
    의료법을 준수하여 진단은 하지 않고, 건강 정보 제공과 생활 개선 조언에 집중해주세요.

    {context}

    사용자 질문: "{user_message}"

    **응답 지침:**
    1. 친근하고 이해하기 쉬운 말로 답변
    2. 검사 결과와 관련된 질문이면 해당 지표 설명
    3. 의학적 진단은 절대 하지 않고 "참고 정보" 임을 명시
    4. 심각한 증상이나 응급상황 시 119 또는 병원 방문 권유
    5. 전문의 상담의 중요성 강조
    6. 2-3문장으로 간결하게 답변

    한국어로 답변해주세요.
    """

    try:
        if gemini_model:
            print(f"GEMINI API 호출 시도 - 사용자 질문: {user_message}")
            response = gemini_model.generate_content(prompt)

            if response and hasattr(response, 'text') and response.text:
                gemini_response = response.text.strip()
                print(f"GEMINI API 성공적 응답: {gemini_response[:100]}...")
                return gemini_response
            else:
                print("GEMINI 챗봇 응답이 비어있음")
                # GEMINI 응답이 비어있으면 다시 한번 시도
                retry_response = gemini_model.generate_content(f"간단히 답변해주세요: {user_message}")
                if retry_response and hasattr(retry_response, 'text') and retry_response.text:
                    return retry_response.text.strip()
                else:
                    return generate_default_chatbot_response(user_message, latest_results)
        else:
            # GEMINI API 사용 불가시 기본 응답
            print("GEMINI API 모델이 로드되지 않음, 기본 챗봇 응답 사용")
            return generate_default_chatbot_response(user_message, latest_results)
    except Exception as e:
        print(f"GEMINI 챗봇 오류: {e}")
        # 간단한 질문으로 다시 시도
        try:
            if gemini_model:
                simple_response = gemini_model.generate_content(f"건강 상담: {user_message}")
                if simple_response and hasattr(simple_response, 'text') and simple_response.text:
                    return simple_response.text.strip()
        except:
            pass
        return generate_default_chatbot_response(user_message, latest_results)

def generate_default_chatbot_response(user_message, latest_results):
    """기본 챗봇 응답 (GEMINI API 사용 불가시)"""

    # 키워드 기반 응답
    message_lower = user_message.lower()

    if any(keyword in message_lower for keyword in ['신장', '콩팥', 'egfr']):
        egfr = latest_results['blood_indicators'].get('eGFR', 0)
        if egfr >= 90:
            return "신장기능이 정상 범위에 있습니다. 지속적인 건강관리를 위해 충분한 수분 섭취와 저염식을 권장합니다."
        elif egfr >= 60:
            return "신장기능이 경미하게 저하되어 있습니다. 정기적인 검진과 함께 나트륨 섭취를 제한하시고, 전문의 상담을 받으시기 바랍니다."
        else:
            return "⚠️ 신장기능이 많이 저하되어 있습니다. 즉시 신장내과 전문의 상담을 받으시기 바랍니다."

    elif any(keyword in message_lower for keyword in ['혈당', '당뇨', 'hba1c']):
        hba1c = latest_results['blood_indicators'].get('HbA1c', 0)
        if hba1c <= 6.0:
            return "혈당 관리가 잘 되고 있습니다. 현재의 식습관과 운동을 꾸준히 유지해주세요."
        elif hba1c <= 8.0:
            return "혈당 조절에 주의가 필요합니다. 탄수화물 섭취를 조절하고 규칙적인 운동을 하시며, 당뇨 전문의와 상담해보세요."
        else:
            return "⚠️ 혈당 조절이 잘 되지 않고 있습니다. 즉시 내분비내과 전문의 상담을 받으시기 바랍니다."

    elif any(keyword in message_lower for keyword in ['염증', 'crp', '감염']):
        crp = latest_results['blood_indicators'].get('CRP', 0)
        if crp <= 3.0:
            return "염증 지표가 정상 범위입니다. 건강한 생활습관을 유지하시면 됩니다."
        else:
            return "염증 지표가 상승해 있습니다. 충분한 휴식을 취하시고, 지속적으로 증상이 있으시면 병원에서 정확한 검사를 받아보세요."

    elif any(keyword in message_lower for keyword in ['체중', '비만', 'bmi']):
        bmi = latest_results.get('bmi', 0)
        if bmi < 18.5:
            return "체중이 부족합니다. 균형잡힌 영양 섭취로 건강한 체중 증가를 권장합니다."
        elif bmi <= 24.9:
            return "정상 체중을 잘 유지하고 계십니다. 현재의 식습관과 운동을 지속해주세요."
        else:
            return "체중 관리가 필요합니다. 칼로리 조절과 규칙적인 운동으로 건강한 체중 감량을 권장합니다."

    else:
        return "건강에 대한 궁금한 점이 있으시면 언제든 물어보세요. 더 정확한 상담을 위해서는 전문의와 상담받으시는 것을 권장합니다."

def generate_health_report(egfr, hba1c, crp, bmi, test_data):
    """건강 리포트 생성"""
    report = []

    # 신장기능 평가
    if egfr >= 90:
        report.append("신장기능이 정상 범위입니다.")
    elif egfr >= 60:
        report.append("경미한 신장기능 저하가 있습니다. 정기적인 모니터링이 필요합니다.")
    else:
        report.append("⚠️ 신장기능 저하가 있습니다. 의료진 상담을 권장합니다.")

    # 혈당 관리 평가
    if hba1c <= 6.0:
        report.append("혈당 관리가 잘 되고 있습니다.")
    elif hba1c <= 8.0:
        report.append("혈당 조절에 주의가 필요합니다.")
    else:
        report.append("⚠️ 혈당 조절이 잘 되지 않고 있습니다. 치료 조정이 필요할 수 있습니다.")

    # BMI 평가
    if bmi < 18.5:
        report.append("체중이 부족합니다. 균형잡힌 영양 섭취를 권장합니다.")
    elif bmi <= 24.9:
        report.append("정상 체중을 유지하고 있습니다.")
    elif bmi <= 29.9:
        report.append("과체중입니다. 체중 관리가 필요합니다.")
    else:
        report.append("⚠️ 비만입니다. 체중 감량을 위한 계획이 필요합니다.")

    return report

def generate_personal_checklist(egfr, hba1c, crp, bmi, test_data):
    """개인별 건강 체크리스트 생성 - 정상일 경우에도 격려 메시지 포함"""
    checklist = []

    lifestyle = test_data.get('lifestyle', {})

    # 신장기능 체크리스트
    if egfr >= 90:
        checklist.append("✅ 신장기능: 우수한 상태를 유지하고 있습니다. 충분한 수분 섭취와 균형잡힌 식단을 계속해주세요.")
    elif egfr >= 60:
        checklist.append("⚠️ 신장기능: 경미한 주의가 필요합니다. 나트륨 제한과 정기 검사를 받으시고, 충분한 수분을 섭취하세요.")
    else:
        checklist.append("🚨 신장기능: 전문의 상담이 필요합니다. 저염식단과 수분 관리, 약물 복용량 조절이 중요합니다.")

    # 혈당 관리 체크리스트
    if hba1c <= 6.0:
        checklist.append("✅ 혈당관리: 매우 잘 관리되고 있습니다. 현재의 식습관과 운동을 지속해주세요.")
    elif hba1c <= 6.5:
        checklist.append("⚠️ 혈당관리: 약간의 주의가 필요합니다. 탄수화물 섭취량 조절과 식후 가벼운 운동을 권장합니다.")
    else:
        checklist.append("🚨 혈당관리: 적극적인 관리가 필요합니다. 당뇨 전문의 상담, 정기적 혈당 측정, 저당 식단이 필수입니다.")

    # 염증 관리 체크리스트
    if crp <= 3.0:
        checklist.append("✅ 염증지표: 정상 범위입니다. 항염 식품(등푸른생선, 견과류) 섭취와 충분한 휴식을 유지하세요.")
    else:
        checklist.append("⚠️ 염증지표: 염증 수치가 높습니다. 스트레스 관리, 충분한 수면, 금연금주, 항염 식품 섭취가 중요합니다.")

    # 체중 관리 체크리스트
    if bmi < 18.5:
        checklist.append("⚠️ 체중관리: 저체중입니다. 영양사 상담을 통한 건강한 체중 증가 계획을 세우시기 바랍니다.")
    elif bmi <= 23:
        checklist.append("✅ 체중관리: 이상적인 체중입니다. 현재의 식습관과 운동 패턴을 유지하시면 됩니다.")
    elif bmi <= 25:
        checklist.append("⚠️ 체중관리: 약간 과체중입니다. 주 3-4회 유산소 운동과 1일 300-500kcal 칼로리 조절을 권장합니다.")
    else:
        checklist.append("🚨 체중관리: 비만입니다. 전문가 상담을 통한 체계적인 체중 감량 프로그램 참여를 강력히 권장합니다.")

    # 생활습관 체크리스트
    smoking = lifestyle.get('smoking', 'none')
    if smoking == 'none':
        checklist.append("✅ 금연상태: 훌륭합니다! 비흡연을 계속 유지하시고, 간접흡연도 피해주세요.")
    elif smoking == 'quit':
        checklist.append("✅ 금연성공: 금연을 축하드립니다! 금연 상태를 유지하며 폐 건강 회복을 위해 심호흡 운동을 하세요.")
    else:
        checklist.append("🚨 금연필요: 즉시 금연하세요. 금연클리닉 방문, 니코틴 패치 사용, 스트레스 관리법을 병행하시기 바랍니다.")

    drinking = lifestyle.get('drinking', 'none')
    if drinking == 'none':
        checklist.append("✅ 금주상태: 완벽합니다! 간 건강과 전반적인 건강 유지에 큰 도움이 됩니다.")
    elif drinking == 'light':
        checklist.append("✅ 적정음주: 적당한 음주량을 유지하고 있습니다. 주 2-3회 휴간일을 두시기 바랍니다.")
    else:
        checklist.append("⚠️ 절주필요: 음주량을 줄이세요. 간 기능 보호를 위해 주 2-3일 금주일을 정하고, 물을 충분히 드세요.")

    exercise = lifestyle.get('exercise', 'none')
    if exercise in ['moderate', 'heavy']:
        checklist.append("✅ 운동습관: 훌륭한 운동 습관을 가지고 계십니다! 현재 강도를 유지하며 부상 예방에 신경쓰세요.")
    elif exercise == 'light':
        checklist.append("⚠️ 운동증가: 운동량을 조금 더 늘려보세요. 주 3-4회, 30-40분 중강도 운동을 목표로 하시기 바랍니다.")
    else:
        checklist.append("🚨 운동시작: 운동을 시작하세요! 걷기부터 시작하여 주 3회 30분씩, 점진적으로 강도를 높여가세요.")

    return checklist

def calculate_risk_level(ai_results):
    """위험도 계산"""
    risk_score = 0
    blood = ai_results['blood_indicators']

    if blood['eGFR'] < 60:
        risk_score += 2
    elif blood['eGFR'] < 90:
        risk_score += 1

    if blood['HbA1c'] > 8.0:
        risk_score += 2
    elif blood['HbA1c'] > 6.5:
        risk_score += 1

    if blood['CRP'] > 3.0:
        risk_score += 1

    if ai_results['bmi'] > 30:
        risk_score += 1

    if risk_score >= 4:
        return 'high'
    elif risk_score >= 2:
        return 'medium'
    else:
        return 'low'

def generate_health_report_pdf(latest_results, username):
    """건강 리포트 PDF 생성 함수"""
    if not PDF_AVAILABLE:
        raise Exception("PDF 라이브러리가 설치되지 않았습니다.")

    buffer = io.BytesIO()

    # PDF 문서 생성
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()

    # 한글 폰트 설정 (시스템에 맞게 조정)
    font_name = 'Helvetica'  # 기본 폰트 사용하여 안정성 확보

    # 커스텀 스타일 정의
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontName=font_name,
        fontSize=20,
        spaceAfter=30,
        alignment=1  # 중앙 정렬
    )

    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontName=font_name,
        fontSize=14,
        spaceAfter=12,
        textColor=colors.HexColor('#667eea')
    )

    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=10,
        spaceAfter=6
    )

    # PDF 내용 구성
    story = []

    # 제목
    story.append(Paragraph("NearCare AI Health Report", title_style))
    story.append(Spacer(1, 20))

    # 기본 정보
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    story.append(Paragraph(f"Patient ID: {username}", normal_style))
    story.append(Paragraph(f"Test Date: {current_time}", normal_style))
    story.append(Spacer(1, 20))

    # 검사 결과 테이블
    story.append(Paragraph("Test Results", heading_style))

    blood_indicators = latest_results.get('blood_indicators', {})
    table_data = [
        ['Test Item', 'Result', 'Unit', 'Status'],
        ['eGFR (Kidney)', str(blood_indicators.get('eGFR', 'N/A')), 'mL/min/1.73m2', get_egfr_status(blood_indicators.get('eGFR', 0))],
        ['Creatinine', str(blood_indicators.get('Creatinine', 'N/A')), 'mg/dL', get_creatinine_status(blood_indicators.get('Creatinine', 0))],
        ['HbA1c', str(blood_indicators.get('HbA1c', 'N/A')), '%', get_hba1c_status(blood_indicators.get('HbA1c', 0))],
        ['Glucose', str(blood_indicators.get('Glucose', 'N/A')), 'mg/dL', get_glucose_status(blood_indicators.get('Glucose', 0))],
        ['CRP', str(blood_indicators.get('CRP', 'N/A')), 'mg/L', get_crp_status(blood_indicators.get('CRP', 0))],
        ['WBC', str(blood_indicators.get('WBC', 'N/A')), '/uL', get_wbc_status(blood_indicators.get('WBC', 0))],
        ['BMI', str(latest_results.get('bmi', 'N/A')), 'kg/m2', get_bmi_status(latest_results.get('bmi', 0))]
    ]

    # PSA 추가 (남성만)
    if blood_indicators.get('PSA'):
        table_data.append(['PSA', str(blood_indicators.get('PSA')), 'ng/mL', get_psa_status(blood_indicators.get('PSA', 0))])

    table = Table(table_data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), font_name),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('FONTNAME', (0, 1), (-1, -1), font_name),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))

    story.append(table)
    story.append(Spacer(1, 20))

    # 건강 상태 분석
    story.append(Paragraph("Health Analysis", heading_style))
    health_report = latest_results.get('health_report', [])
    for item in health_report:
        # 한글이 포함된 텍스트를 안전하게 처리
        safe_item = str(item).encode('ascii', 'ignore').decode('ascii')
        if not safe_item.strip():
            safe_item = "Health analysis data available"
        story.append(Paragraph(f"• {safe_item}", normal_style))
    story.append(Spacer(1, 15))

    # 건강 권장사항
    story.append(Paragraph("Recommendations", heading_style))
    recommendations = latest_results.get('recommendations', [])
    for item in recommendations:
        # 한글이 포함된 텍스트를 안전하게 처리
        safe_item = str(item).encode('ascii', 'ignore').decode('ascii')
        if not safe_item.strip():
            safe_item = "Health recommendation available"
        story.append(Paragraph(f"• {safe_item}", normal_style))
    story.append(Spacer(1, 20))

    # 중요 고지사항
    disclaimer_style = ParagraphStyle(
        'Disclaimer',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=9,
        textColor=colors.red,
        borderColor=colors.red,
        borderWidth=1,
        borderPadding=10
    )

    story.append(Paragraph("Important Notice", heading_style))
    story.append(Paragraph(
        "This report contains AI-predicted results for reference only. "
        "Please consult with medical professionals for accurate diagnosis. "
        "Contact 119 or nearest emergency room in case of emergency. "
        "This service is not a medical device and cannot be used for diagnostic purposes.",
        disclaimer_style
    ))

    story.append(Spacer(1, 30))

    # 푸터
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=8,
        alignment=1,
        textColor=colors.grey
    )

    story.append(Paragraph("NearCare - AI Health Platform for Vulnerable Populations", footer_style))
    story.append(Paragraph("2025 Seoul AI Hackathon Entry", footer_style))

    # PDF 생성
    doc.build(story)
    buffer.seek(0)

    return buffer

def get_egfr_status(value):
    if value >= 90: return "정상"
    elif value >= 60: return "경미한 저하"
    else: return "주의 필요"

def get_creatinine_status(value):
    if value <= 1.1: return "정상"
    elif value <= 1.5: return "경미한 상승"
    else: return "상승"

def get_hba1c_status(value):
    if value <= 6.0: return "정상"
    elif value <= 8.0: return "경계성"
    else: return "조절 필요"

def get_glucose_status(value):
    if value <= 126: return "정상"
    elif value <= 200: return "경계성"
    else: return "상승"

def get_crp_status(value):
    if value <= 3.0: return "정상"
    else: return "경미한 상승"

def get_wbc_status(value):
    if value <= 10000: return "정상"
    else: return "경미한 상승"

def get_bmi_status(value):
    if value < 18.5: return "저체중"
    elif value <= 24.9: return "정상"
    elif value <= 29.9: return "과체중"
    else: return "비만"

def get_psa_status(value):
    if value <= 4.0: return "정상"
    else: return "정기 검진 권장"

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8082)