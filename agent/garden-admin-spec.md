# Garden Admin — Техническое задание

> Версия 1.0  
> Платформа: Python 3.14 (backend) + Alpine.js + Tailwind CSS (frontend)  
> Тип: SPA-приложение (Single Page Application)

---

## Обзор

Личная веб-админка для управления домашним садом/огородом.
Пользователь загружает CSV с описанием растений, система парсит данные, строит
карточки и хронологию событий (посадка, полив, пересадка, всходы, цветение,
гибель). Всё отображается на одном экране с возможностью фильтрации по
растениям и группам.

---

## Технический стек

### Backend
| Слой | Инструмент |
|---|---|
| Язык | Python 3.14 |
| Фреймворк | FastAPI (рекомендуется) или Flask |
| Парсинг CSV | `csv` (stdlib) + `pydantic` для валидации |
| Хранение данных | SQLite через `aiosqlite` + `SQLModel` |
| API | REST JSON API |
| Сервер | Uvicorn |

### Frontend
| Слой | Инструмент |
|---|---|
| Реактивность | Alpine.js v3 (CDN) |
| Стили | Tailwind CSS v4 (CDN или CLI) |
| Графики | Chart.js v4 (CDN) |
| Иконки | Lucide Icons (CDN) |
| HTTP-клиент | `fetch` API |

---

## Структура проекта

```
garden-admin/
├── backend/
│   ├── main.py                  # FastAPI entry point
│   ├── models.py                # SQLModel / Pydantic схемы
│   ├── database.py              # Подключение SQLite
│   ├── routers/
│   │   ├── plants.py            # CRUD для растений
│   │   ├── events.py            # CRUD для событий
│   │   ├── groups.py            # CRUD для групп
│   │   └── upload.py            # CSV upload + парсинг
│   └── requirements.txt
│
├── frontend/
│   ├── index.html               # Единственная HTML-страница (SPA)
│   ├── app.js                   # Alpine.js компоненты
│   ├── chart.js                 # Chart.js конфигурация
│   └── style.css                # Tailwind + кастомные стили
│
└── data/
    ├── samples/
    │   ├── greens.csv           # Пример: зелень
    │   └── succulents.csv       # Пример: суккуленты
    └── garden.db                # SQLite база
```

---

## Формат входных CSV

### Зелень (`greens.csv`)
```
культура,тара,субстрат,подготовка семян,схема посева,температура,свет,полив,примечание
Салат Отличник,торфяной горшочек 80x80,универсальный грунт для рассады,...
Лук шнитт,...
Базилик Рубиновая королева,...
Мелисса лекарственная Изумруд,...
```

### Суккуленты (`succulents.csv`)
```
группа,вид,тара,субстрат,подготовка семян,схема посева,температура,свет,полив,особенности
Sedum,Sedum adolphii,...
Sedum,Sedum Voodoo,...
Crassula,Crassula capitella subsp. thyrsiflora,...
Mesemb,Frithia pulchra,...
Mesemb,Lapidaria margaretae,...
```

> Оба формата должны поддерживаться. Система автоопределяет тип по наличию
> колонки `группа` / `group`.

### Правила парсинга

1. Первая строка — заголовки (любой регистр, trim пробелов).
2. Кодировка: UTF-8.
3. Разделитель: запятая (`,`).
4. Пустые строки — игнорируются.
5. Поле `вид` или `культура` → становится именем растения (`name`).
6. Поле `группа` → предустановленная группа (если есть).
7. Все остальные поля → JSON-блоб `care_info` у растения.

---

## Модели данных

### Plant (растение)
```python
class Plant(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str                          # Название (из CSV)
    display_name: str | None = None    # Пользовательское имя
    care_info: dict = Field(           # Все поля из CSV как JSON
        default_factory=dict,
        sa_column=Column(JSON)
    )
    is_alive: bool = True              # Жив / погиб
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Связи
    group_ids: list[int] = Field(      # M:N с группами
        default_factory=list,
        sa_column=Column(JSON)
    )
    events: list["Event"] = Relationship(back_populates="plant")
```

