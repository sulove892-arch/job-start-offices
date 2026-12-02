"""[오피스 2] 진로 방향성이 모호한 구직자를 위한 개인 맞춤형 취업·창업 진로 지도 오피스"""
import argparse, csv, io, json, os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent
FEED = ROOT / "agents.json"
INTAKE_CSV = ROOT / "career_intake.csv"
GEMINI_MODEL = "gemini-3.8-flash"
TASK_IDS = {"aggregate": "OF2-01", "qa": "OF2-02", "brief": "OF2-03"}

def write_atomic(path: Path, text: str, encoding: str = "utf-8") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding=encoding, newline="", dir=path.parent, delete=False) as h:
        tmp = Path(h.name)
        h.write(text)
    for attempt in range(4):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt == 3: raise
            sleep(0.05)

def update_state(feed, agent_id, status, title, *, done=False):
    ag = next(a for a in feed["agents"] if a["id"] == agent_id)
    ag.update(status=status, task={"id": TASK_IDS[agent_id], "title": title})
    if done: ag["completedAt"] = datetime.now(timezone.utc).isoformat()
    write_atomic(FEED, json.dumps(feed, ensure_ascii=False, indent=2) + "\n")
    print(" | ".join(f"{a['name']} [{a['status']}]" for a in feed["agents"]), flush=True)

def call_gemini(client: genai.Client, prompt: str) -> str:
    for attempt in range(3):
        try:
            res = client.models.generate_content(
                model=GEMINI_MODEL, contents=prompt,
                config=types.GenerateContentConfig(temperature=0.5, max_output_tokens=1000)
            )
            return res.text.strip()
        except Exception as e:
            if any(k in str(e) for k in ("503", "429", "UNAVAILABLE")) and attempt < 2:
                sleep((attempt + 1) * 4)
            else: raise e

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hold", type=float, default=2.0)
    parser.add_argument("--api-delay", type=float, default=5.0)
    parser.add_argument("--auto-approve", action="store_true")
    opts = parser.parse_args()

    feed = json.loads(FEED.read_text(encoding="utf-8-sig"))
    out = ROOT / "output"

    # 1. Aggregate: 내담자 강점/선호 근무형태/창업 의향 구조화
    update_state(feed, "aggregate", "running", "내담자 경험·강점·근무조건 데이터 구조화")
    sleep(opts.hold)
    clients = []
    with INTAKE_CSV.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            anon = f"내담자-{row['client_code'].strip()}"
            # 간단한 규칙 기반 트랙 사전 분류
            risk = int(row["risk_tolerance"])
            flex = row["need_flexible_time"].strip().upper()
            if risk >= 4:
                track = "소자본·1인 창업 트랙"
            elif risk == 3 or flex == "Y":
                track = "유연근무 취업 / 사이드프로젝트 병행 트랙"
            else:
                track = "안정형 직무 취업 트랙"
            clients.append({**row, "anon_id": anon, "recommended_track": track})

    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["익명ID", "과거경력", "보유강점·취미", "위험감수도(1~5)", "시간유연성필요", "추천진로트랙"])
    for c in clients:
        w.writerow([c["anon_id"], c["past_career"], c["strengths_hobbies"], c["risk_tolerance"], c["need_flexible_time"], c["recommended_track"]])
    write_atomic(out / "summary.csv", buf.getvalue(), encoding="utf-8-sig")
    update_state(feed, "aggregate", "idle", f"내담자 {len(clients)}명 성향 구조화 완료", done=True)

    # 2. QA: 진로 트랙 적합도 진단서 생성
    update_state(feed, "qa", "running", "취업·창업·병행 트랙 적합도 진단")
    sleep(opts.hold)
    qa_lines = ["# 내담자 진로 트랙 적합도 진단 리포트", "", "| 익명ID | 과거경력 | 강점·관심사 | 추천 진로 트랙 | 핵심 고민 |", "| --- | --- | --- | --- | --- |"]
    for c in clients:
        qa_lines.append(f"| {c['anon_id']} | {c['past_career']} | {c['strengths_hobbies']} | **{c['recommended_track']}** | {c['main_concern']} |")
    write_atomic(out / "qa.md", "\n".join(qa_lines))
    update_state(feed, "qa", "idle", "진로 트랙 판정 완료", done=True)

    if not opts.auto_approve:
        if input("Gemini 맞춤형 진로 지도 로드맵을 발행할까요? [y/N] ").strip().lower() != "y":
            update_state(feed, "brief", "paused", "발행 보류")
            return

    # 3. Brief: Gemini 기반 개인 맞춤형 진로 지도서
    update_state(feed, "brief", "running", "Gemini AI 개인 맞춤형 진로 지도 설계 중")
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    briefs = ["# 개인 맞춤형 진로(취업·창업) 지도 로드맵 브리프", f"- 발행일시: {datetime.now():%Y-%m-%d %H:%M} | 고용24 및 공공 지원제도 기준", "", "---"]
    for i, c in enumerate(clients):
        print(f"  -> 진로 지도 생성 중 ({i+1}/{len(clients)}): {c['anon_id']}...", flush=True)
        prompt = f"""당신은 공공 여성새로일하기센터 및 고용24 연계 전문 직업상담사입니다. 실제 성명 없이 반드시 '{c['anon_id']}'로만 지칭하세요.
[내담자 프로필]
- 식별코드: {c['anon_id']}
- 과거 경력: {c['past_career']}
- 강점 및 취미: {c['strengths_hobbies']}
- 추천 진로 트랙: {c['recommended_track']}
- 현재 핵심 고민: "{c['main_concern']}"

[요청사항]
위 내담자의 과거 경력과 강점을 연결하여 방향성을 명확히 잡아주는 **맞춤형 진로 지도서**를 작성하세요:
1. **추천 직무/창업 아이템 2가지** (왜 이 방향이 적합한지 근거 포함)
2. **단계별 실행 로드맵 (1개월 준비 -> 3개월 실행 -> 6개월 정착)**
3. **활용 가능한 공공 지원제도 및 추천 교육** (고용24 국민내일배움카드, 여성새일센터 직업교육훈련, 소상공인시장진흥공단 창업교육 등 최신 명칭 사용)"""
        briefs.append(f"## {c['anon_id']} 맞춤형 진로 지도서\n" + call_gemini(client, prompt) + "\n---")
        if i < len(clients) - 1: sleep(opts.api_delay)
    write_atomic(out / "brief.md", "\n\n".join(briefs))
    update_state(feed, "brief", "idle", "output/brief.md 진로 지도 발행 완료", done=True)
    print("발행 완료: output/brief.md")

if __name__ == "__main__":
    main()
