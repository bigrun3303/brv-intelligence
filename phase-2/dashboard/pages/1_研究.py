from dotenv import load_dotenv; load_dotenv()
"""研究面板 — 异步触发 Pipeline + 手动轮询状态."""
import os
import requests
import streamlit as st

API = os.environ.get("BRV_API_URL", "http://localhost:8503")

st.title("🔍 研究面板")
st.caption("点击后立即创建后台任务；在本页或「工作流历史」查看 queued / running / done / failed 状态。")

domain = st.text_input("公司域名", placeholder="bonn-group.com", key="research_domain")

if "active_run_id" not in st.session_state:
    st.session_state.active_run_id = None
if "active_domain" not in st.session_state:
    st.session_state.active_domain = None

start_disabled = not domain.strip()
if st.button("🔍 开始研究", type="primary", key="start_research_button", disabled=start_disabled):
    try:
        response = requests.post(f"{API}/api/research", json={"domain": domain.strip()}, timeout=10)
        response.raise_for_status()
        body = response.json()
        if body.get("status") == "accepted":
            st.session_state.active_run_id = body["run_id"]
            st.session_state.active_domain = domain.strip()
            st.success(f"已创建后台研究任务：{body['run_id']}")
        else:
            st.warning(f"研究任务返回状态：{body.get('status')}")
    except Exception as exc:
        st.error(f"启动研究失败：{exc}")

if start_disabled:
    st.info("请输入域名后开始研究。")

st.divider()
st.subheader("📡 当前研究状态")

if not st.session_state.active_run_id:
    st.caption("暂无当前任务。启动研究后会显示 run_id 和阶段状态。")
else:
    st.write(f"Run ID：`{st.session_state.active_run_id}`")
    st.write(f"Domain：`{st.session_state.active_domain}`")
    if st.button("🔄 刷新状态", key="refresh_research_status"):
        st.session_state.refresh_requested = True

    try:
        runs_response = requests.get(f"{API}/api/runs", timeout=10)
        runs_response.raise_for_status()
        runs = [r for r in runs_response.json() if r.get("run_id") == st.session_state.active_run_id]
        if not runs:
            st.info("任务已创建，等待后端写入阶段状态。")
        else:
            status_order = {"queued": "⏳", "running": "🔄", "done": "✅", "failed": "❌"}
            done_count = len([r for r in runs if r.get("status") == "done"])
            failed_count = len([r for r in runs if r.get("status") == "failed"])
            running_count = len([r for r in runs if r.get("status") == "running"])
            st.metric("阶段进度", f"{done_count}/{len(runs)} done")
            if failed_count:
                st.error("部分阶段失败，请查看错误信息。")
            elif running_count:
                st.info("任务正在后台 running。可稍后点击刷新状态。")
            else:
                st.success("任务已进入 queued 或完成状态。")
            for item in runs:
                icon = status_order.get(item.get("status"), "•")
                st.write(f"{icon} **{item['stage']}** — `{item['status']}`")
                if item.get("summary"):
                    st.caption(item["summary"])
                if item.get("error_msg"):
                    st.error(item["error_msg"])
    except Exception as exc:
        st.error(f"加载状态失败：{exc}")

st.divider()
st.caption("💡 这个页面不自动刷新，避免 Streamlit 前端 DOM 在长请求和 rerun 中冲突。")
