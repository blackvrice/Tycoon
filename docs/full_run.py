"""완주 확인용 빌드를 새 게임부터 엔딩 뒤까지 실행하고 결과를 정리한다.

빌드는 Unity에서 Tycoon.Editor.PortfolioBuildTool.BuildFullRunFromCommandLine으로 만든다.
저장은 제품 이름으로 정해지는 폴더에 쓰므로, 자기 저장이 있는 이름으로는 실행하지 않는다.

    python docs/full_run.py <exe> <저장 폴더> <결과 폴더> [--time 0.8] [--invest 0.75] ...

게임이 스스로 꺼질 때마다 저장 파일을 확인하고 다시 켜서 이어하기부터 계속한다.
"""
import argparse
import json
import pathlib
import subprocess
import sys

ACTIVITY_COLUMNS = ["travel", "harvest", "water", "yard", "workshop", "ship", "orders", "shop", "till", "plant", "wood", "neighbors"]


def read_log(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def run(args):
    out = pathlib.Path(args.out).resolve()
    save = pathlib.Path(args.save).resolve() / "save_data.json"
    log_path = out / "full_run.jsonl"

    if save.exists():
        sys.exit(f"이미 저장이 있습니다. 새 게임부터 확인하려면 비워 주세요: {save}")
    if out.exists() and any(out.iterdir()):
        sys.exit(f"결과 폴더가 비어 있지 않습니다: {out}")

    out.mkdir(parents=True, exist_ok=True)
    failures = []

    for launch in range(1, args.max_launches + 1):
        player_log = out / f"player_{launch}.log"
        code = subprocess.run([
            args.exe, "-fullrun", "-fullrun-out", str(out),
            "-fullrun-time", str(args.time), "-fullrun-invest", str(args.invest),
            "-fullrun-reaction", str(args.reaction), "-fullrun-quit-days", args.quit_days,
            "-fullrun-kill-day", str(args.kill_day), "-fullrun-last-day", str(args.last_day),
            "-logFile", str(player_log),
            *(["-fullrun-fullscreen"] if args.fullscreen else []),
            *(["-fullrun-film", str(out / "film"), "-fullrun-film-days", args.film_days] if args.film_days else []),
        ]).returncode
        entries = read_log(log_path)
        last = entries[-1]["type"] if entries else "nothing"
        print(f"실행 {launch}: 종료 코드 {code}, 마지막 기록 {last}", flush=True)

        if last == "kill":
            # 강제 종료 때는 마지막 자동 저장이 남아 있어야 한다.
            if not save.exists():
                failures.append("강제 종료 뒤 저장이 없음")
        elif code != 0:
            failures.append(f"실행 {launch}이 종료 코드 {code}로 끝남")
            break

        if last not in ("kill", "quit"):
            failures.append(f"실행 {launch}이 '{last}'에서 끝남")
            break
        if any(entry["type"] == "done" for entry in entries):
            break
    else:
        failures.append("정한 횟수 안에 끝나지 않음")

    return read_log(log_path), failures


def merge_parts(entries):
    """하루 중간에 껐다 켠 날은 나뉜 기록을 그날에 합친다."""
    days, pending = [], []
    for entry in entries:
        if entry["type"] == "part":
            pending.append(entry)
        elif entry["type"] == "day":
            for part in pending:
                for group in ("seconds", "counts"):
                    for name, value in part[group].items():
                        entry[group][name] = entry[group].get(name, 0) + value
            pending = []
            days.append(entry)
    return days


def report(entries, failures, args):
    days = merge_parts(entries)
    print("\n일차 시각  골드  수입  누적매출 등급 대출 구획 도구 작물 동물 | " + " ".join(ACTIVITY_COLUMNS))

    for day in days:
        minute = day["minute"]
        seconds = " ".join(f"{day['seconds'].get(name, 0):6.0f}" for name in ACTIVITY_COLUMNS)
        print(f"{day['day']:>3} {minute // 60:02d}:{minute % 60:02d} {day['gold']:>5} {day['income']:>5} "
              f"{day['revenue']:>7} {day['rank']:>3} {day['loan']:>5} {day['plots']:>3} {day['tool']:>3} "
              f"{day['crops']:>4} {day['animals']:>3} | {seconds}")

    for entry in entries:
        if entry["type"] not in ("day", "part", "problem"):
            print(f"[{entry['day']}일 {entry['at'] // 60:02d}:{entry['at'] % 60:02d}] {entry['type']} {entry.get('detail', '')}")

    problems = [entry for entry in entries if entry["type"] == "problem"]
    for entry in problems:
        print(f"문제 [{entry['day']}일 {entry['activity']}] {entry['message']}")

    # 짧게 돌리거나 다시 켜지 않는 실행에서는 볼 수 없는 기록이 있다.
    relaunches = args.kill_day > 0 or args.quit_days.strip("0,") != ""
    # 28일차 밤에 저절로 갚으면 장부에서 갚은 기록(paid_off)은 없으므로, 완납은 엔딩으로 확인한다.
    for wanted in ["done"] + ["load_matches"] * relaunches + ["ending"] * (args.last_day >= 28):
        if not any(entry["type"] == wanted for entry in entries):
            failures.append(f"'{wanted}' 기록이 없음")

    for failure in failures:
        print(f"실패: {failure}")

    print(f"\n{'통과' if not failures and not problems else '확인 필요'}: "
          f"{len(days)}일, 문제 {len(problems)}건, 실패 {len(failures)}건")
    return not failures and not problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("exe")
    parser.add_argument("save", help="이 빌드가 저장을 쓰는 persistentDataPath 폴더")
    parser.add_argument("out")
    parser.add_argument("--time", type=float, default=0.8, help="하루 가운데 일하는 시간의 비율")
    parser.add_argument("--invest", type=float, default=0.75, help="가진 돈 가운데 시설과 씨앗에 쓰는 비율")
    parser.add_argument("--reaction", type=float, default=0.15, help="행동마다 더하는 반응 시간(초)")
    parser.add_argument("--quit-days", default="1,5,14,24", help="저장하고 껐다 켤 날")
    parser.add_argument("--kill-day", type=int, default=9, help="저장하지 않고 강제로 끄는 날. 0이면 하지 않음")
    parser.add_argument("--last-day", type=int, default=31)
    parser.add_argument("--film-days", default="", help="화면을 결과 폴더의 film에 PNG로 남길 날. 예: 1,3,25")
    parser.add_argument("--max-launches", type=int, default=10)
    parser.add_argument("--fullscreen", action="store_true", help="창 대신 게임의 기본값인 전체 화면으로 실행")
    args = parser.parse_args()
    sys.exit(0 if report(*run(args), args) else 1)


if __name__ == "__main__":
    main()
