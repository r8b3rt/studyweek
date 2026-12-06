import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from studyweek.__main__ import load, main, make_plan, report

START = date(2026, 12, 7)


class PlannerTests(unittest.TestCase):
    def test_splits_work_and_respects_limits(self):
        due = START + timedelta(days=1)
        entries, results = make_plan([("Lab", due, 130)], START, 90)
        self.assertEqual(entries, [(START, "Lab", 90), (due, "Lab", 40)])
        self.assertEqual(results, [("Lab", due, 130, 130, 0, "В плане")])

    def test_earliest_deadline_and_input_order_win(self):
        later = START + timedelta(days=1)
        entries, results = make_plan([("later", later, 90), ("first", START, 60),
                                      ("second", START, 60)], START, 90)
        self.assertEqual(entries, [(START, "first", 60), (START, "second", 30),
                                   (later, "later", 90)])
        self.assertEqual(results[1][-2:], (30, "Не хватает времени"))

    def test_overdue_and_future_do_not_get_allocated(self):
        entries, results = make_plan([("old", START - timedelta(days=1), 30),
                                      ("future", START + timedelta(days=7), 40)], START, 90)
        self.assertEqual(entries, [])
        self.assertEqual([row[3] for row in results], [0, 0])

    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            make_plan([], START, 0)

    def test_invalid_csv_has_row_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp, "tasks.csv")
            file.write_text("task,due,minutes\nA,2026-02-29,30\n")
            with self.assertRaisesRegex(ValueError, "строка 2"):
                load(file)

    def test_csv_quotes_and_escaped_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp, "tasks.csv")
            file.write_text('task,due,minutes\n"<script>, x",2026-12-07,15\n')
            entries, results = make_plan(load(file), START, 90)
            output = report(entries, results, START, 90)
            self.assertIn("&lt;script&gt;, x", output)
            self.assertNotIn("<script>", output)

    def test_cli_writes_repeatable_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp, "index.html")
            args = ["examples/week.csv", "--start", "2026-12-07", "--output", str(output)]
            self.assertEqual(main(args), 0)
            previous = output.read_bytes()
            self.assertIn("Дефицит к дедлайнам недели: 105 мин.".encode(), previous)
            self.assertEqual(main(args), 0)
            self.assertEqual(output.read_bytes(), previous)
