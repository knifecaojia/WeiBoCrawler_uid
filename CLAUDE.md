# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

WeiBoCrawler is a Python-based web scraping tool for collecting Weibo (Chinese social media) data for academic research. It features an asynchronous scraping engine with a Streamlit web interface and SQL database storage.

## Common Development Commands

### Environment Setup
```bash
# Install dependencies using uv package manager
uv pip install -r requirements.txt

# Run the Streamlit web interface
streamlit run web/main.py
```

### Running Components
```bash
# Start the web interface (main entry point)
streamlit run web/main.py

# No test commands available - project lacks testing infrastructure
# No linting commands configured - project lacks code quality tools
```

## Architecture Overview

### Core Architecture
The project follows a layered architecture with clear separation of concerns:

1. **Request Layer** (`WeiBoCrawler/request/`): Handles HTTP requests using httpx with asyncio
2. **Parsing Layer** (`WeiBoCrawler/parse/`): HTML parsing using parsel (CSS/XPath selectors)
3. **Data Processing** (`WeiBoCrawler/pack/`): Downloaders that orchestrate requests and parsing
4. **Database Layer** (`WeiBoCrawler/database/`): SQLAlchemy-based with both sync/async support
5. **Web Interface** (`web/`): Streamlit multi-page application with Chinese UI

### Key Design Patterns
- **BaseDownloader Pattern**: Abstract base class for all data downloaders in `WeiBoCrawler/pack/BaseDownloader.py`
- **Async-First**: Uses asyncio throughout for concurrent scraping operations
- **Configuration-Driven**: TOML-based configuration (`config.toml`, `request.toml`)
- **Cookie Management**: Automated cookie acquisition via QR code scanning

### Data Flow
1. User configures search parameters in Streamlit interface
2. Request layer constructs HTTP requests with proper headers/cookies
3. Data processing layer coordinates requests and parsing
4. Parsed data is validated using Pydantic models
5. Results stored in SQL database (default: SQLite)

### Important Implementation Details
- **Chinese Language**: All UI and many comments are in Chinese
- **Weibo-Specific**: Hardcoded to Weibo's HTML structure and API patterns
- **Cookie Dependency**: Requires valid Weibo cookies (auto-acquired via QR code)
- **Date Restrictions**: Weibo's advanced search has 10-year date range limitation
- **No Testing Infrastructure**: Project lacks tests, test commands, or testing framework setup

### Database Schema
Uses SQLAlchemy with models defined in `WeiBoCrawler/database/sql_record.py`. Supports multiple data types:
- Weibo posts (list data)
- Detailed post content
- First-level comments
- Second-level comments
- User-specific Weibo posts (new feature)

### New Features Added
**User Weibo Download**: Added functionality to download all Weibo posts from a specific user UID:
- **New Module**: `WeiBoCrawler/pack/get_user_weibo_data.py` - UserWeiboDownloader class
- **New Request Module**: `WeiBoCrawler/request/get_user_weibo_request.py` - API calls for user timeline
- **New Parser**: `WeiBoCrawler/parse/parse_user_weibo.py` - JSON response parser
- **Web Interface**: `web/web_pages/搜索/用户微博下载.py` - Streamlit UI page
- **Features**: Time range selection, database/JSON storage options, progress recovery
- **Data Format**: Returns user_id, id, text, created_at, user_name for each Weibo post

### Configuration Files
- `config.toml`: Database path and cookie settings
- `request.toml`: HTTP request configuration (headers, timeouts, retry settings)