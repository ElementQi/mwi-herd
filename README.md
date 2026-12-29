# 水桶牛 · MWI Herd

**简体中文** · [English](README.en.md) · [安装油猴脚本](https://raw.githubusercontent.com/ElementQi/mwi-herd/main/mwi-allround.user.js)

**一键把银河奶牛放置国服的多个角色导出成一份本地 JSON，交给 Agent 分析。**

想知道每个号做装备还缺多少材料、哪颗符石闲置、哪些预设共用它？快照会把仓库、身上装备、技能经验、全部符石和配装按角色分开保存。标准号和铁牛可以一起导出，材料各算各的。

## 导出一次

1. 安装 Tampermonkey，打开[脚本安装页](https://raw.githubusercontent.com/ElementQi/mwi-herd/main/mwi-allround.user.js)确认安装。更新后刷新同一浏览器配置中已打开的[国服角色页](https://www.milkywayidlecn.com/)，每页地址都要有自己的 `characterId`。
2. 在任一角色页点 **水桶牛 · 导出快照**。脚本重读已响应的标签页，在本机下载 `MWI-inventory-*.json`。也可点「预览」核对名单、模式、背包行数、符石、技能和预设，再点「合并库存 JSON」。
3. 休眠标签页可能完全没有响应。核对角色名，缺号就唤醒对应页面再导出。符石数为问号或带 ⚠ 时，先检查读取状态。

首次默认使用简体中文。标题栏可选 EN 和跟随系统、浅色或深色主题。设置会保存在本机。

## 交给 Agent

把文件路径交给能访问本地文件的 Agent，或把文件发给信任的工具。下面这句可以直接用。

> 先列出角色、模式、采集时间和缺失字段。只分析铁牛，按号分别核对背包和已穿戴装备。找出闲置的战斗符石、使用它们的预设，以及做下一件装备还缺的材料。没读到的数据标为未知。

仓库提供 [read_snapshot.py](read_snapshot.py)，只需 Python 3.10+。将示例中的文件名换成实际路径。先读摘要，再取需要的部分，避免把整份 JSON 塞进上下文。

```sh
python read_snapshot.py snapshot.json
python read_snapshot.py snapshot.json --mode ironcow --item ancient_lumber
python read_snapshot.py snapshot.json --role Demo --section talismans
python read_snapshot.py snapshot.json --role Demo --section presets --key 8
```

[字段说明与读取约定](SNAPSHOT.md)涵盖技能和经验、库存位置、符石引用、生活工具与饮料、行动队列、增益和迷宫设置。快照只反映读取时客户端已加载的字段。不同角色读到的时间可能略有差异。

## 数据边界

导出只写本地文件，不会自动上传给 AI 或 LayU。角色名、装备和预设可能暴露游戏进度，请勿把真实快照提交到公开仓库。脚本不代替玩家换装或提交游戏操作。

## 交给 LayU 模拟

「预览 → 更多工具」可以把已绑定的战斗房预设或自选队伍交给 [LayU](https://layu.shapez.ltd/#simulator)。只有主动发送才会传递所选战斗数据，单房另需角色标识。先核对配置，在 LayU 手动运行。水桶牛只提示导入状态，模拟结果以 LayU 为准。

如果使用 LayU 批量模拟，保存结果文件后运行 `python read_snapshot.py simulator-reports.json --layu`，即可把经验、秒伤、阵亡和缺蓝情况交给 Agent。[交接步骤与排错](SNAPSHOT.md#使用说明)

本项目由玩家独立维护，采用 [MIT 许可证](LICENSE)。许可适用于本项目的原创内容，游戏及第三方资源归各自权利人所有。
