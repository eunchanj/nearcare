import sqlite3
import random
import json
from datetime import datetime, timedelta
import os

# 데이터베이스 생성
db_path = 'nearcare.db'

# 기존 데이터베이스 파일 삭제 (있다면)
if os.path.exists(db_path):
    os.remove(db_path)

# 새 데이터베이스 연결
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 테이블 생성
cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    user_type TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS patient_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    test_date TIMESTAMP NOT NULL,
    age INTEGER,
    gender TEXT,
    height REAL,
    weight REAL,
    specific_gravity REAL,
    ph REAL,
    leukocytes TEXT,
    protein TEXT,
    glucose TEXT,
    ketones TEXT,
    bilirubin TEXT,
    urobilinogen TEXT,
    blood TEXT,
    nitrites TEXT,
    smoking TEXT,
    drinking TEXT,
    exercise TEXT,
    egfr REAL,
    creatinine REAL,
    hba1c REAL,
    blood_glucose REAL,
    crp REAL,
    wbc INTEGER,
    psa REAL,
    bmi REAL,
    risk_level TEXT,
    health_report TEXT,
    recommendations TEXT,
    FOREIGN KEY (username) REFERENCES users(username)
)
''')

# 기본 사용자 생성
users_data = [
    ('patient', 'patient123', 'patient'),
    ('doctor', 'doctor123', 'doctor'),
]

# 30명의 환자 더미 사용자 추가
for i in range(1, 31):
    users_data.append((f'patient{i:02d}', f'pass{i:02d}', 'patient'))

for user in users_data:
    cursor.execute('INSERT OR IGNORE INTO users (username, password, user_type) VALUES (?, ?, ?)', user)

# 한국인 이름 리스트 (익명화를 위해 일반적인 성씨와 이름 조합)
korean_names = [
    '김민수', '이영희', '박철수', '최미영', '정대한', '강수진', '조민호', '윤서연',
    '장동건', '임수정', '한지민', '서준호', '신민아', '송중기', '김태희', '이병헌',
    '전지현', '정우성', '박보검', '김유정', '이종석', '박신혜', '유재석', '김종국',
    '송지효', '이광수', '전소민', '양세찬', '하하', '지석진'
]

# 더미 환자 데이터 생성
for i in range(30):
    username = f'patient{i+1:02d}'

    # 여러 검사 기록 생성 (1~3개)
    num_records = random.randint(1, 3)

    for j in range(num_records):
        # 날짜 생성 (최근 3개월 이내)
        days_ago = random.randint(0, 90)
        test_date = datetime.now() - timedelta(days=days_ago)

        # 기본 정보
        age = random.randint(25, 85)
        gender = random.choice(['male', 'female'])
        height = random.uniform(150, 185) if gender == 'male' else random.uniform(145, 170)
        weight = random.uniform(50, 100) if gender == 'male' else random.uniform(45, 80)
        bmi = weight / ((height/100) ** 2)

        # 소변 검사 결과
        specific_gravity = round(random.uniform(1.005, 1.030), 3)
        ph = round(random.uniform(5.0, 8.5), 1)

        # 위험도에 따른 검사 결과 생성
        risk_category = random.choices(['low', 'medium', 'high'], weights=[0.5, 0.35, 0.15])[0]

        if risk_category == 'high':
            leukocytes = random.choice(['trace', '1+', '2+'])
            protein = random.choice(['trace', '1+', '2+'])
            glucose = random.choice(['negative', 'trace', '1+'])
            egfr = round(random.uniform(30, 70), 1)
            hba1c = round(random.uniform(7.0, 10.0), 1)
            crp = round(random.uniform(3.0, 10.0), 1)
        elif risk_category == 'medium':
            leukocytes = random.choice(['negative', 'trace'])
            protein = random.choice(['negative', 'trace'])
            glucose = random.choice(['negative', 'trace'])
            egfr = round(random.uniform(60, 90), 1)
            hba1c = round(random.uniform(5.7, 7.0), 1)
            crp = round(random.uniform(1.0, 3.0), 1)
        else:  # low risk
            leukocytes = 'negative'
            protein = 'negative'
            glucose = 'negative'
            egfr = round(random.uniform(90, 120), 1)
            hba1c = round(random.uniform(4.0, 5.7), 1)
            crp = round(random.uniform(0.1, 1.0), 1)

        ketones = random.choice(['negative', 'trace'])
        bilirubin = 'negative'
        urobilinogen = 'normal'
        blood = random.choice(['negative', 'trace'])
        nitrites = 'negative'

        # 생활 습관
        smoking = random.choice(['never', 'former', 'current'])
        drinking = random.choice(['never', 'occasional', 'regular'])
        exercise = random.choice(['sedentary', 'moderate', 'active'])

        # 혈액 검사 결과
        creatinine = round(random.uniform(0.6, 1.5), 2)
        blood_glucose = round(random.uniform(70, 200), 0)
        wbc = random.randint(4000, 11000)
        psa = round(random.uniform(0.1, 6.0), 1) if gender == 'male' and age > 40 else None

        # 위험도 계산
        if egfr < 60 or hba1c > 8.0:
            risk_level = 'high'
        elif egfr < 90 or hba1c > 6.5:
            risk_level = 'medium'
        else:
            risk_level = 'low'

        # 건강 리포트 생성
        health_report = []
        if egfr < 90:
            health_report.append(f"신장 기능이 {egfr} mL/min/1.73m²로 정상보다 낮습니다.")
        if hba1c > 6.5:
            health_report.append(f"당화혈색소가 {hba1c}%로 당뇨병 위험이 있습니다.")
        if bmi > 25:
            health_report.append(f"BMI가 {bmi:.1f}로 과체중입니다.")
        if crp > 3.0:
            health_report.append(f"염증 수치가 {crp} mg/L로 높습니다.")

        if not health_report:
            health_report.append("전반적인 건강 상태가 양호합니다.")

        # 권장사항 생성
        recommendations = []
        if egfr < 90:
            recommendations.append("신장 전문의 상담을 권장합니다.")
        if hba1c > 6.5:
            recommendations.append("내분비내과 진료를 받으시기 바랍니다.")
        if bmi > 25:
            recommendations.append("체중 관리 프로그램 참여를 권장합니다.")
        if smoking == 'current':
            recommendations.append("금연 상담을 받으시기 바랍니다.")

        if not recommendations:
            recommendations.append("정기적인 건강 검진을 유지하세요.")

        # 데이터베이스에 삽입
        cursor.execute('''
        INSERT INTO patient_data (
            username, test_date, age, gender, height, weight,
            specific_gravity, ph, leukocytes, protein, glucose, ketones,
            bilirubin, urobilinogen, blood, nitrites,
            smoking, drinking, exercise,
            egfr, creatinine, hba1c, blood_glucose, crp, wbc, psa,
            bmi, risk_level, health_report, recommendations
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            username, test_date, age, gender, height, weight,
            specific_gravity, ph, leukocytes, protein, glucose, ketones,
            bilirubin, urobilinogen, blood, nitrites,
            smoking, drinking, exercise,
            egfr, creatinine, hba1c, blood_glucose, crp, wbc, psa,
            bmi, risk_level,
            json.dumps(health_report, ensure_ascii=False),
            json.dumps(recommendations, ensure_ascii=False)
        ))

