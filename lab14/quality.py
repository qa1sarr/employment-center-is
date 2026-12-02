"""Лаб 14: тест-кейс кестесін құрады және жүйенің сапасын есептейді.
Қолдану (репо түбінен):  python lab14\\quality.py
Pytest тесттерін өзі іске қосады; өнімділік нәтижесі (perf_result.json) болса, оны да кестеге қосады."""
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))


class Collector:
    """Pytest плагині: әр тесттің нәтижесін жинайды."""

    def __init__(self):
        self.rows = []

    def pytest_runtest_logreport(self, report):
        if report.when == "call" or (report.when == "setup" and report.failed):
            doc = self.docs.get(report.nodeid, "")
            parts = [p.strip() for p in doc.split("|")]
            while len(parts) < 3:
                parts.append("")
            self.rows.append((parts[0], parts[1], parts[2], "PASSED" if report.passed else "FAILED"))

    def pytest_collection_modifyitems(self, items):
        self.docs = {item.nodeid: (item.function.__doc__ or "").strip() for item in items}


def main():
    collector = Collector()
    code = pytest.main([os.path.join(HERE, "test_app.py"), "-q", "-p", "no:cacheprovider"], plugins=[collector])
    rows = sorted(collector.rows)

    print("\n=== Тест-кейстер кестесі ===")
    print("%-6s %-60s %-52s %s" % ("№", "Тест-кейс", "Күтілетін нәтиже", "Нәтиже"))
    for tc, title, expected, status in rows:
        print("%-6s %-60s %-52s %s" % (tc, title, expected, status))

    total = len(rows)
    passed = sum(1 for r in rows if r[3] == "PASSED")
    failed = total - passed
    quality = passed / total * 100 if total else 0.0

    print("\n=== Тестілеу нәтижесін есептеу ===")
    print("Барлық тест:", total)
    print("Сәтті тест:", passed)
    print("Сәтсіз тест:", failed)
    print("Тесттердің сәтті орындалуы:", round(quality, 1), "%")

    perf = None
    perf_path = os.path.join(HERE, "perf_result.json")
    if os.path.exists(perf_path):
        perf = json.load(open(perf_path, encoding="utf-8"))

    status_codes = sum(1 for r in rows if re.search(r"HTTP \d{3}", r[2]))
    status_ok = sum(1 for r in rows if re.search(r"HTTP \d{3}", r[2]) and r[3] == "PASSED")

    print("\n=== Сапаны бағалау кестесі ===")
    print("%-26s %-34s %s" % ("Көрсеткіш", "Өлшеу тәсілі", "Нәтиже"))
    print("%-26s %-34s %.1f %% (%d/%d)" % ("Функционалдық дұрыстық", "Сәтті тесттердің пайызы", quality, passed, total))
    print("%-26s %-34s %d/%d тест өтті" % ("API (HTTP) дұрыстығы", "HTTP статус кодтары", status_ok, status_codes))
    if perf:
        print("%-26s %-34s орташа %.4f сек" % ("Өнімділік", "Сұраныстың орындалу уақыты", perf["overall_average"]))
    else:
        print("%-26s %-34s %s" % ("Өнімділік", "Сұраныстың орындалу уақыты", "performance.py әлі іске қосылмады"))
    print("%-26s %-34s %d қате" % ("Сенімділік", "Қателердің саны", failed))
    print("%-26s %-34s %s" % ("Қолайлылық", "Пайдаланушының интерфейсті бағалауы", "қолмен бағаланады (1–5)"))

    if quality >= 90:
        verdict = "Жоғары"
    elif quality >= 70:
        verdict = "Қанағаттанарлық"
    else:
        verdict = "Төмен"
    print("\nҚорытынды баға:", verdict)
    print("Ескерту: 100% өту жүйенің мінсіз екенін білдірмейді, тесттер тек жазылған сценарийлерді тексереді.")
    sys.exit(0 if code == 0 else 1)


if __name__ == "__main__":
    main()
