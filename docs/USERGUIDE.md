# CryptoCore User Guide

Руководство пользователя CryptoCore. Версия 1.2.0 (после Sprint 7, подготовка Sprint 8).

CryptoCore — учебная библиотека и консольное приложение для шифрования файлов, вычисления хешей, HMAC и получения криптографических ключей. Реализованы AES-128 ECB, CBC, CFB-128, OFB, CTR и GCM, SHA-256, SHA3-256, HMAC-SHA256 и PBKDF2-HMAC-SHA256.

> Проект предназначен для обучения и демонстрации алгоритмов. Для защиты реальных конфиденциальных данных следует использовать проверенные промышленные криптографические средства.

## 1. Установка

### Требования

- Python 3.10 или новее (проверено на Python 3.11.9 в Windows).
- PyCryptodome — реализация базового AES-примитива.
- pytest и pytest-cov — для тестирования и измерения покрытия, не для обычной работы CLI.
- OpenSSL — для независимых проверок совместимости; для обычных команд CryptoCore не требуется.

Исходный код: https://github.com/nidzi-0/cryptocore

Скачайте архив репозитория через Code → Download ZIP и распакуйте его либо клонируйте репозиторий:

```bash
git clone https://github.com/nidzi-0/cryptocore.git
cd cryptocore
```

При использовании ZIP откройте терминал в распакованном каталоге, содержащем `pyproject.toml`.

### Windows (PowerShell)

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Для запуска тестов дополнительно:

```powershell
python -m pip install -r requirements.txt
python -m pip install pytest-cov
```

