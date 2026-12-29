// ==UserScript==
// @name         水桶牛 · 一键分析与配装草稿
// @name:zh-CN   水桶牛 · 角色快照导出
// @name:en      MWI Herd · Character Snapshot Exporter
// @namespace    mwi-allround.local
// @version      0.3.1
// @license      MIT
// @description  一键导出国服多角色 JSON，按角色记录库存、技能、符石、配装与迷宫设置，供 Agent 和本地工具读取。
// @homepageURL  https://github.com/ElementQi/mwi-herd
// @description:en Export CN game characters as local JSON for agents and tools. Includes items, skills, talismans, loadouts and Labyrinth settings.
// @match        https://www.milkywayidlecn.com/game*
// @match        https://layu.shapez.ltd/*
// @grant        unsafeWindow
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_deleteValue
// @grant        GM_listValues
// @grant        GM_addValueChangeListener
// @sandbox      raw
// @run-at       document-idle
// @noframes
// ==/UserScript==
/*
MIT License

Copyright (c) 2026 ElementQi

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
*/
(() => {
'use strict';
const SIM='https://layu.shapez.ltd', GAME='https://www.milkywayidlecn.com';
const game=location.origin===GAME, win=typeof unsafeWindow==='undefined'?window:unsafeWindow;
const version='0.3.1';
if(game?!/^\/game\/?$/.test(location.pathname):location.origin!==SIM||!new URL(location.href).searchParams.has('cowDraft'))return;
if(document.getElementById('mwi-allround'))return;
const prefix='water-v1:';
const prefKey=prefix+'preferences';
const prefs=GM_getValue(prefKey,{})||{};
let lang=prefs.lang==='en'?'en':'zh';
let theme=['auto','dark','light'].includes(prefs.theme)?prefs.theme:'auto';
const t=(zh,en)=>lang==='en'?en:zh;
const labels={griffin_bulwark:'狮鹫重盾',pathbreaker_boots_refined:'开路者靴 ★',ring_of_critical_strike:'暴击戒指',earrings_of_critical_strike:'暴击耳环',necklace_of_speed:'速度项链',necklace_of_efficiency:'效率项链',necklace_of_wisdom:'经验项链',invincible:'无敌',provoke:'挑衅',berserk:'狂暴',spike_shell:'尖刺防护',retribution:'惩戒',precision:'精确',toughness:'坚韧',basic_torch:'普通火把',labyrinth_token:'迷宫代币',pirate_refinement_chest:'海盗精炼箱',basic_talisman_core:'基础核心',talisman_belt:'符石腰带',dragon_belt:'巨龙腰带'};
Object.assign(labels,{
 all_allies:'所有队友',all_enemies:'所有敌人',self:'自身',targeted_enemy:'目标敌人',
 number_of_active_units:'存活数',lowest_hp_percentage:'最低 HP%',current_hp:'当前 HP',current_mp:'当前 MP',
 missing_hp:'缺失 HP',missing_mp:'缺失 MP',less_than_equal:'≤',greater_than_equal:'≥',is_inactive:'未生效',is_active:'已生效',
 critical_aura:'暴击光环',fierce_aura:'物理光环',frenzy:'狂速',speed_aura:'速度光环',shield_bash:'盾击',
 sweep:'重扫',fracturing_impact:'碎裂冲击',quick_aid:'快速治疗术',rejuvenate:'群体治疗术',entangle:'缠绕',
 toxic_pollen:'剧毒粉尘',natures_veil:'自然菌幕',life_drain:'生命吸取'
});
const english={
 cheesesmithing:'Cheesesmithing',off_hand:'Off hand',neck:'Necklace',trinket:'Trinket',
 lowest_hp_percentage:'Lowest HP %',missing_mp:'Missing MP',missing_hp:'Missing HP',current_mp:'Current MP',
 current_hp:'Current HP',number_of_active_units:'Active units',less_than_equal:'≤',greater_than_equal:'≥',
 is_active:'Active',is_inactive:'Inactive',all_allies:'All allies',all_enemies:'All enemies',targeted_enemy:'Target',
};
const displayId=k=>english[k]||k.replace(/_refined$/, ' ★').replaceAll('_',' ').replace(/\b[a-z]/g,c=>c.toUpperCase());
const label=x=>{
 const k=x?.split('/').pop();
 return k?t(labels[k]||k,displayId(k)):t('空','Empty');
};
function routeTitle(k){
 if(lang!=='en'||!Object.hasOwn(bundled,k)||library[k]!==bundled[k])return k;
 const words={'重盾刷片':'Shield farming','连枷刷片':'Flail farming','石钟补攻':'Spear training','巫师塔练级':'Tower training',
  '魔像':'Golem Cave ','巫师塔':'Sorcerer’s Tower ','地狱':'Infernal Abyss ','石钟补攻-':'Spear swap · ',
  '三攻':'Attack training ','补攻':'Attack catch-up '};
 return k.replace(/重盾刷片|连枷刷片|巫师塔练级|石钟补攻-?|魔像|巫师塔|地狱|三攻|补攻/g,w=>words[w]);
}
// The fallback runs only this self-contained, read-only adapter. No GM APIs,
// stored routes or other tabs' data are passed to the page.
function makeReader(win,t){
const life={milking:'挤奶',foraging:'采摘',woodcutting:'伐木',cheesesmithing:'奶酪锻造',crafting:'制作',tailoring:'缝纫',cooking:'烹饪',brewing:'冲泡',alchemy:'炼金',enhancing:'强化'};
const combat={stamina:'耐力',intelligence:'智力',attack:'攻击',defense:'防御',melee:'近战',ranged:'远程',magic:'魔法'};
const slots={head:'头',body:'上衣',legs:'下装',hands:'手',feet:'靴',back:'披风',weapon:'武器',off_hand:'副手',pouch:'饮料袋',neck:'项链',ring:'戒指',earrings:'耳环',charm:'护符',trinket:'饰品',belt:'腰带'};
const foes={cyclops:'独眼巨人',dryad:'树精',frost_sniper:'霜冻狙击手',giant_mantis:'巨螳螂',giant_scorpion:'巨蝎',mimic:'宝箱怪',pyre_hunter:'火焰猎手',salamander:'火蜥蜴',shadow_archer:'暗影弓手',siren:'海妖'};
const arr=(n,f)=>Array.from({length:n},(_,i)=>f(i));
const pairs=x=>typeof x?.entries==='function'?[...x.entries()]:Object.entries(x||{});
const get=(x,k)=>x?.get?.(k)??x?.[k];
const val=(x,prefix)=>typeof x==='string'&&x.startsWith('/'+prefix+'/')&&/^\/[a-z_]+\/[a-z0-9_]+$/.test(x)?x:'';
const item=x=>val(x?.itemHrid??x,'items');
const ability=x=>val(x?.abilityHrid??x,'abilities');
const num=(x,limit=999)=>Number.isInteger(+x)&&+x>=0&&+x<=limit?+x:0;
const positive=(x,max)=>num(x,max)||null;
const keyOf=k=>k.split('_').map(s=>s.charAt(0).toUpperCase()+s.slice(1)).join('');
const fail=msg=>{throw Error(msg)};
const asSlot=k=>['main_hand','two_hand'].includes(k)?'weapon':k;
const filterLevels=(m,prefix,field)=>Object.fromEntries(pairs(m).map(([k,v])=>[val(v?.[field]||v?.hrid||k,prefix),positive(v?.level??v?.currentLevel??v,300)]).filter(([k,v])=>k&&v));
function triggers(list){
 if(!Array.isArray(list))return [];
 return list.map(t=>({
   dependencyHrid:val(t?.dependencyHrid,'combat_trigger_dependencies'),
   conditionHrid:val(t?.conditionHrid,'combat_trigger_conditions'),
   comparatorHrid:val(t?.comparatorHrid,'combat_trigger_comparators'),
   value:Number.isFinite(t?.value)?t.value:0
 })).filter(t=>t.dependencyHrid&&t.conditionHrid&&t.comparatorHrid);
}
function talismans(list){
 return (list||[]).filter(t=>t&&positive(t.slotIndex,6)&&val(t.talismanTypeHrid,'talisman_types')).map(t=>({
   slotIndex:+t.slotIndex,talismanTypeHrid:t.talismanTypeHrid,
   modifiers:(t.modifiers||[]).map(m=>({hrid:val(m.hrid??m.modifierHrid,'talisman_modifiers'),grade:positive(m.grade,6)})).filter(m=>m.hrid&&m.grade)
 }));
}
// One row per owned talisman. A preset only references a row and never owns a copy.
function readTalismans(state,owner){
 const source=state.characterTalismanMap??state.characterTalismanDict??state.characterTalismans;
 const available=source!=null&&typeof source==='object';
 const all=[], byId=new Map(), occupied=new Set();
 let partial=false;
 function modifiers(raw){
   if(!Array.isArray(raw)){partial=true;return []}
   return raw.map(m=>{
     const hrid=val(m?.hrid??m?.modifierHrid,'talisman_modifiers');
     const grade=positive(m?.grade,6);
     if(!hrid||!grade)partial=true;
     return {hrid,grade};
   });
 }
 for(const [key,x] of available?pairs(source):[]){
   if(!x||typeof x!=='object'){partial=true;continue}
   const foreign=x.characterId??x.characterID;
   if(foreign!=null&&String(foreign)!==owner)
     fail(t('发现其他角色的符石，已停止读取。','A talisman belongs to another character. Scan stopped.'));
   const id=positive(x.id??x.talismanId??(Array.isArray(source)?null:key),Number.MAX_SAFE_INTEGER);
   const slot=Number(x.slotIndex??0);
   const slotIndex=Number.isInteger(slot)&&slot>=0&&slot<=6?slot:null;
   const talismanTypeHrid=val(x.talismanTypeHrid,'talisman_types');
   const stone={id,talismanTypeHrid,slotIndex,modifiers:modifiers(x.modifiers),
     lockedModifierHrid:val(x.lockedModifierHrid,'talisman_modifiers')||null,
     pendingModifiers:x.pendingModifiers==null?[]:modifiers(x.pendingModifiers),
     groupNumber:num(x.groupNumber),iconHrid:val(x.iconHrid,'talisman_icons')||null};
   if(!id||!talismanTypeHrid||slotIndex===null||!stone.modifiers.length)partial=true;
   if(id&&byId.has(id)){
     if(JSON.stringify(stone)!==JSON.stringify(byId.get(id)))partial=true;
     continue;
   }
   if(slotIndex&&occupied.has(slotIndex))partial=true;
   if(slotIndex)occupied.add(slotIndex);
   all.push(stone);
   if(id)byId.set(id,stone);
 }
 function preset(raw){
   const ids={}, resolved=[];
   for(const [key,v] of pairs(raw.talismanIdMap)){
     if(v==null||v===0||v==='0'||v==='')continue;
     const slot=positive(key,6),id=positive(v.id??v,Number.MAX_SAFE_INTEGER);
     if(!slot||!id){partial=true;continue}
     ids[slot]=id;
     const stone=byId.get(id);
     if(stone)resolved.push({...stone,slotIndex:slot});
     else partial=true;
   }
   if(!Object.keys(ids).length&&Array.isArray(raw.slottedTalismans)){
     for(const x of raw.slottedTalismans){
       if(!x)continue;
       const slot=positive(x.slotIndex,6),id=positive(x.id??x.talismanId,Number.MAX_SAFE_INTEGER);
       if(!slot){partial=true;continue}
       if(id)ids[slot]=id;
       if(!id||!byId.has(id))partial=true;
       resolved.push({...(byId.get(id)??x),slotIndex:slot});
     }
   }
   return {ids,resolved};
 }
 return {all:available?all:null,preset,status:()=>!available?'unavailable':partial?'partial':'complete'};
}
function gear(map,owner,toolsOnly=false){
 const out={};
 for(const [location,v] of pairs(map)){
   const slot=asSlot(location.split('/').pop());
   if(!v)continue;
   if(toolsOnly?(!slot.endsWith('_tool')||!Object.hasOwn(life,slot.slice(0,-5))):!Object.hasOwn(slots,slot))continue;
   const parts=typeof v==='string'?v.split('::'):[];
   if(parts.length===4&&owner&&String(owner)!==parts[0])fail(t('配装与角色不符，请刷新游戏。','The loadout belongs to another character. Refresh the game.'));
   const hrid=item(parts[2]||v);
   if(!hrid)fail(t('无法识别配装部位 ','Unknown equipment slot · ')+slot);
   out[slot]={itemHrid:hrid,enhancementLevel:num(parts[3]??v.enhancementLevel,20)};
 }
 return out;
}
function parseSetup(raw,levels,owner){
 const equipment=gear(raw.wearableMap||raw.equipment,owner);
 const abilities=arr(5,i=>{
   const a=raw.abilityMap?get(raw.abilityMap,i+1):raw.abilities?.[i];
   const id=ability(a);
   return id?{abilityHrid:id,level:levels[id]||positive(a?.level,200)||1}:null;
 });
 const food=arr(3,i=>item((raw.foodItemHrids||raw.food)?.[i]));
 const drinks=arr(3,i=>item((raw.drinkItemHrids||raw.drinks)?.[i]));
 const triggerMap={};
 for(const id of [...abilities.map(ability),...food,...drinks].filter(Boolean)){
   const t=get(raw.triggerMap,id)??get(raw.abilityCombatTriggersMap,id)??get(raw.consumableCombatTriggersMap,id);
   if(t!=null)triggerMap[id]=triggers(t);
 }
 return {equipment,abilities,food,drinks,triggerMap,slottedTalismans:talismans(raw.slottedTalismans)};
}
function findGame(expected){
 const page=win.wrappedJSObject||win;
 const doc=page.document, root=doc.getElementById('root');
 const queue=[],seen=new Set();
 let handles=0, mismatch=false, pending=false;
 function inspect(s){
   if(!s||!(s.characterItemMap||s.characterItems))return;
   const who=s.character||s.currentCharacter||s.characterDTO||s.characterInfo;
   const id=who?.id??who?.characterId??who?.characterID??s.characterId??s.characterID;
   if(!id)return;
   if(String(id)!==expected){mismatch=true;return}
   const name=who?.name||who?.characterName||s.characterName;
   if(s.isLoading||s.isFullDisconnected||!name||!(s.characterSkillMap||s.characterSkills)){pending=true;return}
   const mode=String(who?.gameMode??who?.gameModeHrid??s.gameMode??s.characterInfo?.gameMode??'')
     .toLowerCase().replace(/^\/game_modes\//,'');
   return {s,name,gameMode:['standard','ironcow','legacy_ironcow'].includes(mode)?mode:null};
 }
 function mount(element){
   const node=element?.wrappedJSObject||element;
   if(!node)return;
   for(const key of Object.getOwnPropertyNames(node)){
     if(!/^__react(?:Fiber|Container|InternalInstance)\$/.test(key))continue;
     const f=node[key];
     if(!f)continue;
     handles++;
     queue.push(f);
     let ancestor=f;
     for(let depth=0;ancestor&&depth<160;depth++,ancestor=ancestor.return){
       const match=inspect(ancestor.stateNode?.state);
       if(match)return match;
     }
   }
   const container=node._reactRootContainer;
   if(container){handles++;queue.push(container._internalRoot||container)}
 }
 const nodes=doc.querySelectorAll('[class*="GamePage_"],[class^="GamePage"],[class*="Inventory_inventory"]');
 for(const el of [...nodes,root,root?.firstElementChild,doc.body]){
   const match=mount(el);
   if(match)return match;
 }
 // A React container can point at a different tree after the app mounts.
 for(let i=0;i<queue.length&&seen.size<50000;i++){
   const f=queue[i];
   if(!f||seen.has(f))continue;
   seen.add(f);
   const match=inspect(f.stateNode?.state);
   if(match)return match;
   for(const next of [f.current,f.stateNode?.current,f.child,f.sibling])if(next)queue.push(next);
 }
 if(mismatch&&!pending)fail(t('网址与载入的角色不一致，请切回对应角色。','Character does not match the URL.'));
 return {pending:pending?'LOADING':handles?'STATE':root||nodes.length?'CONTEXT':'MOUNT'};
}
// Only these game fields enter the local snapshot. Missing sources stay unknown.
function extraFields(s,stat,abilities){
 const count=x=>Number.isSafeInteger(x)&&x>=0?x:null;
 const actionQueue=Array.isArray(s.characterActions)?s.characterActions.map(a=>({
   actionHrid:/^\/actions\/[a-z0-9_]+\/[a-z0-9_]+$/.test(a?.actionHrid)?a.actionHrid:null,
   currentCount:count(a?.currentCount),maxCount:a?.hasMaxCount?count(a.maxCount):null,
   hasMaxCount:typeof a?.hasMaxCount==='boolean'?a.hasMaxCount:null
 })):null;
 function buffs(source,kind){
   if(!source||typeof source!=='object')return null;
   return pairs(source).map(([key,v])=>{
     const hrid=val(v?.hrid??v?.typeHrid??v?.communityBuffTypeHrid??v?.personalBuffTypeHrid??key,kind);
     const raw=v?.expireTime??v?.expiresAt??v?.endTime;
     const time=typeof raw==='number'?raw:typeof raw==='string'?Date.parse(raw):NaN;
     return {hrid:hrid||null,level:count(v?.level??v?.currentLevel??v),
       expiresAt:Number.isFinite(time)&&Math.abs(time)<=8.64e15?new Date(time).toISOString():null};
   });
 }
 const abilityXp={};
 for(const [k,v] of pairs(abilities)){
   const a=ability(v)||ability(k),xp=v?.experience??v?.xp??v?.totalExperience;
   if(a&&xp!=null&&Number.isFinite(+xp)&&+xp>=0)abilityXp[a]=+xp;
 }
 const labSettings={skipThresholds:{}};
 for(const key of ['maxAttemptsPerRoom','rushForExitFloor','fullAutoFloor']){
   const n=count(stat['labyrinth'+keyOf(key)]);
   if(n!=null)labSettings[key]=n;
 }
 for(const k of ['autoStartNextRun','shroudAutoUse','manualPathIgnoreSkip']){
   const v=stat['labyrinth'+keyOf(k)];
   if(typeof v==='boolean')labSettings[k]=v;
 }
 for(const k of ['torch','shroud','beacon']){
   const hrid=item(stat['labyrinth'+keyOf(k)+'Hrid']);
   if(hrid)labSettings[k]=hrid;
 }
 for(const key of [...Object.keys(life),...Object.keys(foes)]){
   const threshold=stat['labyrinthSkip'+keyOf(key)];
   if(Number.isSafeInteger(threshold))labSettings.skipThresholds[key]=threshold;
 }
 const skillingDrinks={};
 for(const key of Object.keys(life)){
   const drinks=get(s.actionTypeDrinkSlotsDict,'/action_types/'+key);
   if(drinks!=null)skillingDrinks[key]=arr(3,i=>item(get(drinks,i))||null);
 }
 return {actionQueue,abilityXp,labSettings,skillingDrinks,
   communityBuffs:buffs(s.communityBuffs??s.communityBuffMap??s.communityBuffDict,'community_buff_types'),
   personalBuffs:buffs(s.characterBuffs,'personal_buff_types')};
}
function snapshot(){
 const url=new URL(win.location.href), ids=url.searchParams.getAll('characterId');
 const id=ids[0];
 if(url.origin!=='https://www.milkywayidlecn.com'||!/^\/game\/?$/.test(url.pathname)||ids.length!==1||!/^[1-9]\d*$/.test(id))
   fail(t('请打开带有唯一 characterId 的国服角色页。','Open a CN game tab with one characterId.'));
 const found=findGame(id);
 if(found.pending)return found;
 const {s,name,gameMode}=found;
 const items=[], equipment={};
 for(const [,x] of pairs(s.characterItemMap??s.characterItems)){
   if(!x||Number(x.count)===0)continue;
   const slot=val(x.itemLocationHrid,'item_locations'), plus=Number(x.enhancementLevel??0);
   if(!item(x)||!slot||!positive(x.count,Number.MAX_SAFE_INTEGER)||num(plus,20)!==plus||
     (x.characterId!=null&&String(x.characterId)!==id))fail(t('物品归属或数量异常，本次不合并。','Item owner or quantity mismatch. This inventory was excluded.'));
   items.push({itemHrid:item(x),count:+x.count,enhancementLevel:plus,itemLocationHrid:slot});
   if(Object.hasOwn(slots,asSlot(slot.split('/').pop())))equipment[slot]=x;
 }
 const bag=items.filter(x=>x.itemLocationHrid==='/item_locations/inventory');
 if(!bag.length||(!bag.some(x=>x.itemHrid==='/items/coin')&&bag.length<50))fail(t('背包仍在加载，请稍后重试。','Inventory is still loading. Try again shortly.'));
 const skills={}, skillXp={}, abilityLevels=filterLevels(s.characterAbilityMap??s.characterAbilityDict??s.characterAbilities,'abilities','abilityHrid');
 for(const [k,x] of pairs(s.characterSkillMap??s.characterSkills)){
   const sk=val(x.skillHrid||x.hrid||k,'skills').slice(8);
   if(Object.hasOwn(life,sk)||Object.hasOwn(combat,sk)){
     skills[sk]=num(x.level??x.currentLevel??x,300);
     const xp=x.experience??x.xp;
     if(xp!=null&&Number.isFinite(+xp)&&+xp>=0)skillXp[sk]=+xp;
   }
 }
 if(Object.keys(skills).length!==17||Object.values(skills).includes(0))fail(t('17 项技能尚未读全，未生成不完整的配置。','Waiting for all 17 skills. Try scanning again.'));
 const stat=s.characterSetting||{},info=s.characterInfo||{};
 const lab={}, roomIds={},crate={};
 for(const field of ['TorchCap','ShroudCap','BeaconCap','CooldownHours','FullAutoLevel','SkillingSuccessLevel','SkillingDoubleProgressLevel','SkillingEfficiencyLevel','SkillActionSpeedLevel','CombatDamageLevel','AttackSpeedLevel','CastSpeedLevel','CriticalRateLevel','ExperienceLevel','Entries']){
   const k='labyrinth'+field;
   if(Number.isInteger(info[k]))lab[k]=info[k];
 }
 for(const k of [...Object.keys(life),...Object.keys(foes)])roomIds[k]=num(stat['labyrinthLoadout'+keyOf(k)],Number.MAX_SAFE_INTEGER);
 for(const k of ['coffee','food','tea'])crate[k]=item(s.characterLabyrinth?.[k+'CrateItemHrid']||stat['labyrinth'+keyOf(k)+'CrateHrid']);
 const stones=readTalismans(s,id);
 const current=parseSetup({equipment,abilities:arr(5,i=>pairs(s.characterAbilityMap??s.characterAbilityDict??s.characterAbilities).find(([,a])=>a.slotNumber===i+1)?.[1]),
   food:get(s.actionTypeFoodSlotsDict,'/action_types/combat'),drinks:get(s.actionTypeDrinkSlotsDict,'/action_types/combat'),
   abilityCombatTriggersMap:s.abilityCombatTriggersDict,consumableCombatTriggersMap:s.consumableCombatTriggersDict,slottedTalismans:stones.all},abilityLevels,id);
 const presets={};
 for(const [,p] of pairs(s.characterLoadoutDict)){
   if(!positive(p?.id,Number.MAX_SAFE_INTEGER))continue;
   const st=stones.preset(p);
   presets[p.id]={...parseSetup({...p,slottedTalismans:st.resolved},abilityLevels,id),
     tools:gear(p.wearableMap??p.equipment,id,true),
     talismanIdMap:st.ids,name:String(p.name||p.id),type:val(p.actionTypeHrid,'action_types')};
 }
 const achievements=Object.fromEntries(pairs(s.characterAchievementMap).filter(([k,a])=>val(k,'achievements')&&a.isCompleted).map(([k])=>[k,true]));
 const houseRooms=filterLevels(s.characterHouseRoomDict,'house_rooms','houseRoomHrid');
 const guildBuffs=filterLevels(s.characterGuildBuffDict,'guild_buffs','guildBuffHrid');
 const warnings=[];
 if(stones.status()==='unavailable')warnings.push(['未读取到符石表，数量未知','Talisman collection unavailable. Count unknown.']);
 if(stones.status()==='partial')warnings.push(['部分符石或预设引用待核对','Some talismans or preset references need review.']);
 if(!Object.keys(presets).length)warnings.push(['没有读到保存配装','No saved loadouts found']);
 if(!Object.keys(abilityLevels).length)warnings.push(['没有读到技能等级','Ability levels unavailable']);
 if(!s.characterHouseRoomDict||!s.characterGuildBuffDict||!s.characterAchievementMap)warnings.push(['房间、神龛或成就数据不完整','Room, shrine or achievement data incomplete']);
 return {id,name:String(name),observedAt:new Date().toISOString(),skills,skillXp,gameMode,items,inventoryRows:bag.length,
    talismans:stones.all,talismanStatus:stones.status(),
    abilityLevels,lab,roomIds,crate,current,presets,houseRooms,guildBuffs,achievements,warnings,
    ...extraFields(s,stat,s.characterAbilityMap??s.characterAbilityDict??s.characterAbilities)};
}

return {snapshot,life,combat,slots,foes,item,ability,num,positive,fail,asSlot,parseSetup};
}
const {snapshot:readDirect,life,combat,slots,foes,item,ability,num,positive,fail,asSlot,parseSetup}=makeReader(win,t);

function readInPage(){
 // In an isolated world DOM nodes are visible but their React properties are not.
 // Use one synchronous, non-bubbling reply on this specific temporary script.
 const node=document.createElement('script');
 let reply;
 node.addEventListener('herd-read',e=>{if(e.target===node&&typeof e.detail==='string')reply=e.detail},{once:true});
 try{
   node.textContent='(()=>{"use strict";const node=document.currentScript;let result;try{'+
     'result=('+makeReader.toString()+')(window,(zh,en)=>'+(lang==='en'?'en':'zh')+').snapshot()'+
     '}catch(err){result={error:err.message}}'+
     'node.remove();node.dispatchEvent(new CustomEvent("herd-read",{detail:JSON.stringify(result)}))})()';
   (document.head||document.documentElement).appendChild(node);
 }catch{
   return {pending:'BLOCKED'};
 }finally{node.remove()}
 if(!reply)return {pending:'BLOCKED'};
 const data=JSON.parse(reply);
 if(data.error)fail(data.error);
 return data;
}
function snapshot(){
 let data=readDirect();
 if(data.pending==='CONTEXT')data=readInPage();
 if(data.pending){
   const advice={
     MOUNT:t('游戏页尚未挂载。请进入角色后再重读。','Open a character and wait for the game page to mount.'),
     LOADING:t('角色正在同步或连接已断开。请等游戏恢复后重读。','Character is syncing or disconnected. Rescan when connected.'),
     CONTEXT:t('网页没有可识别的游戏组件。请确认当前显示的是角色页。','No game components found. Check that the character is visible.'),
     STATE:t('页面已加载，但尚未找到角色状态。请检查脚本版本和游戏连接。','Page loaded, but no character state found. Check the script version and game connection.'),
     BLOCKED:t('脚本无法读取游戏页面环境。请检查 Tampermonkey 的站点权限。','Page context unavailable. Check Tampermonkey site access.')
   };
   const err=new Error('['+data.pending+'] '+advice[data.pending]);
   err.retry=data.pending!=='BLOCKED';
   throw err;
 }
 const ids=new URL(location.href).searchParams.getAll('characterId');
 if(ids.length!==1||ids[0]!==data.id||!Array.isArray(data.items)||!data.inventoryRows)
   fail(t('读取结果与当前角色不一致，请重新读取。','The result does not match the current character. Rescan.'));
 return data;
}
async function readySnapshot(maxWait){
 const url=location.href, started=performance.now();
 for(;;){
   if(location.href!==url)fail(t('读取期间切换了角色，请重读。','Character changed during the scan. Rescan.'));
   try{return snapshot()}catch(e){
     if(!e.retry||performance.now()-started>=maxWait)throw e;
     await wait(250);
   }
 }
}
const clone=x=>JSON.parse(JSON.stringify(x));
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const sign=x=>JSON.stringify(x);
const stock=(p,k)=>p.items.filter(x=>x.itemHrid==='/items/'+k&&x.itemLocationHrid==='/item_locations/inventory'&&x.enhancementLevel===0).reduce((a,x)=>a+x.count,0);
function owned(p,key){
 const all=p.items.filter(x=>x.itemHrid==='/items/'+key&&
  (x.itemLocationHrid==='/item_locations/inventory'||Object.hasOwn(slots,asSlot(x.itemLocationHrid.split('/').pop()))));
 return all.length?Math.max(...all.map(x=>x.enhancementLevel)):-1;
}
const mimicGear={weapon:'griffin_bulwark',feet:'pathbreaker_boots_refined',ring:'ring_of_critical_strike',earrings:'earrings_of_critical_strike'};
const mimicSkills=['invincible','provoke','berserk','spike_shell','retribution'];
const necklaces={tailoring:'efficiency',woodcutting:'efficiency',cheesesmithing:'speed',crafting:'speed',brewing:'speed',cooking:'speed'};
let splitRooms=false;
function sharedLife(p,k){
 return p.roomIds[k]&&Object.keys(life).some(q=>q!==k&&p.roomIds[q]===p.roomIds[k]);
}
function draft(p,k){
 const id=p.roomIds[k], base=p.presets[id];
 if(!base)fail(t('未找到这间房绑定的预设。请先在游戏里绑定，重新分析。','Assign a loadout to this room in the game, then scan again.'));
 const result=clone(base);
 if(k==='mimic'){
   for(const [slot,key] of Object.entries(mimicGear))
     result.equipment[slot]={itemHrid:'/items/'+key,enhancementLevel:Math.max(0,owned(p,key))};
   const old=result.abilities.map(ability);
   old.forEach(a=>delete result.triggerMap[a]);
   result.abilities=mimicSkills.map(key=>{
     const a='/abilities/'+key;
     result.triggerMap[a]=key==='provoke'?[]:[{dependencyHrid:'/combat_trigger_dependencies/self',
       conditionHrid:'/combat_trigger_conditions/'+key,comparatorHrid:'/combat_trigger_comparators/is_inactive',value:0}];
     return {abilityHrid:a,level:p.abilityLevels[a]||1};
   });
 }else{
   const neck='necklace_of_'+(!splitRooms&&sharedLife(p,k)?'speed':necklaces[k]);
   result.equipment.neck={itemHrid:'/items/'+neck,enhancementLevel:Math.max(0,owned(p,neck))};
 }
 return result;
}
function issues(p,d){
 const missing=[];
 for(const g of Object.values(d.equipment)){
   const have=owned(p,g.itemHrid.slice(7));
   if(have<g.enhancementLevel)missing.push(label(g.itemHrid)+(have<0?t(' 缺件',' missing'):t(' 最高 +',' available up to +')+have));
 }
 for(const a of d.abilities)if(a&&!p.abilityLevels[a.abilityHrid])missing.push(label(a.abilityHrid)+t(' 未学',' not learned'));
 for(const k of [...d.food,...d.drinks])if(k&&!stock(p,k.slice(7)))missing.push(label(k)+t(' 仓内为零',' out of stock'));
 if(d.drinks.some(x=>/\/(super|ultra)_.*coffee$/.test(x)))missing.push(t('含超级或究极咖啡，请核对用途','Check whether you want to spend Super or Ultra Coffee.'));
 return missing;
}
function displayGear(g){return g?label(g.itemHrid)+' +'+g.enhancementLevel:t('空','Empty')}
function diffs(base,d){
 const rows=[];
 function put(where,from,to,key){
   if(from!==to)rows.push({where,from,to,key});
 }
 for(const [slot,cn] of Object.entries(slots)){
   const g=d.equipment[slot];
   put(t(cn,displayId(slot)),displayGear(base.equipment[slot]),displayGear(g),item(g));
 }
 const rules=(x,id)=>x.triggerMap[id]?.map(t=>[label(t.dependencyHrid),label(t.conditionHrid),label(t.comparatorHrid),t.comparatorHrid.includes('/is_')?'':t.value].join(' ').trim()).join(t('、',', '))||t('无条件','Always');
 for(const [kind,title] of [['abilities',t('技能','Ability ')],['food',t('食物','Food ')],['drinks',t('饮料','Drink ')]]){
   const a=kind==='abilities'?ability:item;
   d[kind].forEach((v,i)=>{
     const k=a(v), from=a(base[kind][i]);
     put(title+(i+1),label(from),label(k),k);
     if(k)put(label(k)+t(' 触发',' trigger'),from===k?rules(base,k):t('待核对','Review'),rules(d,k),k);
   });
 }
 if(sign(d.slottedTalismans)!==sign(base.slottedTalismans))put(t('符石','Talismans'),sign(base.slottedTalismans),sign(d.slottedTalismans),'');
 return rows;
}
function player(p,setup,i){
 const {equipment,abilities,food,drinks,triggerMap,slottedTalismans}=setup;
 return {id:String(i+1),selected:true,name:p.name,levels:Object.fromEntries(Object.keys(combat).map(k=>[k,p.skills[k]])),
   abilityLevels:p.abilityLevels,equipment,abilities,food,drinks,triggerMap,slottedTalismans,
   houseRooms:p.houseRooms,guildBuffs:p.guildBuffs,achievements:p.achievements,combatScrolls:{}};
}
function roomData(p,setup,level){
 if(!positive(level,400))fail(t('房间等级应为 1 到 400。','Choose a room level from 1 to 400.'));
 const data=player(p,setup,0);
 data.food=[];data.drinks=[];
 data.triggerMap=Object.fromEntries(Object.entries(data.triggerMap).filter(([k])=>ability(k)));
 const lab={};
 for(const field of ['CombatDamage','AttackSpeed','CastSpeed','CriticalRate','Experience']){
   const k='labyrinth'+field+'Level';
   if(p.lab[k]==null)fail(t('暂未读全迷宫战斗增益。请打开迷宫页后重读。','Labyrinth upgrades unavailable. Open Labyrinth, then rescan.'));
   lab[k]=p.lab[k];
 }
 const result={source:'mwi-labyrinth-calc-clear-rate-overlay',version:1,monsterHrid:'/monsters/mimic',
    roomLevel:+level,ownerKey:'live:'+p.id,roomType:'combat',uiLanguage:lang,importSet:{player:data,labyrinth:lab}};
 for(const key of ['coffee','food','tea']){
   const v=p.crate[key];
   if(v&&!new RegExp('^/items/(basic|advanced|expert)_'+key+'_crate$').test(v))fail(t('无法识别补给箱。','Unknown supply crate.'));
   if(v)result[key+'CrateItemHrid']=v;
 }
 return result;
}
const idFor=()=>crypto.randomUUID();
const ttl=90000;
const gmGet=k=>GM_getValue(prefix+k,null);
const gmPut=(k,v)=>GM_setValue(prefix+k,v);
const remove=k=>GM_deleteValue(prefix+k);
const all=()=>GM_listValues().filter(k=>k.startsWith(prefix)).map(k=>k.slice(prefix.length));
const fresh=t=>Number.isFinite(t)&&Date.now()-t>=0&&Date.now()-t<ttl;
function purge(){
 for(const k of all())if(k!=='library'&&k!=='preferences'&&!fresh(gmGet(k)?.time))remove(k);
}
purge();
const host=document.createElement('div');
host.id='mwi-allround';
const shadow=host.attachShadow({mode:'closed'});
const $=s=>shadow.querySelector(s);
shadow.innerHTML=`<style>
/* Theme variables apply only to the assistant's shadow tree. */
:host{all:initial;position:fixed;right:14px;top:12%;z-index:2147483600;font:14px/1.55 "Segoe UI","Microsoft YaHei UI",system-ui,sans-serif;
 --base:#f2f7f7;--surface:#fff;--control:#ebf3f5;--edge:#c9dadd;--text:#183343;--faint:#4d6673;--accent:#086b60;--action:#096b5e;--on:#fff;--warn:#8b4e0b;--notice:#fff4dc;color:var(--text);color-scheme:light}
:host([data-palette=dark]){--base:#102431;--surface:#183342;--control:#213f50;--edge:#385866;--text:#e8f5fa;--faint:#b5ccd5;--accent:#81e6ce;--action:#78e1c2;--on:#0d3935;--warn:#ffd394;--notice:#433725;color-scheme:dark}
*{box-sizing:border-box}button,select,input{font:inherit;border:1px solid var(--edge);border-radius:8px;background:var(--control);color:var(--text);padding:6px 10px;max-width:100%;min-width:0;cursor:pointer}
button:hover,select:hover{border-color:var(--accent);color:var(--accent)}button:disabled{opacity:.55;cursor:wait}
button.on,.primary,button.on:hover,.primary:hover{color:var(--on);background:var(--action);border-color:var(--action);font-weight:600}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
#launcher{filter:drop-shadow(0 4px 10px #14293844);display:flex;gap:3px}
#launcher[hidden],#quick[hidden]{display:none}
section{width:min(470px,94vw);border:1px solid var(--edge);border-radius:16px;background:var(--base);box-shadow:0 12px 40px #071d3338;max-height:84dvh;overflow:auto}
.snapshot{margin:0;padding:12px}.snapshot h3{margin:0}.snapshot table{margin:8px 0;width:100%;table-layout:fixed}
.snapshot th{font-size:12px;color:var(--faint);font-weight:500;text-align:right}
.snapshot td{text-align:right;font-variant-numeric:tabular-nums}
.snapshot :is(th,td):first-child{width:37%;text-align:left}
.snapshot td small{display:block}.snapshot button{width:100%;margin:6px 0}
.snapshot .warn{margin:6px 0;font-size:13px}
#extras>summary{font-weight:600}#extras[open]>summary{margin-bottom:10px}
header,.row,nav{display:flex;align-items:center;gap:6px;flex-wrap:wrap}header{padding:12px 14px;border-bottom:1px solid var(--edge);background:var(--surface)}
header b{font-size:18px;letter-spacing:.2px;margin-right:auto;color:var(--accent)}header select{font-size:13px}
#body{padding:12px;overflow-wrap:anywhere}nav{margin:12px 0}nav button{flex:1;white-space:nowrap;padding:6px}
h3{font-size:16px;margin:0 0 6px}p{margin:6px 0}small,.sub{color:var(--faint);font-size:12.5px}summary{cursor:pointer}
article,details{border:1px solid var(--edge);background:var(--surface);border-radius:11px;padding:12px;margin-top:10px}
strong,.good{color:var(--accent)}.warn{color:var(--warn)}table{color:var(--text);font-size:13px;width:100%;border-collapse:collapse}td{padding:6px 4px;border-top:1px solid var(--edge)}td:first-child{min-width:52px}td:last-child{color:var(--accent)}input[type=number]{width:80px}
#note{margin:0;padding:9px 12px;color:var(--warn);background:var(--notice);overflow-wrap:anywhere;max-height:16vh;overflow:auto}#note:empty{display:none}
@media(max-width:550px){:host{right:6px;top:6%;font-size:13px}section{max-height:89dvh}#body,header{padding:9px}button,select{padding:6px 7px}nav button{padding:6px 3px}td{font-size:12px}}
</style>
<div id="launcher"><button id="quick" class="primary" hidden></button><button id="open"></button></div>
<section hidden><header>
<b id="brand"></b>
<select id="language" aria-label="语言 / Language"><option value="zh">中文</option><option value="en">EN</option></select>
<select id="theme"><option value="auto"></option><option value="light"></option><option value="dark"></option></select>
<button id="close"></button>
<div class="row" style="width:100%"><button id="scan"></button><button id="side"></button><small>MWI Herd · 0.3.1</small></div>
</header>
<div id="note" role="status"></div><div id="body"></div></section>`;
document.body.append(host);
const darkQuery=window.matchMedia('(prefers-color-scheme: dark)');
function palette(){
 host.dataset.palette=theme==='auto'?(darkQuery.matches?'dark':'light'):theme;
}
let refreshBody=()=>{};
function repaint(){
 host.lang=t('zh-CN','en');
 $('#language').value=lang;
 $('#theme').value=theme;
 $('#theme').setAttribute('aria-label',t('主题','Theme'));
 const names=[t('跟随系统','System'),t('浅色','Light'),t('深色','Dark')];
 [...$('#theme').options].forEach((o,i)=>o.textContent=names[i]);
 $('#brand').textContent=t('水桶牛','MWI Herd');
 $('#quick').hidden=!game;
 $('#quick').textContent=t('水桶牛 · 导出快照','MWI Herd · Export');
 $('#open').textContent=game?t('预览','Preview'):t('打开水桶牛','Open MWI Herd');
 $('#scan').textContent=t('一键重读','Rescan tabs');
 $('#side').textContent=t('移边','Switch sides');
 $('#close').textContent=t('收起','Hide');
 palette();
}
function changePrefs(next){
 const relabel=lang!==next.lang;
 lang=next.lang;theme=next.theme;
 repaint();
 if(!relabel)return;
 const controls=[...shadow.querySelectorAll('#body select, #body input[type=number]')].map(el=>[el.id,el.value]);
 const expanded=[...shadow.querySelectorAll('details')].map(el=>el.open);
 const y=$('section').scrollTop;
 $('#note').textContent='';
 refreshBody();
 for(const [id,value] of controls)if($('#'+id))$('#'+id).value=value;
 shadow.querySelectorAll('details').forEach((el,i)=>el.open=!!expanded[i]);
 $('section').scrollTop=y;
}
$('#theme').onchange=$('#language').onchange=()=>{
 const next={lang:$('#language').value,theme:$('#theme').value};
 changePrefs(next);GM_setValue(prefKey,next);
};
GM_addValueChangeListener(prefKey,(_k,_prev,next,remote)=>{
 if(remote&&['en','zh'].includes(next?.lang)&&['auto','dark','light'].includes(next.theme))changePrefs(next);
});
darkQuery.addEventListener('change',palette);
repaint();
const note=msg=>$('#note').textContent=msg;
function visible(v){$('section').hidden=!v;$('#launcher').hidden=v}
$('#close').onclick=()=>visible(false);
$('#side').onclick=()=>{
 const left=host.style.left;
 host.style.left=left?'':'10px';host.style.right=left?'':'auto';
};
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const button=(act,title,primary=false)=>`<button data-do="${act}" class="${primary?'primary':''}">${esc(title)}</button>`;
function download(obj,file){
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)],{type:'application/json'}));
 a.download=file+'.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),20000);
}
function notifyError(err){note(err?.message||t('无法完成，请刷新后重试。','Refresh the page and try again.'))}
function bind(parent,fn){
 parent.addEventListener('click',e=>{
   const btn=e.target.closest('[data-do]');if(!btn||!e.isTrusted)return;
   note('');
   Promise.resolve().then(()=>fn(btn.dataset.do)).catch(notifyError);
 });
}
function handoffRoom(payload){
 const id=idFor(), tab=win.open(SIM+'/?handoff='+id+'#labyrinth','_blank');
 if(!tab)fail(t('弹窗被阻止。请允许打开 LayU。','Pop-up blocked. Allow LayU to open.'));
 const cleanup=()=>{clearInterval(timer);win.removeEventListener('message',receive)};
 function receive(e){
   if(e.origin!==SIM||e.source!==tab||e.data?.id!==id||e.data.type!=='mwi-planner-ready')return;
   cleanup();tab.postMessage({type:'mwi-planner-delivery',kind:'room',id,payload},SIM);
   note(t('已交给 LayU。请核对单房配置，运行由我们确认。','Sent to LayU. Check the room setup before starting the simulation.'));
 }
 win.addEventListener('message',receive);
 const end=Date.now()+55000;
 const timer=setInterval(()=>{
   if(tab.closed||Date.now()>end){cleanup();note(t('LayU 未接收。请核对站点与弹窗设置，或下载单房 JSON。','No response from LayU. Check pop-up settings or download the room JSON.'));return}
   tab.postMessage({type:'mwi-planner-offer',id},SIM);
 },350);
 note(t('等待 LayU 的迷宫页面接收…','Waiting for LayU Labyrinth…'));
}
function sendTeam(payload){
 const id=idFor(), k='team:'+id;
 gmPut(k,{time:Date.now(),payload});
 if(!win.open(SIM+'/?cowDraft='+id+'#simulator','_blank')){remove(k);fail(t('请允许打开 LayU 弹窗。','Allow pop-ups to open LayU.'))}
 setTimeout(()=>remove(k),ttl);
 note(t('仅传递战斗配置。请到 LayU 确认替换，核对队员和地图。','Combat setup sent. Confirm replacement in LayU and check the party and zone.'));
}
async function receiveTeam(){
 const id=new URL(location.href).searchParams.get('cowDraft');
 if(!/^[a-f0-9-]{36}$/.test(id))return;
 const k='team:'+id, packet=gmGet(k);
 if(!fresh(packet?.time)||!packet.payload?.players?.length){host.remove();return}
 remove(k);
 const config=packet.payload;
 visible(true);$('#scan').hidden=true;
 $('#open').onclick=()=>visible(true);
 refreshBody=()=>{$('#body').innerHTML=`<h3>${t('导入 LayU 战斗模拟器','Import into LayU')}</h3><p>${config.players.map(p=>esc(p.name)).join(' · ')}</p><p>${t('将替换规划助手当前草稿。先保存需要保留的修改。不会自动开跑。','This will replace the current planner draft. Save any changes you want to keep first. The simulation will not start automatically.')}</p>
 <div class="row">${button('replace',t('替换当前草稿','Replace draft'),true)}${button('save',t('保存 JSON','Save JSON'))}</div>`};
 refreshBody();
 bind($('#body'),async act=>{
   if(act==='save')return download(config,'MWI-team');
   const root=win.document.querySelector('#simulator');
   if(!root||root.hidden||location.hash!=='#simulator')fail(t('请打开 LayU 的战斗模拟器。','Open the LayU combat simulator.'));
   const dlg=()=>win.document.querySelector('.sim-party-add-dialog[open]')||win.document.querySelector('.sim-party-add-dialog:not([hidden]) [data-sim-party-paste-input]')?.closest('.sim-party-add-dialog');
   if(!dlg())root.querySelector('[data-sim-modal="partyAdd"]')?.click();
   for(let i=0;i<20&&!dlg()?.querySelector('[data-sim-party-paste-input]');i++)await wait(100);
   const dialog=dlg(), box=dialog?.querySelector('[data-sim-party-paste-input]'), submit=dialog?.querySelector('[data-sim-party-replace-submit]');
   if(!box||!submit||submit.disabled)fail(t('请切到规划助手版并打开「添加队员」后重试，也可保存 JSON 手动导入。','Switch to Planner, open Add Member and try again, or import the JSON manually.'));
   box.value=JSON.stringify(config);box.dispatchEvent(new win.Event('input',{bubbles:true}));submit.click();
   await wait(500);
   note(dialog.querySelector('.sim-party-paste-error')?.textContent?.trim()||t('已交给模拟器。请检查队伍、地图、食饮和卷轴开关。','Sent to the simulator. Review the party, zone, supplies and scroll settings.'));
 });
}
if(!game){receiveTeam().catch(notifyError);return}

