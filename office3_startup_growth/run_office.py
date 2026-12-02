"""[오피스 3] 창업부스 입주기업 성장 지표 분석 + 동종업계 성공 비결 벤치마킹 및 시장조사 피드백 오피스"""
import argparse, csv, io, json, os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent
FEED = ROOT / "agents.json"
BOOTH_CSV = ROOT / "startup_booths.csv"
GEMINI_MODEL = "gemini-3.8-flash"
TASK_IDS = {"aggregate": "OF3-01", "qa": "OF3-02", "brief": "OF3-03"}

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
                config=types.GenerateContentConfig(temperature=0.45, max_output_tokens=1100)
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

    # 1. Aggregate: 입주기업 매출 및 증감률 계산
    update_state(feed, "aggregate", "running", "창업부스 입주기업 월별 매출 및 성장률 집계")
    sleep(opts.hold)
    booths = []
    with BOOTH_CSV.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            prev_rev = int(row["prev_month_krw"])
            curr_rev = int(row["curr_month_krw"])
            growth = ((curr_rev - prev_rev) / prev_rev * 100) if prev_rev > 0 else 0.0
            anon = f"입주기업-{row['booth_no'].strip()}"
            booths.append({**row, "anon_id": anon, "prev_rev": prev_rev, "curr_rev": curr_rev, "growth_pct": round(growth, 1)})

    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["익명부스ID", "업종카테고리", "전월매출(원)", "당월매출(원)", "성장률(%)", "주요판매채널", "현재애로사항"])
    for b in booths:
        w.writerow([b["anon_id"], b["industry"], b["prev_rev"], b["curr_rev"], f"{b['growth_pct']}%", b["sales_channel"], b["bottleneck"]])
    write_atomic(out / "summary.csv", buf.getvalue(), encoding="utf-8-sig")
    update_state(feed, "aggregate", "idle", f"창업부스 {len(booths)}개사 지표 산출 완료", done=True)

    # 2. QA: 성장 정체/하락 및 집중 컨설팅 대상 진단
    update_state(feed, "qa", "running", "성장률 및 경영 병목 구간 진단 중")
    sleep(opts.hold)
    qa_lines = ["# 창업부스 입주기업 성장 지표 및 경영 진단서", "", "| 익명부스ID | 업종 | 당월매출 | 전월대비 성장률 | 진단 등급 | 핵심 병목 |", "| --- | --- | ---: | ---: | :---: | --- |"]
    for b in booths:
        grade = "우수 성장" if b["growth_pct"] >= 15 else ("보합·유지" if b["growth_pct"] >= 0 else "집중 개선 필요")
        qa_lines.append(f"| {b['anon_id']} | {b['industry']} | {b['curr_rev']:,}원 | {b['growth_pct']:+.1f}% | **{grade}** | {b['bottleneck']} |")
    write_atomic(out / "qa.md", "\n".join(qa_lines))
    update_state(feed, "qa", "idle", "경영 진단 리포트 완료", done=True)

    if not opts.auto_approve:
        if input("Gemini 동종업계 성공비결 및 시장조사 개선 브리프를 발행할까요? [y/N] ").strip().lower() != "y":
            update_state(feed, "brief", "paused", "발행 보류")
            return

    # 3. Brief: 동종업계 성공 대표 비결 + 시장조사 기반 실질 개선책 생성
    update_state(feed, "brief", "running", "Gemini AI 동종업계 벤치마킹 및 시장조사 피드백 생성 중")
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    briefs = ["# 창업부스 입주기업 성장 피드백 & 동종업계 성공 비결 브리프", f"- 발행일시: {datetime.now():%Y-%m-%d %H:%M} | 대표자 성명 및 상호 비공개 익명 처리", "", "---"]
    for i, b in enumerate(booths):
        print(f"  -> 경영 피드백 생성 중 ({i+1}/{len(booths)}): {b['anon_id']} ({b['industry']})...", flush=True)
        prompt = f"""당신은 스타트업 액셀러레이터이자 소상공인·1인 기업 전문 경영 멘토입니다. 대표자 성명이나 실제 상호는 절대 언급하지 말고 반드시 '{b['anon_id']}'로만 지칭하세요.
[입주기업 현황]
- 식별코드: {b['anon_id']}
- 업종 분야: {b['industry']}
- 매출 추이: 전월 {b['prev_rev']:,}원 -> 당월 {b['curr_rev']:,}원 ({b['growth_pct']:+.1f}%)
- 현재 판매채널: {b['sales_channel']}
- 대표자의 현재 애로사항: "{b['bottleneck']}"

[작성 요청사항]
1. **지표 진단 및 우선순위 코멘트**: 현재 매출 추이와 판매채널 구조에서 가장 먼저 손봐야 할 핵심 포인트
2. **동종 업종 성공 대표들의 핵심 비결 (벤치마킹 인사이트)**: 해당 업종({b['industry']})에서 초기 1인 창업가들이 매출을 폭발적으로 늘릴 때 실제로 사용하는 검증된 성공 전략 2가지 (예: 패키지화, B2B/기관 납품 전환, 숏폼 팬덤 구축, 구독형 모델 등 구체적 사례 중심)
3. **시장 트렌드 기반 실질적 개선 액션 플랜 (즉시 실행 3단계)**: 현재 애로사항("{b['bottleneck']}")을 돌파하기 위해 이번 주부터 바로 실행할 수 있는 구체적 상품·마케팅·채널 개선 방법"""
        briefs.append(f"## {b['anon_id']} ({b['industry']}) 성장 컨설팅 리포트\n" + call_gemini(client, prompt) + "\n---")
        if i < len(booths) - 1: sleep(opts.api_delay)
    write_atomic(out / "brief.md", "\n\n".join(briefs))
    update_state(feed, "brief", "idle", "output/brief.md 경영 피드백 발행 완료", done=True)
    print("발행 완료: output/brief.md")

if __name__ == "__main__":
    main()
