"""원하는 게임 추천 Streamlit 앱.

입력: 게임 타입(텍스트), 플랫폼(다운로드/웹 버튼), 추천 개수(슬라이더)
처리: 찾기 버튼 → ai.helper.py 의 ask_ai() 로 Claude에게 추천 요청
출력: 추천 게임을 랜덤 색상 카드로 표시
"""

import html
import importlib.util
import json
import random
import re
from pathlib import Path
from urllib.parse import quote

import streamlit as st

# ai.helper.py 는 파일명에 '.' 이 있어 일반 import 가 안 되므로 직접 로드합니다.
# CLAUDE.md 규칙에 따라 Claude 호출은 반드시 ask_ai() 를 거칩니다.
_spec = importlib.util.spec_from_file_location(
    "ai_helper", Path(__file__).parent / "ai.helper.py"
)
_ai_helper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ai_helper)
ask_ai = _ai_helper.ask_ai

# 카드 배경색 후보 (추천 때마다 랜덤으로 하나씩 뽑습니다)
CARD_COLORS = [
    "#FFADAD", "#FFD6A5", "#FDFFB6", "#CAFFBF",
    "#9BF6FF", "#A0C4FF", "#BDB2FF", "#FFC6FF",
]

# 플랫폼 선택지: 내부 키 → (버튼 라벨, AI에게 전달할 설명)
PLATFORMS = {
    "download": ("💾 다운로드", "PC/모바일에 설치해서 하는 게임"),
    "web": ("🌐 웹", "웹 브라우저에서 바로 하는 게임"),
}


def set_platform(key: str) -> None:
    """플랫폼 버튼을 누르면 선택값을 저장합니다 (on_click 콜백)."""
    st.session_state.platform = key


def make_link(url, name: str, platform_key: str) -> str:
    """AI가 준 주소가 http(s) 형식이면 그대로 쓰고, 아니면 검색 링크로 대체합니다."""
    if isinstance(url, str) and url.startswith(("http://", "https://")):
        return url
    suffix = "download" if platform_key == "download" else "play online"
    query = quote(f"{name} {suffix}")
    return f"https://www.google.com/search?q={query}"


def recommend_games(game_type: str, platform_key: str, count: int) -> list[dict]:
    """ask_ai() 로 게임을 추천받아 dict 리스트로 반환합니다."""
    _, platform_desc = PLATFORMS[platform_key]

    # 플랫폼에 따라 AI에게 요청할 링크 종류를 다르게 지정합니다.
    link_guide = (
        "공식 다운로드 페이지 주소 (공식 홈페이지 또는 스토어 페이지)"
        if platform_key == "download"
        else "웹 브라우저에서 바로 플레이할 수 있는 페이지 주소"
    )

    system = (
        "당신은 게임 추천 전문가입니다. 요청에 맞는 게임을 추천하고, "
        "반드시 JSON 배열만 출력하세요. 설명 문장이나 코드블록은 쓰지 마세요."
    )
    prompt = f"""게임 타입: {game_type}
플랫폼: {platform_desc}
추천 개수: {count}개

유명한 게임뿐 아니라 잘 알려지지 않은 무명 게임도 섞어서 추천해주세요.
다음 형식의 JSON 배열로만 답하세요:
[{{"name": "게임 이름", "genre": "장르", "description": "한두 문장 소개", "reason": "이 사용자에게 추천하는 이유 한 문장", "url": "{link_guide}"}}]
url은 확실히 아는 주소만 쓰고, 모르면 빈 문자열("")로 두세요."""

    text = ask_ai(prompt, system=system, max_tokens=2048)

    # 응답에서 JSON 배열 부분만 찾아 파싱합니다.
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if not match:
        raise ValueError("AI 응답을 해석할 수 없습니다. 다시 시도해주세요.")

    games = json.loads(match.group())[:count]
    for game in games:
        game["color"] = random.choice(CARD_COLORS)  # 카드 색상 랜덤 지정
        game["platform"] = platform_key  # 카드에서 다운로드/웹 링크 종류를 구분하기 위함
        game["url"] = make_link(game.get("url"), str(game.get("name", "")), platform_key)
    return games


def render_card(game: dict) -> str:
    """게임 정보를 카드 HTML 문자열로 만듭니다. (AI 출력은 escape 해서 안전하게 표시)"""
    name = html.escape(str(game.get("name", "")))
    genre = html.escape(str(game.get("genre", "")))
    desc = html.escape(str(game.get("description", "")))
    reason = html.escape(str(game.get("reason", "")))
    color = game["color"]
    url = html.escape(game.get("url", ""), quote=True)
    link_label = "⬇️ 다운로드 페이지" if game.get("platform") == "download" else "🌐 웹에서 플레이"

    # markdown 이 코드블록으로 오인하지 않도록 한 줄로 만듭니다.
    return (
        f'<div style="background:{color};border-radius:16px;padding:18px;'
        f'margin-bottom:12px;box-shadow:0 2px 8px rgba(0,0,0,0.15);'
        f'min-height:220px;color:#222;">'
        f'<div style="font-size:12px;opacity:0.7;">{genre}</div>'
        f'<h3 style="margin:4px 0 8px 0;color:#111;">{name}</h3>'
        f'<p style="margin:0 0 10px 0;">{desc}</p>'
        f'<p style="margin:0;font-size:13px;"><b>추천 이유</b> {reason}</p>'
        f'<a href="{url}" target="_blank" rel="noopener noreferrer" '
        f'style="display:inline-block;margin-top:12px;padding:8px 14px;background:#111;'
        f'color:#fff;border-radius:8px;text-decoration:none;font-size:14px;">{link_label}</a>'
        f'</div>'
    )


# ---------------- 화면 ----------------
st.set_page_config(page_title="게임 추천", page_icon="🎮")
st.title("🎮 원하는 게임 추천")

# 세션 상태 초기화: 플랫폼 선택과 추천 결과를 리런 후에도 유지합니다.
if "platform" not in st.session_state:
    st.session_state.platform = "download"
if "games" not in st.session_state:
    st.session_state.games = []

# ---- 입력 ----
game_type = st.text_input("게임 타입", placeholder="예: 공포, 퍼즐, 로그라이크, RPG")

st.write("플랫폼")
cols = st.columns(len(PLATFORMS))
for col, (key, (label, _)) in zip(cols, PLATFORMS.items()):
    with col:
        is_selected = st.session_state.platform == key
        st.button(
            label,
            key=f"platform_{key}",
            type="primary" if is_selected else "secondary",
            on_click=set_platform,
            args=(key,),
        )

count = st.slider("추천 개수", min_value=1, max_value=10, value=3)

search = st.button("🔍 찾기", type="primary")

# ---- 처리 ----
if search:
    if not game_type.strip():
        st.warning("게임 타입을 입력해주세요.")
    else:
        with st.spinner("게임을 찾는 중..."):
            try:
                st.session_state.games = recommend_games(
                    game_type.strip(), st.session_state.platform, count
                )
            except Exception as e:  # API 오류, JSON 파싱 오류 등
                st.error(f"추천 중 오류가 발생했습니다: {e}")

# ---- 출력 ----
if st.session_state.games:
    st.subheader("추천 결과")
    card_cols = st.columns(2)
    for i, game in enumerate(st.session_state.games):
        with card_cols[i % 2]:
            st.markdown(render_card(game), unsafe_allow_html=True)
