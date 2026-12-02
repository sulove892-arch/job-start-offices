import os
import pandas as pd
from google import genai

# 1. API 키 설정 (환경 변수 또는 직접 입력)
api_key = os.getenv("GEMINI_API_KEY", "여기에_API_키_입력")
client = genai.Client(api_key=api_key)

# 2. 결과 저장용 폴더 생성
output_dir = "outputs"
os.makedirs(output_dir, exist_ok=True)

# 3. 데이터 로드 (jobseekers.csv)
csv_path = "jobseekers.csv"
if not os.path.exists(csv_path):
    print(f"오류: {csv_path} 파일을 찾을 수 없습니다.")
    exit()

df = pd.read_csv(csv_path)
print(f"총 {len(df)}명의 구직자 데이터를 불러왔습니다. 에이전트 분석을 시작합니다...\n")

# 4. 반복문(Loop)을 돌며 일괄 처리
for index, row in df.iterrows():
    jobseeker_id = row.get('id', f"user_{index}")
    desired_job = row.get('desired_job', '사무행정')
    skills = row.get('skills', '역량 미기재')
    cover_letter = row.get('cover_letter', '초안 없음')
    
    print(f"[{index+1}/{len(df)}] '{jobseeker_id}' 구직자 서류 분석 중...")
    
    prompt = f"""
    전문 직업상담사 관점에서 아래 구직자의 서류 클리닉 브리프를 작성해 주세요.
    - 구직자 ID/이름: {jobseeker_id}
    - 희망직무: {desired_job}
    - 보유 역량: {skills}
    - 자소서 초안: {cover_letter}
    
    [출력 양식]
    1. 상단 강조 키워드 3가지
    2. 자기소개서 보완점 및 피드백
    3. 두괄식 리라이팅 수정안
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-3.5-flash-lite',
            contents=prompt
        )
        
        # 5. 결과물을 마크다운(.md) 파일로 자동 저장
        file_path = os.path.join(output_dir, f"resume_brief_{jobseeker_id}.md")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(response.text)
            
        print(f"  └ 완료! 저장됨: {file_path}")
        
    except Exception as e:
        print(f"  └ 오류 발생: {e}")

print("\n🎉 모든 구직자 서류 클리닉 에이전트 작업이 완료되었습니다!")