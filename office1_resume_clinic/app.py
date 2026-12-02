import os
import streamlit as st
import pandas as pd
from google import genai

# 페이지 설정
st.set_page_config(
    page_title="올인원 구직자 서류 클리닉 오피스",
    page_icon="💼",
    layout="wide"
)

st.title("💼 올인원 구직자 서류 클리닉 대시보드")
st.write("구직자 데이터를 불러와 최신 Gemini AI로 맞춤형 서류 첨삭 브리프를 실시간 생성합니다.")

# 사이드바 설정 (API 키 입력 및 구직자 선택)
st.sidebar.header("🔑 시스템 설정")
api_key = st.sidebar.text_input("Gemini API Key 입력", type="password")

# 데이터 로드
try:
    df_jobseekers = pd.read_csv("jobseekers.csv")
except Exception as e:
    st.error(f"샘플 데이터(jobseekers.csv)를 불러오지 못했습니다: {e}")
    df_jobseekers = None

if df_jobseekers is not None:
    st.subheader("📋 구직자 명단 및 정보 확인")
    st.dataframe(df_jobseekers, use_container_width=True)
    
    # 분석할 구직자 선택 드롭다운 생성
    jobseeker_ids = df_jobseekers.get('id', df_jobseekers.index).tolist()
    selected_id = st.selectbox("🎯 첨삭을 진행할 구직자 선택 (ID 또는 순번)", jobseeker_ids)
    
    # 선택된 행 데이터 추출
    selected_row = df_jobseekers[df_jobseekers.get('id', df_jobseekers.index) == selected_id].iloc[0]

    # 실행 버튼
    if st.button("🚀 선택한 구직자 서류 클리닉 AI 분석 시작", type="primary"):
        if not api_key:
            st.warning("먼저 좌측 사이드바에 Gemini API 키를 입력해 주세요.")
        else:
            with st.spinner("Gemini AI가 서류를 분석하고 맞춤형 브리프를 작성 중입니다..."):
                try:
                    # 안정적인 호출을 위해 gemini-3.5-flash-lite 모델 적용
                    client = genai.Client(api_key=api_key)
                    
                    prompt = f"""
                    당신은 전문 직업상담사입니다. 아래 구직자 정보를 바탕으로 고품질 서류 클리닉 브리프를 작성해 주세요.
                    - 구직자 ID/이름: {selected_row.get('id', '구직자')}
                    - 희망직무: {selected_row.get('desired_job', '사무행정')}
                    - 보유 역량/경력: {selected_row.get('skills', '엑셀, 문서 작성')}
                    - 자기소개서 초안: {selected_row.get('cover_letter', '성실하게 근무하겠습니다.')}

                    [출력 양식]
                    1. 상단 강조 키워드 3가지
                    2. 자기소개서 보완점 및 피드백
                    3. 두괄식 리라이팅 수정안
                    """
                    
                    response = client.models.generate_content(
                        model='gemini-3.5-flash-lite',
                        contents=prompt
                    )
                    
                    st.success("✅ 분석 완료!")
                    st.markdown("---")
                    st.markdown("### 📄 생성된 서류 클리닉 리포트")
                    st.markdown(response.text)
                    
                    # 마크다운 파일 다운로드 버튼 제공
                    st.download_button(
                        label="📥 브리프 파일(.md)로 다운로드",
                        data=response.text,
                        file_name=f"resume_clinic_{selected_id}.md",
                        mime="text/markdown"
                    )
                    
                except Exception as e:
                    st.error(f"API 호출 중 오류가 발생했습니다: {e}")