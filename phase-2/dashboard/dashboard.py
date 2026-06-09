from dotenv import load_dotenv; load_dotenv()
"""BRV Intelligence Dashboard — Multipage Home."""
import streamlit as st
st.set_page_config(page_title="BRV Intelligence", page_icon="🔍", layout="wide")
st.title("🔍 BRV Intelligence Dashboard")
st.caption("FastAPI Backend + Streamlit Frontend — Phase G")
st.markdown("""
### 📋 页面导航
- **1_研究** → 输入域名，Pipeline 爬取分析
- **2_数据库** → 查看/编辑/标记/导出所有数据
- **3_工作流** → 查看每次研究的历史记录
""")
st.info("使用左侧边栏切换页面 ↑")
