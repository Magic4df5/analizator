import csv, json, sys
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

LEVELS = {"TRACE", "DEBUG", "INFO", "WARN", "ERROR"}

def parse_ts(s):
    if "T" not in s: raise ValueError
    dt = datetime.fromisoformat(s[:-1] + "+00:00" if s.endswith("Z") else s)
    if dt.utcoffset() != timedelta(0): raise ValueError
    return dt

def parse_line(line):
    p = [x.strip() for x in line.rstrip("\r\n").split("|")]
    if len(p) != 5 or not all(p) or p[1] not in LEVELS: return None
    try: return parse_ts(p[0]), p[1], p[2], p[3], p[4]
    except ValueError: return None

def match_filter(ev, t_from, t_to, level, source):
    ts, lv, src, _, _ = ev
    return ((t_from is None or ts >= t_from) and (t_to is None or ts < t_to)
            and (not level or lv == level) and (not source or src == source))

def analyze(path, t_from=None, t_to=None, level=None, source=None, top=5):
    valid = bad = matched = 0
    by_lvl, by_src, err_codes = Counter(), Counter(), Counter()
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            ev = parse_line(line)
            if not ev:
                bad += 1
                print(f"Ошибка в строке {i}", file=sys.stderr)
                continue
            valid += 1
            if match_filter(ev, t_from, t_to, level, source):
                matched += 1
                by_lvl[ev[1]] += 1
                by_src[ev[2]] += 1
                if ev[1] == "ERROR": err_codes[ev[3]] += 1
    top_err = [{"code": k, "count": v} for k, v in
               sorted(err_codes.items(), key=lambda x: (-x[1], x[0]))[:top]]
    return {"valid": valid, "invalid": bad, "matched": matched,
            "by_level": dict(sorted(by_lvl.items())),
            "by_source": dict(sorted(by_src.items())),
            "top_errors": top_err}

def save_report(res, fmt, out):
    if fmt == "json":
        text = json.dumps(res, ensure_ascii=False, indent=2)
        if out: Path(out).write_text(text, encoding="utf-8")
        return text
    rows = ([["summary", "valid", res["valid"]], ["summary", "invalid", res["invalid"]],
             ["summary", "matched", res["matched"]]]
            + [["level", k, v] for k, v in res["by_level"].items()]
            + [["source", k, v] for k, v in res["by_source"].items()]
            + [["top_error", x["code"], x["count"]] for x in res["top_errors"]])
    if out:
        with open(out, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([["section", "key", "value"], *rows])
    return "\n".join(",".join(map(str, r)) for r in [["section", "key", "value"], *rows])

def main(argv=None):
    ap = ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--from", dest="t_from")
    ap.add_argument("--to", dest="t_to")
    ap.add_argument("--level")
    ap.add_argument("--source")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--format", choices=["json", "csv"], default="json")
    ap.add_argument("--output")
    a = ap.parse_args(argv)
    if not Path(a.input).is_file():
        print(f"Файл не найден: {a.input}", file=sys.stderr); return 1
    if a.level and a.level not in LEVELS:
        print(f"Неверный уровень: {a.level}", file=sys.stderr); return 1
    try:
        t_from = parse_ts(a.t_from) if a.t_from else None
        t_to = parse_ts(a.t_to) if a.t_to else None
    except ValueError:
        print("Неверная дата (нужен ISO 8601 UTC)", file=sys.stderr); return 1
    res = analyze(a.input, t_from, t_to, a.level, a.source, a.top)
    if res["valid"] == 0 and res["invalid"] == 0:
        print("Файл пуст", file=sys.stderr)
    print(save_report(res, a.format, a.output))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())