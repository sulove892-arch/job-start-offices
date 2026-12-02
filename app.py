import os
import streamlit as st
import pandas as pd
from google import genai

# 페이지 설정
st.set_page_config(
    page_title="올인원 잡앤스타트 오피스 대시보드",
    page_icon="🏢",
    layout="wide"
)

st.title("🏢 올인원 잡앤스타트 오피스 통합 대시보드")
st.write("구직자 서류 첨삭(직접 입력), 진로 로드맵, 창업 성장 지원, 설문 분석까지 4대 오피스를 실시간 연동합니다.")

# 사이드바 설정 (API 키 통합 입력)
st.sidebar.header("🔑 시스템 공통 설정")
api_key = st.sidebar.text_input("Gemini API Key 입력", type="password")

# 4대 오피스 탭 구성
tab1, tab2, tab3, tab4 = st.tabs([
    "💼 1. 서류 클리닉", 
    "🗺️ 2. 진로 로드맵", 
    "🚀 3. 창업 성장 지원", 
    "📊 4. 설문 및 평가 분석"
])

# ==========================================
# [탭 1] 오피스 1: 서류 클리닉 (직접 입력 방식)
# ==========================================
with tab1:
    st.header("💼 구직자 서류 클리닉 & 자소서 첨삭 (직접 입력)")
    st.write("상담 중인 구직자의 정보를 직접 입력하여 즉시 맞춤형 서류 클리닉 브리프를 생성합니다.")
    
    col_a, col_b = st.columns(2)
    with col_a:
        input_id = st.text_input("👤 구직자 이름 / ID", "김수정_지원자", key="t1_id")
        input_job = st.text_input("🎯 희망 직무", "사무행정 및 기획", key="t1_job")
    with col_b:
        input_skills = st.text_area("🛠️ 보유 역량 / 자격증", "엑셀, 파워포인트, 문서 작성, 데이터 정리", key="t1_skills")
        
    input_cover = st.text_area("📝 자기소개서 초안", "성실한 태도로 맡은 바 업무를 완수하며, 팀원들과 원활하게 소통하여 시너지를 내는 인재입니다.", key="t1_cover")

    if st.button("🚀 서류 클리닉 AI 분석 시작", type="primary", key="t1_btn"):
        if not api_key:
            st.warning("좌측 사이드바에 Gemini API 키를 입력해 주세요.")
        else:
            with st.spinner("AI가 서류를 분석하고 맞춤형 브리프를 작성 중입니다..."):
                client = genai.Client(api_key=api_key)
                prompt = f"""
                전문 직업상담사 관점에서 아래 구직자의 서류 클리닉 브리프를 작성해 주세요.
                - 구직자 ID/이름: {input_id}
                - 희망직무: {input_job}
                - 보유 역량: {input_skills}
                - 자소서 초안: {input_cover}
                
                [출력 양식]
                1. 상단 강조 키워드 3가지
                2. 자기소개서 보완점 및 피드백
                3. 두괄식 리라이팅 수정안
                """
                res = client.models.generate_content(model='gemini-3.5-flash-lite', contents=prompt)
                st.success("✅ 분석 완료!")
                st.markdown("---")
                st.markdown("### 📄 생성된 서류 클리닉 리포트")
                st.markdown(res.text)
                st.download_button("📥 브리프 다운로드(.md)", res.text, f"brief_{input_id}.md", "text/markdown", key="t1_down")

