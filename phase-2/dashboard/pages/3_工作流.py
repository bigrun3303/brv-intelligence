from dotenv import load_dotenv; load_dotenv()
"""工作流历史面板 — 查看每次研究的完整运行记录."""
import streamlit as st
import os
import requests
from collections import defaultdict

API = os.environ.get("BRV_API_URL", "http://localhost:8503")

st.title("📊 工作流历史")

try:
    r = requests.get(f"{API}/api/runs")
    runs = r.json()
    if not runs:
        st.info("暂无工作流记录。在「研究面板」中开始一次研究后记录将显示在此。")
    else:
        grouped = defaultdict(list)
        for run in runs:
            grouped[run["run_id"]].append(run)
        
        for run_id, stages in list(grouped.items())[:20]:
            domain = stages[0]["domain"]
            statuses = [s["status"] for s in stages]
            done_count = statuses.count("done")
            fail_count = statuses.count("failed")
            running_count = statuses.count("running")
            
            icon = "✅" if fail_count == 0 and running_count == 0 else ("🔄" if running_count > 0 else "❌")
            with st.expander(f"{icon} {domain} — {run_id} ({done_count}/{len(stages)} stages)"):
                for s in stages:
                    stage_icon = {"done":"✅","failed":"❌","running":"🔄"}.get(s["status"],"⏳")
                    st.write(f"{stage_icon} **{s['stage']}**: {s['status']}")
                    if s.get("summary"):
                        st.caption(f"  {s['summary']}")
                    if s.get("error_msg"):
                        st.error(f"  {s['error_msg']}")
                    if s.get("started_at") and s.get("finished_at"):
                        st.caption(f"  {s['started_at'][:19]} → {s['finished_at'][:19]}")
except Exception as e:
    st.error(f"加载失败: {e}")

st.caption("需要刷新时请使用浏览器刷新按钮，避免自动 rerun 与长任务状态更新冲突。")
