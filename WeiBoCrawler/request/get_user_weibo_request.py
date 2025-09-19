import httpx
from datetime import datetime
from typing import Optional
from .util import request_headers
from ..util import cookies_config


def build_user_weibo_params(uid: str, page: int, since_id: Optional[str] = None) -> tuple:
    """构建用户微博列表参数

    Args:
        uid (str): 用户ID
        page (int): 页码
        since_id (Optional[str], optional): 用于分页的since_id. Defaults to None.

    Returns:
        tuple: (url, params, headers)
    """
    headers = request_headers.body_headers.copy()  # 复制一份，避免修改原始配置

    # 更新XSRF-TOKEN从cookies
    if hasattr(cookies_config, 'cookies') and 'XSRF-TOKEN' in cookies_config.cookies:
        headers['x-xsrf-token'] = cookies_config.cookies['XSRF-TOKEN']
    elif hasattr(cookies_config, 'cookies') and 'X-CSRF-TOKEN' in cookies_config.cookies:
        headers['x-xsrf-token'] = cookies_config.cookies['X-CSRF-TOKEN']

    # 更新referer
    headers['referer'] = f"https://weibo.com/u/{uid}"

    url = "https://weibo.com/ajax/statuses/mymblog"
    params = {
        "uid": uid,
        "page": page,
        "feature": "0",  # 全部微博
        "locale": "zh-CN",
        "is_get_longtext": "1",  # 获取长微博全文
        "is_text_expand": "1"   # 展开被截断的文本
    }

    if since_id:
        params["since_id"] = since_id

    return url, params, headers


def build_user_weibo_params_by_time(uid: str, page: int, start_time: Optional[datetime] = None, end_time: Optional[datetime] = None) -> tuple:
    """构建用户微博列表参数（按时间筛选）

    Args:
        uid (str): 用户ID
        page (int): 页码
        start_time (Optional[datetime], optional): 起始时间. Defaults to None.
        end_time (Optional[datetime], optional): 结束时间. Defaults to None.

    Returns:
        tuple: (url, params, headers)
    """
    headers = request_headers.body_headers.copy()  # 复制一份，避免修改原始配置

    # 更新XSRF-TOKEN从cookies
    if hasattr(cookies_config, 'cookies') and 'XSRF-TOKEN' in cookies_config.cookies:
        headers['x-xsrf-token'] = cookies_config.cookies['XSRF-TOKEN']
    elif hasattr(cookies_config, 'cookies') and 'X-CSRF-TOKEN' in cookies_config.cookies:
        headers['x-xsrf-token'] = cookies_config.cookies['X-CSRF-TOKEN']

    # 更新referer
    headers['referer'] = f"https://weibo.com/u/{uid}"

    url = "https://weibo.com/ajax/statuses/mymblog"
    params = {
        "uid": uid,
        "page": page,
        "feature": "0",  # 全部微博
        "locale": "zh-CN",
        "is_get_longtext": "1",  # 获取长微博全文
        "is_text_expand": "1"   # 展开被截断的文本
    }

    # 添加时间筛选参数
    if start_time:
        params["start_time"] = int(start_time.timestamp())
    if end_time:
        params["end_time"] = int(end_time.timestamp())

    return url, params, headers


def get_user_weibo_response(uid: str, page: int, *, client: httpx.Client, since_id: Optional[str] = None,
                           start_time: Optional[datetime] = None, end_time: Optional[datetime] = None) -> httpx.Response:
    """获取用户微博列表响应

    Args:
        uid (str): 用户ID
        page (int): 页码
        client (httpx.Client): 客户端
        since_id (Optional[str], optional): 用于分页的since_id. Defaults to None.
        start_time (Optional[datetime], optional): 起始时间. Defaults to None.
        end_time (Optional[datetime], optional): 结束时间. Defaults to None.

    Returns:
        httpx.Response: 返回用户微博列表响应
    """
    if start_time or end_time:
        url, params, headers = build_user_weibo_params_by_time(uid, page, start_time, end_time)
    else:
        url, params, headers = build_user_weibo_params(uid, page, since_id)

    response = client.get(url, params=params, headers=headers)
    return response


async def get_user_weibo_response_asyncio(uid: str, page: int, *, client: httpx.AsyncClient, since_id: Optional[str] = None,
                                         start_time: Optional[datetime] = None, end_time: Optional[datetime] = None) -> httpx.Response:
    """获取用户微博列表响应（异步）

    Args:
        uid (str): 用户ID
        page (int): 页码
        client (httpx.AsyncClient): 异步客户端
        since_id (Optional[str], optional): 用于分页的since_id. Defaults to None.
        start_time (Optional[datetime], optional): 起始时间. Defaults to None.
        end_time (Optional[datetime], optional): 结束时间. Defaults to None.

    Returns:
        httpx.Response: 返回用户微博列表响应
    """
    if start_time or end_time:
        url, params, headers = build_user_weibo_params_by_time(uid, page, start_time, end_time)
    else:
        url, params, headers = build_user_weibo_params(uid, page, since_id)

    response = await client.get(url, params=params, headers=headers)
    return response