# 변경사항 저장
conn.commit()

# 생성된 데이터 확인
cursor.execute('SELECT COUNT(*) FROM users')
user_count = cursor.fetchone()[0]
print(f"✅ 생성된 사용자 수: {user_count}명")

cursor.execute('SELECT COUNT(*) FROM patient_data')
data_count = cursor.fetchone()[0]
print(f"✅ 생성된 검사 데이터 수: {data_count}건")

# 위험도별 통계
cursor.execute('SELECT risk_level, COUNT(*) FROM patient_data GROUP BY risk_level')
risk_stats = cursor.fetchall()
print("\n📊 위험도별 분포:")
for risk, count in risk_stats:
    print(f"  - {risk}: {count}건")

# 환자별 최신 데이터 샘플 출력
print("\n👥 환자 샘플 (최근 5명):")
cursor.execute('''
    SELECT DISTINCT username, age, gender, risk_level, test_date
    FROM patient_data
    ORDER BY test_date DESC
    LIMIT 5
''')
samples = cursor.fetchall()
for sample in samples:
    print(f"  - {sample[0]}: {sample[1]}세/{sample[2]}, 위험도: {sample[3]}, 검사일: {sample[4][:10]}")

# 연결 종료
conn.close()
print(f"\n✅ 데이터베이스 '{db_path}' 생성 완료!")