import streamlit as st
from datetime import date, datetime
from util import get_user_weibo_data, db, BodyRecord, process_list_documents
import json
import os

st.header("用户微博下载")

# 创建输入列
cols = st.columns([2, 2, 2, 2, 2, 2], vertical_alignment="bottom")

# 用户ID输入
cols[0].text_input("用户UID", value="7519797263", key="user_uid")

# 存储配置 - 默认选择JSON文件
cols[1].selectbox("存储类型", options=["JSON文件", "数据库"], index=0, key="storage_type")

# 根据存储类型显示相应的输入框（使用on_change回调来避免session_state问题）
if "storage_type" in st.session_state and st.session_state["storage_type"] == "JSON文件":
    default_filename = f"user_{st.session_state.get('user_uid', '7519797263')}_weibo.json"
    cols[2].text_input("JSON文件名", value=default_filename, key="json_filename")
else:
    cols[2].text_input("数据表名", value="user_weibo", key="table_name")

# 时间范围选择
cols[3].date_input("开始日期", value=date(year=2001, month=1, day=1),
                   min_value=date(year=2001, month=1, day=1),  # 修改为2001年
                   max_value=date.today(),
                   key="start_date")

cols[4].date_input("结束日期", value=date.today(),
                   min_value=date(year=2009, month=8, day=16),
                   max_value=date.today(),
                   key="end_date")

# 下载按钮
cols[5].button("开始下载", type="primary", key="download_button")

# 高级选项
with st.expander("高级选项"):
    adv_cols = st.columns(3)
    adv_cols[0].number_input("并发数", min_value=1, max_value=200, value=1, key="concurrency")
    adv_cols[1].checkbox("显示详细日志", value=False, key="show_logs")
    adv_cols[2].checkbox("清理历史进度", value=False, key="clean_progress")

# 进度显示区域
progress_container = st.container()

# 结果展示区域
result_container = st.container()

if "download_button" in st.session_state and st.session_state["download_button"]:
    # 验证输入
    if not st.session_state.get("user_uid", ""):
        st.error("用户UID不能为空")
    elif st.session_state.get("storage_type") == "数据库" and not st.session_state.get("table_name", ""):
        st.error("数据表名不能为空")
    elif st.session_state.get("storage_type") == "JSON文件" and not st.session_state.get("json_filename", ""):
        st.error("JSON文件名不能为空")
    else:
        try:
            # 清理进度（如果用户选择）
            if st.session_state.get("clean_progress", False):
                progress_file = f"progress_{st.session_state.get('user_uid', '7519797263')}.json"
                if os.path.exists(progress_file):
                    os.remove(progress_file)
                    st.info("已清理历史进度文件")

            # 转换存储类型
            storage_type = "database" if st.session_state.get("storage_type") == "数据库" else "json"

            # 转换日期为datetime对象
            start_date = datetime.combine(st.session_state.get("start_date"), datetime.min.time())
            end_date = datetime.combine(st.session_state.get("end_date"), datetime.max.time())

            # 设置存储参数
            table_name = st.session_state.get("table_name") if storage_type == "database" else st.session_state.get("json_filename")

            # 显示进度条
            with progress_container:
                with st.spinner(f"正在下载用户 {st.session_state.get('user_uid')} 的微博数据..."):
                    st.info(f"存储类型: {st.session_state.get('storage_type')}")
                    st.info(f"时间范围: {start_date.date()} 到 {end_date.date()}")

                    # 执行下载
                    weibo_data = get_user_weibo_data(
                        uid=st.session_state.get("user_uid"),
                        table_name=table_name,
                        start_date=start_date,
                        end_date=end_date,
                        storage_type=storage_type,
                        json_file_path=st.session_state.get("json_filename") if storage_type == "json" else None
                    )

            # 显示结果
            with result_container:
                st.success(f"下载完成！共获取 {len(weibo_data)} 条微博数据")

                # 显示数据预览
                if weibo_data:
                    st.subheader("数据预览")

                    # 转换为DataFrame格式显示
                    preview_data = []
                    for weibo in weibo_data[:10]:  # 显示前10条
                        preview_data.append({
                            "微博ID": weibo.get("id", ""),
                            "用户ID": weibo.get("user_id", ""),
                            "用户昵称": weibo.get("user_name", ""),
                            "发布时间": weibo.get("created_at", ""),
                            "微博内容": weibo.get("text", "")[:100] + "..." if len(weibo.get("text", "")) > 100 else weibo.get("text", "")
                        })

                    st.dataframe(preview_data)

                    # 存储结果信息到session state
                    st.session_state["weibo_data"] = weibo_data
                    st.session_state["download_completed"] = True

                    # 根据存储类型显示不同的信息
                    if storage_type == "json":
                        json_path = st.session_state.get("json_filename")
                        if json_path and os.path.exists(json_path):
                            file_size = os.path.getsize(json_path)
                            st.info(f"JSON文件已保存: {json_path} (大小: {file_size:,} 字节)")

                            # 提供下载链接
                            with open(json_path, 'rb') as f:
                                st.download_button(
                                    label="下载JSON文件",
                                    data=f,
                                    file_name=os.path.basename(json_path),
                                    mime="application/json"
                                )
                    else:
                        st.info(f"数据已保存到数据库表: {table_name}")

                        # 显示数据库中的统计信息
                        try:
                            records = db.sync_get_records_by_search_for(BodyRecord, table_name)
                            st.info(f"数据库中共有 {len(records)} 条记录")
                        except Exception as e:
                            st.warning(f"无法获取数据库统计信息: {e}")

        except Exception as e:
            st.error(f"下载过程中出现错误: {str(e)}")
            if st.session_state.get("show_logs", False):
                st.exception(e)

# 如果已有下载结果，显示完整数据
if "download_completed" in st.session_state and st.session_state["download_completed"]:
    if st.checkbox("显示完整数据"):
        if "weibo_data" in st.session_state:
            all_data = []
            for weibo in st.session_state["weibo_data"]:
                all_data.append({
                    "微博ID": weibo.get("id", ""),
                    "用户ID": weibo.get("user_id", ""),
                    "用户昵称": weibo.get("user_name", ""),
                    "发布时间": weibo.get("created_at", ""),
                    "微博内容": weibo.get("text", "")
                })

            st.dataframe(all_data)

            # 导出功能
            if st.button("导出为CSV"):
                import pandas as pd
                df = pd.DataFrame(all_data)
                csv = df.to_csv(index=False)
                st.download_button(
                    label="下载CSV文件",
                    data=csv,
                    file_name=f"user_{st.session_state.get('user_uid', '7519797263')}_weibo.csv",
                    mime="text/csv"
                )

# 帮助信息
with st.expander("使用说明"):
    st.markdown("""
    ### 功能说明
    本功能可以下载指定用户的全部微博正文数据，支持时间范围筛选和多种存储方式。

    ### 参数说明
    - **用户UID**: 微博用户的数字ID，例如：1669879400
    - **存储类型**:
        - 数据库：保存到SQLite数据库
        - JSON文件：保存为JSON格式文件
    - **时间范围**: 选择要下载的微博发布时间范围
    - **数据表名/JSON文件名**: 设置保存的文件名或表名

    ### 进度恢复
    系统会自动保存下载进度，如果中断了可以重新开始，会从上次的位置继续下载。

    ### 输出格式
    每条微博包含以下信息：
    - 微博ID
    - 用户ID
    - 用户昵称
    - 微博正文
    - 发布时间
    """)