Если PowerShell запрещает запуск скрипта активации, можно работать без активации, вызывая интерпретатор напрямую:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m cryptocore --help
```

### Linux, WSL и macOS

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Для тестирования:

```bash
python -m pip install -r requirements.txt
python -m pip install pytest-cov
```

В некоторых дистрибутивах Linux для создания виртуального окружения требуется пакет `python3-venv`. Инструкции для Unix-подобных систем основаны на стандартной установке Python-пакетов; полный набор тестов на macOS отдельно не подтверждён.

### Проверка установки

```bash
cryptocore --help
cryptocore dgst --help
cryptocore derive --help
```

Альтернативный запуск без консольного entry point:

```bash
python -m cryptocore --help
python -m cryptocore dgst --help
python -m cryptocore derive --help
```

## 2. Основные команды

| Команда | Назначение |
| --- | --- |
| `cryptocore --algorithm aes` | Шифрование и расшифрование файлов AES-128 |
| `cryptocore dgst` | Вычисление хешей, генерация и проверка HMAC |
| `cryptocore derive` | Получение ключа из пароля с помощью PBKDF2 |

Примеры ниже выполняются из корня проекта. Для демонстрации используйте копию файла `plaintext.txt`, который уже есть в репозитории. Все фиксированные ключи, пароли и соли в примерах являются исключительно тестовыми. Не используйте их для реальных секретов.

## 3. Шифрование и расшифрование файлов

### Параметры AES

| Параметр | Назначение |
| --- | --- |
| `--algorithm aes` | Алгоритм AES-128 |
| `--mode MODE` | `ecb`, `cbc`, `cfb`, `ofb`, `ctr` или `gcm` |
| `--encrypt` | Шифрование |
| `--decrypt` | Расшифрование |
| `--key KEY` | Ключ: 16 байт, 32 hex-символа; при шифровании можно не указывать |
| `--iv IV` | IV в hex-формате при расшифровании CBC/CFB/OFB/CTR; совместимый псевдоним nonce для GCM |
| `--nonce NONCE` | Внешний nonce в hex-формате только при расшифровании GCM |
| `--aad AAD` | Дополнительные аутентифицируемые данные в hex-формате только для GCM |
| `--input FILE` | Входной файл |
| `--output FILE` | Выходной файл; необязательный параметр |

`--encrypt` и `--decrypt` взаимоисключающие. Если `--output` отсутствует, при шифровании к имени входного файла добавляется `.enc`, при расшифровании — `.dec`. Существующий выходной файл может быть перезаписан. Не указывайте путь к важному оригиналу в качестве выходного файла.

### Выбор режима

| Режим | Padding | IV / nonce | Аутентификация |
| --- | --- | --- | --- |
| ECB | PKCS#7 | Нет | Нет |
| CBC | PKCS#7 | 16 байт | Нет |
| CFB-128 | Нет | 16 байт | Нет |
| OFB | Нет | 16 байт | Нет |
| CTR | Нет | 16 байт, начальный счётчик | Нет |
| GCM | Нет | 12 байт при автоматической генерации | Да, тег 16 байт |

Для учебных сценариев, где требуется одновременно конфиденциальность и целостность, выбирайте GCM. ECB предназначен только для демонстрации и проверок совместимости. CBC, CFB, OFB и CTR сами по себе не защищают от подмены данных.

### AES-128 ECB

```bash
cryptocore --algorithm aes --mode ecb --encrypt --key 00112233445566778899aabbccddeeff --input plaintext.txt --output ecb.enc
cryptocore --algorithm aes --mode ecb --decrypt --key 00112233445566778899aabbccddeeff --input ecb.enc --output ecb_restored.txt
```

ECB не использует IV. Одинаковые блоки открытого текста дают одинаковые блоки шифртекста при одном ключе.

### AES-128 CBC

```bash
cryptocore --algorithm aes --mode cbc --encrypt --key 00112233445566778899aabbccddeeff --input plaintext.txt --output cbc.enc
cryptocore --algorithm aes --mode cbc --decrypt --key 00112233445566778899aabbccddeeff --input cbc.enc --output cbc_restored.txt
```

IV создаётся автоматически и сохраняется в начале зашифрованного файла. PKCS#7 добавляется и удаляется автоматически.

### AES-128 CFB-128

```bash
cryptocore --algorithm aes --mode cfb --encrypt --key 00112233445566778899aabbccddeeff --input plaintext.txt --output cfb.enc
cryptocore --algorithm aes --mode cfb --decrypt --key 00112233445566778899aabbccddeeff --input cfb.enc --output cfb_restored.txt
```

Размер сегмента — 128 бит. Дополнение PKCS#7 не требуется.

### AES-128 OFB

```bash
cryptocore --algorithm aes --mode ofb --encrypt --key 00112233445566778899aabbccddeeff --input plaintext.txt --output ofb.enc
cryptocore --algorithm aes --mode ofb --decrypt --key 00112233445566778899aabbccddeeff --input ofb.enc --output ofb_restored.txt
```

OFB формирует гамму шифрования независимо от входных данных. Повторное использование пары ключ/IV недопустимо.

### AES-128 CTR

```bash
cryptocore --algorithm aes --mode ctr --encrypt --key 00112233445566778899aabbccddeeff --input plaintext.txt --output ctr.enc
cryptocore --algorithm aes --mode ctr --decrypt --key 00112233445566778899aabbccddeeff --input ctr.enc --output ctr_restored.txt
```

IV используется как начальное значение 128-битного счётчика. Нельзя повторно использовать те же значения счётчика с одним ключом.

### AES-128 GCM без AAD

```bash
cryptocore --algorithm aes --mode gcm --encrypt --key 00112233445566778899aabbccddeeff --input plaintext.txt --output gcm.enc
cryptocore --algorithm aes --mode gcm --decrypt --key 00112233445566778899aabbccddeeff --input gcm.enc --output gcm_restored.txt
```

GCM генерирует случайный 12-байтовый nonce и формирует 16-байтовый тег аутентификации. При расшифровании тег проверяется до выдачи открытого текста.

### Проверка восстановления

Windows PowerShell:

```powershell
(Get-FileHash plaintext.txt -Algorithm SHA256).Hash -eq (Get-FileHash gcm_restored.txt -Algorithm SHA256).Hash
```

Ожидается `True`. В Linux/macOS для прямого сравнения байтов можно использовать:

```bash
cmp plaintext.txt gcm_restored.txt
```

При совпадении `cmp` завершается с кодом 0. Аналогично проверяются остальные восстановленные файлы.

## 4. Автоматическая генерация ключа

При шифровании параметр `--key` можно опустить:

```bash
cryptocore --algorithm aes --mode gcm --encrypt --input plaintext.txt --output auto.enc
```

Программа создаст случайный AES-128 ключ через CSPRNG и выведет сообщение:

```text
[INFO] Generated random key: <32 hex-символа>
```

Сохраните полученный ключ в защищённом месте. Он не включается в зашифрованный файл. При расшифровании укажите сохранённое значение вместо `KEY_HEX`:

```bash
cryptocore --algorithm aes --mode gcm --decrypt --key KEY_HEX --input auto.enc --output auto_restored.txt
```

Не публикуйте вывод терминала с реальными ключами. CryptoCore выводит автоматически созданный ключ по предусмотренному CLI-сценарию; это не механизм безопасного хранения секретов.

## 5. Форматы зашифрованных файлов, IV и nonce

| Режим | Формат выходного файла |
| --- | --- |
| ECB | `ciphertext` |
| CBC, CFB, OFB, CTR | `IV (16 bytes) || ciphertext` |
| GCM | `nonce (12 bytes) || ciphertext || tag (16 bytes)` |

При обычном расшифровании CryptoCore извлекает IV или nonce из файла автоматически. При шифровании вручную задавать IV или nonce нельзя.

Если ciphertext получен из внешнего инструмента и не содержит IV, передайте его отдельно:

```bash
cryptocore --algorithm aes --mode cbc --decrypt --key 00112233445566778899aabbccddeeff --iv 000102030405060708090a0b0c0d0e0f --input external_ciphertext.bin --output restored.txt
```

Этот пример предполагает, что `external_ciphertext.bin` действительно был зашифрован тем же ключом и IV и содержит только шифртекст с совместимым PKCS#7 padding.

Для внешнего GCM-файла формата `ciphertext || tag` можно передать nonce отдельно:

```bash
cryptocore --algorithm aes --mode gcm --decrypt --key 00112233445566778899aabbccddeeff --nonce 000102030405060708090a0b --input external_gcm.bin --output restored.txt
```

`--iv` для GCM поддерживается как совместимый псевдоним `--nonce`; одновременно задавать оба параметра нельзя. Не передавайте явный IV или nonce для обычного файла CryptoCore, в котором он уже записан в начале.

## 6. GCM и Associated Authenticated Data (AAD)

AAD — данные, которые не шифруются, но защищаются тегом аутентификации. Например, версия формата, идентификатор сообщения или заголовок протокола.

В CryptoCore AAD задаётся шестнадцатеричной строкой. Например, ASCII-строка `version1` представляется как `76657273696f6e31`.

### Шифрование с AAD

```bash
cryptocore --algorithm aes --mode gcm --encrypt --key 00112233445566778899aabbccddeeff --input plaintext.txt --output aad.enc --aad 76657273696f6e31
```

### Расшифрование с тем же AAD

```bash
cryptocore --algorithm aes --mode gcm --decrypt --key 00112233445566778899aabbccddeeff --input aad.enc --output aad_restored.txt --aad 76657273696f6e31
```

### Проверка защиты от неправильного AAD

В следующем примере AAD изменён на `version2`. Используйте имя выходного файла, которого ещё нет:

```bash
cryptocore --algorithm aes --mode gcm --decrypt --key 00112233445566778899aabbccddeeff --input aad.enc --output rejected.txt --aad 76657273696f6e32
```

Ожидается ошибка аутентификации, ненулевой код завершения и отсутствие нового файла `rejected.txt`. Если файл с таким именем уже существовал, CryptoCore не удаляет его. Аналогичная ошибка возникает при неверном ключе, подмене шифртекста или тега.

AAD не записывается автоматически в зашифрованный файл. Его значение следует сохранять отдельно и точно воспроизводить при расшифровании.

## 7. Хеширование файлов

### Параметры `dgst`

| Параметр | Назначение |
| --- | --- |
| `--algorithm sha256` | SHA-256 |
| `--algorithm sha3-256` | SHA3-256 |
| `--input FILE` | Входной файл; `-` означает stdin |
| `--output FILE` | Запись результата в текстовый файл |
| `--hmac` | Включение HMAC-SHA256 |
| `--key KEY` | HMAC-ключ в hex-формате |
| `--verify FILE` | Проверка HMAC по сохранённому значению |

### SHA-256 и SHA3-256

```bash
cryptocore dgst --algorithm sha256 --input plaintext.txt
cryptocore dgst --algorithm sha3-256 --input plaintext.txt
```

Оба алгоритма формируют 256-битный хеш (32 байта, 64 hex-символа). Формат вывода:

```text
DIGEST_HEX  INPUT_FILE
```

### Сохранение хеша

```bash
cryptocore dgst --algorithm sha256 --input plaintext.txt --output plaintext.sha256
```

Результат сохраняется в текстовом формате UTF-8. Хеширование выполняется порциями по 8192 байта; файл не загружается целиком в оперативную память.

### Проверка хеша файла

В CryptoCore параметр `--verify` предназначен только для HMAC. Для обычного хеша вычислите его повторно и сравните с доверенным эталоном.

Windows PowerShell (проверка SHA-256 по ранее сохранённому файлу):

```powershell
$expected = ((Get-Content plaintext.sha256 -Raw).Trim() -split '\s+')[0]
$actual = ((cryptocore dgst --algorithm sha256 --input plaintext.txt) -split '\s+')[0]
$actual -eq $expected
```

Независимая проверка SHA-256:

```powershell
Get-FileHash plaintext.txt -Algorithm SHA256
```

Linux с GNU coreutils (из каталога с исходным файлом):

```bash
sha256sum -c plaintext.sha256
```

В Linux также доступна подача данных через стандартный ввод:

```bash
cryptocore dgst --algorithm sha256 --input - < plaintext.txt
```

Обычный хеш не обеспечивает аутентификацию, если злоумышленник может изменить и файл, и эталонный хеш. Для проверки с секретным ключом используйте HMAC.

## 8. HMAC-SHA256

HMAC предназначен для проверки целостности и подлинности данных с использованием общего секретного ключа. В CryptoCore он реализован поверх собственной SHA-256.

### Вычисление HMAC

```bash
cryptocore dgst --algorithm sha256 --hmac --key 00112233445566778899aabbccddeeff --input plaintext.txt
```

### Сохранение HMAC

```bash
cryptocore dgst --algorithm sha256 --hmac --key 00112233445566778899aabbccddeeff --input plaintext.txt --output plaintext.hmac
```

### Проверка HMAC

```bash
cryptocore dgst --algorithm sha256 --hmac --key 00112233445566778899aabbccddeeff --input plaintext.txt --verify plaintext.hmac
```

При успешной проверке:

```text
[OK] HMAC verification successful
```

Код завершения — 0. При неверном ключе или изменённом файле:

```text
[ERROR] HMAC verification failed
```

Код завершения — 1. Сравнение HMAC выполняется через `secrets.compare_digest`.

Файл проверки должен содержать 64 шестнадцатеричных символа HMAC, при необходимости после них может следовать имя файла. Ключ задаётся hex-строкой чётной длины. Для HMAC используется только `--algorithm sha256`, а `--verify` применяется вместе с `--hmac` и `--key`.

HMAC не шифрует данные. Для одновременного обеспечения конфиденциальности и аутентификации используйте GCM.

## 9. Получение ключа из пароля (PBKDF2)

Команда `derive` использует собственную реализацию PBKDF2-HMAC-SHA256.

| Параметр | Назначение | По умолчанию |
| --- | --- | --- |
| `--password PASSWORD` | Пароль (строка) | Обязательный |
| `--salt SALT` | Salt в hex-формате | Случайные 16 байт |
| `--iterations COUNT` | Положительное число итераций | 100 000 |
| `--length LENGTH` | Положительная длина ключа в байтах | 32 |
| `--algorithm pbkdf2` | Алгоритм получения ключа | `pbkdf2` |
| `--output FILE` | Сохранение ключа в бинарном файле | Не задан |

### Быстрый проверочный пример

```bash
cryptocore derive --password "password" --salt 73616c74 --iterations 1 --length 32
```

Ожидаемый результат:

```text
120fb6cffcf8b32c43e7225256c4f837a86548c92ccc35480805987cb70be17b 73616c74
```

Одна итерация и фиксированная соль используются здесь исключительно для проверки известного результата, а не для реальной защиты пароля.

### Получение 16-байтового ключа для AES-128

```bash
cryptocore derive --password "DemoPassword123!" --iterations 100000 --length 16
```

Соль создаётся автоматически. Вывод имеет формат:

```text
KEY_HEX SALT_HEX
```

Чтобы восстановить тот же ключ, повторите команду с тем же паролем, солью, количеством итераций и длиной. Соль не является секретом, но должна быть сохранена вместе с параметрами derivation. Сам производный ключ необходимо защищать.

### Запись ключа в бинарный файл

```bash
cryptocore derive --password "DemoPassword123!" --iterations 100000 --length 16 --output derived_key.bin
```

Файл содержит ровно 16 сырых байтов ключа, без hex-кодирования и без соли. Ключ и соль также выводятся в терминал. В текущем CLI AES принимает ключ как hex-строку, а не путь к бинарному файлу ключа.

### Производительность

PBKDF2 специально увеличивает стоимость перебора пароля. Учебная реализация CryptoCore дополнительно работает медленнее нативных библиотек, поскольку использует собственные SHA-256 и HMAC-SHA256 на Python.

На Windows / Python 3.11.9 получены ориентиры: 10 000 итераций — около 7,2 с, 100 000 — около 70 с для 32-байтового ключа. Тест на 1 000 000 итераций предусмотрен отдельно, но его полный замер пока не подтверждён. Время зависит от оборудования и числа блоков производного ключа.

Значение 100 000 — предусмотренный ТЗ учебный default, а не гарантия достаточной стойкости для современной промышленной системы. Для реальных приложений параметры KDF следует выбирать по актуальным рекомендациям и измерениям на целевой платформе, используя проверенную криптографическую библиотеку.

## 10. Иерархия ключей и дополнительные API

Получение отдельных ключей из master key реализовано как библиотечная функция `derive_key`, а не отдельная команда CLI.

```python
from cryptocore.csprng import generate_random_bytes
from cryptocore.kdf.hkdf import derive_key

