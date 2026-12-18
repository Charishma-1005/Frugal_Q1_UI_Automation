"""Create a portable summary of the latest completed pytest run."""
import json
from pathlib import Path


def main() -> None:
    root = Path(__file__).parent / "artifacts"
    report = max(root.glob("*/report.json"), default=None)
    if not report:
        raise SystemExit("No completed run found")
    run = json.loads(report.read_text(encoding="utf-8"))
    for result in run["tests"].values():
        folder = report.parent / result.get("folder", "")
        data_file = folder / "events.json"
        if data_file.exists():
            data = json.loads(data_file.read_text(encoding="utf-8"))
            result["evidence"] = data
            result["screenshots"] = [p.name for p in folder.glob("*.png")]
            print(folder.name, result.get("call", {}).get("outcome"),
                  "double-click ms", data.get("double_click_ms"))
    output = report.with_name("summary.json")
    output.write_text(json.dumps(run, indent=2), encoding="utf-8")
    print(output)
    raise SystemExit(run["exit_code"])


if __name__ == "__main__":
    main()
