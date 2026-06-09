from dotenv import load_dotenv; load_dotenv()
"""调查工作台 UI — Case / People / Email / Review queue."""
import os
import requests
import streamlit as st

API = os.environ.get("BRV_API_URL", "http://localhost:8503")

st.title("🧭 调查工作台")
st.caption("把 Case、People candidate、Evidence chain、Email candidate 变成可操作卡片和人工复核队列。")

case_id = st.text_input("Case ID", placeholder="例如：case_abc123def456")


def load_workbench(case_id: str):
    response = requests.get(f"{API}/api/cases/{case_id}/workbench", timeout=10)
    response.raise_for_status()
    return response.json()


def update_status(candidate_id: str, status: str):
    response = requests.put(
        f"{API}/api/candidates/{candidate_id}/status",
        json={"status": status},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def render_status_actions(candidate_id: str, key_prefix: str):
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        if st.button("✅ 支持", key=f"{key_prefix}_supported"):
            update_status(candidate_id, "supported")
            st.success("已标记为 supported，请点击浏览器刷新或重新输入 Case ID 查看最新队列。")
    with col_b:
        if st.button("⭐ 高置信", key=f"{key_prefix}_high"):
            update_status(candidate_id, "high_confidence")
            st.success("已标记为 high_confidence，请点击浏览器刷新或重新输入 Case ID 查看最新队列。")
    with col_c:
        if st.button("🚫 拒绝", key=f"{key_prefix}_rejected"):
            update_status(candidate_id, "rejected")
            st.warning("已标记为 rejected，请点击浏览器刷新或重新输入 Case ID 查看最新队列。")


def render_evidence_chain(evidence: list[dict], key_prefix: str):
    st.markdown("**证据链**")
    if not evidence:
        st.info("暂无证据。")
        return
    for index, item in enumerate(evidence):
        title = f"{item.get('tool_name')} · {item.get('evidence_type')}"
        with st.expander(title, expanded=False):
            if item.get("source_url"):
                st.write(f"来源：{item['source_url']}")
            if item.get("snippet"):
                st.write(item["snippet"])
            if item.get("signal"):
                st.caption(f"Signal: {item['signal']}")


if not case_id:
    st.info("输入 Case ID 后加载候选人卡片、邮箱推测卡片、证据链和人工复核队列。")
    st.stop()

try:
    data = load_workbench(case_id)
except Exception as exc:
    st.error(f"加载工作台失败：{exc}")
    st.stop()

case = data["case"]
st.subheader(f"Case: {case['domain']}")
st.caption(f"公司：{case.get('company_name') or '-'} ｜ 区域：{case.get('region') or '-'} ｜ 状态：{case.get('status')}")

metric_a, metric_b, metric_c = st.columns(3)
metric_a.metric("候选人", len(data["peopleCards"]))
metric_b.metric("邮箱候选", len(data["emailCards"]))
metric_c.metric("人工复核队列", len(data["reviewQueue"]))

st.divider()

left, right = st.columns([2, 1])
with left:
    st.subheader("👤 候选人卡片")
    if not data["peopleCards"]:
        st.info("暂无 People candidate。")
    for card in data["peopleCards"]:
        with st.container(border=True):
            st.markdown(f"### {card['name']}")
            st.caption(card.get("title") or "暂无职位线索")
            cols = st.columns(4)
            cols[0].metric("Confidence", f"{card['confidence']:.2f}")
            cols[1].metric("Source count", card["sourceCount"])
            cols[2].metric("Company affinity", f"{card['companyAffinity']:.2f}")
            cols[3].write(f"状态：`{card['status']}`")
            render_status_actions(card["candidate_id"], f"person_{card['candidate_id']}")
            render_evidence_chain(card["evidence"], f"evidence_{card['candidate_id']}")

    st.subheader("✉️ 邮箱推测卡片")
    if not data["emailCards"]:
        st.info("暂无 Email candidate。")
    for card in data["emailCards"]:
        with st.container(border=True):
            st.markdown(f"### {card['email']}")
            st.write(f"Pattern：`{card.get('pattern') or '-'}`")
            st.write(f"下一候选：`{card.get('nextCandidate') or '-'}`")
            st.progress(float(card.get("confidence") or 0))
            st.caption(f"状态：{card['status']}")
            if card["verificationSignals"]:
                st.write("验证信号：")
                st.write(card["verificationSignals"])
            if card["failureFeedback"]:
                st.warning("失败反馈：")
                st.write(card["failureFeedback"])
            render_status_actions(card["candidate_id"], f"email_{card['candidate_id']}")

with right:
    st.subheader("🧾 人工复核队列")
    if not data["reviewQueue"]:
        st.success("当前没有待复核候选。")
    for item in data["reviewQueue"]:
        with st.container(border=True):
            st.write(f"**{item['display_name']}**")
            st.caption(f"{item['entity_type']} ｜ confidence {item['confidence']:.2f}")
            render_status_actions(item["candidate_id"], f"review_{item['candidate_id']}")