### Group (группа)
```python
class Group(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str           # "Седумы", "Суккуленты", "Пищевые"
    color: str          # HEX цвет метки, напр. "#4f98a3"
    description: str | None = None
```

> Растение может принадлежать нескольким группам одновременно.  
> Пример: Sedum adolphii → [Седумы, Суккуленты], но не Пищевые.

### Event (событие)
```python
class EventType(str, Enum):
    PLANTED   = "planted"     # Посев / посадка
    WATERED   = "watered"     # Полив
    REPOTTED  = "repotted"    # Пересадка
    SPROUTED  = "sprouted"    # Всходы
    BLOOMED   = "bloomed"     # Цветение
    DIED      = "died"        # Гибель
    NOTE      = "note"        # Заметка

class Event(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    plant_id: int = Field(foreign_key="plant.id")
    type: EventType
    date: date
    note: str | None = None   # Дополнительный комментарий
    
    plant: Plant = Relationship(back_populates="events")
```

---

## API Endpoints

### Загрузка CSV
```
POST /api/upload
  Content-Type: multipart/form-data
  Body: file (CSV)
  Response: { imported: int, plants: Plant[] }
```

### Растения
```
GET    /api/plants              # Список всех растений
GET    /api/plants/{id}         # Конкретное растение + события
PUT    /api/plants/{id}         # Обновить display_name, is_alive
DELETE /api/plants/{id}         # Удалить растение
```

### Группы
```
GET    /api/groups              # Список групп
POST   /api/groups              # Создать группу { name, color }
PUT    /api/groups/{id}         # Переименовать / изменить цвет
DELETE /api/groups/{id}         # Удалить группу
POST   /api/plants/{id}/groups  # Добавить растение в группу { group_id }
DELETE /api/plants/{id}/groups/{group_id}  # Убрать из группы
```

### События
```
GET    /api/events?plant_id=&group_id=&from=&to=
       # Фильтрация: по растению, группе, диапазону дат
POST   /api/events              # { plant_id, type, date, note }
PUT    /api/events/{id}         # Изменить событие
DELETE /api/events/{id}         # Удалить событие
```

### Данные для графика
```
GET /api/chart?plant_ids[]=1&plant_ids[]=2&group_id=3&from=2026-01-01&to=2026-12-31
Response:
{
  "labels": ["2026-04-09", "2026-04-15", ...],
  "datasets": [
    {
      "plant_id": 1,
      "plant_name": "Салат Отличник",
      "events": [
        { "date": "2026-04-09", "type": "planted", "count": 1 },
        { "date": "2026-04-20", "type": "sprouted", "count": 1 }
      ]
    }
  ]
}
```

---

## Frontend — Архитектура Alpine.js

### Глобальное состояние (`app.js`)

```javascript
// Корневое хранилище Alpine
Alpine.store('garden', {
  // Данные
  plants: [],           // Plant[]
  groups: [],           // Group[]
  events: [],           // Event[]

  // Фильтры
  selectedPlantIds: [], // number[]
  selectedGroupId: null, // number | null
  dateFrom: null,
  dateTo: null,

  // UI-состояние
  activePlant: null,    // Plant | null — открытая карточка
  loading: false,
  activeTab: 'plants',  // 'plants' | 'chart' | 'groups'

  // Методы
  async init() { ... },
  async loadPlants() { ... },
  async uploadCSV(file) { ... },
  async addEvent(plantId, type, date, note) { ... },
  async assignGroup(plantId, groupId) { ... },
  buildChartData() { ... }
});
```

### Компоненты (разделы index.html)