const tabId=idFor();
GM_addValueChangeListener(prefix+'request',async (_k,_old,req,remote)=>{
 if(!remote||!fresh(req?.time)||Date.now()-req.time>5000||typeof req.id!=='string')return;
 const k='reply:'+req.id+':'+tabId;
 let result;
 try{result={data:await readySnapshot(750)}}catch{result={error:t('有游戏页未就绪或角色不符','Game tab unavailable or character mismatch')}}
 gmPut(k,{...result,time:Date.now()});
 setTimeout(()=>remove(k),15000);
});
let profiles=[],focus='',page='overview',target='mimic',sourceId='',drafts={},chosen={},notice=[],loaded=null,roomLevel=190;
const current=()=>profiles.find(p=>p.id===focus);
let showTools=false, scanInfo=null;
const rooms={mimic:'宝箱怪',...Object.fromEntries(Object.keys(necklaces).map(k=>[k,life[k]]))};
const maps={golem_cave:'魔像洞穴',sorcerers_tower:'巫师塔',infernal_abyss:'地狱深渊'};
Object.assign(labels,maps);
const select=(id,choices,selected)=>`<select id="${id}">${choices.map(([v,l])=>`<option value="${esc(v)}" ${String(v)===String(selected)?'selected':''}>${esc(l)}</option>`).join('')}</select>`;
function ownCheck(){
 const p=snapshot();
 if(!profiles.some(q=>p.id===q.id&&p.name===q.name))fail(t('当前游戏角色已变动。请重新读取。','The active character changed. Rescan.'));
 return p;
}
function pick(p){
 const k=chosen[p.id];
 return k==='loaded'?drafts[p.id]:p.presets[k]||p.current;
}
async function scan(){
 if($('#scan').disabled)return;
 visible(true);$('#scan').disabled=true;note(t('正在读取本窗口与其他已打开的角色页…','Reading open character tabs…'));
 profiles=[];$('#body').replaceChildren();purge();
 try{
   const p=await readySnapshot(2250),id=idFor(), time=Date.now();
   gmPut('request',{id,time});await wait(1600);
   const seen=new Map([[p.id,p]]), problems=[];
   let unreadableReplies=0,duplicateReplies=0;
   for(const k of all().filter(k=>k.startsWith('reply:'+id+':'))){
     const reply=gmGet(k);remove(k);
     if(!reply?.data){unreadableReplies++;problems.push(['另有页面未就绪','Another tab is not ready']);continue}
     const q=reply.data;
     if(seen.has(q.id)){duplicateReplies++;problems.push([q.name+' 重复页只计一次',q.name+' counted once across duplicate tabs']);continue}
     seen.set(q.id,q);
   }
   const verify=await readySnapshot(750);
   if(verify.id!==p.id||verify.name!==p.name)fail(t('读取期间切换了角色，请重读。','The character changed during the scan. Try again.'));
   seen.set(p.id,verify);
   profiles=[...seen.values()];focus=p.id;
   scanInfo={characters:profiles.length,unreadableReplies,duplicateReplies};
   if(loaded){
     try{loadConfig(loaded)}catch{loaded=null;drafts={};chosen={};problems.push(['原文件和本轮角色不匹配，已移除草稿','The saved route did not match this scan. Draft cleared.'])}
   }
   for(const q of profiles)if(chosen[q.id]&&chosen[q.id]!=='loaded'&&!q.presets[chosen[q.id]])chosen[q.id]='';
   notice=problems;note('');render();
 }finally{$('#scan').disabled=false}
}
function loadConfig(raw){
 const entries=(raw?.format==='mwi-vue-solo'?[raw.player]:raw?.format==='mwi-vue-group'?raw.players:[]);
 if(!Array.isArray(entries)||!entries.length)fail(t('需要配装台或 LayU 导出的组队 / 单人 JSON。','Choose a party or solo JSON exported by LayU or the loadout planner.'));
 const next={}, order=[];
 for(const r of entries.filter(x=>x&&x.selected!==false)){
   const matches=profiles.filter(p=>p.name===r.name&&(r.characterId==null||String(r.characterId)===p.id));
   if(matches.length!==1||next[matches[0]?.id])fail(t('找不到唯一对应的角色 ','No unique match for ')+String(r.name||t('未命名','unnamed'))+t('，先同时打开对应游戏页。','. Open the matching game tabs together.'));
   const p=matches[0];
   if(!r.equipment||!Array.isArray(r.abilities))fail(t('缺装备或技能，未采用。','Equipment or ability data missing. Import skipped.'));
   next[p.id]=parseSetup(r,p.abilityLevels);
   order.push(p.id);
 }
 if(!order.length||order.length>5)fail(t('请提供 1–5 名已选队员。','Include 1–5 active party members.'));
 const s=raw.simulationSettings||{};
 const zone=/^\/actions\/combat\/[a-z_0-9]+$/.test(s.zoneHrid)?s.zoneHrid:'';
 if(!zone&&s.zoneHrid)fail(t('地图格式无法识别。','Unknown zone format.'));
 const dungeon=s.useDungeon===true;
 if(dungeon&&!/^\/actions\/combat\/[a-z_0-9]+$/.test(s.dungeonHrid))fail(t('副本地址不受支持。','Unsupported dungeon identifier.'));
 loaded=raw;drafts=next;
 profiles.sort((a,b)=>(next[a.id]?order.indexOf(a.id):100)-(next[b.id]?order.indexOf(b.id):100));
 chosen=Object.fromEntries(profiles.map(p=>[p.id,next[p.id]?'loaded':'skip']));
 target='loaded';focus=next[focus]?focus:order[0];page='draft';sourceId='';
}
function checkScanAge(members){
 const now=Date.now();
 const stale=members.filter(member=>{
   const age=now-Date.parse(member.observedAt);
   return !Number.isFinite(age)||age<0||age>300000;
 });
 if(stale.length){
   const names=stale.map(member=>member.name).join(t('、',', '));
   fail(names+t(' 的数据超过 5 分钟或时间异常。请一键重读，或从队伍中排除过期角色。',
                ' · Scan is over five minutes old or has an invalid time. Rescan tabs or exclude stale members.'));
 }
}
function teamData(){
 const s=loaded?.simulationSettings||{};
 const members=profiles.filter(p=>chosen[p.id]!=='skip');
 if(!members.length||members.length>5)fail(t('请选择 1–5 个角色。','Choose 1–5 characters.'));
 checkScanAge(members);
 const simulationSettings={mode:'zone',useDungeon:s.useDungeon===true,
   zoneHrid:s.zoneHrid||'/actions/combat/'+$('#zone').value,dungeonHrid:s.useDungeon?s.dungeonHrid:'',
   difficultyTier:s.zoneHrid?num(s.difficultyTier,10):num($('#tier').value,10),
   simulationTimeHours:positive($('#hours').value,720)||24,isTask:false,isGuildTrial:false,combatScrollsEnabled:false};
 return {format:'mwi-vue-group',version:2,players:members.map((p,i)=>player(p,pick(p),i)),simulationSettings};
}
const modifierLabels={
 auto_attack_damage:'自动攻击伤害',ability_damage:'技能伤害',attack_speed:'攻击速度',cast_speed:'施法速度',
 ability_haste:'技能急速',critical_rate:'暴击率',critical_damage:'暴击伤害',melee_accuracy:'近战精准度',
 ranged_accuracy:'远程精准度',magic_accuracy:'魔法精准度',melee_damage:'近战伤害',ranged_damage:'远程伤害',
 magic_damage:'魔法伤害',defensive_damage:'防御伤害',physical_amplify:'物理增幅',elemental_amplify:'元素增幅',
 healing_amplify:'治疗增幅',armor_penetration:'护甲穿透',elemental_penetration:'元素穿透',thorns:'荆棘',
 max_hitpoints:'最大HP',max_manapoints:'最大MP',melee_evasion:'近战闪避',ranged_evasion:'远程闪避',
 magic_evasion:'魔法闪避',armor:'护甲',elemental_resistance:'元素抗性',damage_taken:'承受伤害',
 tenacity:'韧性',threat:'威胁',hp_regen:'生命恢复',mp_regen:'法力恢复',
 combat_drop_rate:'战斗掉落率',combat_rare_find:'战斗稀有发现',combat_experience:'战斗经验',stamina_experience:'耐力经验',
 intelligence_experience:'智力经验',attack_experience:'攻击经验',defense_experience:'防御经验',melee_experience:'近战经验',
 ranged_experience:'远程经验',magic_experience:'魔法经验',smite:'制裁',overkill:'过量伤害',
 echo:'回响',shatter:'破甲',fortify:'坚守',consistency:'稳定',
 abundance:'丰饶',prosperity:'招财',invigoration:'振奋',conservation:'节用',epiphany:'顿悟',
 essence_find:'精华发现',rare_find:'稀有发现',experience:'经验',speed:'速度',efficiency:'效率',challenge_success:'挑战成功率'
};
function modifierName(hrid){
 if(!hrid)return t('未知词条','Unknown modifier');
 const key=hrid.split('/').pop();
 if(lang==='en')return displayId(key);
 if(modifierLabels[key])return modifierLabels[key];
 const [skill,...suffix]=key.split('_');
 const task=skill==='skilling'?'生活':life[skill];
 const suffixLabel=modifierLabels[suffix.join('_')];
 return task&&suffixLabel?task+suffixLabel:displayId(key);
}
function stoneView(p){
 if(!p.talismans)return '';
 const equipped=p.talismans.filter(x=>x.slotIndex>0).length;
 const combatCount=p.talismans.filter(x=>x.talismanTypeHrid==='/talisman_types/combat').length;
 const lifeCount=p.talismans.filter(x=>x.talismanTypeHrid==='/talisman_types/skilling').length;
 const description=(lines,locked)=>lines.map(m=>esc(modifierName(m.hrid))+' G'+(m.grade??'?')+
   (m.hrid&&locked===m.hrid?t('（锁定）',' (locked)'):'')).join(t('、',', '))||t('未读到词条','No modifiers read');
 const rows=p.talismans.map(x=>{
   const used=Object.values(p.presets).filter(r=>x.id&&Object.values(r.talismanIdMap).includes(x.id));
   const kind=x.talismanTypeHrid==='/talisman_types/combat'?t('战斗','Combat'):
     x.talismanTypeHrid==='/talisman_types/skilling'?t('生活','Skilling'):t('未知','Unknown');
   const slot=x.slotIndex===0?t('未佩戴','Unequipped'):x.slotIndex?t('佩戴槽 ','Slot ')+x.slotIndex:t('位置未知','Unknown slot');
   return `<p><b>#${x.id??'?'} · ${kind} · ${slot}</b><br>${description(x.modifiers,x.lockedModifierHrid)}
    ${x.pendingModifiers.length?'<br><span class="warn">'+t('待确认 · ','Pending · ')+description(x.pendingModifiers)+'</span>':''}
    ${used.length?'<br><small>'+t('预设 · ','Loadouts · ')+esc(used.map(r=>r.name).join(' / '))+'</small>':''}</p>`;
 });
 return `<article><strong>${t('符石','Talismans')} · ${p.talismans.length}</strong>　${t('战斗','Combat')} ${combatCount} · ${t('生活','Skilling')} ${lifeCount} · ${t('佩戴','Equipped')} ${equipped}
 ${rows.length?'<details'+(rows.length<=5?' open':'')+'><summary>'+t('全部词条与预设','Modifiers and loadouts')+'</summary>'+rows.join('')+'</details>':''}</article>`;
}
function modeName(mode){
 if(mode==='ironcow')return t('铁牛','Ironcow');
 if(mode==='legacy_ironcow')return t('传统铁牛','Legacy Ironcow');
 if(mode==='standard')return t('标准','Standard');
 return t('模式未知','Unknown mode');
}
function overview(p){
 const bag=stock.bind(null,p), cap=p.lab.labyrinthTorchCap;
 const hasBelt=['talisman_belt','dragon_belt'].some(x=>owned(p,x)>=0);
 const rolled=p.talismans?.filter(x=>x.talismanTypeHrid==='/talisman_types/combat').length||0;
 const cnt=Math.max(0,2-rolled-bag('basic_talisman_core'));
 const pouch=owned(p,'guzzling_pouch');
 const artisan=[3,4].includes(pouch);
 const a=hasBelt?0:artisan?445:500,b=cnt*(artisan?178:200);
 const need={ethereal_fabric:[t('空灵布料','Ethereal Fabric'),a],dragon_leather:[t('龙皮革','Dragon Leather'),a],eternal_cheese:[t('永恒奶酪','Eternal Cheese'),a+b],ancient_lumber:[t('远古木板','Ancient Lumber'),b]};
 const allSkills={...life,...combat};
 const weak=Object.keys(allSkills).sort((x,y)=>p.skills[x]-p.skills[y]);
 return stoneView(p)+`<article><strong>${t('全职业进度','All skills')}</strong>　${t('生活 115','Skilling 115')} · ${Object.keys(life).filter(k=>p.skills[k]>=115).length}/10　${t('战斗 110','Combat 110')} · ${Object.keys(combat).filter(k=>p.skills[k]>=110).length}/7
 <p>${t('最低三项','Lowest three')}　${weak.slice(0,3).map(k=>t(allSkills[k],displayId(k))+' '+p.skills[k]).join(t('、',', '))}</p>
 <p>${t('攻击 ','Attack ')}${p.skills.attack} · ${p.skills.attack<126?t('离 126 差 '+(126-p.skills.attack)+' 级，先核对主修攻击护符',(126-p.skills.attack)+' levels to 126. Check your Attack Charm.'):t('检查防御和副修护符','Review Defense and secondary skill charms.')}</p>
 <small>${t('阶段参考，不代表迷宫毕业。','Milestones only. Check individual rooms for Labyrinth readiness.')}</small>
 <details><summary>${t('全部 17 项技能','All 17 skills')}</summary>${weak.map(k=>t(allSkills[k],displayId(k))+' '+p.skills[k]).join('　')}</details></article>
 <article><strong>${t('迷宫','Labyrinth')}</strong>${t('　入场 ','　Entries ')}${p.lab.labyrinthEntries??t('未知','unknown')}${t('　代币 ','　Tokens ')}${bag('labyrinth_token')}
 <p>${t('普通火把 ','Basic torches ')}${bag('basic_torch')} / ${cap??t('未知','unknown')}　${cap?t('补满需 ','Refill in ')+Math.max(0,Math.ceil((cap-bag('basic_torch'))/10))+t(' 批',' batches'):''}</p>
 <p>${t('斗篷上限 ','Shroud capacity ')}${p.lab.labyrinthShroudCap??t('未知','unknown')}${t('　专业成功 Lv.','　Skilling success Lv.')}${p.lab.labyrinthSkillingSuccessLevel??'?'}</p>
 <small>${t('只看背包，不计已带进迷宫的物资。同房最多 20 试不重复扣火。','Bag only. Excludes supplies already in the Labyrinth. Up to 20 attempts per room share one torch cost.')}</small>
 <p>${button('mimic',t('对比宝箱怪与生活预设','Compare Mimic and skilling loadouts'),true)}</p></article>
 <article><strong>${hasBelt?t('腰带已有','Belt owned'):t('腰带待做','Craft a belt')}${t(' · 仓内核心 ',' · Basic cores in bag ')}${bag('basic_talisman_core')}</strong>
 <p>${t('目标两颗战斗符石，还需制作核心 ','Two combat talismans · cores to craft ')}${cnt} · ${artisan?t('暴饮之囊 +','Guzzling Pouch +')+pouch+t(' 配工匠茶',' with Artisan Tea'):t('未确认暴饮 +3/+4，按原价预留','Full cost without a verified +3/+4 pouch')}</p>
 <table>${Object.entries(need).map(([k,[title,required]])=>`<tr><td>${title}</td><td>${t('现有 ','In stock ')}${bag(k)}</td><td>${t('缺 ','Need ')}${Math.max(0,required-bag(k))}</td></tr>`).join('')}</table>
 <small>${p.talismanStatus==='complete'?t('已扣除现有战斗符石和仓内基础核心。','Owned combat talismans and spare cores are deducted.'):t('符石未读全，缺口仅作上限参考。','Incomplete talisman data. Gaps are upper bounds.')}</small>
 <p>${t('海盗精炼箱 ','Pirate refinement chests ')}${bag('pirate_refinement_chest')}${t(' · 精炼片 ',' · Shards ')}${bag('pirate_refinement_shard')}</p></article>`;
}
function presetOptions(p,withNew){
 return [['',t('当前穿戴','Equipped now')],...Object.entries(p.presets).filter(([,l])=>l.type==='/action_types/combat'||!l.type).map(([id,l])=>[id,l.name]),
   ...(withNew&&drafts[p.id]?[['loaded',t('导入的路线配置','Imported route')]]:[])];
}
function draftView(p){
 if(target==='loaded'&&!drafts[p.id])target='mimic';
 const choice=select('target',[...(drafts[p.id]?[['loaded',t('路线 JSON','Route JSON')]]:[]),...Object.entries(rooms).map(([k,v])=>[k,t(v,displayId(k))])],target);
 const imported=target==='loaded', id=imported?sourceId:p.roomIds[target];
 const base=imported?(p.presets[id]||p.current):p.presets[id];
 const top=`<div class="row">${t('导入草稿 ','Draft ')}${choice}</div>${imported?t('<p>对照 ','<p>Compare with ')+select('source',presetOptions(p,false),sourceId)+'</p>':''}`;
 if(!base)return top+t('<article>未识别该房间绑定的预设。请先在游戏迷宫页指定配装，再重读。已有路线文件也可从下方直接导入。</article>','<article>Assign a loadout to this room in the game and rescan, or import a route file above.</article>');
 const d=imported?drafts[p.id]:draft(p,target), rows=diffs(base,d);
 const shared=id?Object.entries(p.roomIds).filter(([,v])=>v&&v===id).map(([k])=>t(foes[k]||life[k],displayId(k))):[];
 const flags=issues(p,d);
 const isMimic=target==='mimic';
 const match=Object.values(mimicGear).every((k,i)=>owned(p,k)===[5,5,3,3][i])&&p.skills.melee===104&&p.skills.defense===120;
 return top+`<article><strong>${esc(base.name||t('当前穿戴','Equipped now'))} · ${rows.length}${t(' 项差异',' differences')}</strong>
 ${shared.length>1?t('<p class="warn">共用预设 · ','<p class="warn">Shared loadout · ')+shared.join(t('、',', '))+t('。换装会影响这些房间。</p>','. Changes affect all these rooms.</p>'):''}
 ${!imported&&!isMimic&&shared.length>1?'<p>'+button('split',splitRooms?t('切回共用方案','Use shared setup'):t('查看拆分方案','Compare separate setups'))+' '+(splitRooms?t('单独设置需额外预设位。','Separate setups require extra loadout slots.'):t('共用时比较速度项链。','The shared setup uses a Necklace of Speed.'))+'</p>':''}
 ${flags.length?'<p class="warn">'+esc(flags.join(t('，',', ')))+'</p>':''}
 ${isMimic?t('<p>反盾输出候选 · 无敌、挑衅、狂暴、尖刺防护、惩戒，五项恢复默认触发。','<p>Reflect build · Invincible, Provoke, Berserk, Spike Shell, Retribution. Reset all five triggers to their defaults. ')+(match?'':t('等级或装备与样例不同，请复测。','Your gear or levels differ from the example. Simulate before switching.'))+'</p>':imported?'':t('<p>项链候选只用于迷宫，请核对动作数与单次进度。已有贤者项链时不建议照搬。</p>','<p>Labyrinth only. Check action count and progress per action before switching, especially if you have a Philosopher’s Necklace.</p>')}
 <p class="sub">${t('左边是原值，右边是草稿。点右侧名称定位游戏中已显示的选项。游戏会逐格保存，请亲自确认。','Current on the left, draft on the right. Click a name to highlight a visible option in the game. Check before selecting. Each slot saves immediately.')}</p>
 <table>${rows.map((r,i)=>`<tr><td>${esc(r.where)}</td><td>${esc(r.from)}</td><td>${r.key&&!r.where.endsWith(t('触发','trigger'))?button('locate:'+i,r.to):esc(r.to)}</td></tr>`).join('')}</table>
 ${!rows.length?t('<p>所比较各项一致。</p>','<p>All compared slots match.</p>'):''}
 <div class="row">${button('recheck',t('重新对比','Compare again')) }${button('plan',t('保存差异 JSON','Save changes as JSON'))}</div></article>
 ${isMimic?`<article><strong>${t('LayU · 宝箱怪','LayU · Mimic')}</strong><p>${esc(Object.values(p.crate).map(label).join(' · '))}</p><div class="row">${t('房间 ','Level ')}<input id="level" type="number" min="1" max="400" value="${roomLevel}">${button('orig',t('原装 → LayU','Original → LayU')) }${button('new',t('草稿 → LayU','Draft → LayU'),true)}</div><p>${button('roomfile',t('下载单房 JSON','Save room JSON'))}</p><small>${t('发送该角色 ID、名称、战斗配置与迷宫增益，需在 LayU 切到对应角色。未识别的补给箱请核对。不会自动开跑。','Sends the character ID, name, combat setup and Labyrinth upgrades. Select this character in LayU and check the crates before running.')}</small></article>`:''}`;
}
function teamView(){
 const s=loaded?.simulationSettings||{};
 return profiles.map(p=>{
   const flags=chosen[p.id]==='skip'?[]:issues(p,pick(p));
   return `<article><b>${esc(p.name)}</b>　${select('sel'+p.id,[['skip',t('不带入','Exclude')],...presetOptions(p,true)],chosen[p.id]||'')}
   <p class="sub">${chosen[p.id]==='skip'?t('未加入','Excluded'):esc(displayGear(pick(p).equipment.weapon)+' · '+pick(p).abilities.map(ability).map(label).join(' / '))}</p>
   ${flags.length?'<p class="warn">'+esc(flags.join(t('，',', ')))+'</p>':''}</article>`;
 }).join('')+`<article><div class="row">${s.zoneHrid?esc(label(s.dungeonHrid||s.zoneHrid)+' T'+num(s.difficultyTier)):select('zone',Object.entries(maps).map(([k,v])=>[k,t(v,displayId(k))]),'golem_cave')+' T<input type="number" min="0" max="10" id="tier" value="4">'} <input type="number" min="1" max="720" id="hours" value="${positive(s.simulationTimeHours,720)||24}">${t(' 小时',' hours')}</div>
 <p>${t('使用本轮角色与技能等级，关闭战斗卷轴。核对食饮、腰带与符石后再运行。','Uses scanned levels with combat scrolls off. Check food, drinks, belts and talismans before running.')}</p><div class="row">${button('team',t('发往 LayU','Send to LayU'),true)}${button('teamfile',t('下载队伍 JSON','Save party JSON'))}</div>
 <small>${t('仅发送选中角色名与模拟所需战斗数据，不含库存。请先保存模拟器旧草稿。','Only selected names and combat data are sent. Inventory stays local. Save your previous LayU draft first.')}</small></article>`;
}

