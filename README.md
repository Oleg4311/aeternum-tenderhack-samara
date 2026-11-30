# AEProject: помощник по закупкам на естественном языке

Проект команды **AEternum Team** для хакатона [TenderHack](https://tenderhack.ru/) в Самаре (19-21.09.2025).

🏆 По README команды: «ПОБЕДИТЕЛИ», команда заняла призовое место.

Это самостоятельная приватная копия исходного репозитория [coffeinium/AEProject](https://github.com/coffeinium/AEProject)
с полной историей коммитов и сохранённым авторством. Копия сделана с согласия команды. Лицензия не указана.

## Что делает

Пользователь пишет запрос обычными словами, например «Создай контракт … сумма 500 тысяч». Сервис:

1. определяет намерение (создать контракт, котировочную сессию, закупку или профиль компании; найти документы или компанию; справка) моделью TF-IDF и логистической регрессии, с исправлением опечаток по расстоянию Левенштейна;
2. извлекает сумму, ИНН, названия и другие поля регулярными выражениями;
3. открывает заполненную форму либо ищет контракты и котировочные сессии в PostgreSQL;
4. хранит историю запросов и подсказывает по ней в строке поиска.

Панель `/ml/admin` позволяет проверить классификатор вручную.

![Главная страница с примерами запросов](docs/screenshots/main.png)

![Форма котировочной сессии, заполненная из запроса](docs/screenshots/ks-form.png)

Снимки сделаны после доработок на локально запущенном приложении, запросы вымышленные.

## Команда AEternum Team

| Участник | Роль |
|---|---|
| Оксана | менеджер проекта, TeamLead |
| Валерий ([coffeinium](https://github.com/coffeinium)) | Fullstack, ML-Engineer |
| Олег ([Oleg4311](https://github.com/Oleg4311)) | капитан команды, full-stack разработчик; в этом проекте в коде отвечал за фронтенд, выступал с защитой |
| Владимир | ML-Engineer |

Вклад участников в код виден в истории коммитов (авторы: `peremotka`, `Oleg4311`, `coffeinium`).

## Архитектура

```
React + Vite (frontend/)  ->  FastAPI (backend/)  ->  PostgreSQL
                                   |
                                   +-- классификатор намерений (scikit-learn)
                                   +-- извлечение полей (settings.json)
```

| Путь | Содержимое |
|---|---|
| `backend/main.py` | запуск приложения, подключение маршрутов |
| `backend/src/api/` | маршруты и обработчики намерений |
| `backend/src/core/ml/` | классификатор, Левенштейн, датасет и настройки |
| `backend/src/core/storage/` | работа с PostgreSQL |
| `backend/src/assets/` | тексты ответов и Excel с данными для демонстрации |
| `frontend/src/` | интерфейс: поиск, формы, результаты, история |

Описание API: [API.md](API.md).

## Запуск

Нужны Docker и Docker Compose.

```bash
docker compose up --build
```

- интерфейс: http://localhost:5173
- панель ML: http://localhost:8000/ml/admin
- Swagger: http://localhost:8000/docs

При первом старте модель обучается из `dataset.json` и сохраняется в том `model_runtime`, а данные из Excel загружаются в базу.
Занятые порты меняются переменными `BACKEND_PORT`, `FRONTEND_PORT`, `POSTGRES_PORT`.
Остальные настройки перечислены в [.env.example](.env.example). Остановка: `docker compose down` (с удалением данных: `down -v`).

После изменения кода нужно повторить `docker compose up --build`.

## Проверки

```bash
cd backend && pip install -r requirements-dev.txt && python -m pytest
cd frontend && npm ci && npm test && npm run build
```

Тесты не обращаются к базе и сети и используют синтетические значения (обучение в тесте идёт на датасете команды).
CI запускает их и проверку запуска через Docker Compose.

## Состояние на хакатоне и доработки после него

| Тег | Что это |
|---|---|
| `hackathon` | последний коммит 21.09.2025 |
| `hackathon-defense` | коммит 23.09.2025 с локальными изменениями, сделанными во время защиты |

**Доработано после хакатона** (сделано с помощью Claude Code, в хакатонную работу не входит):

- запуск на текущих версиях библиотек: в чистой установке не работали подключение к базе, обучение модели и панель ML, а демо-данные не загружались;
- суммы с множителями («500 тысяч», «2,5 млн») больше не превращаются в «500» и «2.5»;
- исправлен `/user/complete_data` (вызывал несуществующие методы), добавлены тексты для закупки;
- пароли маскируются в таблице переменных окружения;
- frontend снова собирается; поля КС и закупки из ответа сервера попадают в формы; показываются пустой результат и ошибки;
- удалены `.env` из рабочего дерева, неиспользуемые файлы и старые модели; зависимости закреплены;
- запуск одной командой, тесты, CI, Dependabot.

## Ограничения

- Это прототип. Кнопки «Сохранить» в формах только пишут значения в консоль браузера: документы не создаются.
- Лайк и дизлайк не работают: маршрута `/user/feedback` на сервере нет.
- Нет аутентификации, CORS открыт для всех источников, есть маршрут очистки истории. Не публикуйте сервис в интернете.
- Качество на реальных запросах не измерялось. Датасет шаблонный, и оценка на его отложенной части ничего не говорит о работе с живыми формулировками.
- Извлечение полей основано на регулярных выражениях и на свободных фразах ошибается: например, в название КС попадает слово «наименование», а из «на сумму 100000 рублей» сумма не извлекается.
- Поиск по категории («контракты на мебель») не реализован: категория извлекается, но в запросах к базе не используется.
- При загрузке демо-данных неполные строки и повторы идентификаторов пропускаются.
- История по умолчанию показывается только за последние 24 часа.
- В репозитории остались `.pkl` команды из `backend/src/core/ml/assets/`. По умолчанию они не используются и в образ не попадают; их совместимость с текущей scikit-learn не проверялась. Загрузка pickle выполняет код.
- `contracts.xlsx` и `sessions.xlsx` похожи на выгрузку из чужой базы (внутри есть листы с SQL-запросами, названия организаций и ИП). Права на эти данные неизвестны: до решения репозиторий нельзя делать публичным.
- У зависимостей сборки frontend есть известные уязвимости по `npm audit`.
- Пароль PostgreSQL по умолчанию (`postgres`) годится только для локального запуска.

## English

AEProject is a procurement assistant built by AEternum Team at TenderHack Samara (19-21 September 2025); the team's README reports a winning, prize-taking result.
A user types a request in plain Russian; a TF-IDF and logistic regression classifier detects the intent, regular expressions extract fields, and the app opens a pre-filled form or searches contracts and quotation sessions in PostgreSQL.
Stack: FastAPI, scikit-learn, PostgreSQL, React, Vite. Run with `docker compose up --build`.

Team: Oksana (project manager, team lead), Valery (coffeinium; full-stack, ML engineer), Oleg (Oleg4311; team captain, full-stack developer who wrote frontend code in this project and presented the defence), Vladimir (ML engineer).

This is a private standalone copy of [coffeinium/AEProject](https://github.com/coffeinium/AEProject) with full history, made with the team's consent. Post-hackathon fixes were made with Claude Code. It is a prototype: form submission and feedback are not implemented, there is no authentication, and data rights for the bundled spreadsheets are unknown.
