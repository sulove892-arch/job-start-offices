"""[오피스 4] 특강 및 교육 프로그램 설문조사 통합 분석 및 차기 운영 개선안 자동 발행 오피스"""
import argparse, csv, io, json, os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent
FEED = ROOT / "agents.json"
SURVEY_CSV = ROOT / "program_surveys.csv"
GEMINI_MODEL = "gemini-3.8-flash"
TASK_IDS = {"aggregate": "OF4-01", "qa": "OF4-02", "brief": "OF4-03"}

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
                config=types.GenerateContentConfig(temperature=0.35, max_output_tokens=1100)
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

    # 1. Aggregate: 과정별 정량 점수 집계
    update_state(feed, "aggregate", "running", "프로그램별 만족도 정량 지표 집계 중")
    sleep(opts.hold)
    grouped = defaultdict(list)
    with SURVEY_CSV.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            grouped[row["program_name"].strip()].append({
                "content_score": float(row["content_score"]),
                "instructor_score": float(row["instructor_score"]),
                "ops_score": float(row["ops_score"]),
                "feedback": row["open_feedback"].strip()
            })

    stats = []
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["프로그램명", "응답자수", "교육내용평점(5점)", "강사만족도(5점)", "운영환경평점(5점)", "종합평균"])
    for prog, items in grouped.items():
        n = len(items)
        c_avg = sum(x["content_score"] for x in items) / n
        i_avg = sum(x["instructor_score"] for x in items) / n
        o_avg = sum(x["ops_score"] for x in items) / n
        tot_avg = (c_avg + i_avg + o_avg) / 3
        stats.append({"program": prog, "count": n, "c_avg": c_avg, "i_avg": i_avg, "o_avg": o_avg, "tot_avg": tot_avg, "items": items})
        w.writerow([prog, n, f"{c_avg:.2f}", f"{i_avg:.2f}", f"{o_avg:.2f}", f"{tot_avg:.2f}"])
    write_atomic(out / "summary.csv", buf.getvalue(), encoding="utf-8-sig")
    update_state(feed, "aggregate", "idle", f"{len(stats)}개 프로그램 정량 집계 완료", done=True)

    # 2. QA: 저점수(3.5 미만) 및 운영 리스크 검증
    update_state(feed, "qa", "running", "저점수 항목 및 운영 개선 경보 탐지")
    sleep(opts.hold)
    qa_lines = ["# 교육·특강 설문 데이터 검증 및 이상 징후 리포트", "", "| 프로그램명 | 응답수 | 종합평균 | 최저 점수 영역 | 상태 판정 |", "| --- | ---: | ---: | --- | :---: |"]
    for st in stats:
        scores = {"교육내용": st["c_avg"], "강사역량": st["i_avg"], "운영·환경": st["o_avg"]}
        min_area = min(scores, key=scores.get)
        status = "보완 필요" if scores[min_area] < 4.0 else "우수 운영"
        qa_lines.append(f"| {st['program']} | {st['count']}명 | {st['tot_avg']:.2f}점 | {min_area} ({scores[min_area]:.2f}점) | **{status}** |")
    write_atomic(out / "qa.md", "\n".join(qa_lines))
    update_state(feed, "qa", "idle", "설문 정합성 및 취약 영역 진단 완료", done=True)

    if not opts.auto_approve:
        if input("Gemini 설문 통합 분석 및 차기 개선안 보고서를 발행할까요? [y/N] ").strip().lower() != "y":
            update_state(feed, "brief", "paused", "발행 보류")
            return

    # 3. Brief: Gemini 기반 정성 VOC 분석 및 차기 커리큘럼 개선안 보고서
    update_state(feed, "brief", "running", "Gemini AI 주관식 피드백 군집화 및 개선안 도출 중")
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    briefs = ["# 특강 및 프로그램 설문조사 통합 분석 및 차기 운영 개선 보고서", f"- 발행일시: {datetime.now():%Y-%m-%d %H:%M} | 응답자 전원 익명 통계 처리", "", "---"]
    for i, st in enumerate(stats):
        print(f"  -> 설문 분석 보고서 생성 중 ({i+1}/{len(stats)}): {st['program']}...", flush=True)
        voc_list = "\n".join(f"- {x['feedback']}" for x in st["items"] if x["feedback"])
        prompt = f"""당신은 공공 교육·취창업 지원기관의 프로그램 기획 전문가입니다. 응답자 개인정보 없이 객관적 평가 보고서 톤으로 작성하세요.
[프로그램명] {st['program']} (총 응답 {st['count']}명)
[정량 점수] 교육내용 {st['c_avg']:.2f}점 / 강사만족도 {st['i_avg']:.2f}점 / 운영·환경 {st['o_avg']:.2f}점 (종합 {st['tot_avg']:.2f}점)
[참여자 주관식 피드백 원문]
{voc_list}

[보고서 작성 양식]
1. **성과 요약 및 강점 분석**: 참여자들이 가장 높게 평가한 핵심 만족 요인 (키워드 중심)
2. **주요 개선 요구사항 (Pain Points) 군집화**: 주관식 의견에서 도출된 아쉬운 점 및 보완 필요사항 요약
3. **차기 프로그램 운영 및 커리큘럼 개선 액션 플랜**: 다음 회차 기획 시 즉시 반영할 구체적 운영·강의 개선안 3가지"""
        briefs.append(f"## [{st['program']}] 결과 분석 및 개선안\n" + call_gemini(client, prompt) + "\n---")
        if i < len(stats) - 1: sleep(opts.api_delay)
    write_atomic(out / "brief.md", "\n\n".join(briefs))
    update_state(feed, "brief", "idle", "output/brief.md 개선 보고서 발행 완료", done=True)
    print("발행 완료: output/brief.md")

if __name__ == "__main__":
    main()
