"""Report aggregate counts for two expanded Apple Health exports."""

import argparse
import hashlib
import os
import sys
from pathlib import Path
from typing import BinaryIO

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.ingestion.input import ExportInputError, open_export_xml


INBOX = Path("data/inbox/apple-health")


DECEMBER_5_BASELINE = {
    "Direct records": 1_269_736,
    "Distinct direct record types": 49,
    "Workouts": 1_342,
    "Activity summaries": 774,
}


def inspect(source: BinaryIO) -> dict[str, int]:
    counts = {"Record": 0, "Workout": 0, "ActivitySummary": 0}
    record_types = set()

    events = etree.iterparse(
        source,
        events=("start", "end"),
        resolve_entities=False,
        load_dtd=False,
        no_network=True,
    )
    _, root = next(events)
    if root.tag != "HealthData":
        raise ValueError("Unexpected root element")

    for event, element in events:
        if event == "start" or element is root:
            continue
        parent = element.getparent()
        if parent is root and element.tag in counts:
            counts[element.tag] += 1
            if element.tag == "Record":
                record_type = element.get("type")
                if record_type:
                    record_types.add(record_type)

        element.clear()
        while element.getprevious() is not None:
            del parent[0]

    return {
        "Direct records": counts["Record"],
        "Distinct direct record types": len(record_types),
        "Workouts": counts["Workout"],
        "Activity summaries": counts["ActivitySummary"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("december_5_folder", type=Path)
    parser.add_argument("december_8_folder", type=Path)
    args = parser.parse_args()

    results = []
    for label, folder in (
        ("December 5", args.december_5_folder),
        ("December 8", args.december_8_folder),
    ):
        try:
            with open_export_xml(INBOX, folder) as source:
                before_size = os.fstat(source.fileno()).st_size
                before_hash = hashlib.file_digest(source, "sha256").digest()
                source.seek(0)
                counts = inspect(source)
                source.seek(0)
                after_hash = hashlib.file_digest(source, "sha256").digest()
                after_size = os.fstat(source.fileno()).st_size
        except ExportInputError as error:
            parser.exit(1, f"{label}: {error}\n")
        except (OSError, etree.XMLSyntaxError, StopIteration, ValueError):
            parser.exit(1, f"{label}: Could not read a complete HealthData XML file.\n")

        size_matches = before_size == after_size
        hash_matches = before_hash == after_hash
        print(f"{label}: XML scan complete ({after_size:,} bytes).")
        print(f"  Size matches: {size_matches}. SHA-256 matches: {hash_matches}.")
        if not (size_matches and hash_matches):
            parser.exit(1, f"{label}: Input changed during inspection.\n")
        for metric, count in counts.items():
            print(f"  {metric}: {count:,}")
        results.append(counts)

    december_5, december_8 = results
    print("December 5 compared with the recorded baseline:")
    for metric, baseline in DECEMBER_5_BASELINE.items():
        print(f"  {metric}: {december_5[metric] - baseline:+,}")
    print("December 8 minus December 5:")
    for metric in december_5:
        print(f"  {metric}: {december_8[metric] - december_5[metric]:+,}")


if __name__ == "__main__":
    main()