# ==========================================
# [탭 2] 오피스 2: 맞춤형 진로 로드맵
# ==========================================
with tab2:
    st.header("🗺️ 맞춤형 진로 및 커리어 로드맵 설계")
    
    c1, c2 = st.columns(2)
    with c1:
        target_job = st.text_input("🎯 목표 직무 / 분야", "데이터 분석 및 AI 실무", key="t2_job")
        level = st.selectbox("📊 현재 숙련도", ["초급 (입문)", "중급 (실무 경험)", "고급 (전문가)"], key="t2_lvl")
    with c2:
        period = st.text_input("⏰ 가용 기간", "3개월 (주 10시간)", key="t2_per")
        goal = st.text_input("💡 세부 목표", "취업 및 포트폴리오 완성", key="t2_goal")

    if st.button("🚀 커리어 로드맵 설계", type="primary", key="t2_btn"):
        if not api_key:
            st.warning("좌측 사이드바에 Gemini API 키를 입력해 주세요.")
        else:
            with st.spinner("성장 로드맵을 설계 중입니다..."):
                client = genai.Client(api_key=api_key)
                prompt = f"수석 커리어 컨설턴트로서 목표 직무({target_job}), 숙련도({level}), 기간({period}), 목표({goal})에 맞는 3단계 성장 로드맵과 추천 자격증/과제를 작성해 주세요."
                res = client.models.generate_content(model='gemini-3.5-flash-lite', contents=prompt)
                st.success("✅ 로드맵 완성!")
                st.markdown(res.text)

# ==========================================
# [탭 3] 오피스 3: 창업 성장 지원
# ==========================================
with tab3:
    st.header("🚀 창업 성장 및 입주 부스 컨설팅")
    
    startup_name = st.text_input("🏢 창업 아이템 / 기업명", "달빛은하 (1인 출판 및 페이퍼아트)", key="t3_name")
    startup_stage = st.selectbox("📈 사업 단계", ["아이디어 구상 단계", "초기 창업 (입주 부스 운영)", "마케팅 및 확장 단계"], key="t3_stage")
    biz_challenge = st.text_area("❓ 주요 고민 및 요청사항", "온라인 판로 개척 및 SNS 마케팅 차별화 전략이 필요합니다.", key="t3_ch")

    if st.button("🚀 창업 성장 진단 브리프 생성", type="primary", key="t3_btn"):
        if not api_key:
            st.warning("좌측 사이드바에 Gemini API 키를 입력해 주세요.")
        else:
            with st.spinner("창업 전문가 관점에서 분석 중입니다..."):
                client = genai.Client(api_key=api_key)
                prompt = f"창업 멘토로서 기업명({startup_name}), 단계({startup_stage}), 고민({biz_challenge})에 대한 맞춤형 성장 전략, 마케팅 아이디어, 정부지원사업 연계 팁을 제안해 주세요."
                res = client.models.generate_content(model='gemini-3.5-flash-lite', contents=prompt)
                st.success("✅ 창업 진단 완료!")
                st.markdown(res.text)

# ==========================================
# [탭 4] 오피스 4: 설문 및 평가 분석
# ==========================================
with tab4:
    st.header("📊 교육 및 만족도 설문 분석 오피스")
    
    survey_topic = st.text_input("📋 분석 대상 프로그램", "2026 국시원 시험감독관 인증교육 만족도 조사", key="t4_top")
    raw_feedback = st.text_area("📝 수합된 정성적 피드백 / 응답 내용", "전반적인 강의 내용이 매우 유익했으나 실습 시간이 조금 더 길었으면 좋겠습니다. 장소 안내가 더 명확했으면 합니다.", key="t4_fb")

    if st.button("🚀 설문 인사이트 분석 실행", type="primary", key="t4_btn"):
        if not api_key:
            st.warning("좌측 사이드바에 Gemini API 키를 입력해 주세요.")
        else:
            with st.spinner("설문 데이터를 분석하여 인사이트를 도출 중입니다..."):
                client = genai.Client(api_key=api_key)
                prompt = f"데이터 분석가로서 프로그램({survey_topic})의 피드백({raw_feedback})을 분석하여 핵심 긍정 요소, 개선 필요 사항, 차기년도 운영 반영 팁을 체계적인 보고서 형태로 작성해 주세요."
                res = client.models.generate_content(model='gemini-3.5-flash-lite', contents=prompt)
                st.success("✅ 설문 분석 완료!")
                st.markdown(res.text)