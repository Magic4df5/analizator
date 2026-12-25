import json
from pathlib import Path
import app

def test_parse_and_invalid():
    assert app.parse_line("2026-09-01T00:00:00Z | INFO | api | OK | msg")
    for bad in ["bad|INFO|api|OK|m", "2026-09-01 00:00:00|INFO|api|OK|m",
                "2026-09-01T00:00:00Z|NO|api|OK|m", "2026-09-01T00:00:00Z|INFO|api||m",
                "2026-09-01T00:00:00Z|INFO|api|OK|a|b", ""]:
        assert app.parse_line(bad) is None

def test_filters_top_and_json_csv(tmp_path):
    p = tmp_path / "l.log"
    p.write_text("\n".join([
        "2026-09-01T00:00:00Z | ERROR | a | E2 | m",
        "2026-09-01T01:00:00Z | ERROR | a | E1 | m",
        "2026-09-01T02:00:00Z | ERROR | a | E1 | m",
        "2026-09-01T02:00:00Z | INFO | b | OK | m",
        "broken line",
    ]), encoding="utf-8")
    out_j, out_c = tmp_path / "r.json", tmp_path / "r.csv"
    assert app.main(["--input", str(p), "--from", "2026-09-01T00:00:00Z",
                     "--to", "2026-09-01T02:00:00Z", "--level", "ERROR",
                     "--source", "a", "--top", "1", "--format", "json", "--output", str(out_j)]) == 0
    d = json.loads(out_j.read_text(encoding="utf-8"))
    assert d["valid"] == 4 and d["invalid"] == 1 and d["matched"] == 2
    assert d["top_errors"] == [{"code": "E1", "count": 1}]
    assert app.main(["--input", str(p), "--format", "csv", "--output", str(out_c)]) == 0
    assert "section,key,value" in out_c.read_text(encoding="utf-8")

def test_empty_missing_and_bad_args(tmp_path, capsys):
    assert app.main(["--input", str(tmp_path / "no.log")]) == 1
    e = tmp_path / "empty.log"; e.write_text("", encoding="utf-8")
    assert app.main(["--input", str(e)]) == 0
    assert "Файл пуст" in capsys.readouterr().err
    b = tmp_path / "bad.log"; b.write_text("x\ny\n", encoding="utf-8")
    assert app.analyze(b)["invalid"] == 2
    assert app.main(["--input", str(e), "--level", "NO"]) == 1
    assert app.main(["--input", str(e), "--from", "bad"]) == 1

def test_large_file(tmp_path):
    p = tmp_path / "big.log"
    line = "2026-09-01T00:00:00Z | ERROR | gw | E500 | fail\n"
    with open(p, "w", encoding="utf-8") as f: f.writelines(line for _ in range(50000))
    assert app.analyze(p)["matched"] == 50000