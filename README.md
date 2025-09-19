# WeiboCrawler

一个强大的基于Python的微博数据爬取工具，专为学术研究设计。具有异步爬取引擎、Streamlit Web界面和SQL数据库存储功能。

## 🍴 项目来源

本项目fork自 [https://github.com/zhouyi207/WeiBoCrawler](https://github.com/zhouyi207/WeiBoCrawler)，根据需求增添了**下载具体微博用户全部微博**的功能。授权与原项目一致。

## 🌟 新增功能

### 用户微博下载功能
- **完整用户时间线**: 支持下载指定用户的全部微博数据
- **动态分页处理**: 使用since_id动态分页，避免静态页码限制
- **进度保存恢复**: 自动保存下载进度，支持断点续传
- **时间范围筛选**: 可按时间范围筛选用户微博
- **JSON/数据库导出**: 支持JSON文件或数据库存储
- **并发处理**: 异步处理提高下载效率

### 数据过滤工具
- **字段提取**: 自动提取text和created_at字段
- **数据简化**: 生成简洁的JSON格式便于分析

## 🌟 原有功能

### 核心能力
- **多类型数据采集**: 支持微博帖子、详情页、多级评论爬取
- **异步处理**: 高性能异步爬取，支持并发请求
- **高级搜索**: 支持关键词、话题标签和高级筛选
- **时间范围筛选**: 基于时间的定向数据采集
- **进度恢复**: 大任务自动保存和恢复功能

### 数据存储选项
- **数据库存储**: SQLite/SQL数据库集成，使用SQLAlchemy ORM
- **JSON导出**: 直接导出JSON文件用于数据分析
- **数据验证**: 使用Pydantic模型确保数据完整性

### 用户界面
- **Web仪表板**: 基于Streamlit的直观Web界面
- **Cookie管理**: 通过二维码扫描自动获取微博Cookie
- **实时进度**: 实时进度跟踪和状态更新
- **中文界面**: 全中文操作界面

## 🏗️ 系统架构

```
WeiBoCrawler/
├── WeiBoCrawler/           # 核心爬取引擎
│   ├── database/          # 数据库模型和操作
│   ├── pack/              # 数据下载编排
│   │   ├── get_user_weibo_data.py  # 新增：用户微博下载
│   │   └── ...
│   ├── parse/             # HTML/JSON解析工具
│   ├── request/           # HTTP请求处理
│   └── util/              # 工具函数
├── web/                   # Streamlit Web界面
│   ├── web_pages/         # UI组件
│   │   ├── search/        # 搜索功能
│   │   ├── query/         # 数据库查询界面
│   │   └── Cookie/        # Cookie管理
│   └── main.py            # Web应用入口
└── filter_weibos.py       # 数据过滤工具
```

### 关键组件
- **BaseDownloader**: 所有数据下载器的抽象基类
- **异步优先设计**: 使用asyncio构建并发操作
- **配置驱动**: 基于TOML的配置系统
- **模块化架构**: 清晰的关注点分离

## 🚀 快速开始

### 环境要求
- Python 3.8+
- uv包管理器（推荐）或pip

### 安装步骤

1. **克隆仓库**
```bash
git clone https://github.com/your-username/WeiboCrawler.git
cd WeiboCrawler
```

2. **安装依赖**
```bash
# 使用uv（推荐）
uv pip install -r requirements.txt

# 或使用pip
pip install -r requirements.txt
```

3. **配置Cookie**
- 运行Web界面并导航到Cookie管理
- 扫描二维码获取微博Cookie
- Cookie将自动保存到`config.toml`

4. **启动Web界面**
```bash
streamlit run web/main.py
```

### 基本用法

#### Web界面
1. 浏览器打开 `http://localhost:8501`
2. 使用Cookie管理进行身份验证
3. 选择爬取模式：
   - **列表搜索**: 搜索并爬取微博帖子
   - **用户时间线**: 下载特定用户的全部微博
   - **评论**: 爬取一级和二级评论
   - **SQL查询**: 查询已收集的数据

#### 命令行用户微博下载
```python
from WeiBoCrawler.pack import get_user_weibo_data

# 下载用户时间线
data = get_user_weibo_data(
    uid="7519797263",
    table_name="user_weibo_data",
    storage_type="json",
    json_file_path="user_weibo.json"
)
```

#### 数据过滤
使用附带的工具过滤数据：
```bash
python filter_weibos.py
```

## 📊 数据结构

### 微博帖子数据
```json
{
  "user_id": 7519797263,
  "id": 5153531691275216,
  "text": "帖子内容（含HTML格式）",
  "created_at": "2025-04-09",
  "user_name": "用户名"
}
```

### 数据库模式
- **列表数据**: 微博搜索结果和基本帖子信息
- **详情数据**: 详细帖子内容和元数据
- **评论数据**: 一级和二级评论及用户信息
- **用户时间线**: 完整用户帖子历史

## ⚙️ 配置

### Cookie配置 (`config.toml`)
```toml
[cookies]
SCF = "your_scf_cookie"
SUB = "your_sub_cookie"
SUBP = "your_subp_cookie"
XSRF-TOKEN = "your_xsrf_token"
# ... 其他cookie
```

### 请求配置 (`request.toml`)
- 不同请求类型的自定义头信息
- 超时和重试设置
- 用户代理和浏览器指纹识别

## 🔧 开发指南

### 项目结构
```
WeiBoCrawler/
├── WeiBoCrawler/          # 核心包
│   ├── pack/              # 数据下载器
│   │   ├── BaseDownloader.py
│   │   ├── get_list_data.py
│   │   ├── get_user_weibo_data.py  # 新增：用户时间线功能
│   │   └── ...
│   ├── request/           # HTTP请求处理器
│   ├── parse/             # 数据解析器
│   ├── database/          # 数据库操作
│   └── util/              # 工具函数
├── web/                   # Streamlit界面
└── filter_weibos.py      # 数据过滤工具
```

### 主要特性
- **异步处理**: 并发请求处理
- **进度跟踪**: 实时进度更新
- **错误恢复**: 自动重试和错误处理
- **数据验证**: 使用Pydantic模型确保数据完整性
- **模块化设计**: 易于扩展和维护

### 添加新功能
1. 在`WeiBoCrawler/pack/`中创建新的下载器
2. 继承`BaseDownloader`
3. 实现必需的方法
4. 在`web/web_pages/`中添加Web界面

## 💡 新增功能详解

### 用户微博下载器 (UserWeiboDownloader)
- **动态分页**: 使用since_id进行动态分页，而非固定页码
- **智能进度**: 实时显示已获取的微博数量
- **错误处理**: 完善的异常处理和重试机制
- **内容完整**: 自动获取被截断的长微博完整内容
- **灵活存储**: 支持数据库和JSON两种存储方式

### 数据过滤脚本
- **字段提取**: 从完整数据中提取text和created_at字段
- **格式简化**: 生成简洁的JSON格式便于后续分析
- **批量处理**: 支持大文件的批量处理

## 📝 注意事项

### 微博API限制
- 高级搜索有10年日期范围限制
- 所有请求都受速率限制
- 需要Cookie认证才能访问
- 部分内容可能被截断，需要获取完整内容

### 学术使用
本工具专为学术研究设计，请：
- 遵守微博服务条款
- 遵守数据保护法规
- 负责任和道德地使用
- 考虑速率限制以避免服务器过载

### 新增功能使用建议
- **用户微博下载**: 适合收集特定用户的完整发帖历史
- **数据过滤**: 适合提取关键信息用于文本分析
- **进度保存**: 建议用于大用户的长时间下载任务

## 🤝 贡献

1. Fork 仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m '添加新功能'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

## 🐛 问题报告

请使用GitHub Issues报告错误或请求功能。包括：
- 重现问题的步骤
- 预期与实际情况
- 错误信息和堆栈跟踪
- 系统信息（操作系统、Python版本等）

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件。

## ⚠️ 免责声明

本工具仅供教育和研究目的。用户需遵守适用的法律法规。作者不对本工具的任何滥用负责。

## 🙏 致谢

感谢原项目 [zhouyi207/WeiBoCrawler](https://github.com/zhouyi207/WeiBoCrawler) 提供的基础框架和功能。

## 📚 参考资料

- [Streamlit 文档](https://docs.streamlit.io/)
- [HTTPX 文档](https://www.python-httpx.org/)
- [SQLAlchemy 文档](https://docs.sqlalchemy.org/)
- [Pydantic 文档](https://docs.pydantic.dev/)

---

**⭐ 如果您觉得这个项目有用，请考虑在GitHub上给它一个星标！**