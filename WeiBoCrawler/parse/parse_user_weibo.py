import json
from datetime import datetime
from typing import List, Dict, Optional
import httpx
from ..request import get_body_response


def parse_user_weibo_json(response_text: str, *, client: Optional[httpx.Client] = None, fetch_full: bool = True) -> List[Dict]:
    """解析用户微博JSON响应（同步版本）

    Args:
        response_text (str): 响应文本
        client (Optional[httpx.Client]): HTTP客户端，用于获取完整内容
        fetch_full (bool): 是否获取完整内容，默认为True

    Returns:
        List[Dict]: 解析后的微博数据列表
    """
    try:
        data = json.loads(response_text)
        if 'data' not in data:
            return []

        weibo_list = data['data'].get('list', [])
        parsed_weibos = []

        for weibo in weibo_list:
            parsed_weibo = extract_weibo_info(weibo, client=client, fetch_full=fetch_full)
            if parsed_weibo:
                parsed_weibos.append(parsed_weibo)

        return parsed_weibos
    except json.JSONDecodeError as e:
        print(f"JSON解析错误: {e}")
        return []


async def parse_user_weibo_json_async(response_text: str, *, async_client: Optional[httpx.AsyncClient] = None, fetch_full: bool = True) -> List[Dict]:
    """解析用户微博JSON响应

    Args:
        response_text (str): 响应文本
        client (Optional[httpx.Client]): HTTP客户端，用于获取完整内容
        fetch_full (bool): 是否获取完整内容，默认为True
        async_client (Optional[httpx.AsyncClient]): 异步HTTP客户端，用于获取完整内容

    Returns:
        List[Dict]: 解析后的微博数据列表
    """
    try:
        data = json.loads(response_text)
        if 'data' not in data:
            return []

        weibo_list = data['data'].get('list', [])
        parsed_weibos = []

        for weibo in weibo_list:
            parsed_weibo = await extract_weibo_info_async(weibo, async_client=async_client, fetch_full=fetch_full)
            if parsed_weibo:
                parsed_weibos.append(parsed_weibo)

        return parsed_weibos
    except json.JSONDecodeError as e:
        print(f"JSON解析错误: {e}")
        return []


def fetch_full_weibo_content(weibo_id: str, *, client: Optional[httpx.Client] = None) -> Optional[str]:
    """获取单个微博的完整内容（同步版本）

    Args:
        weibo_id (str): 微博ID
        client (Optional[httpx.Client]): HTTP客户端，如果为None则创建新的

    Returns:
        Optional[str]: 完整内容，如果获取失败则返回None
    """
    try:
        if client:
            response = get_body_response(weibo_id, client=client)
        else:
            with httpx.Client() as new_client:
                response = get_body_response(weibo_id, client=new_client)

        if response.status_code == 200:
            data = response.json()
            if 'text' in data:
                return data['text']
        return None
    except Exception as e:
        print(f"获取微博 {weibo_id} 完整内容失败: {e}")
        return None


async def fetch_full_weibo_content_async(weibo_id: str, *, client: httpx.AsyncClient) -> Optional[str]:
    """获取单个微博的完整内容（异步版本）

    Args:
        weibo_id (str): 微博ID
        client (httpx.AsyncClient): 异步HTTP客户端

    Returns:
        Optional[str]: 完整内容，如果获取失败则返回None
    """
    try:
        from ..request import get_body_response_asyncio
        response = await get_body_response_asyncio(weibo_id, client=client)

        if response.status_code == 200:
            data = response.json()
            if 'text' in data:
                return data['text']
        return None
    except Exception as e:
        print(f"获取微博 {weibo_id} 完整内容失败: {e}")
        return None