```
index.html
├── <header>                    Логотип, кнопка загрузки CSV, переключатель темы
├── <nav>                       Вкладки: Растения | График | Группы
│
├── #tab-plants                 Вкладка "Растения"
│   ├── FilterBar               Поиск по имени, фильтр по группе
│   ├── PlantGrid               Сетка карточек растений
│   │   └── PlantCard           Мини-карточка: имя, последнее событие, метки групп
│   └── PlantModal              Модальное окно с карточкой растения
│       ├── PlantHeader         Имя, статус (жив/погиб), бейджи групп
│       ├── CareInfo            Инфо из CSV (тара, субстрат, полив...)
│       ├── EventForm           Форма добавления события (тип + дата + заметка)
│       ├── EventTimeline       Хронология всех событий растения
│       └── GroupSelector       Добавить/убрать растение из группы
│
├── #tab-chart                  Вкладка "График"
│   ├── ChartFilters            Выбор растений и/или группы, диапазон дат
│   └── ChartCanvas             Chart.js scatter/timeline chart
│
└── #tab-groups                 Вкладка "Группы"
    ├── GroupList               Список групп с цветовой меткой
    └── GroupForm               Создать/редактировать группу (имя + цвет)
```

---

## График — детали реализации

### Тип диаграммы

Используется **Scatter Chart** в Chart.js с кастомными точками по оси X (дата,
преобразованная в `timestamp`), ось Y — индекс растения или группы.

### Цветовые коды событий

| Тип события | Цвет точки | Иконка-подсказка |
|---|---|---|
| `planted` | `#437a22` (зелёный) | 🌱 |
| `watered` | `#006494` (синий) | 💧 |
| `repotted` | `#d19900` (золотой) | 🪴 |
| `sprouted` | `#6daa45` (светло-зелёный) | 🌿 |
| `bloomed` | `#a13544` (красный) | 🌸 |
| `died` | `#7a7974` (серый) | 💀 |
| `note` | `#7a39bb` (фиолетовый) | 📝 |

### Режимы графика

```
1. По растению — одна горизонтальная дорожка на растение
2. По группе   — одна горизонтальная дорожка на группу (агрегация)
```

Переключается через `<select>` над графиком.

### Tooltip (всплывающая подсказка)

```
[Дата] Тип события
Растение: <name>
Заметка: <note или "-">
```

---

## Карточка растения — подробно

Открывается кликом на PlantCard в сетке. Реализуется как модальное окно
(overlay) поверх основного контента, без перехода на новую страницу.

### Секции карточки

```
┌────────────────────────────────────────────────────┐
│  🌱 Салат Отличник                    [✗ закрыть]  │
│  Статус: Жив                                        │
│  Группы: [Пищевые ×]  [+ добавить в группу]        │
├────────────────────────────────────────────────────┤
│  УХОД (из CSV)                                      │
│  Тара: Торфяной горшочек 80x80                      │
│  Субстрат: Универсальный грунт                      │
│  Полив: Поддерживать слегка влажным                 │
│  ...                                                │
├────────────────────────────────────────────────────┤
│  ДОБАВИТЬ СОБЫТИЕ                                   │
│  [Тип ▾]  [Дата 📅]  [Заметка]  [Сохранить]       │
├────────────────────────────────────────────────────┤
│  ХРОНОЛОГИЯ                                         │
│  • 09.04.2026  🌱 Посев                             │
│  • 20.04.2026  🌿 Всходы  "4 из 4 проросли"        │
└────────────────────────────────────────────────────┘
```

---

## UX и интерфейс

