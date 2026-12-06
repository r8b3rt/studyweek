"""StudyWeek: turn a task CSV into a one-week HTML schedule."""
import argparse
import csv
import html
import sys
from datetime import date, timedelta
from pathlib import Path


def load(path):
    tasks = []
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)
        if next(reader, None) != ["task", "due", "minutes"]:
            raise ValueError("ожидаются столбцы task,due,minutes")
        for row in reader:
            try:
                name, deadline, raw_minutes = row
                due = date.fromisoformat(deadline)
                minutes = int(raw_minutes)
                if not name.strip() or due.isoformat() != deadline or minutes <= 0:
                    raise ValueError
            except ValueError as exc:
                raise ValueError(f"строка {reader.line_num}: нужны задача, YYYY-MM-DD и минуты > 0") from exc
            tasks.append((name.strip(), due, minutes))
    return tasks


def make_plan(tasks, start, daily):
    if daily <= 0:
        raise ValueError("дневной лимит должен быть больше нуля")
    days = [start + timedelta(days=n) for n in range(7)]
    time_left = dict.fromkeys(days, daily)
    entries, results = [], []
    for name, due, estimate in sorted(tasks, key=lambda task: task[1]):
        left = estimate
        if start <= due <= days[-1]:
            for day in days:
                if day > due or not left:
                    break
                spent = min(left, time_left[day])
                if spent:
                    entries.append((day, name, spent))
                    time_left[day] -= spent
                    left -= spent
        status = ("Просрочено" if due < start else "Следующая неделя или позже"
                  if due > days[-1] else "Не хватает времени" if left else "В плане")
        results.append((name, due, estimate, estimate - left, left, status))
    return sorted(entries, key=lambda entry: entry[0]), results


def table(id_, headings, rows):
    def cells(tag, items):
        return "".join(f"<{tag}>{html.escape(str(item))}</{tag}>" for item in items)

    head = cells("th", headings)
    body = "".join(f"<tr>{cells('td', row)}</tr>" for row in rows)
    return f'<table id="{id_}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def report(entries, results, start, daily):
    end = start + timedelta(days=6)
    scheduled = sum(row[2] for row in entries)
    deficit = sum(row[4] for row in results if start <= row[1] <= end)
    schedule = table("schedule", ("День", "Задача", "Минуты"), entries)
    tasks = table("tasks", ("Задача", "Срок", "Нужно", "В плане", "Осталось", "Статус"), results)
    return f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8" /><title>StudyWeek</title>
<meta name="viewport" content="width=device-width, initial-scale=1" />
<style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem}}
header{{background:#174450;color:white;padding:1rem 1.5rem;border-radius:.7rem}}
h1{{margin:0}} table{{width:100%;border-collapse:collapse;text-align:left}}
td,th{{border-bottom:1px solid #d5e0e5;padding:.4rem}} th{{background:#edf4f6}}
.scroll{{overflow-x:auto}}
</style></head><body><main>
<header><h1>StudyWeek</h1><p>{start} — {end} · не более {daily} мин в день</p></header>
<p id="summary">В плане {scheduled} мин. Дефицит к дедлайнам недели: {deficit} мин.</p>
<h2>Когда заниматься</h2><div class="scroll">{schedule}</div>
<h2>Что успеет к сроку</h2><div class="scroll">{tasks}</div>
<p>Задачи с одинаковым сроком идут в порядке CSV. Свободное время после дедлайна
не считается доступным для этой задачи.</p>
</main></body></html>"""


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("--start", required=True, type=date.fromisoformat)
    cli.add_argument("--daily", type=int, default=90)
    cli.add_argument("--output", type=Path, default=Path("dist/index.html"))
    args = cli.parse_args(argv)
    try:
        entries, results = make_plan(load(args.input), args.start, args.daily)
        args.output.parent.mkdir(exist_ok=True, parents=True)
        args.output.write_text(report(entries, results, args.start, args.daily), encoding="utf-8")
    except (OSError, ValueError, csv.Error) as exc:
        print(f"studyweek: {exc}", file=sys.stderr)
        return 2
    print(f"Отчёт: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
