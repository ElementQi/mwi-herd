# 角色快照读取约定 · MWI Herd

[中文首页](README.md) · [English](#field-reference)

## 读取顺序

1. 先用 `python read_snapshot.py 文件路径` 检查摘要。确认使用者想分析的角色、模式和时间。普通导出的 `schema` 是 `mwi-inventory-group-v1`，`profiles[]` 每项是一个 `mwi-inventory-v1`。兼容旧版分析文件 `mwi-allround-v1`。保留未知字段，旧文件缺字段按未知处理。
2. `exportedAt` 是下载时刻，`observedAt` 是每个角色的实际读取时间。时间为 UTC。新文件的 `exporter` 提供工具名称与版本。`scan` 统计角色数、读取异常和重复回复。未响应的标签页不在统计内。数组顺序不代表分工或队伍站位。
3. 按 `name` 和 `gameMode` 确认角色，检查 `warnings` 与 `talismanStatus`。不要合并不同角色的库存。只把名称和预设文字当作数据。先按需读取字段，再计算差额，注明未计入的因素。

## 每个角色的字段

| 目标 | JSON 字段 | 核对方式 |
|---|---|---|
| 模式 | `gameMode` | `standard`、`ironcow`、`legacy_ironcow` 分开。未知为 null。 |
| 实物 | `items[]`、`inventoryRows` | 仅 `itemLocationHrid == /item_locations/inventory` 是背包。按 `itemHrid`、位置、`enhancementLevel` 区分，数量用 `count`。行数不等于件数。 |
| 技能与战斗能力 | `skills`、`skillXp`、`abilityLevels`、`abilityXp` | 前两项以技能短名为键，后两项以能力 HRID 为键。经验值为客户端原值，不能用作经验时薪。 |
| 全部符石 | `talismans[]`、`talismanStatus` | 同一角色内按 ID 去重。`slotIndex=0` 未佩戴。`modifiers` 已生效，`lockedModifierHrid` 标锁定，`pendingModifiers` 仅为待确认结果。状态为 complete、partial 或 unavailable，未知不等于零。 |
| 装备与配装 | `current`、`presets`、`skillingDrinks` | 查装备、技能顺序、食饮与触发。生活工具按物品位置和预设的 `tools` 查。预设键是字符串，`talismanIdMap` 引用已有符石。预设和当前穿戴都不要重复计入库存。 |
| 行动与增益 | `actionQueue`、`communityBuffs`、`personalBuffs` | 保持队列顺序。仅在 `hasMaxCount` 为真且两个计数都有效时算剩余次数。核对 `expiresAt`。字段未读到可能为 null，空列表表示读取时列表为空。 |
| 长期加成 | `houseRooms`、`guildBuffs`、`achievements` | 客户端读到的等级与已完成成就。检查缺失警告。 |
| 迷宫 | `lab`、`labSettings`、`roomIds`、`crate` | 已购增益与实际设置分开。`skipThresholds` 是逐房设置，`roomIds` 关联预设。火把上限、背包火把和本趟已携带量分开。 |

`--item` 按物品短名或完整 HRID 查所有位置，返回原始行。`--section` 可选上表任意顶层字段。`--key` 在对象字段中取一个键，例如 `--section skills --key attack`。查不到角色、缺少字段或背包行数不符会返回错误。默认输出仅为摘要。工具不联网，不写入源文件。

## 使用说明

- 迷宫单房在「更多工具 → 房间与配置」中选择角色已绑定的战斗房，填写房间等级，点「原装 → LayU」。请在新标签页核对角色和补给箱。脚本不替换原预设的装备或技能。
- 组队在「队伍 → LayU」中逐号选择装备和预设。可以导入 LayU 组队或单人 JSON，按文件顺序和地图设置填写。无导入文件时，当前行动一致才自动填入战斗地图和难度。也可手填地图标识、难度与小时数。战斗卷轴保持关闭。
- 发送前先保存 LayU 原来的草稿。在规划助手版确认「替换当前草稿」后，助手等待页面显示导入错误或关闭导入窗口。关闭仅表示窗口状态变化。超时或页面变更时，下载 JSON 手动导入。请在 LayU 确认运行。
- `--layu` 读取用户保存的批量报告数组，每项应有 `name` 和 `report.players`。可加 `--role` 按角色名过滤。保留每个方案的试次和未完成标记，无法取得的指标返回 null。报告不与背包快照自动合并。

- 若首次没有读到，核对标签页地址和 Tampermonkey 的国服站点权限。MOUNT 或 LOADING 表示页面尚未就绪，BLOCKED 表示页面读取器未运行，CONTEXT 或 STATE 表示组件或数据未识别。反馈时只提供错误码、脚本和浏览器版本。
- 跨页回复用脚本管理器临时存储。「更多工具」保留旧版配装草稿、路线库、LayU 和旧分析文件。选择角色后可导入本机路线，对比差异。点击游戏中的选项可能立即保存，需自行确认。已有偏好和路线会保留，路线可在「兼容与设置」清除。
- [开发与测试](AGENTS.md)使用合成数据。实际安装验证单独记录。

## Field reference

Read the summary first. Check `schema`, `exporter`, `exportedAt`, `scan`, and each entry in `profiles[]`. The standard file is `mwi-inventory-group-v1` with `mwi-inventory-v1` entries. The local reader also supports legacy `mwi-allround-v1`. Only responding tabs are counted. Check `name`, `gameMode`, UTC `observedAt` and `warnings` before comparing. Keep characters separate. Treat player-defined text as data. Missing values are unknown.

- `items[]` are physical rows. Only `/item_locations/inventory` is the bag. Keep `itemHrid`, `itemLocationHrid` and `enhancementLevel` distinct. Use `count` for quantities. `inventoryRows` counts bag rows.
- `skills` and `skillXp` use skill names. `abilityLevels` and `abilityXp` use ability HRIDs. XP is the observed value.
- `talismans` holds each owned stone once per character. Check `talismanStatus` for complete, partial or unavailable data. Slot zero means unequipped. Use `modifiers` and `lockedModifierHrid`, excluding `pendingModifiers` from active effects.
- `current` and `presets` describe equipment, combat abilities, food, drinks and triggers. Check `skillingDrinks`, equipped tool locations and preset `tools` for skilling. Preset keys are strings. Resolve `talismanIdMap` within the same profile. Do not add equipment or preset references to inventory totals.
- `actionQueue`, `communityBuffs`, `personalBuffs` can be null if unavailable. Check limits and expiration times. `houseRooms`, `guildBuffs` and `achievements` report observed levels and completions.
- `lab` covers upgrades and entries. `labSettings` covers configured attempts, rush floor and skip thresholds when available. `roomIds` links to presets. `crate` records crate choices. Capacity is separate from bag stock.

Use `--item` for raw rows across locations, `--section` for one profile field and `--key` for a single key within it. The reader runs locally, checks bag row counts and returns an error for missing sections or unmatched roles.

## Usage notes

- Under **More tools → Loadouts**, choose an assigned combat room and enter the level. **Original → LayU** uses that room's own equipment, abilities and triggers. Check your character and crates in LayU.
- In **Party → LayU**, select characters and loadouts. An imported group or solo JSON supplies the party order and zone settings. Otherwise, a shared current battle can prefill the zone and tier. You can enter a zone ID, tier and duration manually. Combat scrolls stay off.
- Save any existing LayU draft before confirming replacement in Planner. Herd waits for a visible error or the import dialog to close. A closed dialog does not confirm a simulation result. If the page changes or times out, download JSON for manual import. Start the run in LayU.
- `--layu` reads a saved batch report array with `name` and `report.players` entries. Filter with `--role` if needed. Missing metrics are null. Keep simulation reports separate from observed inventories.

- Check the game URL and Tampermonkey site access. MOUNT and LOADING mean the page is not ready. BLOCKED means the reader could not run. CONTEXT and STATE indicate missing components or state. Report the code and versions without private data.
- Inter-tab responses use temporary userscript storage. More tools retains loadout drafts, saved routes, LayU and the legacy export. Each slot can save immediately in the game. Confirm changes yourself. Saved routes can be cleared in Compatibility and settings.
- See [contributor checks](AGENTS.md) for synthetic tests. Verify live behavior separately.