async def extract_weibo_info_async(weibo: Dict, *, async_client: httpx.AsyncClient, fetch_full: bool = True) -> Optional[Dict]:
    """异步提取微博关键信息

    Args:
        weibo (Dict): 原始微博数据
        async_client (httpx.AsyncClient): 异步HTTP客户端
        fetch_full (bool): 是否获取完整内容，默认为True

    Returns:
        Optional[Dict]: 提取后的微博信息
    """
    try:
        # 基础信息
        user_info = weibo.get('user', {})
        user_id = user_info.get('id', '')
        user_name = user_info.get('screen_name', '')

        # 微博信息
        weibo_id = weibo.get('id', '')
        text = weibo.get('text', '')

        # 检查是否为截断内容，如果是则获取完整内容
        if fetch_full and text and '\u003cspan class="expand"\u003e' in text and async_client:
            print(f"检测到微博 {weibo_id} 内容被截断，正在获取完整内容...")
            try:
                full_text = await fetch_full_weibo_content_async(weibo_id, client=async_client)
                if full_text:
                    text = full_text
                    print(f"成功获取微博 {weibo_id} 的完整内容")
                else:
                    print(f"无法获取微博 {weibo_id} 的完整内容，使用截断版本")
            except Exception as e:
                print(f"获取完整内容失败: {e}，使用截断版本")

        created_at = weibo.get('created_at', '')

        # 转换时间格式
        if created_at:
            try:
                # 处理不同格式的时间字符串
                if '分钟前' in created_at or '小时前' in created_at:
                    created_at = datetime.now().strftime('%Y-%m-%d')
                elif '昨天' in created_at:
                    from datetime import timedelta
                    created_at = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
                elif len(created_at) == 5:  # MM-DD format
                    created_at = f"{datetime.now().year}-{created_at}"
                elif len(created_at) == 10:  # YYYY-MM-DD format
                    pass  # Already in correct format
                else:
                    # Try to parse as datetime
                    dt = datetime.strptime(created_at, '%a %b %d %H:%M:%S %z %Y')
                    created_at = dt.strftime('%Y-%m-%d')
            except:
                created_at = datetime.now().strftime('%Y-%m-%d')

        # 提取完整的微博信息
        return {
            "user_id": user_id,
            "id": weibo_id,
            "text": text,
            "created_at": created_at,
            "user_name": user_name,
            "raw_data": weibo  # 保存原始数据以备后用
        }
    except Exception as e:
        print(f"提取微博信息时出错: {e}")
        return None

def extract_weibo_info(weibo: Dict, *, client: Optional[httpx.Client] = None, fetch_full: bool = True) -> Optional[Dict]:
    """提取微博关键信息

    Args:
        weibo (Dict): 原始微博数据
        client (Optional[httpx.Client]): HTTP客户端，用于获取完整内容
        fetch_full (bool): 是否获取完整内容，默认为True

    Returns:
        Optional[Dict]: 提取后的微博信息
    """
    try:
        # 基础信息
        user_info = weibo.get('user', {})
        user_id = user_info.get('id', '')
        user_name = user_info.get('screen_name', '')

        # 微博信息
        weibo_id = weibo.get('id', '')
        text = weibo.get('text', '')

        # 检查是否为截断内容，如果是则获取完整内容
        if fetch_full and text and '\u003cspan class="expand"\u003e' in text and client:
            print(f"检测到微博 {weibo_id} 内容被截断，正在获取完整内容...")
            # 根据客户端类型选择合适的获取方式
            if isinstance(client, httpx.AsyncClient):
                # 异步客户端 - 跳过完整内容获取，避免协程问题
                print(f"跳过微博 {weibo_id} 完整内容获取（异步客户端）")
            else:
                # 同步客户端 - 正常获取完整内容
                full_text = fetch_full_weibo_content(weibo_id, client=client)
                if full_text:
                    text = full_text
                    print(f"成功获取微博 {weibo_id} 的完整内容")
                else:
                    print(f"无法获取微博 {weibo_id} 的完整内容，使用截断版本")

        created_at = weibo.get('created_at', '')

        # 转换时间格式
        if created_at:
            try:
                # 处理不同格式的时间字符串
                if '分钟前' in created_at or '小时前' in created_at:
                    created_at = datetime.now().strftime('%Y-%m-%d')
                elif '昨天' in created_at:
                    from datetime import timedelta
                    created_at = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
                elif len(created_at) == 5:  # MM-DD format
                    created_at = f"{datetime.now().year}-{created_at}"
                elif len(created_at) == 10:  # YYYY-MM-DD format
                    pass  # Already in correct format
                else:
                    # Try to parse as datetime
                    dt = datetime.strptime(created_at, '%a %b %d %H:%M:%S %z %Y')
                    created_at = dt.strftime('%Y-%m-%d')
            except:
                created_at = datetime.now().strftime('%Y-%m-%d')

        # 提取完整的微博信息
        return {
            "user_id": user_id,
            "id": weibo_id,
            "text": text,
            "created_at": created_at,
            "user_name": user_name,
            "raw_data": weibo  # 保存原始数据以备后用
        }
    except Exception as e:
        print(f"提取微博信息时出错: {e}")
        return None


def get_next_since_id(response_text: str) -> Optional[str]:
    """获取下一页的since_id

    Args:
        response_text (str): 响应文本

    Returns:
        Optional[str]: 下一页的since_id，如果没有更多数据则返回None
    """
    try:
        data = json.loads(response_text)
        return data.get('data', {}).get('since_id')
    except:
        return None


def has_more_pages(response_text: str) -> bool:
    """检查是否还有更多页面

    Args:
        response_text (str): 响应文本

    Returns:
        bool: 是否还有更多页面
    """
    try:
        data = json.loads(response_text)
        return data.get('data', {}).get('since_id') is not None
    except:
        return False