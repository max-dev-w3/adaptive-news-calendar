from pathlib import Path
from engine import (
    FALLBACK_NEWS,
    add_task,
    apply_feedback,
    default_state,
    load_state,
    rank_news,
    save_state,
    toggle_task,
)


def test_like_increases_tag_weight_and_ranks_higher():
    state = default_state("2026-12-16")
    web3_item = next(x for x in FALLBACK_NEWS if x["tag"] == "web3")
    apply_feedback(state, web3_item, "like")
    assert state["weights"]["web3"] == 1.25
    ranked = rank_news(FALLBACK_NEWS, state)
    assert ranked[0]["id"] == web3_item["id"]
    assert len(state["history"]) == 1


def test_hide_removes_item_and_decreases_weight():
    state = default_state("2026-12-16")
    ai_item = next(x for x in FALLBACK_NEWS if x["tag"] == "ai")
    apply_feedback(state, ai_item, "hide")
    assert state["weights"]["ai"] == 0.70
    ranked = rank_news(FALLBACK_NEWS, state)
    assert all(x["id"] != ai_item["id"] for x in ranked)


def test_calendar_task_updates_weight_and_persists(tmp_path: Path):
    state_file = tmp_path / "state.json"
    state = load_state(state_file)
    add_task(state, "2026-12-16", "16:00", "Проверить аудит токенов", "security")
    assert state["weights"]["security"] == 1.15
    new_task_id = state["tasks"][-1]["id"]
    toggle_task(state, new_task_id)
    assert state["weights"]["security"] == 1.25
    save_state(state_file, state)

    reloaded = load_state(state_file)
    assert reloaded["weights"]["security"] == 1.25
    assert any(t["done"] for t in reloaded["tasks"])