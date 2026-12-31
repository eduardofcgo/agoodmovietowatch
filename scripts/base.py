"""Read and write base.json, the committed list of every movie ever found."""

import json

PATH = "base.json"


def load():
    with open(PATH, encoding="utf-8") as base_file:
        base = json.load(base_file)

    return {
        section: {record["id"]: record for record in records}
        for section, records in base.items()
    }


def save(base):
    # One record per line, sorted by id, so that git diffs stay readable
    sections = []

    for section, records in base.items():
        lines = [json.dumps(records[id], ensure_ascii=False) for id in sorted(records)]
        sections.append(f'"{section}": [\n' + ",\n".join(lines) + "\n]")

    with open(PATH, "w", encoding="utf-8") as base_file:
        base_file.write("{\n" + ",\n".join(sections) + "\n}\n")
