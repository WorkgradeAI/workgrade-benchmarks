"""Score first-choice note reranking predictions offline against choices.json.

Standard-library-only CLI for Workgrade Customer Note Reranking.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections.abc import Sequence
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn

MAX_REPORTED_EXAMPLES = 5
# Pinned from public revision d4cb9e5c. The key ignores row and candidate
# permutations. Letter predictions additionally depend on exact option order.
KEY_HASH = "0ef99fd960792620e696a9bfd26b0cfc6f8d359330d27a0b2f04f0c1b67839b3"
ORDER_HASH = "5ae6762a75951821072a82911374ecc65ad6d96c5a83eb042f87cca8874c8dbb"


class ScoreError(Exception):
    """Raised when choices.json or a predictions CSV is invalid."""


@dataclass(frozen=True)
class Question:
    query_id: str
    account_index: int
    role: str
    correct_note_id: str
    text: str


@dataclass(frozen=True)
class Account:
    index: int
    candidate_ids: tuple[str, ...]
    texts: tuple[str, ...]
    candidate_set: frozenset[str]
    note_role: dict[str, str]
    question_ids: tuple[str, ...]


@dataclass(frozen=True)
class Benchmark:
    roles: tuple[str, ...]
    accounts: tuple[Account, ...]
    questions: dict[str, Question]
    note_to_account: dict[str, int]


def default_choices_path() -> Path:
    return Path(__file__).resolve().with_name("choices.json")


def _is_valid_id(value: Any) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and value == value.strip()
        and not any(0xD800 <= ord(ch) <= 0xDFFF for ch in value)
    )


def _format_examples(items: Sequence[str], limit: int = MAX_REPORTED_EXAMPLES) -> str:
    shown = ", ".join(items[:limit])
    extra = len(items) - limit
    return f"{shown} (+{extra} more)" if extra > 0 else shown


def _fingerprint(rows) -> str:
    encoded = json.dumps(sorted(rows), separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _text_id(kind: str, text: str) -> str:
    return hashlib.sha256(f"workgrade-{kind}-v1|{text}".encode()).hexdigest()[:20]


def check_order(benchmark: Benchmark) -> None:
    rows = (
        (q.query_id, benchmark.accounts[q.account_index].candidate_ids)
        for q in benchmark.questions.values()
    )
    if _fingerprint(rows) != ORDER_HASH:
        raise ScoreError(
            "Option order differs from the published A-D choices. "
            "Use the original choices file or score note IDs instead."
        )


def load_benchmark(choices_path: Path) -> Benchmark:
    """Load and validate choices.json without relying on account or note order."""

    def fail(msg: str) -> NoReturn:
        raise ScoreError(f"Invalid choices file '{choices_path}': {msg}")

    try:
        raw = json.loads(choices_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ScoreError(f"Could not read choices file '{choices_path}': {exc}") from exc
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ScoreError(f"Invalid JSON in choices file '{choices_path}': {exc}") from exc

    if not isinstance(raw, dict):
        fail("top-level value must be a JSON object.")

    roles_raw = raw.get("roles")
    if not isinstance(roles_raw, list) or not roles_raw or not all(_is_valid_id(r) for r in roles_raw):
        fail("'roles' must be a non-empty list of strings.")
    if len(set(roles_raw)) != len(roles_raw):
        fail("'roles' contains duplicate entries.")
    roles = tuple(roles_raw)
    if set(roles) != {"current", "previous", "related", "administrative"}:
        fail("expected the four published question categories.")

    accounts_raw = raw.get("accounts")
    if not isinstance(accounts_raw, list) or len(accounts_raw) != 90:
        fail("expected exactly 90 accounts and 360 questions.")

    accounts: list[Account] = []
    questions: dict[str, Question] = {}
    note_to_account: dict[str, int] = {}

    for acc_idx, acc_raw in enumerate(accounts_raw):
        if not isinstance(acc_raw, dict):
            fail(f"account {acc_idx} must be an object.")

        ids_raw = acc_raw.get("ids")
        if not isinstance(ids_raw, list) or len(ids_raw) != len(roles):
            fail(f"account {acc_idx} must have {len(roles)} candidate 'ids'.")
        if not all(_is_valid_id(nid) for nid in ids_raw):
            fail(f"account {acc_idx} contains an invalid candidate note ID.")
        if len(set(ids_raw)) != len(ids_raw):
            fail(f"account {acc_idx} contains duplicate candidate note IDs.")
        for nid in ids_raw:
            if nid in note_to_account:
                fail(
                    f"duplicate candidate note ID '{nid}' shared by accounts {note_to_account[nid]} and {acc_idx}."
                )
            note_to_account[nid] = acc_idx

        notes_raw = acc_raw.get("notes")
        if not isinstance(notes_raw, list) or len(notes_raw) != len(ids_raw):
            fail(f"account {acc_idx} 'notes' length does not match 'ids'.")
        for nid, note in zip(ids_raw, notes_raw):
            if not _is_valid_id(note) or _text_id("note", note) != nid:
                fail(f"note text does not match ID '{nid}'.")

        qs_raw = acc_raw.get("questions")
        if not isinstance(qs_raw, list) or len(qs_raw) != len(roles):
            fail(f"account {acc_idx} must have {len(roles)} questions.")

        seen_keys: set[int] = set()
        seen_roles: set[str] = set()
        note_role: dict[str, str] = {}
        account_qids: list[str] = []

        for q_idx, q_raw in enumerate(qs_raw):
            if not isinstance(q_raw, dict):
                fail(f"account {acc_idx} question {q_idx} must be an object.")
            qid = q_raw.get("id")
            if not _is_valid_id(qid):
                fail(f"account {acc_idx} question {q_idx} has invalid 'id'.")
            if qid in questions:
                fail(f"duplicate question id '{qid}'.")

            key = q_raw.get("key")
            if isinstance(key, bool) or not isinstance(key, int) or not (0 <= key < len(ids_raw)):
                fail(f"question '{qid}' has invalid 'key' index {key!r}.")
            if key in seen_keys:
                fail(f"account {acc_idx} assigns key {key} to multiple questions.")
            seen_keys.add(key)

            role = q_raw.get("role", roles[q_idx])
            if not isinstance(role, str) or role not in roles:
                fail(f"question '{qid}' has unknown role {role!r}.")
            if role in seen_roles:
                fail(f"account {acc_idx} has duplicate role '{role}'.")
            seen_roles.add(role)

            correct_nid = ids_raw[key]
            note_role[correct_nid] = role
            text = q_raw.get("text")
            if not _is_valid_id(text) or _text_id("query", text) != qid:
                fail(f"question text does not match ID '{qid}'.")
            questions[qid] = Question(qid, acc_idx, role, correct_nid, text)
            account_qids.append(qid)

        accounts.append(
            Account(
                acc_idx,
                tuple(ids_raw),
                tuple(notes_raw),
                frozenset(ids_raw),
                note_role,
                tuple(account_qids),
            )
        )

    keys = (
        (q.query_id, q.role, q.correct_note_id, sorted(accounts[q.account_index].candidate_ids))
        for q in questions.values()
    )
    if _fingerprint(keys) != KEY_HASH:
        fail("questions, answers or candidate sets differ from the published key.")
    return Benchmark(roles, tuple(accounts), questions, note_to_account)


def _select_columns(header: list[str], csv_path: Path, column: str | None, score_all: bool) -> list[str]:
    if not header:
        raise ScoreError(f"Predictions file '{csv_path}' is empty (missing header row).")
    if any(not _is_valid_id(col) for col in header):
        raise ScoreError(
            f"Invalid header in '{csv_path}': column names must be non-empty without surrounding whitespace."
        )

    seen: set[str] = set()
    dups = [col for col in header if col in seen or seen.add(col)]
    if dups:
        raise ScoreError(
            f"Invalid header in '{csv_path}': duplicate column name(s): {', '.join(dict.fromkeys(dups))}."
        )
    if "query_id" not in header:
        raise ScoreError(
            f"Invalid header in '{csv_path}': missing required 'query_id' column (found: {', '.join(header)})."
        )

    available = [col for col in header if col != "query_id"]
    if not available:
        raise ScoreError(
            f"Invalid header in '{csv_path}': no prediction columns found besides 'query_id'."
        )
    if score_all:
        return available
    if column is not None:
        if column == "query_id":
            raise ScoreError(
                f"Cannot score 'query_id' as a prediction column. Available prediction columns: {', '.join(available)}."
            )
        if column not in header:
            raise ScoreError(
                f"Column '{column}' not found in '{csv_path}'. Available prediction columns: {', '.join(available)}."
            )
        return [column]
    if len(available) == 1:
        return available
    raise ScoreError(
        f"Multiple prediction columns found in '{csv_path}': {', '.join(available)}. "
        f"Specify one with --column <NAME> or pass --all."
    )


def load_predictions(
    csv_path: Path,
    benchmark: Benchmark,
    column: str | None = None,
    score_all: bool = False,
    letters: bool = False,
) -> dict[str, dict[str, str]]:
    """Read and strictly validate predictions CSV for the chosen column(s)."""
    if letters:
        check_order(benchmark)
    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.reader(handle, strict=True))
    except OSError as exc:
        raise ScoreError(f"Could not read predictions file '{csv_path}': {exc}") from exc
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ScoreError(f"Invalid CSV in '{csv_path}': {exc}") from exc

    if not rows:
        raise ScoreError(f"Predictions file '{csv_path}' is empty (missing header row).")

    header = rows[0]
    target_cols = _select_columns(header, csv_path, column=column, score_all=score_all)
    col_index = {name: idx for idx, name in enumerate(header)}
    qid_idx = col_index["query_id"]
    expected_width = len(header)

    predictions: dict[str, dict[str, str]] = {col: {} for col in target_cols}
    first_seen_line: dict[str, int] = {}

    malformed_rows: list[str] = []
    blank_qids: list[str] = []
    duplicate_qids: list[str] = []
    unknown_qids: list[str] = []
    missing_cands: dict[str, list[str]] = {col: [] for col in target_cols}
    foreign_other: dict[str, list[str]] = {col: [] for col in target_cols}
    foreign_unknown: dict[str, list[str]] = {col: [] for col in target_cols}

    for line_no, row in enumerate(rows[1:], start=2):
        if len(row) != expected_width:
            malformed_rows.append(f"line {line_no} (expected {expected_width} columns, got {len(row)})")
            continue

        qid = row[qid_idx]
        if not qid.strip():
            blank_qids.append(f"line {line_no}")
            continue

        is_duplicate = qid in first_seen_line
        if is_duplicate:
            duplicate_qids.append(f"line {line_no}: '{qid}' (first seen on line {first_seen_line[qid]})")
        else:
            first_seen_line[qid] = line_no

        question = benchmark.questions.get(qid)
        if question is None:
            unknown_qids.append(f"line {line_no}: {qid!r}")
            continue

        account = benchmark.accounts[question.account_index]
        for col in target_cols:
            cand = row[col_index[col]]
            if not cand.strip():
                missing_cands[col].append(f"line {line_no} (query_id '{qid}')")
            elif letters:
                if cand not in ("A", "B", "C", "D"):
                    foreign_unknown[col].append(
                        f"line {line_no} (query_id '{qid}', expected A-D, got {cand!r})"
                    )
                elif not is_duplicate:
                    predictions[col][qid] = account.candidate_ids["ABCD".index(cand)]
            elif cand not in account.candidate_set:
                if cand in benchmark.note_to_account:
                    foreign_other[col].append(f"line {line_no} (query_id '{qid}', note_id '{cand}')")
                else:
                    foreign_unknown[col].append(f"line {line_no} (query_id '{qid}', note_id {cand!r})")
            elif not is_duplicate:
                predictions[col][qid] = cand

    missing_qids = sorted(set(benchmark.questions) - set(first_seen_line))

    errors: list[str] = []
    for label, items in (
        ("Malformed CSV row(s)", malformed_rows),
        ("Missing/blank query_id(s)", blank_qids),
        ("Duplicate query_id(s)", duplicate_qids),
        ("Unknown/foreign query_id(s)", unknown_qids),
    ):
        if items:
            errors.append(f"{label} ({len(items)}): {_format_examples(items)}")
    if missing_qids:
        errors.append(
            f"Missing {len(missing_qids)} of {len(benchmark.questions)} query_id(s): "
            f"{_format_examples(missing_qids)}"
        )

    for col in target_cols:
        for label, items in (
            ("missing/blank candidate(s)", missing_cands[col]),
            ("foreign candidate(s) from another account", foreign_other[col]),
            ("unknown/foreign candidate(s)", foreign_unknown[col]),
        ):
            if items:
                errors.append(f"Column '{col}': {label} ({len(items)}): {_format_examples(items)}")

    if errors:
        bullets = "\n".join(f"- {item}" for item in errors)
        raise ScoreError(f"Invalid predictions in '{csv_path}' (no score computed):\n{bullets}")

    return predictions


def score_column(benchmark: Benchmark, column_name: str, predictions: dict[str, str]) -> dict[str, Any]:
    """Score individual requests and paired requests within the same account."""
    total_questions = len(benchmark.questions)
    overall_correct = 0
    role_totals = {role: 0 for role in benchmark.roles}
    role_correct = {role: 0 for role in benchmark.roles}
    current_picks = {role: 0 for role in benchmark.roles}
    accounts_all_correct = 0
    repeated = repeated_previous = both_correct = 0

    for account in benchmark.accounts:
        account_hits = 0
        picks = {}
        for qid in account.question_ids:
            question = benchmark.questions[qid]
            picked = predictions[qid]
            picks[question.role] = account.note_role[picked]
            role_totals[question.role] += 1
            if picked == question.correct_note_id:
                overall_correct += 1
                role_correct[question.role] += 1
                account_hits += 1
            if question.role == "current":
                current_picks[picks["current"]] += 1
        if picks["current"] == picks["previous"]:
            repeated += 1
            if picks["current"] == "previous":
                repeated_previous += 1
        elif picks["current"] == "current" and picks["previous"] == "previous":
            both_correct += 1
        if account_hits == len(account.question_ids):
            accounts_all_correct += 1

    current_total = role_totals["current"]
    previous_on_current = current_picks["previous"]
    total_accounts = len(benchmark.accounts)

    return {
        "column": column_name,
        "overall": {
            "correct": overall_correct,
            "total": total_questions,
            "accuracy": overall_correct / total_questions,
        },
        "by_type": {
            role: {
                "correct": role_correct[role],
                "total": role_totals[role],
                "accuracy": role_correct[role] / role_totals[role],
            }
            for role in benchmark.roles
        },
        "previous_on_current": {
            "count": previous_on_current,
            "total": current_total,
            "rate": previous_on_current / current_total,
        },
        "current_question_picks": current_picks,
        "current_previous_pairs": {
            "total": total_accounts,
            "same_note": repeated,
            "previous_twice": repeated_previous,
            "both_correct": both_correct,
        },
        "accounts_all_correct": {
            "count": accounts_all_correct,
            "total": total_accounts,
            "rate": accounts_all_correct / total_accounts,
        },
    }


def _pct(count: int, total: int) -> str:
    return f"{(100.0 * count / total):.1f}%"


def format_result(result: dict[str, Any], questions_per_account: int) -> str:
    overall = result["overall"]
    prev = result["previous_on_current"]
    picks = result["current_question_picks"]
    accts = result["accounts_all_correct"]
    pairs = result["current_previous_pairs"]
    all_label = "all four" if questions_per_account == 4 else f"all {questions_per_account}"

    lines = [
        f"Column: {result['column']}",
        f"Overall: {overall['correct']} / {overall['total']} ({_pct(overall['correct'], overall['total'])})",
        "By question type:",
        *(
            f"  {role}: {s['correct']} / {s['total']} ({_pct(s['correct'], s['total'])})"
            for role, s in result["by_type"].items()
        ),
        f"Previous selected on current questions: {prev['count']} / {prev['total']} ({_pct(prev['count'], prev['total'])})",
        f"  (current-question picks: {', '.join(f'{r}={c}' for r, c in picks.items())})",
        f"Same note for current and previous requests: {pairs['same_note']} / {pairs['total']}",
        f"  Of those, previous note twice: {pairs['previous_twice']}",
        f"Both time questions correct: {pairs['both_correct']} / {pairs['total']}",
        f"Accounts with {all_label} correct: {accts['count']} / {accts['total']} ({_pct(accts['count'], accts['total'])})",
    ]
    return "\n".join(lines)


def export_rows(
    benchmark: Benchmark, target: str, *, sample: bool, column: str | None = None, letters: bool = False
) -> int:
    """Keep requests independent, with IDs for joining predictions after the run."""
    check_order(benchmark)
    name = column if column is not None else ("choice" if letters else "note_id")
    if not _is_valid_id(name) or name == "query_id":
        raise ScoreError("Provide a nonempty prediction column other than query_id.")
    try:
        with (
            nullcontext(sys.stdout)
            if target == "-"
            else Path(target).open("x", encoding="utf-8", newline="")
        ) as handle:
            if sample:
                writer = csv.writer(handle, lineterminator="\n")
                writer.writerow(["query_id", name])
            for qid, q in sorted(benchmark.questions.items()):
                group = benchmark.accounts[q.account_index]
                if sample:
                    writer.writerow([qid, "A" if letters else group.candidate_ids[0]])
                else:
                    candidates = [
                        {"note_id": nid, "text": text}
                        for nid, text in zip(group.candidate_ids, group.texts)
                    ]
                    item = {"query_id": qid, "request": q.text, "candidates": candidates}
                    print(json.dumps(item, ensure_ascii=False), file=handle)
    except OSError as exc:
        raise ScoreError(f"Could not write '{target}': {exc}") from exc
    return len(benchmark.questions)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="score_notes.py",
        description="Score first-choice customer note reranking predictions offline against Workgrade's choices.json.",
        epilog=(
            "Examples:\n"
            "  python3 score_notes.py first-choices.csv --column all-MiniLM-L6-v2\n"
            "  python3 score_notes.py first-choices.csv --all\n"
            "  python3 score_notes.py --write-inputs requests.jsonl\n"
            "  python3 score_notes.py my-letters.csv --letters\n"
            "  python3 score_notes.py --write-sample sample.csv --column my_model\n"
            "  python3 score_notes.py sample.csv --column my_model"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "predictions", nargs="?", help="Path to predictions CSV (query_id + returned note ID column(s))."
    )
    parser.add_argument(
        "--choices",
        type=Path,
        default=None,
        help="Answer key for this release (defaults to choices.json beside this script).",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "-c",
        "--column",
        help="Prediction column name to score (required if CSV has multiple prediction columns). Also names the --write-sample column.",
    )
    group.add_argument("--all", action="store_true", help="Score every prediction column in the CSV.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    parser.add_argument(
        "--letters",
        action="store_true",
        help="Use letters A through D in the published order instead of note IDs.",
    )
    outputs = parser.add_mutually_exclusive_group()
    outputs.add_argument(
        "--write-inputs",
        metavar="PATH",
        help="Export 360 requests and candidate notes as JSON Lines, without answers or metadata. Use - for stdout.",
    )
    outputs.add_argument(
        "--write-sample",
        metavar="PATH",
        help="Generate one prediction per request (query_id + first note ID, or A with --letters) at PATH (or '-' for stdout) and exit.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    choices_path = args.choices if args.choices is not None else default_choices_path()

    if args.write_sample is not None or args.write_inputs is not None:
        sample = args.write_sample is not None
        target = args.write_sample if sample else args.write_inputs
        if args.predictions is not None or args.all or args.json:
            parser.error("Export requests or sample predictions separately from scoring.")
        if not sample and (args.letters or args.column is not None):
            parser.error("--letters and --column apply to predictions only.")
        try:
            count = export_rows(
                load_benchmark(choices_path),
                target,
                sample=sample,
                column=args.column,
                letters=args.letters,
            )
        except ScoreError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        if target != "-":
            what = "sample first choices" if sample else "requests without answers"
            print(f"Wrote {count} {what} to {target}.")
        return 0

    if args.predictions is None:
        parser.error(
            "Provide a predictions CSV path to score, or use --write-inputs PATH or --write-sample PATH."
        )

    try:
        benchmark = load_benchmark(choices_path)
        preds_by_col = load_predictions(
            Path(args.predictions),
            benchmark,
            column=args.column,
            score_all=args.all,
            letters=args.letters,
        )
        results = [score_column(benchmark, col_name, preds) for col_name, preds in preds_by_col.items()]
    except ScoreError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"results": results} if args.all else results[0], indent=2))
    else:
        print("\n\n".join(format_result(res, len(benchmark.roles)) for res in results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
