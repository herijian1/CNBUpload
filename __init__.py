"""
CNB图床插件 - 早柚核心 (gsuid_core)
通过 monkey patch 替换 gsuid_core 的图片上传逻辑
"""
from io import BytesIO

from gsuid_core.sv import Plugins
from gsuid_core.server import on_core_start
from gsuid_core.aps import scheduler
from gsuid_core.logger import logger

from .cnb import CNB
from .config import cnb_config

# 注册插件（必须在最前面）
Plugins(
    name="CNBUpload",
    force_prefix=["corecnb图床"],
    allow_empty_prefix=False,
)

# 导入状态查询指令（模块级别导入，确保SV服务在网页控制台显示）
from . import cnb_status  # noqa: E402, F401

_original_pclient = None


class CNBWrapper:
    """
    包装类：代理 pclient.upload，优先使用 CNB，失败回退到原始上传
    同时兼容 pclient 为 None 的情况
    """

    def __init__(self, original):
        self._original = original
        logger.info(f"[CNBUpload] CNBWrapper 初始化，原始 pclient 类型: {type(original)}")

    async def upload(self, file_name, files, *args, **kwargs):
        logger.info(f"[CNBUpload] upload 被调用，file_name={file_name}")
        try:
            from . import cnb as _cnb_mod

            # 先尝试 CNB 上传
            if _cnb_mod.cnb_client is not None:
                logger.info("[CNBUpload] 尝试 CNB 上传...")
                result = await _cnb_mod.cnb_client.upload(file_name, files)
                if result:
                    logger.info(f"[CNBUpload] CNB 上传成功: {result}")
                    return result
                logger.warning("[CNBUpload] CNB上传返回空，回退到原始上传")
            else:
                logger.info("[CNBUpload] cnb_client 未初始化，使用原始上传")

            # 回退到原始方法
            if self._original is not None and hasattr(self._original, "upload"):
                logger.info("[CNBUpload] 调用原始 upload 方法")
                return await self._original.upload(file_name, files, *args, **kwargs)
            logger.warning("[CNBUpload] 没有原始 upload 方法可回退")
            return None
        except Exception as e:
            logger.error(f"[CNBUpload] 上传异常: {e}")
            if self._original is not None and hasattr(self._original, "upload"):
                return await self._original.upload(file_name, files, *args, **kwargs)
            return None

    def __getattr__(self, name):
        if self._original is not None:
            return getattr(self._original, name)
        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")


def _do_patch():
    """猴子补丁：替换 segment.pclient 为包装类"""
    global _original_pclient
    try:
        import gsuid_core.segment as segment

        # 保存原始 pclient
        _original_pclient = segment.pclient
        logger.info(f"[CNBUpload] 原始 pclient 类型: {type(_original_pclient)}, IS_UPLOAD={segment.IS_UPLOAD}")

        # 创建包装类并替换
        segment.pclient = CNBWrapper(_original_pclient)
        segment.IS_UPLOAD = True

        logger.info("[CNBUpload] 已替换 segment.pclient 为 CNBWrapper")
        return True

    except Exception as e:
        logger.error(f"[CNBUpload] patch 失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False


# 模块导入时立即执行 patch（确保在 segment 被使用前就替换好）
_patch_result = _do_patch()


@on_core_start
async def init_cnb_upload():
    """GsCore 启动时初始化 CNB 客户端"""
    from . import cnb as _cnb_mod

    enable = cnb_config.get_config("CNBEnable").data
    logger.info(f"[CNBUpload] init_cnb_upload 被调用，CNBEnable={enable}")

    if not enable:
        logger.info("[CNBUpload] CNB图床未启用，跳过初始化")
        return

    token = cnb_config.get_config("CNBToken").data
    repo = cnb_config.get_config("CNBRepo").data
    base_url = cnb_config.get_config("CNBBaseUrl").data

    logger.info(f"[CNBUpload] 配置读取: token={'有' if token else '无'}, repo={repo}, base_url={base_url}")

    if not token or not repo:
        logger.warning("[CNBUpload] CNB Token或仓库名为空，请检查配置")
        return

    # 初始化 CNB 客户端
    _cnb_mod.cnb_client = CNB(token, base_url, repo)
    logger.info(f"[CNBUpload] CNB客户端已初始化，仓库: {repo}")

    # 注册自动清理任务
    auto_clean = cnb_config.get_config("CNBAutoClean").data
    if auto_clean:
        try:
            clean_minutes = int(cnb_config.get_config("CNBCleanMinutes").data)
        except ValueError:
            clean_minutes = 1440

        @scheduler.scheduled_job("cron", hour=4, minute=0)
        async def _auto_clean():
            from . import cnb as _cnb_mod
            if _cnb_mod.cnb_client is None:
                return
            try:
                count = await _cnb_mod.cnb_client.clean_expired(clean_minutes)
                if count > 0:
                    logger.info(f"[CNBUpload] 自动清理完成，删除{count}张过期图片")
            except Exception as e:
                logger.error(f"[CNBUpload] 自动清理失败: {e}")

        logger.info(f"[CNBUpload] 已启用自动清理，保留{clean_minutes}分钟")
