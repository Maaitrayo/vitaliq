import subprocess
import sys
from pathlib import Path


def test_inspection_counts_direct_records_without_printing_values(tmp_path):
    inbox = tmp_path / "data/inbox/apple-health"
    older = inbox / "older"
    newer = inbox / "newer"
    older.mkdir(parents=True)
    newer.mkdir()
    (older / "export.xml").write_text(
        '<HealthData><Record type="private-type"/>'
        '<Workout><Record type="nested-type"/></Workout></HealthData>',
        encoding="utf-8",
    )
    (newer / "export.xml").write_text(
        '<HealthData><Record type="private-type"/><Record type="another-type"/>'
        '<ActivitySummary/></HealthData>',
        encoding="utf-8",
    )
    script = Path(__file__).resolve().parents[1] / "scripts/inspect-apple-health-export.py"
    result = subprocess.run(
        [sys.executable, str(script), str(older), str(newer)],
        check=True,
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert result.stdout.count("Size matches: True. SHA-256 matches: True.") == 2
    differences = result.stdout.split("December 8 minus December 5:\n")[1]
    assert differences.splitlines() == [
        "  Direct records: +1",
        "  Distinct direct record types: +1",
        "  Workouts: -1",
        "  Activity summaries: +1",
    ]
    assert "-type" not in result.stdout