const bundled={};
let library={...bundled,...gmGet('library')};
function addFiles(list){
 const next={...library};
 for(const [title,o] of list){
   const players=o?.format==='mwi-vue-solo'?[o.player]:o?.format==='mwi-vue-group'?o.players:null;
   if(!Array.isArray(players)||!players.length||players.length>5||!title||['__proto__','prototype','constructor'].includes(title))fail(t('请使用配装台或 LayU 导出的战斗 JSON。','Choose combat JSON from LayU or the loadout planner.'));
   const s=o.simulationSettings||{};
   for(const field of ['zoneHrid','dungeonHrid'])if(s[field]&&!/^\/actions\/combat\/[a-z_0-9]+$/.test(s[field]))fail(t('地图格式不受支持。','Unsupported zone format.'));
   const clean=players.filter(p=>p&&p.selected!==false).map(p=>{
     if(!p.name||typeof p.name!=='string'||!p.equipment||!Array.isArray(p.abilities))fail(t('角色名或配装不完整。','Character name or loadout missing.'));
     return {name:p.name,characterId:positive(p.characterId,Number.MAX_SAFE_INTEGER),...parseSetup(p,{})};
   });
   if(!clean.length)fail(t('没有启用的角色。','No active characters.'));
   next[title]={format:'mwi-vue-group',players:clean,simulationSettings:{
     zoneHrid:s.zoneHrid||'',dungeonHrid:s.dungeonHrid||'',useDungeon:s.useDungeon===true,
     difficultyTier:num(s.difficultyTier,10),simulationTimeHours:positive(s.simulationTimeHours,720)||24}};
 }
 if(sign(next).length>2000000)fail(t('路线库超过 2 MB，请清理后再加。','Route library exceeds 2 MB. Clear space before importing.'));
 gmPut('library',Object.fromEntries(Object.entries(next).filter(([k,v])=>v!==bundled[k])));library=next;
}
function preview(){
 const headings=lang==='zh'?['角色','背包','符石','技能','预设']:['Character','Bag','Stones','Skills','Sets'];
 const rows=profiles.map(q=>`<tr><td><b>${esc(q.name)}</b><small>${modeName(q.gameMode)}</small></td>
 <td>${q.inventoryRows}</td><td>${q.talismans?.length??'?'}${q.talismanStatus==='complete'?'':' ⚠'}</td>
 <td>${Object.keys(q.skills).length}</td><td>${Object.keys(q.presets).length}</td></tr>`).join('');
 const warnings=[...notice.map(pair=>t(...pair)),...profiles.flatMap(q=>q.warnings.map(pair=>q.name+' · '+t(...pair)))];
 return `<article class="snapshot"><h3>${t('角色快照','Character snapshot')} · ${profiles.length}</h3>
 <small>${t('仅统计已响应的角色。背包按物品行计，穿戴件另存。','Responding characters only. Bag counts exclude equipped items.')}</small>
 <table><thead><tr>${headings.map(h=>'<th>'+h+'</th>').join('')}</tr></thead><tbody>${rows}</tbody></table>
 ${warnings.length?'<div class="warn">'+warnings.map(esc).join('<br>')+'</div>':''}
 ${button('inventory',t('合并库存 JSON','Inventory JSON'),true)}
 <small>${t('导出前会重读。文件含角色名和配装，只交给信任的 Agent。','Tabs are rescanned before export. Share names and loadouts only with a trusted agent.')}</small></article>`;
}
function render(){
 const p=current();if(!p)return;
 const tabs=[['overview',t('实仓分析','Overview')],['draft',t('配装草稿','Draft')],['team',t('队伍 → LayU','Party → LayU')]];
 const options=Object.keys(library).map((k,i)=>[i,routeTitle(k)]);
 const body=page==='overview'?overview(p):page==='draft'?draftView(p):teamView();
 $('#body').innerHTML=`${preview()}<details id="extras" ${showTools?'open':''}><summary>${t('更多工具','More tools')}</summary>
 <div class="row">${profiles.map(q=>`<button data-do="who:${q.id}" class="${p===q?'on':''}">${esc(q.name)}</button>`).join('')}</div>
 <small>${modeName(p.gameMode)} · ${t('本轮 ','Scanned ')}${profiles.length}${t(' 个角色 · ',' characters · ')}${esc(new Date(p.observedAt).toLocaleTimeString(lang))} · ${p.inventoryRows}${t(' 条仓库',' inventory rows')}</small>
 <nav>${tabs.map(([k,t])=>`<button data-do="page:${k}" class="${page===k?'on':''}">${t}</button>`).join('')}</nav>
 <div class="row">${button('add',t('＋ 导入路线','+ Import routes'))}<input multiple hidden id="files" type="file" accept=".json">
 ${options.length?select('library',[['',t('选择本地路线…','Choose a saved route…')],...options],''):''}
 ${loaded?button('unload',t('退出路线','Exit route')):''}</div>
 ${loaded?t('<small>已应用 · ','<small>Applied · ')+esc(routeTitle(Object.keys(library).find(k=>library[k]===loaded)||t('本地路线','Local route')))+'</small>':''}
 ${body}
 <details><summary>${t('兼容与设置','Compatibility and settings')}</summary><div class="row">${button('report',t('旧版分析 JSON','Legacy analysis JSON'))}${button('clear',t('清除路线库','Clear saved routes'))}</div></details></details>`;
 const extras=$('#extras');
 extras.ontoggle=()=>{if(extras.isConnected)showTools=extras.open};
 $('#files').onchange=async e=>{
   try{
     const files=[...e.target.files];if(!files.length)return;
     if(files.length>30||files.some(f=>f.size>1000000))fail(t('每次最多 30 份，每份不超过 1 MB。','Choose up to 30 files of 1 MB each.'));
     const list=await Promise.all(files.map(async f=>[f.name.replace(/\.json$/i,''),JSON.parse(await f.text())]));
     if(new Set(list.map(([k])=>k)).size!==files.length)fail(t('文件同名，请先加上路线前缀。','Duplicate filenames. Add distinct route prefixes first.'));
     if(list.some(([k])=>Object.hasOwn(library,k))&&!win.confirm(t('是否替换本地库中的同名路线？','Replace saved routes with matching names?')))return;
     addFiles(list);
     render();loadConfig(library[list[0][0]]);render();note(t('已记住 ','Saved ')+list.length+t(' 份路线。仅生成草稿，未操作游戏。',' route(s). This draft does not change the game.'));
   }catch(e){notifyError(e)}
 };
 if($('#library'))$('#library').onchange=e=>{
   if(e.target.value==='')return;
   try{loadConfig(library[options[+e.target.value][1]]);render();note('')}catch(err){notifyError(err)}
 };
 if($('#target'))$('#target').onchange=e=>{target=e.target.value;render()};
 if($('#source'))$('#source').onchange=e=>{sourceId=e.target.value;render()};
 if($('#level'))$('#level').oninput=e=>roomLevel=num(e.target.value,400);
 for(const q of profiles){
   const sel=$('#sel'+q.id);
   if(sel)sel.onchange=e=>{chosen[q.id]=e.target.value;render()};
 }
}
function locate(p,row){
 if(!row?.key)fail(t('请先打开游戏里对应的物品列表。','Open the item list in the game first.'));
 const value=row.key.split('/').pop();
 const nodes=win.document.querySelectorAll('img,svg use,[data-loadout-id]');
 for(const n of nodes){
   const source=n.getAttribute('href')||n.getAttribute('src')||'';
   if(!source.split(/[\/#]/).some(t=>t===value||t===value+'.svg'||t==='items-'+value||t==='abilities-'+value)&&
     !(n.hasAttribute('data-loadout-id')&&n.dataset.loadoutId===String(p.roomIds[target])))continue;
   const el=n.closest('button,[data-loadout-id],[class*="Item_item"],[class*="Ability_ability"]')||n;
   if(!el.getBoundingClientRect().width)continue;
   el.scrollIntoView({block:'center',inline:'nearest'});
   el.animate([{outline:'3px solid #71f5bc'},{outline:'3px solid #ffc858'}],{duration:650,iterations:5});
   note(t('已标出可见条目，请核对名称、部位和强化等级后手动选择。','Entry highlighted. Check the name, slot and enhancement level before selecting it.'));return;
 }
 note(t('先打开原生配装页和对应选择列表，再点名称定位。','Open the loadout and slot picker in the game, then click the name to locate it.'));
}
function unload(){
 loaded=null;drafts={};chosen={};target='mimic';sourceId='';page='overview';
 const id=new URL(location.href).searchParams.get('characterId');
 if(profiles.some(p=>p.id===id))focus=id;
}
async function exportSnapshot(kind,quick=false){
 if($('#scan').disabled)return;
 const prior=profiles;
 await scan();
 if(quick&&scanInfo.unreadableReplies)fail(t('部分标签页未就绪。请重读，或核对列表后手动导出。','Some tabs were not ready. Rescan or review the list before exporting.'));
 if(prior.length&&(prior.length!==profiles.length||prior.some(old=>!profiles.some(p=>p.id===old.id&&p.name===old.name)))){
   fail(t('响应的角色变了，请核对新列表后重新导出。','Responding characters changed. Review the list and export again.'));
 }
 const stamp=new Date().toISOString().replace(/\D/g,'').slice(0,14);
 if(kind==='inventory'){
   // Keep v1 item rows and counts intact. Talismans have their own collection.
   const entries=profiles.map(({id,...snapshot})=>({...snapshot,schema:'mwi-inventory-v1'}));
   download({schema:'mwi-inventory-group-v1',exportedAt:new Date().toISOString(),
     exporter:{name:'MWI Herd',version},scan:scanInfo,profiles:entries},'MWI-inventory-'+entries.length+'-'+stamp);
 }else download({schema:'mwi-allround-v1',profiles},'MWI-analysis-'+stamp);
 note(t('已请求下载，角色数 ','Download requested. Characters · ')+profiles.length);
}
bind($('#body'),async act=>{
 const [cmd,v]=act.split(':'),p=current();
 if(cmd==='who'){focus=v;sourceId='';render();return}
 if(cmd==='page'){page=v;render();return}
 if(cmd==='split'){splitRooms=!splitRooms;render();return}
 if(cmd==='mimic'){page='draft';target='mimic';render();return}
 if(cmd==='add')return $('#files').click();
 if(cmd==='unload'){unload();render();return}
 if(cmd==='clear'){
   if(win.confirm(t('清除自行导入的路线？内置路线会保留。','Clear imported routes? Built-in routes will remain.'))){remove('library');library={...bundled};unload();render()}return;
 }
 const stamp=new Date().toISOString().replace(/\D/g,'').slice(0,14);
 if(cmd==='inventory'||cmd==='report')return exportSnapshot(cmd);
 const live=ownCheck();
 if(cmd==='recheck'){
   if(p.id!==live.id)fail(t('请在该角色自己的页面核对，或用一键重读刷新全队。','Use this character’s tab or rescan the whole party.'));
   profiles[profiles.indexOf(p)]=live;render();note(t('已从当前角色重读。','Current character refreshed.'));return;
 }
 if(cmd==='team'||cmd==='teamfile'){
   const config=teamData();
   return cmd==='team'?sendTeam(config):download(config,'MWI-team-'+stamp);
 }
 checkScanAge([p]);
 const base=target==='loaded'?(p.presets[sourceId]||p.current):p.presets[p.roomIds[target]];
 const d=target==='loaded'?drafts[p.id]:draft(p,target);
 if(cmd==='locate'){
   if(live.id!==p.id)fail(t('请到该角色自己的游戏页定位。','Open this character’s tab to locate the item.'));
   return locate(p,diffs(base,d)[+v]);
 }
 if(cmd==='plan')return download({name:p.name,preset:base.name||t('当前穿戴','Equipped now'),suggested:d,changes:diffs(base,d)},'MWI-changes-'+stamp);
 if(['orig','new','roomfile'].includes(cmd)){
   const raw=roomData(p,cmd==='orig'?base:d,roomLevel);
   return cmd==='roomfile'?download(raw,'MWI-mimic-'+roomLevel):handoffRoom(raw);
 }
});
refreshBody=render;
$('#quick').onclick=e=>{
 if(!e.isTrusted)return;
 showTools=false;
 exportSnapshot('inventory',true).catch(notifyError);
};
$('#open').onclick=()=>scan().catch(notifyError);
$('#scan').onclick=()=>scan().catch(notifyError);
})();
