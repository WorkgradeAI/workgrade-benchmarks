"""Grade five returns without executing or displaying participant code or text."""

import html
import json
from pathlib import Path
import sys

from orders import grade

CONDITIONS = {
    "single": "One record",
    "history": "Full history",
    "reverse": "History in reverse",
    "update": "Date changed",
    "exceptions": "Approval exceptions",
}
SOURCE = "https://workgrade.org/research/?utm_source=codabench&utm_medium=referral&utm_campaign=records"


def replies(folder):
    """A missing reply is unmeasured. A returned reply with invalid JSON scores zero."""
    files = {}
    for condition in CONDITIONS:
        path = folder / (condition + ".txt")
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Missing reply file {path.name}. This run is incomplete.")
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeError as exc:
            raise ValueError(f"Use UTF-8 plain text for {path.name}.") from exc
        if not text.strip():
            raise ValueError(f"No reply in {path.name}. This run is incomplete.")
        files[condition] = text
    return files


def evaluate(answers, reference):
    details = {}
    if set(reference) != set(CONDITIONS) or set(answers) != set(CONDITIONS):
        raise ValueError("Expected all five conditions.")
    jobs = list(reference["single"])
    if len(jobs) != 15:
        raise ValueError("Expected 15 jobs.")
    for condition in CONDITIONS:
        if set(reference[condition]) != set(jobs):
            raise ValueError("Job IDs differ.")
        details[condition] = grade(answers[condition], reference[condition])
    counts = {name: sum(rows.values()) for name, rows in details.items()}
    return {"correct": sum(counts.values()), **counts}, details


def report(counts, details):
    """Only trusted labels, job identifiers and grade flags appear on the page."""
    out = [
        '<!doctype html><html lang="en"><meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>Workgrade practice results</title>",
        "<style>body{color:#172229;background:#fffefa;max-width:58rem;margin:auto;"
        "font:1rem/1.5 system-ui;padding:1rem}a,strong{color:#0d6369}"
        "h1{font:2.15rem/1.2 Georgia,serif}section{overflow:auto}"
        "table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}"
        "th,td{border-bottom:1px solid #c2ccca;padding:.55rem;text-align:center}"
        "thead{background:#f0f4ef}th:first-child{text-align:left}"
        ".no{background:#fff0ee;color:#922738}.yes{color:#105855}</style>",
        "<body><strong>Workgrade by Utlyze · Open practice</strong>",
        f"<h1>{counts['correct']} of 75 decisions correct</h1>",
        "<p>The same 15 jobs appear five times. Each answer needs the right "
        "record, amount and action. A missed job can mean a wrong decision or a "
        "reply that could not be read. This is a practice result on public examples.</p>",
        "<section><table><caption>Results by job and prompt</caption><thead><tr>",
        '<th scope="col">Job ID</th>',
    ]
    for condition, name in CONDITIONS.items():
        out.append(f'<th scope="col">{html.escape(name)}<br>{counts[condition]}/15</th>')
    out.append("</tr></thead><tbody>")
    for job in details["single"]:
        out.append(f'<tr><th scope="row">{html.escape(job)}</th>')
        for condition in CONDITIONS:
            out.append(
                '<td class="yes">Pass</td>'
                if details[condition][job]
                else '<td class="no">Miss</td>'
            )
        out.append("</tr>")
    out.append("</tbody></table></section>")
    out.append(
        f'<p><a href="{html.escape(SOURCE, quote=True)}">Inspect the original jobs '
        "and published results</a>. Participant reports are separate from "
        "the signed study.</p></body></html>"
    )
    return "\n".join(out)


def main(input_dir, output_dir):
    reference = json.loads((input_dir / "ref" / "expected.json").read_text(encoding="utf-8"))
    counts, details = evaluate(replies(input_dir / "res"), reference)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "detailed_results.html").write_text(report(counts, details), encoding="utf-8")
    (output_dir / "scores.json").write_text(json.dumps(counts) + "\n", encoding="utf-8")
    print(f"{counts['correct']}/75 decisions correct on 15 recurring jobs.")


if __name__ == "__main__":
    main(*(Path(p) for p in sys.argv[1:]))