### Общий стиль
- Нейтральные тёплые поверхности (тёмный/светлый режим)
- Основной акцент — тёмно-тёплый зелёный (#437a22 светлая / #6daa45 тёмная)
- Типографика: General Sans (Fontshare) для тела, Boska для заголовков
- Иконки: Lucide (outline-style)

### Взаимодействие
- CSV загружается через drag-and-drop или `<input type="file">`
- После загрузки — список растений появляется мгновенно
- Карточка растения открывается в overlay (без перехода страницы)
- Добавление события через форму в карточке → обновляет хронологию без перезагрузки
- Фильтры на вкладке "График" применяются немедленно (реактивный пересчёт)
- Тема (светлая/тёмная) переключается кнопкой в шапке, сохраняется в переменной

### Адаптивность
| Экран | Поведение |
|---|---|
| ≥ 1024px | Сетка из 3-4 карточек, боковая навигация |
| 768–1023px | Сетка из 2 карточек, верхняя навигация |
| < 768px | 1 карточка в строку, вкладки внизу экрана |

---

## Группы — поведение

- Группа задаётся вручную или предустанавливается при импорте CSV  
  (колонка `группа` в CSV суккулентов).
- Растение может быть в **нескольких группах одновременно**.
- Пример правильного распределения:

```
Группы:       Седумы   Суккуленты   Пищевые
Sedum adolphii   ✓         ✓            ✗
Frithia pulchra  ✗         ✓            ✗
Crassula tirsif. ✗         ✓            ✗
Салат            ✗         ✗            ✓
Базилик          ✗         ✗            ✓
Лук шнитт        ✗         ✗            ✓
Мелисса          ✗         ✗            ✓
```

- На графике при выборе группы отображаются **все растения из группы**.
- При удалении группы — растения сохраняются, привязка к группе удаляется.

---

## Задачи (порядок реализации)

### Этап 1 — Бэкенд
1. Инициализация FastAPI-проекта, SQLite, SQLModel.
2. Модели: `Plant`, `Group`, `Event`.
3. Эндпоинт `POST /api/upload` с парсингом CSV (оба формата).
4. CRUD-эндпоинты для растений, групп, событий.
5. Эндпоинт `GET /api/chart` с агрегацией по растениям/группам.
6. CORS для фронтенда (localhost:5173 или любой origin в dev-режиме).

### Этап 2 — Фронтенд
1. `index.html` с базовой структурой: header, nav-tabs, три вкладки.
2. Alpine.js store `garden` с методами API.
3. Вкладка "Растения": загрузка CSV, сетка карточек, фильтры.
4. Модальная карточка растения: care info + форма события + хронология + группы.
5. Вкладка "График": Chart.js scatter timeline + фильтры.
6. Вкладка "Группы": список + форма создания/редактирования.
7. Светлая / тёмная тема.
8. Адаптивность (мобильная версия).

### Этап 3 — Полировка
- Skeleton-лоадеры при загрузке данных.
- Empty-state для пустого списка растений.
- Валидация формы событий.
- Обработка ошибок API (toast-уведомления).
- Экспорт событий растения в CSV.

---

## Примеры данных для тестирования

### Запрос создания растения вручную (POST /api/plants)
```json
{
  "name": "Салат Отличник",
  "care_info": {
    "тара": "Торфяной горшочек 80x80",
    "субстрат": "Универсальный грунт для рассады",
    "полив": "Поддерживать слегка влажным",
    "температура": "18–22°C",
    "свет": "Лампа 10–12ч/сутки"
  }
}
```

### Запрос добавления события (POST /api/events)
```json
{
  "plant_id": 1,
  "type": "planted",
  "date": "2026-04-09",
  "note": "Посеяно 2 семени в торфяной горшочек"
}
```

### Ответ GET /api/chart
```json
{
  "labels": ["2026-04-09", "2026-04-20", "2026-05-01"],
  "datasets": [
    {
      "plant_id": 1,
      "plant_name": "Салат Отличник",
      "color": "#437a22",
      "events": [
        { "date": "2026-04-09", "type": "planted" },
        { "date": "2026-04-20", "type": "sprouted" }
      ]
    }
  ]
}
```

---

## Зависимости (`requirements.txt`)

```
fastapi>=0.111.0
uvicorn[standard]>=0.29.0
sqlmodel>=0.0.19
aiosqlite>=0.20.0
python-multipart>=0.0.9
pydantic>=2.7.0
```

---

## Запуск

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend (если Tailwind CLI)
npx @tailwindcss/cli -i style.css -o dist/style.css --watch

# Открыть frontend
open frontend/index.html
# или через live-server:
npx live-server frontend --port=5173
```

---

*Конец технического задания*
