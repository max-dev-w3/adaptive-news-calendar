import json
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path
from typing import Any
import requests

DEFAULT_WEIGHTS: dict[str, float] = {
    "python": 1.0,
    "ai": 1.0,
    "web3": 1.0,
    "security": 1.0,
    "productivity": 1.0,
}

FALLBACK_NEWS: list[dict[str, Any]] = [
    {
        "id": "news-1",
        "title": "Python 3.13: ускорение asyncio и свободная многопоточность без GIL",
        "tag": "python",
        "source": "Python Digest",
        "url": "https://python.org",
        "summary": "Разбор практических улучшений стандартной библиотеки и производительности асинхронных воркеров.",
    },
    {
        "id": "news-2",
        "title": "Локальные LLM-агенты и структурированный вывод без облачных ключей",
        "tag": "ai",
        "source": "AI Engineering",
        "url": "https://streamlit.io",
        "summary": "Как проектировать детерминированные пайплайны с прозрачными весами и контролем галлюцинаций.",
    },
    {
        "id": "news-3",
        "title": "Оптимизация RPC-запросов и дедупликация событий в EVM-сетях",
        "tag": "web3",
        "source": "OnChain Dev",
        "url": "https://ethereum.org",
        "summary": "Батчинг диапазонов блоков и обработка лимитов 429 при мониторинге смарт-контрактов.",
    },
    {
        "id": "news-4",
        "title": "Чек-лист защиты токенов и переменных окружения в CI/CD пайплайнах",
        "tag": "security",
        "source": "SecOps Weekly",
        "url": "https://owasp.org",
        "summary": "Практики изоляции секретов, минимальных прав GitHub Actions и аудита зависимостей.",
    },
    {
        "id": "news-5",
        "title": "Асинхронная работа по текстовым спецификациям: как держать фокус без созвонов",
        "tag": "productivity",
        "source": "Remote Craft",
        "url": "https://github.com",
        "summary": "Планирование дня короткими спринтами и фиксация решений в артефактах репозитория.",
    },
]

TAG_KEYWORDS: dict[str, tuple[str, ...]] = {
    "python": ("python", "asyncio", "fastapi", "pytest", "django", "питон"),
    "ai": ("ai", "llm", "gpt", "нейросет", "ии", "модел", "ml", "agent"),
    "web3": ("web3", "crypto", "ethereum", "blockchain", "defi", "rpc", "блокчейн", "крипт"),
    "security": ("security", "hack", "cve", "token", "auth", "безопасн", "уязвим"),
    "productivity": ("remote", "product", "work", "task", "продуктив", "удален", "план"),
}

RSS_FEEDS: list[tuple[str, str]] = [
    ("Habr Python", "https://habr.com"),
    ("Habr AI", "https://habr.com"),
]


def detect_tag(text: str) -> str:
    lowered = text.lower()
    for tag, words in TAG_KEYWORDS.items():
        if any(w in lowered for w in words):
            return tag
    return "productivity"


def default_state(today: str | None = None) -> dict[str, Any]:
    current_day = today or date.today().isoformat()
    return {
        "weights": dict(DEFAULT_WEIGHTS),
        "liked_ids": [],
        "hidden_ids": [],
        "history": [],
        "tasks": [
            {
                "id": "task-1",
                "date": current_day,
                "time": "10:30",
                "title": "Собрать и проверить адаптивный прототип",
                "tag": "python",
                "done": False,
            },
            {
                "id": "task-2",
                "date": current_day,
                "time": "14:00",
                "title": "Проверить логику ранжирования и сброс весов",
                "tag": "ai",
                "done": False,
            },
        ],
    }


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        state = default_state()
        save_state(path, state)
        return state
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        base = default_state()
        base["weights"].update(data.get("weights", {}))
        base["liked_ids"] = list(data.get("liked_ids", []))
        base["hidden_ids"] = list(data.get("hidden_ids", []))
        base["history"] = list(data.get("history", []))
        base["tasks"] = list(data.get("tasks", base["tasks"]))
        return base
    except Exception:
        state = default_state()
        save_state(path, state)
        return state


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def adjust_weight(state: dict[str, Any], tag: str, delta: float, reason: str) -> dict[str, Any]:
    weights = state.setdefault("weights", dict(DEFAULT_WEIGHTS))
    old_val = round(float(weights.get(tag, 1.0)), 2)
    new_val = round(max(0.2, min(3.0, old_val + delta)), 2)
    weights[tag] = new_val
    entry = {
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "tag": tag,
        "old": old_val,
        "new": new_val,
        "reason": reason,
    }
    state.setdefault("history", []).insert(0, entry)
    state["history"] = state["history"][:15]
    return state


