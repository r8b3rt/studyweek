"""Check the downloaded HTML artifact against the demo input and expected totals."""
import csv
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


def check(condition, message):
    if not condition:
        raise SystemExit(f"Отчёт не прошёл проверку: {message}")


def verify(path):
    root = ET.parse(path).getroot()
    with Path("examples/week.csv").open(newline="", encoding="utf-8") as file:
        source = {r["task"]: (r["due"], int(r["minutes"])) for r in csv.DictReader(file)}

    def rows(name):
        return [[cell.text for cell in row] for row in
                root.findall(f".//table[@id='{name}']/tbody/tr")]

    days, minutes = Counter(), Counter()
    for day, task, raw in rows("schedule"):
        value = int(raw)
        check("2026-12-07" <= day <= source[task][0] <= "2026-12-13",
              f"занятие за пределами недели или срока: {task}")
        check(value > 0, "найдена нулевая или отрицательная длительность")
        days[day] += value
        minutes[task] += value
    check(all(value <= 90 for value in days.values()), "превышен дневной лимит")
    tasks = rows("tasks")
    check(len(tasks) == len(source) and {r[0] for r in tasks} == set(source),
          "список задач отличается от CSV")
    for task, due, need, booked, left, _ in tasks:
        check(source[task] == (due, int(need)), f"исходные данные отличаются: {task}")
        check(int(booked) == minutes[task] and 0 <= int(booked) <= int(need)
              and int(left) + int(booked) == int(need), f"минуты не сходятся: {task}")
    deficit = sum(int(r[4]) for r in tasks if "2026-12-07" <= r[1] <= "2026-12-13")
    check((sum(minutes.values()), deficit) == (460, 105), "контрольные итоги не сходятся")
    check(root.find(".//p[@id='summary']").text ==
          "В плане 460 мин. Дефицит к дедлайнам недели: 105 мин.", "неверный итог HTML")
    return tasks


if __name__ == "__main__":
    result = verify(Path(sys.argv[1]))
    lines = ["## StudyWeek · 7–13 декабря 2026", "",
             "В плане **460 мин**; дефицит к дедлайнам недели **105 мин**.", "",
             "| Задача | Срок | Нужно | В плане | Осталось | Статус |",
             "| --- | --- | ---: | ---: | ---: | --- |"]
    lines += ["| " + " | ".join(row) + " |" for row in result]
    lines += ["", "Полный офлайн-отчёт: **Artifacts → studyweek-report → index.html**."]
    print("\n".join(lines))
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as file:
            file.write("\n".join(lines) + "\n")
