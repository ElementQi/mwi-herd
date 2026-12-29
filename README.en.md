# MWI Herd · 水桶牛

[简体中文](README.md) · **English** · [Install userscript](https://raw.githubusercontent.com/ElementQi/mwi-herd/main/mwi-allround.user.js)

**Export multiple Milky Way Idle CN characters to one local JSON file for an agent to analyze.**

Each character keeps their own inventory, equipped gear, skill experience, talismans and loadouts. Check material gaps, unused talismans and shared presets without pooling items across characters. Standard and Ironcow characters can share a file.

## Export

1. Install Tampermonkey, open the [userscript](https://raw.githubusercontent.com/ElementQi/mwi-herd/main/mwi-allround.user.js) and confirm installation. Refresh the open [CN game tabs](https://www.milkywayidlecn.com/) in the same browser profile. Each URL needs its own `characterId`.
2. Click **水桶牛 · 导出快照** (**MWI Herd · Export**) in any game tab. Responding tabs are scanned together and saved to `MWI-inventory-*.json`. To review character names, modes and counts first, choose **预览** (**Preview**), then **Inventory JSON**.
3. Sleeping tabs may not respond at all. Check the names, wake missing tabs and export again. Check any talisman count marked with a question mark or ⚠.

The first run uses Simplified Chinese. Choose EN in the header for English. System, Light and Dark themes are available. Preferences are saved locally.

## Give an agent the snapshot

Share the path with an agent that can read your files or attach the JSON to a trusted tool. For example, ask it to do the following.

> Check character names, modes, observation times and missing sections first. For each Ironcow, distinguish bag items from equipped gear. Find unused combat talismans, check preset references and calculate material gaps. Treat unavailable fields as unknown.

[read_snapshot.py](read_snapshot.py) requires Python 3.10+ with no extra packages. Replace the sample path and character name. Start with the summary and load only the sections that matter.

```sh
python read_snapshot.py snapshot.json
python read_snapshot.py snapshot.json --mode ironcow --item ancient_lumber
python read_snapshot.py snapshot.json --role Demo --section talismans
python read_snapshot.py snapshot.json --role Demo --section presets --key 8
```

The [snapshot reference](SNAPSHOT.md#field-reference) covers inventory locations, talisman references, skill and ability XP, skilling tools and drinks, action queues, buffs and Labyrinth settings. A snapshot reflects the data available in each tab at its own observation time.

## Privacy

Export saves a local file. It does not send your inventory to an AI service or LayU. Names and loadouts reveal character progress. Keep snapshots out of public repositories. The script does not submit game actions.

## Simulate in LayU

Under **Preview → More tools**, send an assigned combat room loadout or a selected party to [LayU](https://layu.shapez.ltd/#simulator). A manual handoff shares the selected combat data. A room handoff also includes a character identifier. Check the setup and start the run in LayU. Herd reports import status only.

After a batch run, save the report and use `python read_snapshot.py simulator-reports.json --layu` for a compact summary of XP, DPS, deaths and mana downtime. [Handoff and troubleshooting](SNAPSHOT.md#usage-notes)

This independent community project uses the [MIT License](LICENSE) for its original work. The game and third-party materials remain the property of their respective owners.
