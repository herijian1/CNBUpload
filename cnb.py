import json
import hashlib
import asyncio
from io import BytesIO
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

import aiohttp
from gsuid_core.logger import logger
from gsuid_core.data_store import get_res_path


class CNB:
    def __init__(
        self,
        token: str,
        base_url: str = "https://api.cnb.cool",
        repo: str = "",
    ) -> None:
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.repo = repo
        self.cache: Dict[str, str] = {}
        self.stats: Dict[str, Any] = {
            "total_count": 0,
            "total_size": 0,
            "total_saved": 0,
            "failed_count": 0,
            "records": [],
        }
        self._cache_file = get_res_path("CNBUpload") / "cache.json"
        self._load_cache()

    def _load_cache(self) -> None:
        if self._cache_file.exists():
            try:
                with open(self._cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.cache = data.get("cache", {})
                    self.stats = data.get("stats", self.stats)
            except Exception as e:
                logger.warning(f"[CNB] 加载缓存失败: {e}")

    def _save_cache(self) -> None:
        try:
            self._cache_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self._cache_file, "w", encoding="utf-8") as f:
                json.dump(
                    {"cache": self.cache, "stats": self.stats},
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
        except Exception as e:
            logger.warning(f"[CNB] 保存缓存失败: {e}")

    @staticmethod
    def _md5(data: bytes) -> str:
        return hashlib.md5(data).hexdigest()

    async def _request_upload_url(
        self, file_name: str, file_size: int
    ) -> Optional[Dict[str, Any]]:
        url = f"{self.base_url}/{self.repo}/-/upload/imgs"
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        payload = {
            "name": file_name,
            "size": file_size,
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as resp:
                    text = await resp.text()
                    if resp.status == 200:
                        try:
                            data = json.loads(text)
                        except json.JSONDecodeError:
                            logger.error(f"[CNB] API返回的不是JSON: {text[:500]}")
                            return None
                        # CNB API 返回结构: {"assets": {...}, "upload_url": "..."}
                        if data and ("upload_url" in data or "data" in data):
                            return data
                        else:
                            logger.warning(f"[CNB] API返回200但无有效字段: {data}")
                    else:
                        logger.error(
                            f"[CNB] 获取上传URL失败，状态码: {resp.status}, 响应: {text}"
                        )
        except Exception as e:
            logger.error(f"[CNB] 获取上传URL异常: {e}")
        return None

    async def upload(self, file_name: str, files: BytesIO) -> Optional[str]:
        file_data = files.getvalue()
        if not file_data:
            logger.warning("[CNB] 上传文件为空")
            return None

        md5 = self._md5(file_data)

        # 命中缓存
        if md5 in self.cache:
            self.stats["total_saved"] += len(file_data)
            self._save_cache()
            logger.info(f"[CNB] 命中缓存: {self.cache[md5]}")
            return self.cache[md5]

        # 获取上传URL
        result = await self._request_upload_url(file_name, len(file_data))
        if not result:
            self.stats["failed_count"] += 1
            self._save_cache()
            return None

        # CNB API 返回结构: {"assets": {"path": "..."}, "upload_url": "..."}
        upload_url = result.get("upload_url") or result.get("data", {}).get("uploadUrl")
        assets = result.get("assets", {})
        file_url = assets.get("path")
        # path 可能是相对路径，需要从 base_url 推断正确的图片域名
        # 例如 base_url=https://api.cnb.cool -> 图片域名 https://cnb.cool
        if file_url and file_url.startswith("/"):
            parsed = urlparse(self.base_url)
            # 去掉 api. 前缀作为图片域名
            image_host = parsed.netloc.replace("api.", "")
            file_url = f"{parsed.scheme}://{image_host}{file_url}"

        if not upload_url:
            logger.error("[CNB] 上传URL为空")
            self.stats["failed_count"] += 1
            self._save_cache()
            return None

        # 如果API没返回path，尝试从uploadUrl推断
        if not file_url:
            file_url = upload_url.split("?")[0]

        # PUT上传
        try:
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    upload_url,
                    data=file_data,
                    timeout=aiohttp.ClientTimeout(total=120),
                ) as resp:
                    if resp.status in (200, 204):
                        self.cache[md5] = file_url
                        self.stats["total_count"] += 1
                        self.stats["total_size"] += len(file_data)
                        self.stats["records"].append({
                            "time": datetime.now().isoformat(),
                            "url": file_url,
                            "size": len(file_data),
                            "md5": md5,
                        })
                        self._save_cache()
                        logger.info(f"[CNB] 上传成功: {file_url}")
                        return file_url
                    else:
                        text = await resp.text()
                        logger.error(
                            f"[CNB] 上传失败，状态码: {resp.status}, 响应: {text}"
                        )
                        self.stats["failed_count"] += 1
                        self._save_cache()
        except Exception as e:
            logger.error(f"[CNB] 上传异常: {e}")
            self.stats["failed_count"] += 1
            self._save_cache()
        return None

    async def delete(self, url: str) -> None:
        try:
            # 从URL中提取路径
            # URL格式: https://image.cnb.cool/{repo}/{path} 或其他
            path = url.split("/")[-1]
            if not path:
                logger.warning(f"[CNB] 无法从URL提取路径: {url}")
                return

            delete_url = f"{self.base_url}/{self.repo}/-/upload/imgs/{path}"
            headers = {"Authorization": f"Bearer {self.token}"}
            async with aiohttp.ClientSession() as session:
                async with session.delete(
                    delete_url,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as resp:
                    if resp.status in (200, 204):
                        logger.info(f"[CNB] 删除成功: {url}")
                    else:
                        text = await resp.text()
                        logger.warning(
                            f"[CNB] 删除失败，状态码: {resp.status}, 响应: {text}"
                        )
        except Exception as e:
            logger.warning(f"[CNB] 删除异常: {e}")

    def get_stats(self, minutes: int = 0) -> Dict[str, Any]:
        records = self.stats.get("records", [])
        if minutes > 0:
            cutoff = datetime.now() - timedelta(minutes=minutes)
            records = [
                r for r in records
                if datetime.fromisoformat(r["time"]) > cutoff
            ]

        total_count = len(records)
        total_size = sum(r["size"] for r in records)
        total_saved = self.stats.get("total_saved", 0)
        failed_count = self.stats.get("failed_count", 0)

        return {
            "total_count": total_count,
            "total_size": total_size,
            "total_saved": total_saved,
            "failed_count": failed_count,
            "cache_count": len(self.cache),
            "records": records,
        }

    async def clean_expired(self, minutes: int = 1440) -> int:
        cutoff = datetime.now() - timedelta(minutes=minutes)
        records = self.stats.get("records", [])
        expired = [
            r for r in records
            if datetime.fromisoformat(r["time"]) < cutoff
        ]
        for r in expired:
            await self.delete(r["url"])
            records.remove(r)

        # 清理缓存中不再使用的条目
        active_md5 = {r["md5"] for r in records}
        self.cache = {k: v for k, v in self.cache.items() if k in active_md5}

        self.stats["records"] = records
        self._save_cache()
        return len(expired)


# 全局实例（由 __init__.py 初始化）
cnb_client: CNB = None  # type: ignore
