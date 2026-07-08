import json
import os
import uuid
from datetime import datetime

import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "todos.json")

CATEGORIES = ["업무", "개인", "공부"]
CATEGORY_COLOR = {"업무": "#4c6ef5", "개인": "#12b886", "공부": "#f59f00"}
CATEGORY_BG = {"업무": "#e8edfd", "개인": "#e3f9f1", "공부": "#fef3d9"}
AUTO_OPTION = "자동 분류"

# 우선순위: 업무 > 공부 > 개인 (여러 카테고리에 동시에 걸리면 앞쪽이 우선)
KEYWORD_RULES = {
    "업무": ["회의", "보고서", "업무", "프로젝트", "미팅", "발표", "출장",
             "결재", "이메일", "고객", "계약", "회사", "야근", "기획", "상사"],
    "공부": ["공부", "시험", "숙제", "과제", "강의", "수업", "독서",
             "자격증", "논문", "복습", "예습", "문제집", "학원"],
}


def detect_category(text):
    for category, keywords in KEYWORD_RULES.items():
        if any(keyword in text for keyword in keywords):
            return category
    return "개인"

st.set_page_config(page_title="할 일 관리", page_icon="✅", layout="centered")


def load_todos():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_todos(todos):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(todos, f, ensure_ascii=False, indent=2)


if "todos" not in st.session_state:
    st.session_state.todos = load_todos()


def add_todo():
    text = st.session_state.new_todo_text.strip()
    if not text:
        return
    selected = st.session_state.new_todo_category
    category = detect_category(text) if selected == AUTO_OPTION else selected

    st.session_state.todos.append(
        {
            "id": str(uuid.uuid4()),
            "text": text,
            "category": category,
            "completed": False,
            "createdAt": datetime.now().isoformat(),
        }
    )
    save_todos(st.session_state.todos)

    if selected == AUTO_OPTION:
        st.toast(f"'{category}' 카테고리로 자동 분류되었습니다.")


def delete_todo(todo_id):
    st.session_state.todos = [t for t in st.session_state.todos if t["id"] != todo_id]
    save_todos(st.session_state.todos)


def toggle_complete(todo_id, checkbox_key):
    new_value = st.session_state[checkbox_key]
    for t in st.session_state.todos:
        if t["id"] == todo_id:
            t["completed"] = new_value
            break
    save_todos(st.session_state.todos)


def edit_todo_text(todo_id, text_key):
    new_text = st.session_state[text_key].strip()
    for t in st.session_state.todos:
        if t["id"] != todo_id:
            continue
        if new_text:
            t["text"] = new_text
            save_todos(st.session_state.todos)
        else:
            st.session_state[text_key] = t["text"]
        break


st.title("할 일 관리")

todos = st.session_state.todos
total = len(todos)
completed_count = sum(1 for t in todos if t["completed"])
percent = round((completed_count / total) * 100) if total else 0

st.progress(percent / 100)
st.caption(f"진행률: {percent}% ({completed_count}/{total} 완료)")

with st.form("add_form", clear_on_submit=True):
    col_text, col_category, col_button = st.columns([3, 1, 1])
    with col_text:
        st.text_input(
            "할 일",
            key="new_todo_text",
            placeholder="할 일을 입력하세요",
            label_visibility="collapsed",
        )
    with col_category:
        st.selectbox(
            "카테고리",
            [AUTO_OPTION] + CATEGORIES,
            index=0,
            key="new_todo_category",
            label_visibility="collapsed",
        )
    with col_button:
        st.form_submit_button("추가", on_click=add_todo, use_container_width=True)

category_filter = st.radio(
    "카테고리 필터", ["전체"] + CATEGORIES, horizontal=True, key="category_filter"
)
status_filter = st.radio(
    "상태 필터", ["전체", "진행중", "완료"], horizontal=True, key="status_filter"
)

st.divider()


def is_visible(todo):
    category_ok = category_filter == "전체" or todo["category"] == category_filter
    if status_filter == "완료":
        status_ok = todo["completed"]
    elif status_filter == "진행중":
        status_ok = not todo["completed"]
    else:
        status_ok = True
    return category_ok and status_ok


filtered_todos = [t for t in todos if is_visible(t)]

if not filtered_todos:
    st.info("표시할 할 일이 없습니다.")

for todo in filtered_todos:
    checkbox_key = f"chk_{todo['id']}"
    text_key = f"text_{todo['id']}"
    delete_key = f"del_{todo['id']}"

    col_check, col_text, col_badge, col_delete = st.columns([0.6, 4.4, 1.2, 0.8])

    with col_check:
        st.checkbox(
            "완료",
            value=todo["completed"],
            key=checkbox_key,
            on_change=toggle_complete,
            args=(todo["id"], checkbox_key),
            label_visibility="collapsed",
        )

    with col_text:
        st.text_input(
            "내용",
            value=todo["text"],
            key=text_key,
            on_change=edit_todo_text,
            args=(todo["id"], text_key),
            label_visibility="collapsed",
        )

    with col_badge:
        color = CATEGORY_COLOR[todo["category"]]
        bg = CATEGORY_BG[todo["category"]]
        st.markdown(
            f"<span style='display:inline-block;margin-top:8px;padding:4px 12px;"
            f"border-radius:999px;font-size:0.8rem;font-weight:600;"
            f"background:{bg};color:{color};'>{todo['category']}</span>",
            unsafe_allow_html=True,
        )

    with col_delete:
        st.button("삭제", key=delete_key, on_click=delete_todo, args=(todo["id"],))
