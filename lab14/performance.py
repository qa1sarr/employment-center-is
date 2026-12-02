"""Лаб 14: өнімділікті бағалау. Қосулы серверге 10 сұраныс жіберіп, орташа жауап беру уақытын өлшейді.
Алдымен қолданбаны іске қосыңыз:  python src\\app_secure.py   (порт 5002)
Содан кейін (репо түбінен):  python lab14\\performance.py
Қосымша (Lab 10 REST API қосулы болса):  python lab14\\performance.py --api http://localhost:3000"""
import argparse
import json
import os
import re
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
REPEAT = 10


def measure(session, name, url):
    times = []
    for i in range(REPEAT):
        start = time.perf_counter()
        response = session.get(url, timeout=15)
        end = time.perf_counter()
        times.append(end - start)
        print(f"  Тест {i + 1}: {response.status_code}, {times[-1]:.4f} сек")
    average = sum(times) / len(times)
    print(f"  Орташа жауап беру уақыты: {round(average, 4)} сек\n")
    return {"name": name, "url": url, "status": response.status_code, "average": average,
            "min": min(times), "max": max(times)}


def login(session, base, email, password):
    page = session.get(base + "/login", timeout=15).text
    token = re.search(r'name="csrf_token"\s+value="([^"]+)"', page) or re.search(r'value="([^"]+)"\s+name="csrf_token"', page)
    session.post(base + "/login", data={"email": email, "password": password, "csrf_token": token.group(1)},
                 timeout=15, allow_redirects=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:5002", help="Flask қолданбасының мекенжайы")
    parser.add_argument("--email", default="aigerim@mail.kz")
    parser.add_argument("--password", default="123456")
    parser.add_argument("--api", default=None, help="Lab 10 REST API мекенжайы, мысалы http://localhost:3000")
    args = parser.parse_args()

    results = []
    anonymous = requests.Session()
    print("1) Кіру беті (GET /login)")
    results.append(measure(anonymous, "GET /login", args.base + "/login"))

    session = requests.Session()
    login(session, args.base, args.email, args.password)
    for name, path in [("GET /vacancies", "/vacancies"), ("GET /vacancies/1", "/vacancies/1"),
                       ("GET /applications", "/applications"), ("GET /dashboard", "/dashboard")]:
        print(name)
        results.append(measure(session, name, args.base + path))

    if args.api:
        print("Lab 10 REST API: GET /api/vacancies")
        results.append(measure(requests.Session(), "API GET /api/vacancies", args.api + "/api/vacancies"))

    overall = sum(r["average"] for r in results) / len(results)
    print("=== Қорытынды ===")
    print("%-26s %-8s %-10s %-10s %s" % ("Сұраныс", "Статус", "Орташа, с", "Мин, с", "Макс, с"))
    for r in results:
        print("%-26s %-8s %-10.4f %-10.4f %.4f" % (r["name"], r["status"], r["average"], r["min"], r["max"]))
    print("Жалпы орташа жауап беру уақыты:", round(overall, 4), "сек")

    with open(os.path.join(HERE, "perf_result.json"), "w", encoding="utf-8") as f:
        json.dump({"overall_average": overall, "results": results}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
