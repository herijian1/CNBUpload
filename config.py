from typing import Dict
from gsuid_core.data_store import get_res_path
from gsuid_core.utils.plugins_config.gs_config import StringConfig
from gsuid_core.utils.plugins_config.models import (
    GSC,
    GsStrConfig,
    GsBoolConfig,
)

CONFIG_DEFAULT: Dict[str, GSC] = {
    "CNBToken": GsStrConfig(
        "CNB Token",
        "CNB图床的访问Token（必填）",
        "",
    ),
    "CNBBaseUrl": GsStrConfig(
        "CNB BaseUrl",
        "CNB API基础地址",
        "https://api.cnb.cool",
    ),
    "CNBRepo": GsStrConfig(
        "CNB 仓库",
        "CNB图片仓库名（必填）",
        "",
    ),
    "CNBEnable": GsBoolConfig(
        "启用CNB图床",
        "是否启用CNB图床（启用后会覆盖GsCore默认图床设置）",
        False,
    ),
    "CNBAutoClean": GsBoolConfig(
        "自动清理",
        "是否自动清理超过保留天数的图片",
        False,
    ),
    "CNBCleanMinutes": GsStrConfig(
        "清理分钟数",
        "自动清理超过该分钟数的图片",
        "1440",
    ),
}

CONFIG_PATH = get_res_path("CNBUpload") / "config.json"
cnb_config = StringConfig("CNBUpload", CONFIG_PATH, CONFIG_DEFAULT)
