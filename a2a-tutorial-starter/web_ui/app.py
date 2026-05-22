import os

import requests
import streamlit as st
from streamlit_autorefresh import st_autorefresh

LOCAL_AGENT_URL = os.getenv("LOCAL_AGENT_URL", "http://localhost:8001")
REMOTE_AGENT_URL = os.getenv("REMOTE_AGENT_URL", "http://localhost:8002")

st.set_page_config(page_title="A2A Travel Tutorial", layout="wide")
st.title("A2A 旅行代理店チュートリアル")
st.caption("プランナー（Local）とリサーチャー（Remote）が協力して旅程を作成します")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

st_autorefresh(interval=1000, key="log_poll")

col_chat, col_local, col_remote = st.columns(3)

with col_chat:
    st.subheader("チャット")
    user_input = st.text_area(
        "旅行の条件を入力",
        placeholder="例: 予算5万円で京都1泊2日",
        height=100,
    )
    if st.button("送信", type="primary"):
        if user_input.strip():
            try:
                resp = requests.post(
                    f"{LOCAL_AGENT_URL}/chat",
                    json={"message": user_input.strip()},
                    timeout=10,
                )
                st.session_state.chat_history.append(
                    {"role": "user", "content": user_input.strip()}
                )
                if resp.status_code == 202:
                    st.success("プランナーに依頼を送信しました")
                else:
                    st.warning(resp.text)
            except requests.RequestException as exc:
                st.error(f"Local Agent に接続できません: {exc}")
        else:
            st.warning("メッセージを入力してください")

    try:
        reply_resp = requests.get(f"{LOCAL_AGENT_URL}/reply", timeout=5)
        if reply_resp.ok:
            data = reply_resp.json()
            reply_text = data.get("reply")
            if reply_text and st.session_state.get("_last_reply") != reply_text:
                st.session_state._last_reply = reply_text
                st.session_state.chat_history.append(
                    {"role": "assistant", "content": reply_text}
                )
    except requests.RequestException:
        pass

    st.divider()
    st.markdown("**回答履歴**")
    for item in st.session_state.chat_history:
        if item["role"] == "user":
            st.markdown(f"**あなた:** {item['content']}")
        else:
            st.markdown(item["content"])

with col_local:
    st.subheader("Local Agent（プランナー）")
    try:
        logs = requests.get(f"{LOCAL_AGENT_URL}/logs", timeout=5).json().get("logs", [])
        st.markdown("\n\n".join(logs) if logs else "_待機中..._")
    except requests.RequestException as exc:
        st.error(f"ログ取得失敗: {exc}")

with col_remote:
    st.subheader("Remote Agent（リサーチャー）")
    try:
        logs = requests.get(f"{REMOTE_AGENT_URL}/logs", timeout=5).json().get("logs", [])
        st.markdown("\n\n".join(logs) if logs else "_待機中..._")
    except requests.RequestException as exc:
        st.error(f"ログ取得失敗: {exc}")
