import json
import asyncio
from datetime import datetime
from typing import Literal, Optional, Any, List, Dict
import httpx
from ..util import CustomProgress, retry_timeout_decorator, retry_timeout_decorator_asyncio, cookies_config
from ..request import get_user_weibo_response_asyncio, get_user_weibo_response
from ..parse import parse_user_weibo_json, parse_user_weibo_json_async, get_next_since_id, has_more_pages
from .BaseDownloader import BaseDownloader, BodyRecord, RecordFrom


class UserWeiboDownloader(BaseDownloader):
    """用户微博下载器 - 使用动态分页而非静态页码列表

    注意：此类重写了父类的download()方法，使用动态分页策略：
    - 不再预生成1000个页面的参数列表
    - 根据API响应中的since_id和has_more字段动态决定下一页
    - 提供更准确的进度显示和更好的错误处理
    - 原有的_download_single_asyncio/_download_single_sync方法未使用
    """

    def __init__(self, uid: str, *, table_name: str, start_date: Optional[datetime] = None,
                 end_date: Optional[datetime] = None, storage_type: Literal["database", "json"] = "json",
                 json_file_path: Optional[str] = None, concurrency: int = 50):
        """下载指定用户的全部微博数据

        Args:
            uid (str): 用户ID
            table_name (str): 存储表名或文件名
            start_date (Optional[datetime], optional): 起始日期. Defaults to None.
            end_date (Optional[datetime], optional): 结束日期. Defaults to None.
            storage_type (Literal["database", "json"], optional): 存储类型. Defaults to "json".
            json_file_path (Optional[str], optional): JSON文件路径（当storage_type为json时）. Defaults to None.
            concurrency (int, optional): 并发数. Defaults to 50.
        """
        super().__init__(table_name=table_name, concurrency=concurrency)

        self.uid = uid
        self.start_date = start_date
        self.end_date = end_date
        self.storage_type = storage_type
        self.json_file_path = json_file_path or f"user_{uid}_weibo.json"
        self.all_weibos = []  # 用于JSON存储的微博列表
        self.progress_file = f"progress_{uid}.json"  # 进度保存文件
        self.current_page = 1
        self.since_id = None
        self._load_progress()

    def _load_progress(self):
        """加载进度信息"""
        try:
            with open(self.progress_file, 'r', encoding='utf-8') as f:
                progress_data = json.load(f)
                self.current_page = progress_data.get('current_page', 1)
                self.since_id = progress_data.get('since_id', None)
                self.all_weibos = progress_data.get('weibos', [])
                print(f"从进度文件恢复: 第{self.current_page}页, {len(self.all_weibos)}条微博")
        except (FileNotFoundError, json.JSONDecodeError):
            print("没有找到进度文件，从第一页开始")

    def _save_progress(self):
        """保存进度信息"""
        progress_data = {
            'uid': self.uid,
            'current_page': self.current_page,
            'since_id': self.since_id,
            'weibos': self.all_weibos,
            'last_update': datetime.now().isoformat()
        }
        try:
            with open(self.progress_file, 'w', encoding='utf-8') as f:
                json.dump(progress_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存进度失败: {e}")

    def _save_to_json(self):
        """保存到JSON文件"""
        try:
            output_data = {
                'uid': self.uid,
                'total_count': len(self.all_weibos),
                'weibos': self.all_weibos,
                'export_time': datetime.now().isoformat(),
                'date_range': {
                    'start': self.start_date.isoformat() if self.start_date else None,
                    'end': self.end_date.isoformat() if self.end_date else None
                }
            }

            with open(self.json_file_path, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
            print(f"数据已保存到 {self.json_file_path}, 共{len(self.all_weibos)}条微博")
        except Exception as e:
            print(f"保存JSON文件失败: {e}")

    def _get_request_description(self) -> str:
        """获取进度条描述"""
        return f"下载用户 {self.uid} 的微博..."

    def _get_request_params(self) -> list:
        """获取请求参数列表 - 动态生成，每次只返回当前需要的参数

        Returns:
            list: 包含当前请求参数的字典列表
        """
        # 只返回当前页的参数，动态分页将在下载过程中处理
        if self.start_date or self.end_date:
            return [{
                'page': self.current_page,
                'start_time': self.start_date,
                'end_time': self.end_date
            }]
        else:
            return [{
                'page': self.current_page,
                'since_id': self.since_id
            }]

    def _process_items(self, items: List[Dict]) -> List[BodyRecord]:
        """处理微博数据项"""
        records = []
        for item in items:
            record = BodyRecord(
                mid=int(item['id']),
                uid=int(item['user_id']),
                search_for=self.table_name,
                record_from=RecordFrom.Api,
                json_data=item
            )
            records.append(record)

            # 同时添加到JSON列表
            if self.storage_type == "json":
                self.all_weibos.append({
                    "user_id": item['user_id'],
                    "id": item['id'],
                    "text": item['text'],
                    "created_at": item['created_at'],
                    "user_name": item['user_name']
                })

        return records

    def _process_response(self, response: httpx.Response, *, param: Any) -> None:
        """处理响应并存储数据"""
        items = parse_user_weibo_json(response.text)
        if items:
            records = self._process_items(items)
            if self.storage_type == "database":
                self._save_to_database(records)

            # 更新since_id用于下一页
            self.since_id = get_next_since_id(response.text)
            self.current_page = param.get('page', 1) + 1

            # 保存进度
            self._save_progress()

    async def _process_response_asyncio(self, response: httpx.Response, *, param: Any) -> None:
        """异步处理响应并存储数据"""
        items = parse_user_weibo_json(response.text)
        if items:
            records = self._process_items(items)
            if self.storage_type == "database":
                await self._save_to_database_asyncio(records)

            # 更新since_id用于下一页
            self.since_id = get_next_since_id(response.text)
            self.current_page = param.get('page', 1) + 1

            # 保存进度
            self._save_progress()

    @retry_timeout_decorator_asyncio
    async def _download_single_asyncio(self, *, param: Any, client: httpx.AsyncClient, progress: CustomProgress, overall_task: int):
        """异步下载单个页面 - 注意：此方法来自BaseDownloader，但在我们的动态分页实现中未使用"""
        page = param.get('page', 1)
        start_time = param.get('start_time')
        end_time = param.get('end_time')

        response = await get_user_weibo_response_asyncio(
            uid=self.uid,
            page=page,
            client=client,
            since_id=self.since_id,
            start_time=start_time,
            end_time=end_time
        )

        if self._check_response(response):
            await self._process_response_asyncio(response, param=param)

            # 检查是否还有更多数据
            if not has_more_pages(response.text):
                # 标记为完成
                progress.update(overall_task, completed=overall_task.total if overall_task.total else 1)
                return

        progress.update(overall_task, advance=1, description=f"第{page}页...")

    @retry_timeout_decorator
    def _download_single_sync(self, *, param: Any, client: httpx.Client, progress: CustomProgress, overall_task: int):
        """同步下载单个页面 - 注意：此方法来自BaseDownloader，但在我们的动态分页实现中未使用"""
        page = param.get('page', 1)
        start_time = param.get('start_time')
        end_time = param.get('end_time')

        response = get_user_weibo_response(
            uid=self.uid,
            page=page,
            client=client,
            since_id=self.since_id,
            start_time=start_time,
            end_time=end_time
        )

        if self._check_response(response):
            self._process_response(response, param=param)

            # 检查是否还有更多数据
            if not has_more_pages(response.text):
                # 标记为完成
                progress.update(overall_task, completed=overall_task.total if overall_task.total else 1)
                return

        progress.update(overall_task, advance=1, description=f"第{page}页...")

    def download(self, asynchrony: bool = True) -> List[Dict]:
        """下载用户微博数据 - 重写父类方法以支持动态分页

        Args:
            asynchrony (bool, optional): 是否异步下载. Defaults to True.

        Returns:
            List[Dict]: 下载的微博数据列表
        """
        print(f"开始下载用户 {self.uid} 的微博数据...")

        try:
            with CustomProgress() as progress:
                # 创建不确定总数的进度条（动态更新）
                overall_task = progress.add_task(
                    description=self._get_request_description(),
                    total=None  # 不设置总数，动态更新
                )

                if asynchrony:
                    self._download_with_dynamic_pagination_asyncio(progress, overall_task)
                else:
                    self._download_with_dynamic_pagination_sync(progress, overall_task)

                # 标记任务完成
                progress.update(overall_task, completed=1, description="下载完成")

        except Exception as e:
            print(f"下载过程中出错: {e}")
            raise

        # 如果选择了JSON存储，保存到文件
        if self.storage_type == "json":
            self._save_to_json()

        # 清理进度文件
        import os
        try:
            os.remove(self.progress_file)
        except:
            pass

        return self.all_weibos

    def _download_with_dynamic_pagination_asyncio(self, progress: CustomProgress, overall_task: int):
        """异步动态分页下载"""
        async def download_pages():
            async with httpx.AsyncClient(cookies=cookies_config.cookies) as client:
                page_count = 0
                current_page = self.current_page

                while True:
                    print(f"正在下载第 {current_page} 页...")

                    # 构建请求参数
                    start_time = self.start_date
                    end_time = self.end_date

                    try:
                        response = await get_user_weibo_response_asyncio(
                            uid=self.uid,
                            page=current_page,
                            client=client,
                            since_id=self.since_id,
                            start_time=start_time,
                            end_time=end_time
                        )

                        print(f"响应状态码: {response.status_code}")
                        print(f"响应内容前200字符: {response.text[:200]}")
                        print(f"响应头: {dict(response.headers)}")

                        if self._check_response(response):
                            # 解析和处理数据
                            items = await parse_user_weibo_json_async(response.text, async_client=client, fetch_full=True)
                            if items:
                                records = self._process_items(items)
                                if self.storage_type == "database":
                                    await self._save_to_database_asyncio(records)

                                print(f"第 {current_page} 页: 获取到 {len(items)} 条微博")
                                page_count += len(items)
                                progress.update(overall_task, description=f"第{current_page}页 - 已获取{page_count}条微博")

                            # 更新分页信息
                            self.since_id = get_next_since_id(response.text)
                            self.current_page = current_page + 1
                            self._save_progress()

                            # 检查是否还有更多数据
                            has_more = has_more_pages(response.text)
                            if not has_more or not items:
                                print("没有更多数据了")
                                break

                            current_page += 1
                        else:
                            print(f"第 {current_page} 页响应异常 - 状态码: {response.status_code}")
                            print(f"响应头: {dict(response.headers)}")
                            if response.status_code == 403:
                                print("可能是认证失败，请检查cookies和xsrf-token是否有效")
                            elif response.status_code == 404:
                                print("用户不存在或无法访问")
                            elif response.status_code == 429:
                                print("请求过于频繁，请稍后再试")
                            print(f"完整响应内容: {response.text}")
                            break

                    except Exception as e:
                        print(f"第 {current_page} 页下载失败: {e}")
                        break

                print(f"下载完成，共获取 {page_count} 条微博")
                return page_count

        # 运行异步下载
        try:
            return asyncio.run(download_pages())
        except RuntimeError:
            # 如果事件循环已在运行，使用现有循环
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(download_pages())

    def _download_with_dynamic_pagination_sync(self, progress: CustomProgress, overall_task: int):
        """同步动态分页下载"""
        with httpx.Client(cookies=cookies_config.cookies) as client:
            page_count = 0
            has_more = True

            while has_more:
                # 获取当前页参数
                params_list = self._get_request_params()
                if not params_list:
                    break

                param = params_list[0]  # 只处理当前页
                page = param.get('page', 1)
                start_time = param.get('start_time')
                end_time = param.get('end_time')

                print(f"正在下载第 {page} 页...")

                try:
                    response = get_user_weibo_response(
                        uid=self.uid,
                        page=page,
                        client=client,
                        since_id=self.since_id,
                        start_time=start_time,
                        end_time=end_time
                    )

                    print(f"响应状态码: {response.status_code}")
                    print(f"响应内容前200字符: {response.text[:200]}")
                    print(f"响应头: {dict(response.headers)}")

                    if self._check_response(response):
                        # 解析和处理数据
                        items = parse_user_weibo_json(response.text, client=client, fetch_full=True)
                        if items:
                            records = self._process_items(items)
                            if self.storage_type == "database":
                                self._save_to_database(records)

                            print(f"第 {page} 页: 获取到 {len(items)} 条微博")

                            # 更新进度
                            page_count += len(items)
                            progress.update(overall_task, description=f"第{page}页 - 已获取{page_count}条微博")

                        # 更新分页信息
                        self.since_id = get_next_since_id(response.text)
                        self.current_page = page + 1
                        self._save_progress()

                        # 检查是否还有更多数据
                        has_more = has_more_pages(response.text)
                        if not has_more:
                            print("没有更多数据了")
                            break
                    else:
                        print(f"第 {page} 页响应异常 - 状态码: {response.status_code}")
                        print(f"响应头: {dict(response.headers)}")
                        if response.status_code == 403:
                            print("可能是认证失败，请检查cookies和xsrf-token是否有效")
                        elif response.status_code == 404:
                            print("用户不存在或无法访问")
                        elif response.status_code == 429:
                            print("请求过于频繁，请稍后再试")
                        print(f"完整响应内容: {response.text}")
                        break

                except Exception as e:
                    print(f"第 {page} 页下载失败: {e}")
                    break

            print(f"下载完成，共获取 {page_count} 条微博")


def get_user_weibo_data(uid: str, *, table_name: str, start_date: Optional[datetime] = None,
                       end_date: Optional[datetime] = None, storage_type: Literal["database", "json"] = "json",
                       json_file_path: Optional[str] = None, asynchrony: bool = True) -> List[Dict]:
    """获取用户微博数据（便捷函数）

    Args:
        uid (str): 用户ID
        table_name (str): 存储表名或文件名
        start_date (Optional[datetime], optional): 起始日期. Defaults to None.
        end_date (Optional[datetime], optional): 结束日期. Defaults to None.
        storage_type (Literal["database", "json"], optional): 存储类型. Defaults to "json".
        json_file_path (Optional[str], optional): JSON文件路径. Defaults to None.
        asynchrony (bool, optional): 是否异步. Defaults to True.

    Returns:
        List[Dict]: 微博数据列表
    """
    downloader = UserWeiboDownloader(
        uid=uid,
        table_name=table_name,
        start_date=start_date,
        end_date=end_date,
        storage_type=storage_type,
        json_file_path=json_file_path
    )
    return downloader.download(asynchrony)