# Лаб 14. Прототипті тестілеу және сапасын бағалау

Тестілеу объектісі: «Жұмыспен қамту орталығы АЖ» (Flask, 3 деңгей) және Lab 10 REST API (Express).

| № | Тапсырма | Қалай орындалады | Нәтиже |
|---|----------|------------------|--------|
| 1 | Жүйені іске қосу | `python src\app_secure.py` (порт 5002) | Жұмыс істейтін прототип |
| 2 | ≥ 5 тест-кейс | `test_app.py` ішінде 20 тест-кейс (TC-01…TC-20) | Тест-кейстер кестесі |
| 3 | Pytest | `pytest lab14 -v` | Тест нәтижелері |
| 4 | Postman | `api/postman/employment-center.postman_collection.json` (10 сұраныс, 200/201/400/404) | HTTP сұраныстар |
| 5 | Өнімділік | `python lab14\performance.py` | Орташа жауап уақыты |
| 6 | Сапаны бағалау | `python lab14\quality.py` | Есептеу және қорытынды |

## Орнату
```
pip install -r lab14\requirements-lab14.txt
```

## Орындау реті (репо түбінен, PowerShell, `.venv` қосулы)
1. `pytest lab14 -v` — 20 тест, SQL Server керек емес (SQLite-та seed деректермен жұмыс істейді).
2. Бір терминалда `python src\app_secure.py`, екіншісінде `python lab14\performance.py` — өнімділік.
   Lab 10 API-мен бірге: алдымен `cd api` → `npm start`, сонан соң `python lab14\performance.py --api http://localhost:3000`.
3. `python lab14\quality.py` — тест-кейс кестесі, сәтті тесттер пайызы және сапа кестесі.
4. Postman: Import → коллекцияны таңдаңыз → API қосулы тұрғанда Collection → Run.
