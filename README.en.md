# MWI Herd · 水桶牛

[简体中文](README.md) · **English** · [Install the userscript](https://raw.githubusercontent.com/ElementQi/mwi-herd/main/mwi-allround.user.js)

MWI Herd is a bilingual Tampermonkey companion for Milky Way Idle Ironcow players. Read your open character tabs in one scan, compare what each character actually owns with a loadout, and send a draft to LayU for simulation.

**Supported sites** · [CN game client](https://www.milkywayidlecn.com/) and [LayU](https://layu.shapez.ltd/#simulator). The interface supports English and Simplified Chinese. This build runs on the CN game domain only.

| English · Dark | 简体中文 · 浅色 |
| --- | --- |
| ![English inventory and skill overview in dark mode](docs/en-dark.png) | ![中文技能与库存浅色界面](docs/zh-light.png) |

*Screenshots use fictional characters.*

## Get started

1. Install Tampermonkey, then open the [userscript](https://raw.githubusercontent.com/ElementQi/mwi-herd/main/mwi-allround.user.js). Review the site permissions and confirm installation. If the link shows source code, save the `.user.js` file and import it from the Tampermonkey dashboard.
2. Refresh each open game tab in the same browser profile. Each game URL must include its own `characterId`. Click **水桶牛 · 分析** (**MWI Herd · Scan** in English) in any tab. Check the character names and scan time. Wake sleeping tabs and rescan if a character is missing.
3. New installations open in Simplified Chinese, regardless of your browser language. Choose **EN** in the header once to keep using English. Choose **System**, **Light** or **Dark**. Preferences persist across sessions and sync between open tabs. The theme affects the assistant only.

## Export inventories and all talismans

Click **Export all inventories** or choose **Inventory + all talismans** in the export menu. The script rescans responding tabs before download. If the characters change, check the list and click again. Keep the resulting `MWI-inventory-*.json` private. It also includes game mode, skill levels, available experience, loadouts and Labyrinth settings.

- Regular items retain `items` and `inventoryRows`. Each character has a separate `talismans` collection, including combat and skilling stones. Slot 0 means unequipped. Multiple loadouts can reference the same ID through `talismanIdMap`.
- Active modifiers and grades appear in `modifiers`. Locks and unconfirmed rolls are separate in `lockedModifierHrid` and `pendingModifiers`. LayU only receives active modifiers for the selected setup.
- `talismanStatus` is `complete` for a readable collection with no detected gaps, `partial` for incomplete records or preset references, and `unavailable` for a missing collection. The latter two show ⚠. Older files without this field require a fresh export.

## If the scan cannot find a character

Reload each open game tab once after updating. Check the full version in the panel. The assistant waits briefly for the game to load. If the browser isolates the userscript, a one-time page reader returns the current character’s game fields. You do not need to open Inventory or paste code into the console.

- `MOUNT` or `LOADING` means the game is starting or disconnected. Rescan when ready.
- `BLOCKED` means the page reader could not run. Check Tampermonkey site access for the CN client. Keep browser security settings enabled.
- `CONTEXT` or `STATE` means no matching component or character state was found. Report the code, script version and browser version without sending character IDs or snapshots.

## Plan a run

- **Overview** shows talismans, all 17 skill levels, your lowest skills, Labyrinth entries, torch batches, and material gaps for a belt and two combat talismans. Owned combat talismans and spare cores count toward this target. Levels 110, 115 and 126 are planning milestones. Check your actual loadout and room results before investing.
- **Draft** compares the Mimic setup or skilling necklace choices with your assigned presets. Check shared loadouts before splitting them. A highlighted item still requires a manual selection in the game. Each slot can save immediately.
- **Import routes** accepts one or more named `mwi-vue-group` or `mwi-vue-solo` JSON files. It matches character names, preserves party order and uses scanned ability levels when available. The public build starts with an empty library.
- **Party → LayU** lets you choose the current gear, a saved loadout or an imported route per character. Scrolls are off by default. Save your previous simulator draft, then confirm **Replace draft** in the new tab. Review the map and supplies before starting. If the interface has changed, download the JSON and import it manually.
- For the **Mimic**, compare the original and proposed loadouts at the same room level. The room handoff requires the matching character in LayU.

## Privacy and limitations

The script reads selected fields from the loaded game UI. It does not submit game actions, save equipment or run battles. Its page adapters can break after a client update. Missing inventory, skills or tabs can affect the results.

Tab replies and pending transfers use temporary userscript storage. Imported routes and preferences persist locally. **Data and JSON exports** includes an option to clear saved routes. Keep inventory exports and analysis snapshots private.

Sending a draft to LayU shares the selected names and combat configuration. A single-room handoff also includes the character ID and Labyrinth upgrades. Inventory stays local. There is no analytics service. Use synthetic data or redact character details in issues.

## Offline checks

Run `node --check mwi-allround.user.js` and `python -B -m unittest -v test_public` for the public build checks. [GitHub Actions](https://github.com/ElementQi/mwi-herd/actions/workflows/ci.yml) runs both checks and the browser suite on pull requests to main and on main pushes. The workflow has read-only repository permissions and does not publish scripts.

Use a short-lived branch for each change. Check the diff, wait for both OS jobs and squash merge. Before a public release, test the actual installed script in Tampermonkey with one and several CN game tabs, compare inventories by character, and verify both LayU handoffs manually. Confirm the version increased and distribution contains no personal presets.

With Python 3.10+, Playwright and Google Chrome installed, run `python -B test_smoke.py`. The test simulates the game, userscript storage and LayU in an isolated browser. It checks language and theme changes, tab collection, draft comparison, transfers and stale data handling. It does not sign in to the game.

This is an independent community project.
