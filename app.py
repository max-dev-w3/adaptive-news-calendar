from datetime import date
from pathlib import Path
import streamlit as st
from engine import (
    DEFAULT_WEIGHTS,
    FALLBACK_NEWS,
    add_task,
    apply_feedback,
    default_state,
    fetch_live_news,
    load_state,
    rank_news,
    save_state,
    toggle_task,
)

STATE_PATH = Path(__file__).parent / "data" / "state.json"

st.set_page_config(page_title="Личный календарь и адаптивные новости", layout="wide")


@st.cache_data(ttl=600)
def get_news_cached(use_live: bool):
    if not use_live:
        return list(FALLBACK_NEWS), "demo_set"
    return fetch_live_news()


state = load_state(STATE_PATH)

st.title("Личный календарь и адаптивная лента новостей")
st.caption("Прототип с прозрачной адаптацией весов интересов, локальным сохранением состояния и кнопкой полного сброса.")

with st.sidebar:
    st.subheader("Профиль интересов (веса)")
    for tag, weight in state["weights"].items():
        delta = round(weight - DEFAULT_WEIGHTS.get(tag, 1.0), 2)
        st.metric(label=f"Тег #{tag}", value=f"{weight:.2f}", delta=f"{delta:+.2f}" if delta != 0 else "базовый")

    use_live = st.toggle("Загружать свежие RSS-новости", value=True)
    if st.button("Сбросить адаптацию", type="secondary", use_container_width=True):
        fresh = default_state()
        fresh["tasks"] = state.get("tasks", fresh["tasks"])
        save_state(STATE_PATH, fresh)
        st.rerun()

    st.divider()
    st.subheader("Почему изменилась выдача")
    history = state.get("history", [])
    if not history:
        st.info("Пока нет действий. Лайкните или скройте новость, либо добавьте задачу в календарь.")
    else:
        for item in history[:6]:
            st.markdown(f"**{item['timestamp']}** — `#{item['tag']}`: `{item['old']:.2f} → {item['new']:.2f}`  \n_{item['reason']}_")

col_cal, col_news = st.columns([1, 1.35], gap="large")

with col_cal:
    st.subheader("Личный календарь и задачи")
    selected_day = st.date_input("Дата", value=date.today())
    day_str = selected_day.isoformat()

    with st.form("new_task_form", clear_on_submit=True):
        t_title = st.text_input("Новая задача или встреча", placeholder="Например: Подготовить парсер логов")
        c1, c2 = st.columns(2)
        with c1:
            t_time = st.text_input("Время", value="15:00")
        with c2:
            t_tag = st.selectbox("Тема (влияет на новости)", options=list(DEFAULT_WEIGHTS.keys()))
        submitted = st.form_submit_button("Добавить в календарь", use_container_width=True)
        if submitted and t_title.strip():
            add_task(state, day_str, t_time, t_title, t_tag)
            save_state(STATE_PATH, state)
            st.rerun()

    day_tasks = [t for t in state.get("tasks", []) if t.get("date") == day_str]
    day_tasks.sort(key=lambda x: x.get("time", "00:00"))

    if not day_tasks:
        st.info("На выбранную дату задач пока нет.")
    else:
        for task in day_tasks:
            checked = st.checkbox(
                f"{task['time']} — {task['title']} [#{task['tag']}]",
                value=bool(task["done"]),
                key=f"chk_{task['id']}",
            )
            if checked != bool(task["done"]):
                toggle_task(state, task["id"])
                save_state(STATE_PATH, state)
                st.rerun()

with col_news:
    raw_news, mode = get_news_cached(use_live)
    ranked = rank_news(raw_news, state)
    st.subheader(f"Умная лента новостей ({len(ranked)})")
    st.caption(f"Источник данных: `{mode}` • Сортировка по весу темы и вашим реакциям")

    if not ranked:
        st.warning("Все новости скрыты. Нажмите «Сбросить адаптацию» в левой панели, чтобы вернуть ленту.")
    else:
        for item in ranked:
            with st.container(border=True):
                top_l, top_r = st.columns([4, 1])
                with top_l:
                    st.markdown(f"**{item['title']}**")
                with top_r:
                    st.markdown(f"`#{item['tag']}` • **{item['score']:.2f}**")
                st.write(item["summary"])
                st.caption(f"Источник: {item['source']} • Вес темы: {item['tag_weight']:.2f}")
                b1, b2, _ = st.columns([1.2, 1.2, 2.6])
                with b1:
                    if st.button("Интересно (+)", key=f"like_{item['id']}", use_container_width=True):
                        apply_feedback(state, item, "like")
                        save_state(STATE_PATH, state)
                        st.rerun()
                with b2:
                    if st.button("Скрыть (-)", key=f"hide_{item['id']}", use_container_width=True):
                        apply_feedback(state, item, "hide")
                        save_state(STATE_PATH, state)
                        st.rerun()