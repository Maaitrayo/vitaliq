"""Stream supported Apple Health elements in parent-first order."""

from lxml import etree


TOP_LEVEL = frozenset({"Record", "Workout", "ActivitySummary"})
CHILDREN = {
    "HealthData": TOP_LEVEL,
    "Record": {"MetadataEntry", "HeartRateVariabilityMetadataList"},
    "HeartRateVariabilityMetadataList": {"InstantaneousBeatsPerMinute"},
    "Workout": {
        "MetadataEntry", "Record", "WorkoutEvent", "WorkoutStatistics",
        "WorkoutActivity", "WorkoutZoneGroup",
    },
    "WorkoutActivity": {
        "MetadataEntry", "WorkoutEvent", "WorkoutStatistics", "WorkoutZoneGroup",
    },
    "WorkoutEvent": {"MetadataEntry"},
    "WorkoutZoneGroup": {"WorkoutZone"},
}
EXCLUDED = {"ExportDate", "Me", "WorkoutRoute", "ClinicalRecord"}


def staged_elements(source, issues):
    events = etree.iterparse(
        source, events=("start", "end"), resolve_entities=False,
        load_dtd=False, no_network=True,
    )
    _, root = next(events)
    dtd = root.getroottree().docinfo.internalDTD
    if root.tag != "HealthData" or (dtd is not None and dtd.entities()):
        raise ValueError("Unsupported Apple Health XML")

    stack = [("HealthData", None)]
    position = 0
    for event, element in events:
        if event == "start":
            parent_kind, parent_position = stack[-1]
            kind = element.tag
            if kind in CHILDREN.get(parent_kind, ()):
                position += 1
                stack.append((kind, position))
                yield {
                    "position": position,
                    "parent_position": parent_position,
                    "kind": kind,
                    "attributes": dict(element.attrib),
                }
            else:
                stack.append((None, None))
                if parent_kind is not None:
                    code = "excluded_element" if kind in EXCLUDED else "unsupported_element"
                    issues[code] += 1
        else:
            stack.pop()
            if element is root:
                continue
            parent = element.getparent()
            element.clear()
            while element.getprevious() is not None:
                del parent[0]
