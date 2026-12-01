# Участие в разработке CryptoCore

CryptoCore — учебная криптографическая библиотека и CLI. Изменения должны сохранять требования предыдущих спринтов и совместимость существующих форматов. Не используйте учебную реализацию для защиты реальных секретов.

## Подготовка окружения

Рекомендуемая проверенная среда: Python 3.11.9, Windows PowerShell. Заявленная совместимость проекта — Python 3.10+; перед изменением зависимостей проверяйте её отдельно.

```powershell
git clone https://github.com/nidzi-0/cryptocore.git
cd cryptocore
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pip check
```

Linux/macOS: активируйте окружение через `source .venv/bin/activate`, затем выполните те же команды установки. Для внешних проверок необходим OpenSSL, доступный через PATH либо WSL (на Windows). Если тест внешней совместимости пропущен, это не означает, что он пройден.

## Структура

- `src/cryptocore/` — реализация алгоритмов, CLI и вспомогательных функций.
- `tests/unit/` — модульные тесты.
- `tests/integration/` — интеграционные тесты, совместимость, производительность.
- `tests/vectors/` — эталонные данные.
- `scripts/` — дополнительные сценарии проверки.
- `docs/` — описание API, пользователя, разработчика и производительности.

## Правила изменения кода

1. Создайте отдельную ветку, например `git switch -c feature/description`.
2. Сохраняйте принятый стиль Python: четыре пробела, понятные имена, типы параметров и возвращаемых значений, содержательные docstrings. Комментарии объясняют причины и важные ограничения.
3. Не добавляйте реальные ключи, пароли, данные пользователей, дампы памяти и секреты в код, тесты, примеры и логи. Фиксированные тестовые векторы должны быть явно учебными или эталонными.
4. Не заменяйте собственные алгоритмы библиотечными целиком, если это нарушает учебное задание. Независимые реализации допустимы в проверках; AES-примитив берётся из PyCryptodome согласно существующей архитектуре.
5. Не изменяйте публичные сигнатуры, CLI, IV/nonce и форматы шифротекстов без явного описания совместимости и миграции.
6. Для каждой новой функции добавьте модульные тесты; для новых CLI-сценариев — интеграционные. Проверяйте успешный результат, ошибочные входы, граничные значения и эталонные векторы. При исправлении ошибки добавьте регрессионный тест.
7. Обновляйте `docs/API.md`, `docs/USERGUIDE.md`, `docs/DEVELOPMENT.md`, `CHANGELOG.md` и при необходимости `SECURITY.md` и `docs/PERFORMANCE.md`. Изменения зависимостей согласуйте с `pyproject.toml` и `requirements.txt`.

## Проверки перед коммитом

```powershell
python -m compileall -q src
python -m pytest --collect-only -q
python tests/run_tests.py --fast
python -m pytest --cov=cryptocore --cov-branch --cov-report=term-missing -m "not slow"
python tests/run_tests.py
```

Последняя команда включает медленный тест миллиона итераций PBKDF2. Для измерения производительности запускайте тесты без coverage:

```powershell
python -m pytest tests/integration/test_crypto_performance.py -v -s
python -m pytest tests/integration/test_pbkdf2_performance.py -v -s
```

Цель покрытия — более 90% с учётом операторов и ветвлений; измерение покрытия не заменяет проверку корректности. Пропущенные и исключённые тесты указывайте отдельно. Результаты замеров фиксируйте вместе с окружением и размером данных.

## Коммит и проверка изменений

```powershell
git status --short
git diff --check
git add src tests docs README.md CHANGELOG.md CONTRIBUTING.md SECURITY.md pyproject.toml requirements.txt .gitignore
git diff --cached --stat
git diff --cached --check
git commit -m "Describe the change"
```

Перед публикацией проверьте, что в коммит не попали `.venv/`, `__pycache__/`, `.pytest_cache/`, `.coverage`, `htmlcov/`, временные результаты, личные данные и секреты. В описании изменения укажите цель, изменённые модули, тесты и оставшиеся ограничения. Для уязвимостей соблюдайте порядок из [SECURITY.md](SECURITY.md).
