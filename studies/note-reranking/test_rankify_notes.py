"""Optional native Rankify checks. The export and reference scorer are standard-library only."""
import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import rankify_notes as adapter
import score_notes as wg


HERE = Path(__file__).resolve().parent


class ExportTest(unittest.TestCase):
    def test_no_hints(self):
        benchmark = wg.load_benchmark(HERE / "choices.json")
        rows = list(adapter.inputs(benchmark))
        self.assertEqual([r["query_id"] for r in rows], sorted(benchmark.questions))
        self.assertEqual(len(rows), 360)
        self.assertEqual(len({tuple(c["id"] for c in r["ctxs"]) for r in rows}), 90)
        for row in rows:
            self.assertEqual(set(row), {"query_id", "question", "ctxs"})
            q = benchmark.questions[row["query_id"]]
            self.assertEqual(row["question"], q.text)
            self.assertEqual(len(row["ctxs"]), 4)
            for ctx in row["ctxs"]:
                self.assertEqual(set(ctx), {"id", "text", "title"})
                self.assertEqual(ctx["title"], "")

    def test_changed_answer_or_order(self):
        original = json.loads((HERE / "choices.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "changed.json"
            for preserve_key in (True, False):
                data = copy.deepcopy(original)
                row = data["accounts"][0]
                for question in row["questions"]:
                    question["key"] = 3 - question["key"]
                if preserve_key:
                    row["notes"].reverse()
                    row["ids"].reverse()
                path.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaises(wg.ScoreError):
                    list(adapter.inputs(wg.load_benchmark(path)))


@unittest.skipUnless(importlib.util.find_spec("rankify"), "Install Rankify for native replay")
class NativeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.benchmark = wg.load_benchmark(HERE / "choices.json")
        cls.docs = adapter.documents(cls.benchmark)

    def test_reference_scores_and_no_leak(self):
        cols = wg.load_predictions(HERE / "first-choices.csv", self.benchmark, score_all=True)
        for label, total, today in [
            ("all-MiniLM-L6-v2", 298, 40),
            ("baseline-random-encoder", 90, 25),
            ("baseline-no-reranking", 90, 26),
        ]:
            result = adapter.replay(self.benchmark, self.docs, label, cols[label])
            self.assertEqual(result["overall"]["correct"], total)
            self.assertEqual(result["by_type"]["current"]["correct"], today)
            self.assertAlmostEqual(result["rankify_top_1_percent"], 100 * total / 360)
        self.assertEqual(len(self.docs), 360)
        for doc in self.docs:
            self.assertEqual(doc.question.question, self.benchmark.questions[doc.id].text)
            self.assertFalse(doc.reorder_contexts)
            self.assertFalse(any(doc.answers.answers))
            self.assertEqual(len(doc.contexts), 4)
            self.assertTrue(all(ctx.has_answer is None and ctx.score is None for ctx in doc.contexts))

    def test_ranked_export_in_any_question_order(self):
        docs = copy.deepcopy(self.docs)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "own.csv"
            for doc in docs:
                doc.reorder_contexts = doc.contexts[::-1]
            adapter.save_choices(reversed(docs), path)
            with self.assertRaises(FileExistsError):
                adapter.save_choices(docs, path)
            results = wg.load_predictions(path, self.benchmark)["note_id"]
            self.assertEqual(results, {doc.id: doc.contexts[-1].id for doc in docs})
            self.assertEqual(adapter.replay(self.benchmark, self.docs, "own", results)["overall"]["correct"], 90)

    def test_incomplete_or_changed_ranking(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "bad.csv"
            original = copy.deepcopy(self.docs)
            for doc in original:
                doc.reorder_contexts = doc.contexts[:]
            for kind in ("omitted", "duplicate", "text", "question", "unranked", "short", "foreign", "repeat", "label", "answers", "missing_id"):
                with self.subTest(kind=kind):
                    doc = copy.deepcopy(original[0])
                    docs = [doc, *original[1:]]
                    if kind == "omitted":
                        docs.pop()
                    elif kind == "duplicate":
                        docs[-1] = doc
                    elif kind == "text":
                        doc.reorder_contexts[2].text += "!"
                    elif kind == "question":
                        doc.question.question += "?"
                    elif kind == "unranked":
                        doc.reorder_contexts = None
                    elif kind == "short":
                        doc.reorder_contexts.pop()
                    elif kind == "foreign":
                        doc.reorder_contexts[-1] = next(d.contexts[0] for d in original if d.contexts[0].id != doc.contexts[0].id)
                    elif kind == "repeat":
                        doc.reorder_contexts[-1] = doc.reorder_contexts[0]
                    elif kind == "label":
                        doc.reorder_contexts[-1].has_answer = True
                    elif kind == "answers":
                        doc.answers.answers = ["a"]
                    else:
                        doc.reorder_contexts[-1].id = None
                    with self.assertRaises(wg.ScoreError):
                        adapter.save_choices(docs, out)
                    self.assertFalse(out.exists())

    def test_unexpected_loader_change(self):
        from rankify.dataset.dataset import Dataset
        for kind in ("question", "order", "label", "count"):
            with self.subTest(kind=kind):
                docs = copy.deepcopy(self.docs)
                if kind == "question":
                    docs[0].question.question += " modified"
                elif kind == "order":
                    docs[0].contexts.reverse()
                elif kind == "label":
                    docs[-1].contexts[-1].has_answer = False
                else:
                    docs.pop()
                with patch.object(Dataset, "load_dataset", return_value=docs), self.assertRaises(wg.ScoreError):
                    adapter.documents(self.benchmark)


if __name__ == "__main__":
    unittest.main()