def apply_feedback(state: dict[str, Any], item: dict[str, Any], action: str) -> dict[str, Any]:
    item_id = item["id"]
    tag = item["tag"]
    if action == "like":
        if item_id not in state["liked_ids"]:
            state["liked_ids"].append(item_id)
        adjust_weight(state, tag, +0.25, f"Лайк новости «{item['title'][:38]}...»")
    elif action == "hide":
        if item_id not in state["hidden_ids"]:
            state["hidden_ids"].append(item_id)
        adjust_weight(state, tag, -0.30, f"Скрыта новость «{item['title'][:38]}...»")
    return state


def add_task(state: dict[str, Any], task_date: str, task_time: str, title: str, tag: str) -> dict[str, Any]:
    clean_title = title.strip()
    if not clean_title:
        return state
    task_id = f"task-{int(datetime.now().timestamp() * 1000)}"
    state.setdefault("tasks", []).append(
        {
            "id": task_id,
            "date": task_date,
            "time": task_time.strip() or "12:00",
            "title": clean_title,
            "tag": tag,
            "done": False,
        }
    )
    adjust_weight(state, tag, +0.15, f"Добавлена задача в календарь («{clean_title[:30]}»)")
    return state


def toggle_task(state: dict[str, Any], task_id: str) -> dict[str, Any]:
    for task in state.get("tasks", []):
        if task["id"] == task_id:
            task["done"] = not task["done"]
            if task["done"]:
                adjust_weight(state, task["tag"], +0.10, f"Выполнена задача «{task['title'][:30]}»")
            break
    return state


def rank_news(items: list[dict[str, Any]], state: dict[str, Any]) -> list[dict[str, Any]]:
    weights = state.get("weights", DEFAULT_WEIGHTS)
    hidden = set(state.get("hidden_ids", []))
    liked = set(state.get("liked_ids", []))
    visible: list[dict[str, Any]] = []
    for idx, item in enumerate(items):
        if item["id"] in hidden:
            continue
        tag = item["tag"]
        weight = float(weights.get(tag, 1.0))
        score = round(weight + (0.15 if item["id"] in liked else 0.0) - idx * 0.01, 3)
        enriched = dict(item)
        enriched["score"] = score
        enriched["tag_weight"] = weight
        visible.append(enriched)
    visible.sort(key=lambda x: x["score"], reverse=True)
    return visible


def fetch_live_news(timeout: int = 5) -> tuple[list[dict[str, Any]], str]:
    collected: list[dict[str, Any]] = []
    headers = {"User-Agent": "AdaptiveNewsCalendar/1.0"}
    for source_name, feed_url in RSS_FEEDS:
        try:
            resp = requests.get(feed_url, headers=headers, timeout=timeout)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
            for idx, entry in enumerate(root.findall(".//item")[:4]):
                title = (entry.findtext("title") or "").strip()
                link = (entry.findtext("link") or "").strip()
                desc = (entry.findtext("description") or "").strip()
                clean_desc = " ".join(desc.replace("<p>", " ").replace("</p>", " ").split())
                if len(clean_desc) > 180:
                    clean_desc = clean_desc[:177] + "..."
                if title:
                    collected.append(
                        {
                            "id": f"rss-{source_name}-{idx}",
                            "title": title,
                            "tag": detect_tag(f"{title} {clean_desc}"),
                            "source": source_name,
                            "url": link or "https://habr.com",
                            "summary": clean_desc or "Свежая публикация из RSS-ленты.",
                        }
                    )
        except Exception:
            continue
    if collected:
        return collected, "live_rss"
    return list(FALLBACK_NEWS), "offline_fallback"