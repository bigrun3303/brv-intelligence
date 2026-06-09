from dotenv import load_dotenv; load_dotenv()
"""数据库管理面板 — 查看/编辑/标记/导出."""
import streamlit as st
import os
import requests
import pandas as pd

API = os.environ.get("BRV_API_URL", "http://localhost:8503")

# Pre-initialize shared variables to prevent NameError across tabs
companies = []
company_map = {}

st.title("🗄️ 数据库管理")

tab1, tab2, tab3 = st.tabs(["🏢 公司", "📧 联系方式", "👤 人员"])

# === Companies Tab ===
with tab1:
    st.subheader("公司列表")
    try:
        r = requests.get(f"{API}/api/companies")
        companies = r.json()
        if companies:
            df = pd.DataFrame(companies)
            edited = st.data_editor(
                df[["id","domain","name","status"]],
                column_config={
                    "status": st.column_config.SelectboxColumn(
                        "状态", options=["pending","contacted","verified","invalid","high_value"]
                    )
                },
                key="company_editor"
            )
            if st.button("💾 保存修改", type="primary", key="save_companies"):
                for idx, row in edited.iterrows():
                    orig = df.iloc[idx]
                    if row["status"] != orig["status"]:
                        requests.put(f"{API}/api/companies/{row['id']}", json={"status": row["status"]})
                st.success("已保存")
            
            r_csv = requests.get(f"{API}/api/export/companies")
            st.download_button("📥 导出 CSV", r_csv.text, "brv_companies.csv", "text/csv", key="dl_companies")
            
            if st.checkbox("⚠️ 启用删除模式", key="delete_mode"):
                cid = st.number_input("输入要删除的公司 ID", min_value=1, step=1, key="del_cid")
                if st.button("🗑️ 确认删除", type="secondary", key="confirm_del"):
                    r = requests.delete(f"{API}/api/companies/{cid}")
                    if r.status_code == 200:
                        st.success(f"已删除 #{cid}，请使用浏览器刷新查看最新列表")
                    else:
                        st.error(f"删除失败: {r.status_code}")
        else:
            st.info("暂无数据")
    except Exception as e:
        st.error(f"API 连接失败: {e}")

# === Contacts Tab ===
with tab2:
    st.subheader("联系方式")
    try:
        if companies:
            company_map = {c['domain']: c['id'] for c in companies}
            domain = st.selectbox("选择公司", list(company_map.keys()), key="contact_company")
            if domain:
                r_ct = requests.get(f"{API}/api/companies/{company_map[domain]}/contacts")
                contacts = r_ct.json()
                if contacts:
                    df2 = pd.DataFrame(contacts)
                    edited2 = st.data_editor(
                        df2[["id","type","value","verification_status"]],
                        column_config={
                            "verification_status": st.column_config.SelectboxColumn(
                                "验证状态",
                                options=["raw","candidate","mx_verified","holehe_verified","verified","invalid"]
                            )
                        },
                        key="contact_editor"
                    )
                    if st.button("💾 保存联系方式", key="save_contacts"):
                        for idx, row in edited2.iterrows():
                            orig = df2.iloc[idx]
                            if row["verification_status"] != orig["verification_status"]:
                                requests.put(f"{API}/api/contacts/{row['id']}", json={"verification_status": row["verification_status"]})
                        st.success("已保存")
                else:
                    st.info("暂无联系方式")
    except Exception as e:
        st.error(f"加载失败: {e}")

# === People Tab ===
with tab3:
    st.subheader("人员")
    try:
        if companies:
            domain = st.selectbox("选择公司", list(company_map.keys()), key="people_company")
            if domain:
                r_pp = requests.get(f"{API}/api/companies/{company_map[domain]}/people")
                people = r_pp.json()
                if people:
                    st.dataframe(pd.DataFrame(people), use_container_width=True)
                else:
                    st.info("暂无人员数据")
    except Exception as e:
        st.error(f"加载失败: {e}")