master_key = generate_random_bytes(32)
encryption_key = derive_key(master_key, "encryption", 16)
mac_key = derive_key(master_key, "authentication", 32)
```

Разные метки context разделяют назначения ключей. Повторный вызов с одинаковыми параметрами возвращает одинаковый результат. Данная схема соответствует упрощённой HMAC-based hierarchy проекта, а не полной реализации HKDF по RFC 5869.

Encrypt-then-MAC и потоковая обработка AAD также доступны через Python API:

```python
from cryptocore.aead.encrypt_then_mac import encrypt_then_mac, decrypt_then_verify
from cryptocore.csprng import generate_random_bytes

master_key = generate_random_bytes(32)
aad = b"version1"
protected = encrypt_then_mac(b"CryptoCore", master_key, aad)
assert decrypt_then_verify(protected, master_key, aad) == b"CryptoCore"
```

Подробные сигнатуры приведены в [API.md](API.md). Потоковое хеширование, HMAC и потоковое чтение AAD поддерживаются, однако основной AES CLI читает входной файл целиком; не следует считать его шифрование файлов произвольного размера обработкой с постоянным потреблением памяти.

## 11. Типичные ошибки и их устранение

| Ошибка / симптом | Причина | Решение |
| --- | --- | --- |
| `cryptocore` не распознаётся | Пакет не установлен или окружение не активировано | Активировать `.venv`, выполнить `python -m pip install -e .` или использовать `python -m cryptocore` |
| `ModuleNotFoundError: No module named 'Crypto'` | Нет PyCryptodome в используемом Python | Выполнить `python -m pip install -e .` в правильном окружении |
| Ключ должен содержать 16 байт | Длина AES-ключа не соответствует AES-128 | Указать 32 hex-символа |
| Некорректная шестнадцатеричная строка | Ошибка в ключе, IV, nonce, salt или AAD | Использовать корректные hex-символы и допустимую длину |
| Не указан `--key` при расшифровании | Отсутствует секретный ключ | Передать ключ, использованный при шифровании |
| `--iv` или `--nonce` нельзя использовать при шифровании | CryptoCore генерирует их автоматически | Убрать параметр |
| `--aad` используется только в режиме GCM | Выбран другой режим AES | Выбрать GCM или убрать AAD |
| Ошибка PKCS#7 padding | Неверный ключ, повреждённый или несовместимый ciphertext | Проверить ключ, режим и формат файла; корректный padding не доказывает подлинность |
| Authentication failed | Неверный ключ/AAD/nonce или подмена данных/тега | Проверить исходные параметры; не отключать аутентификацию |
| HMAC verification failed | Изменён файл, HMAC или ключ | Проверить доверенный файл HMAC и ключ |
| Файл не найден | Неверный путь | Проверить расположение, пути с пробелами заключать в кавычки |
| Нет прав на чтение или запись | Недостаточно прав либо недоступный путь | Выбрать доступный каталог и проверить разрешения |
| Salt не может быть пустым | Передана пустая hex-строка | Указать непустую соль или убрать `--salt` для генерации |
| Неверное количество итераций или длина ключа | Передано неположительное значение | Указать положительное целое число |
| `derive` долго выполняется | Много итераций собственной реализации | Для учебной проверки использовать известные тестовые параметры; не снижать стойкость реальных паролей ради скорости |
| OpenSSL не найден при запуске тестов | Внешняя утилита отсутствует или недоступна через PATH/WSL | Установить OpenSSL, проверить `openssl version` или `wsl openssl version` и повторить interoperability test |

### Коды завершения

- `0` — успешная операция.
- `1` — обработанная ошибка, в том числе ошибка аутентификации или HMAC-проверки.
- `2` — ошибка параметров командной строки, формируемая argparse.

PowerShell: `$LASTEXITCODE`. Bash: `echo $?` (проверяйте сразу после интересующей команды).

## 12. Рекомендации по безопасности

- Для учебных задач с требованиями целостности используйте GCM, а не ECB или неаутентифицированные режимы.
- Генерируйте ключи через CSPRNG. Не храните реальные ключи в исходном коде, Git, логах или открытых текстовых файлах.
- Никогда не повторяйте nonce GCM, IV OFB и счётчики CTR при одном ключе; для CBC и CFB используйте свежие непредсказуемые IV.
- Не принимайте данные после ошибки аутентификации. Не обходите проверки HMAC или GCM tag.
- Для PBKDF2 используйте уникальные случайные соли (в CryptoCore автоматически создаются 16 байт), длинные стойкие пароли и обоснованное число итераций.
- Не используйте пароль непосредственно в роли AES-ключа. Получайте ключ с помощью KDF.
- Разделяйте ключи шифрования и аутентификации; используйте разные context для разных назначений.
- Аргументы CLI могут быть доступны в истории оболочки и списке процессов. Автоматически созданные и производные ключи выводятся в stdout. В текущей учебной версии нет гарантированного безопасного стирания строк и байтов из памяти Python. Не передавайте реальные секреты через демонстрационные команды.
- Храните резервные копии важных файлов. Утеря ключа может сделать восстановление невозможным.
- Не считайте результаты автоматических тестов доказательством промышленной криптографической безопасности.

## 13. Сравнение с OpenSSL и GPG

| Возможность | CryptoCore | OpenSSL | GPG |
| --- | --- | --- | --- |
| Назначение | Обучение и демонстрация | Криптографические утилиты и библиотека | Защита файлов и сообщений в формате OpenPGP |
| Симметричное шифрование | AES-128, шесть режимов | Широкий набор алгоритмов и режимов | Симметричное шифрование в формате OpenPGP |
| Хеширование | SHA-256, SHA3-256 | `openssl dgst` | Поддержка хешей в операциях OpenPGP |
| HMAC | Собственный HMAC-SHA256 | `openssl dgst` с MAC-параметрами | Не прямой аналог standalone HMAC CLI |
| PBKDF2 | `cryptocore derive` | `openssl kdf` (в поддерживаемых версиях) | Собственные механизмы получения ключей для OpenPGP |
| Формат ciphertext | Простой формат проекта с IV/nonce и тегом | Зависит от интерфейса и параметров | Формат OpenPGP |

Пример сравнения SHA-256 и SHA3-256:

```bash
cryptocore dgst --algorithm sha256 --input plaintext.txt
openssl dgst -sha256 plaintext.txt
cryptocore dgst --algorithm sha3-256 --input plaintext.txt
openssl dgst -sha3-256 plaintext.txt
```

Формат вывода может отличаться, но hex-значения должны совпадать.

Пример OpenSSL PBKDF2 (если версия поддерживает `openssl kdf`):

```bash
cryptocore derive --password "password" --salt 73616c74 --iterations 1000 --length 32
openssl kdf -keylen 32 -kdfopt digest:SHA256 -kdfopt pass:password -kdfopt hexsalt:73616c74 -kdfopt iter:1000 PBKDF2
```

Сравнивайте значение ключа без разделителей `:` и без учёта регистра. Параметр OpenSSL `hexsalt` интерпретирует соль как hex, а `salt` — как текст.

Для CBC, CFB, OFB и CTR при сравнении с `openssl enc` необходимо учитывать IV, записанный CryptoCore в начале файла, а также совпадение режима, длины ключа, padding и отсутствие дополнительного формата соли OpenSSL. Интерфейс `openssl enc` не поддерживает AEAD GCM; для GCM в проекте предусмотрено сравнение с независимой реализацией PyCryptodome. Шифртексты GPG не являются взаимозаменяемыми с файлами CryptoCore.

Пример обычного использования GPG (отдельный формат, не CryptoCore):

```bash
gpg --symmetric --output plaintext.gpg plaintext.txt
gpg --output gpg_restored.txt --decrypt plaintext.gpg
```

## 14. Quick Reference (Cheat Sheet)

Все обозначения `KEY_HEX`, `PASSWORD`, `SALT_HEX` ниже нужно заменить собственными значениями. Команды приведены как шаблоны.

| Задача | Команда |
| --- | --- |
| Справка AES | `cryptocore --help` |
| Справка по хешам/HMAC | `cryptocore dgst --help` |
| Справка PBKDF2 | `cryptocore derive --help` |
| GCM encryption | `cryptocore --algorithm aes --mode gcm --encrypt --key KEY_HEX --input plaintext.txt --output data.enc` |
| GCM decryption | `cryptocore --algorithm aes --mode gcm --decrypt --key KEY_HEX --input data.enc --output restored.txt` |
| SHA-256 | `cryptocore dgst --algorithm sha256 --input plaintext.txt` |
| SHA3-256 | `cryptocore dgst --algorithm sha3-256 --input plaintext.txt` |
| Сохранить хеш | `cryptocore dgst --algorithm sha256 --input plaintext.txt --output digest.txt` |
| Создать HMAC | `cryptocore dgst --algorithm sha256 --hmac --key KEY_HEX --input plaintext.txt --output data.hmac` |
| Проверить HMAC | `cryptocore dgst --algorithm sha256 --hmac --key KEY_HEX --input plaintext.txt --verify data.hmac` |
| Получить AES-128 ключ | `cryptocore derive --password "PASSWORD" --length 16` |
| Повторить derivation | `cryptocore derive --password "PASSWORD" --salt SALT_HEX --iterations 100000 --length 16` |
| Сохранить производный ключ | `cryptocore derive --password "PASSWORD" --length 16 --output key.bin` |
| Полный набор pytest | `pytest -v` |
| Основной набор без долгого PBKDF2 | `pytest -v -m "not slow"` |
| Измерить покрытие | `pytest --cov=cryptocore --cov-report=term-missing -m "not slow"` |

## 15. Дополнительная документация

- [API.md](API.md) — описание программных интерфейсов библиотеки.
- [DEVELOPMENT.md](DEVELOPMENT.md) — структура проекта, тестирование и рекомендации разработчикам (создаётся в рамках Sprint 8).
- [README.md](../README.md) — описание проекта и результатов предыдущих спринтов.
