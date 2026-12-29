# SPDX-License-Identifier: MIT
"""Read local MWI Herd snapshots and user-exported LayU batch reports."""
import argparse
import json
import math
from pathlib import Path
import sys

SCHEMAS = {'mwi-inventory-group-v1', 'mwi-allround-v1'}
BAG = '/item_locations/inventory'


def read_group(path):
    group = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(group, dict) or group.get('schema') not in SCHEMAS:
        raise ValueError('需要水桶牛导出的角色快照 / Unsupported snapshot format')
    profiles = group.get('profiles')
    if not isinstance(profiles, list) or not profiles:
        raise ValueError('快照缺少角色 / No profiles')
    for profile in profiles:
        if not isinstance(profile, dict) or not isinstance(profile.get('name'), str):
            raise ValueError('角色记录无效 / Invalid profile')
        items = profile.get('items')
        if not isinstance(items, list) or not all(isinstance(x, dict) for x in items):
            raise ValueError('物品记录无效 / Invalid items')
        rows = sum(x.get('itemLocationHrid') == BAG for x in items)
        if rows != profile.get('inventoryRows'):
            raise ValueError('背包行数不符 / Inventory row count mismatch')
    return group


def summarize(profile):
    def size(key):
        value = profile.get(key)
        return len(value) if isinstance(value, (list, dict)) else None

    return {key: profile.get(key) for key in ('name', 'gameMode', 'observedAt', 'inventoryRows',
                                             'talismanStatus', 'warnings')} | {
        'itemRows': size('items'),
        'talismans': size('talismans'),
        'skills': size('skills'),
        'presets': size('presets'),
        'sections': [k for k, v in profile.items() if isinstance(v, (dict, list))],
    }


def select(group, *, role=None, mode=None, item=None, section=None, key=None):
    profiles = [p for p in group['profiles'] if (role is None or p['name'] == role)
                and (mode is None or p.get('gameMode') == mode)]
    if not profiles or (role is not None and len(profiles) != 1):
        raise ValueError('没有唯一匹配的角色或模式 / Check the character name and game mode')
    if key is not None and not section:
        raise ValueError('--key 需要配合 --section / Use --key with --section')
    if not item and not section:
        return {k: group.get(k) for k in ('schema', 'exportedAt', 'exporter', 'scan')} | {
            'profiles': [summarize(p) for p in profiles]
        }
    result = []
    for p in profiles:
        row = {k: p.get(k) for k in ('name', 'gameMode', 'observedAt')}
        if item:
            hrid = '/items/' + item.removeprefix('/items/')
            matches = [v for v in p['items'] if v.get('itemHrid') == hrid]
            row.update(itemHrid=hrid, items=matches)
        else:
            if section not in p:
                raise ValueError('该快照缺少字段 / Missing section: ' + section)
            value = p[section]
            if key is not None:
                if not isinstance(value, dict) or key not in value:
                    raise ValueError('字段中无此键 / Key unavailable: ' + key)
                value = {key: value[key]}
            row[section] = value
            if section == 'talismans':
                row['talismanStatus'] = p.get('talismanStatus')
        result.append(row)
    return result


def read_layu_reports(path, role=None):
    """Summarize the simulator-reports.json download without returning inputs or raw reports."""
    def number(value):
        return value if type(value) in (int, float) and abs(value) < 1e308 and math.isfinite(value) else None

    entries = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    error = '请选择 LayU 批量模拟报告 / Expected a LayU batch report'
    if not isinstance(entries, list) or not entries:
        raise ValueError(error)
    results = []
    for entry in entries:
        report = entry.get('report') if isinstance(entry, dict) else None
        if not isinstance(report, dict) or not isinstance(report.get('players'), list):
            raise ValueError(error)
        team = report.get('team')
        players = []
        for player in report['players']:
            if not isinstance(player, dict) or not isinstance(player.get('name'), str):
                raise ValueError(error)
            if role is not None and player['name'] != role:
                continue
            metrics = {k:number(player.get(k)) for k in ('dps','xpPerHourTotal','deathsPerHour','oomTimeRatio')}
            players.append({'name':player['name'], **metrics})
        if role is not None and not players:
            continue
        if role is not None and len(players) != 1:
            raise ValueError('报告内角色重名 / Ambiguous player name')
        results.append({
            'name':entry.get('name') if isinstance(entry.get('name'), str) else None,
            'validRuns':number(report.get('validRuns')),
            'incomplete':report.get('incomplete') if type(report.get('incomplete')) is bool else None,
            'teamXpPerHour':number(team.get('xpPerHourTotal')) if isinstance(team, dict) else None,
            'players':players,
        })
    if not results:
        raise ValueError('没有匹配的模拟角色 / Character absent from reports')
    return {'source':'LayU', 'reports':results}


def main():
    parser = argparse.ArgumentParser(description='读取角色快照 / Inspect a local MWI Herd snapshot')
    parser.add_argument('file', type=Path)
    parser.add_argument('--role', help='角色名 / exact character name')
    parser.add_argument('--mode', choices=['ironcow', 'legacy_ironcow', 'standard'])
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--item', help='物品标识 / item HRID or short name')
    options.add_argument('--section', help='字段 / profile field, e.g. skills, talismans, lab')
    options.add_argument('--layu', action='store_true', help='读取 LayU 批量模拟报告 / summarize LayU batch reports')
    parser.add_argument('--key', help='子键 / one key within the selected field, e.g. a preset ID')
    args = parser.parse_args()
    try:
        if args.layu:
            if args.key or args.mode:
                parser.error('--layu 仅支持 --role / Only --role is supported with --layu')
            result = read_layu_reports(args.file, args.role)
        else:
            result = select(read_group(args.file), role=args.role, mode=args.mode,
                            item=args.item, section=args.section, key=args.key)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, separators=(',', ':')))


if __name__ == '__main__':
    main()
