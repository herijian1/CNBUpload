"""
CNB图床状态查询指令
"""
from gsuid_core.bot import Bot
from gsuid_core.sv import SV
from gsuid_core.models import Event

from .config import cnb_config

sv = SV(
    "CNB图床状态",
    pm=0,  # 仅主人可用
    priority=5,
)


def _get_cnb_client():
    """动态获取 cnb_client，避免模块导入时捕获 None"""
    from . import cnb as _cnb_mod
    return _cnb_mod.cnb_client


def _format_size(size: int) -> str:
    if size < 1024:
        return f"{size}B"
    elif size < 1024 * 1024:
        return f"{size / 1024:.2f}KB"
    else:
        return f"{size / (1024 * 1024):.2f}MB"


@sv.on_fullmatch("状态")
async def cnb_status(bot: Bot, ev: Event):
    cnb_client = _get_cnb_client()
    if cnb_client is None:
        await bot.send("❌ CNB图床未初始化，请检查配置是否启用")
        return

    stats = cnb_client.get_stats()
    repo = cnb_config.get_config("CNBRepo").data
    base_url = cnb_config.get_config("CNBBaseUrl").data
    enable = cnb_config.get_config("CNBEnable").data

    text = "**📊 CNB图床状态**\n"
    text += f">仓库：{repo}\n"
    text += f">服务：{base_url}\n"
    text += f">状态：{'✅ 已启用' if enable else '❌ 已禁用'}\n"
    text += "\n"
    text += f">累计上传：{stats['total_count']} 张\n"
    text += f">累计大小：{_format_size(stats['total_size'])}\n"
    text += f">命中缓存：{_format_size(stats['total_saved'])}\n"
    text += f">缓存数量：{stats['cache_count']} 条\n"
    text += f">失败次数：{stats['failed_count']} 次\n"

    await bot.send(text)


@sv.on_fullmatch("状态24小时")
async def cnb_status_24h(bot: Bot, ev: Event):
    cnb_client = _get_cnb_client()
    if cnb_client is None:
        await bot.send("❌ CNB图床未初始化")
        return

    stats = cnb_client.get_stats(minutes=1440)
    text = "**📊 CNB图床24小时统计**\n"
    text += f">上传数量：{stats['total_count']} 张\n"
    text += f">上传大小：{_format_size(stats['total_size'])}\n"
    text += f">命中缓存：{_format_size(stats['total_saved'])}\n"
    text += f">失败次数：{stats['failed_count']} 次\n"

    await bot.send(text)


@sv.on_fullmatch("状态7天")
async def cnb_status_7d(bot: Bot, ev: Event):
    cnb_client = _get_cnb_client()
    if cnb_client is None:
        await bot.send("❌ CNB图床未初始化")
        return

    stats = cnb_client.get_stats(minutes=10080)
    text = "**📊 CNB图床7天统计**\n"
    text += f">上传数量：{stats['total_count']} 张\n"
    text += f">上传大小：{_format_size(stats['total_size'])}\n"
    text += f">命中缓存：{_format_size(stats['total_saved'])}\n"
    text += f">失败次数：{stats['failed_count']} 次\n"

    await bot.send(text)


@sv.on_fullmatch("清理")
async def cnb_clean(bot: Bot, ev: Event):
    cnb_client = _get_cnb_client()
    if cnb_client is None:
        await bot.send("❌ CNB图床未初始化")
        return

    try:
        minutes = int(cnb_config.get_config("CNBCleanMinutes").data)
    except ValueError:
        minutes = 1440

    await bot.send(f"🧹 开始清理{minutes}分钟前的过期图片...")
    count = await cnb_client.clean_expired(minutes)
    await bot.send(f"✅ 清理完成，共删除 {count} 张过期图片")


@sv.on_fullmatch("帮助")
async def cnb_help(bot: Bot, ev: Event):
    text = "**📖 CNB图床插件帮助**\n"
    text += ">指令前缀：`corecnb图床`\n"
    text += "\n"
    text += ">`corecnb图床状态` - 查看图床总览\n"
    text += ">`corecnb图床状态24小时` - 查看24小时统计\n"
    text += ">`corecnb图床状态7天` - 查看7天统计\n"
    text += ">`corecnb图床清理` - 手动清理过期图片\n"
    text += "\n"
    text += ">配置项可在网页控制台修改：\n"
    text += ">- CNB Token / 仓库 / BaseUrl\n"
    text += ">- 启用开关 / 自动清理 / 清理分钟数\n"

    await bot.send(text)
