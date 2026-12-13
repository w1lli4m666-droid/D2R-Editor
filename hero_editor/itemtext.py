"""Readable item names and property lines (display only; never used for writing).

ItemStatCost descriptions in D2R are printf-style strings ("%+d to Strength",
"%d%% Chance to cast level %d %s on attack"); this module fills them in.
"""
from __future__ import annotations

import re

from .items import QUALITIES, Item, ItemTables
from .skill_labels_zh import SKILL_LABELS_ZH

_SPEC = re.compile(r"%(\+?)(d|s|i|%)")
CLASS_NAMES = ["Amazon", "Sorceress", "Necromancer", "Paladin", "Barbarian", "Druid", "Assassin", "Warlock"]


def _fmt(fmt: str, args: list) -> str:
    args = list(args)

    def sub(m):
        if m.group(2) == "%":
            return "%"
        v = args.pop(0) if args else ""
        if m.group(2) in ("d", "i"):
            try:
                v = int(v)
            except (TypeError, ValueError):
                return str(v)
            return f"{v:+d}" if m.group(1) else str(v)
        return str(v)
    try:
        return _SPEC.sub(sub, fmt)
    except Exception:  # noqa: BLE001 - display only
        return fmt


CLASS_LABELS = ("亚马逊", "法师", "死灵法师", "圣骑士", "野蛮人", "德鲁伊", "刺客", "术士")
PROC_EVENTS = {195: "攻击时", 196: "击杀敌人时", 197: "死亡时", 198: "击中时", 199: "升级时", 201: "被击中时"}
AURA_SKILLS = {98, 99, 100, 102, 103, 104, 105, 108, 109, 110, 113, 114, 115, 118,
               119, 120, 122, 123, 124, 125, 127, 128, 129, 296, 297, 298, 365, 368, 369, 420, 423, 424, 425, 428}
ELEMENTS = ("物理", "火焰", "闪电", "魔法", "冰冷", "毒素")
SKILL_STATS = (97, 107, 151)
_RANGES = {21: "伤害", 23: "伤害", 159: "投掷伤害", 48: "火焰伤害", 50: "闪电伤害",
           52: "魔法伤害", 54: "冰冷伤害"}
_NAMES = {
    17:"增强伤害", 21:"最小伤害", 22:"最大伤害", 23:"副手最小伤害", 24:"副手最大伤害",
    26:"法力恢复", 36:"物理伤害减免百分比", 48:"附加火焰伤害", 50:"附加闪电伤害",
    52:"附加魔法伤害", 54:"附加冰冷伤害", 57:"附加毒素伤害", 67:"移动速度修正", 68:"攻击速度修正",
    71:"物品价值修正", 82:"持续时间", 83:"职业技能等级", 88:"药草持续时间翻倍", 90:"照明颜色",
    92:"等级需求", 94:"等级需求百分比", 97:"非本职业也可使用的技能", 98:"状态",
    107:"指定技能等级（限原职业）", 109:"诅咒抗性", 126:"指定元素技能等级", 127:"所有技能等级",
    140:"额外血迹", 151:"装备时赋予灵气", 159:"投掷最小伤害", 160:"投掷最大伤害",
    181:"能量消解", 185:"额外最小伤害", 186:"额外最大伤害", 187:"破除冰冷免疫",
    188:"职业技能树等级", 189:"破除火焰免疫", 190:"破除闪电免疫", 191:"破除毒素免疫",
    192:"破除物理免疫", 193:"破除魔法免疫", 200:"施放时不消耗聚气", 204:"聚气技能",
    205:"不消耗物品数量", 206:"专精：不消耗数量", 207:"专精：暴击时补充数量",
    213:"专精：攻击速度", 237:"按等级增加毒素吸收", 291:"按时间计算的毒素吸收",
    324:"额外聚气次数", 337:"被动暴击", 338:"被动闪躲", 339:"被动闪避", 340:"被动回避",
    341:"被动法力恢复", 342:"近战专精命中", 343:"近战专精伤害", 344:"近战专精暴击",
    345:"投掷专精命中", 346:"投掷专精伤害", 347:"投掷专精暴击", 348:"武器格挡",
    349:"召唤物抗性", 357:"魔法伤害加成", 358:"敌人魔法抗性修正",
    365:"按等级增加最大魔法伤害", 366:"敌人物理抗性修正",
}


def _label(template):
    return re.sub(r"\s+", " ", _SPEC.sub("", template)).strip(" +−-：:()（）")


def skill_label(T, sid):
    if sid == 222:return "剧毒花藤"
    if sid == 145:return "铁布衫"
    entry = (T.ext.get("skills") or {}).get(str(sid))
    if not entry:
        return f"未知技能（编号 {sid}）"
    name = entry.get("n", "")
    if name and any("\u3400" <= char <= "\u9fff" for char in name):
        return name
    return SKILL_LABELS_ZH.get(sid) or entry.get("k") or name or f"技能 {sid}"


def tree_label(tabs, param):
    cls, index = divmod(param, 8)
    if cls >= len(CLASS_NAMES) or index >= 3:
        return f"未知技能树（编号 {param}）"
    names = (tabs or {}).get(CLASS_NAMES[cls], ())
    name = _label(names[index]) if index < len(names) else ""
    return f"{CLASS_LABELS[cls]} · {name or f'技能树 {index + 1}'}"


def stat_label(T, sid):
    if T.stat(sid)["s"] == "item_manaafterkill":
        return "击杀回复法力"
    if sid in PROC_EVENTS:
        return f"{PROC_EVENTS[sid]}施展技能"
    if sid in _NAMES:
        return _NAMES[sid]
    stat = T.stat(sid)
    desc = _label(stat.get("ds") or "")
    if desc and not desc.isascii():
        return desc
    return f"属性 {sid}（{desc or stat['s'].replace('_', ' ')}）"


def prop_line(T: ItemTables, sid: int, param: int, vals: list[int], skill_tabs: dict | None = None) -> str:
    s = T.stat(sid)
    v = vals[0] if vals else 0
    if s["s"] == "item_manaafterkill":
        return f"每次击杀回复 {v} 点法力值"
    if sid in PROC_EVENTS:
        return f"{PROC_EVENTS[sid]}有 {v}% 几率施展 {param & 63} 级「{skill_label(T, param >> 6)}」"
    if sid == 204:
        return f"{param & 63} 级「{skill_label(T, param >> 6)}」（聚气 {v & 255}/{v >> 8} 次）"
    if sid == 151:
        return f"装备时赋予 {v} 级「{skill_label(T, param)}」灵气"
    if sid in (97, 107):
        return f"{v:+d}「{skill_label(T, param)}」技能等级" + ("（限原职业）" if sid == 107 else "")
    if sid == 83:
        cls = CLASS_LABELS[param] if param < len(CLASS_LABELS) else f"职业 {param}"
        return f"{v:+d} {cls}技能等级"
    if sid == 188:
        return f"{v:+d} {tree_label(skill_tabs, param)}"
    if sid == 126:
        element = ELEMENTS[param] if param < len(ELEMENTS) else f"元素 {param}"
        return f"{v:+d} {element}技能等级"
    if sid == 57 and len(vals) >= 3:
        duration = vals[2]
        lo, hi = (round(n * duration / 256) for n in vals[:2])
        return f"附加 {lo}–{hi} 点毒素伤害（持续 {duration / 25:g} 秒）"
    if sid == 17:
        return f"{v:+d}% 增强伤害"
    if sid in _RANGES and len(vals) >= 2:
        lo, hi = vals[:2]
        damage = f"{lo}–{hi}" if lo != hi else str(lo)
        duration = f"（冰冷持续 {vals[2] / 25:g} 秒）" if sid == 54 and len(vals) >= 3 else ""
        return f"附加 {damage} 点{_RANGES[sid]}{duration}"

    fmt = (s.get("ds") if v >= 0 or not s.get("dn") else s["dn"]) or ""
    d2 = s.get("d2") or ""
    if "Based on Character Level" in d2 or "角色等级" in d2 or "人物等级" in d2:
        return f"{stat_label(T, sid)}：每级 {v / 8:+g}"
    if fmt and not fmt.isascii():
        count = sum(match.group(2) != "%" for match in _SPEC.finditer(fmt))
        desc = _fmt(fmt, vals).strip()
        return ((desc if count else f"{v:+d} {desc}") + (f" {d2}" if d2 else "")).strip()
    suffix = f"（参数 {param}）" if param else ""
    return f"{stat_label(T, sid)}：{', '.join(str(n) for n in vals)}{suffix}"


_RES = (39, 41, 43, 45)          # fire / lightning / cold / poison resist
_DUP_DMG = {22: (24, 160), 21: (23, 159)}   # max / min damage: secondary + throw copies


def prop_lines(T: ItemTables, props: list, skill_tabs: dict | None = None) -> list[str]:
    """Display lines like the game's tooltip: equal four resistances -> 'All Resistances +N';
    the secondary / throw copies of +min / +max damage are not repeated."""
    props = list(props)
    val = {sid: v[0] for sid, _p, v in props if v}
    hide, extra = set(), []
    if all(r in val for r in _RES) and len({val[r] for r in _RES}) == 1:
        hide |= set(_RES)
        extra.append(f"所有抗性 {val[39]:+d}")
    for main, copies in _DUP_DMG.items():
        if main in val:
            hide |= {c for c in copies if val.get(c) == val[main]}
    order = sorted((p for p in props if p[0] not in hide), key=lambda p: -int((T.stat(p[0]) or {}).get("dp") or 0))
    return [prop_line(T, sid, param, vals, skill_tabs) for sid, param, vals in order] + extra


def item_name(T: ItemTables, it: Item) -> tuple[str, str]:
    """(title, subtitle) as the game would show them (best effort)."""
    base = T.name(it.code)
    q, d = it.quality, it.qdata or {}
    title = base
    try:
        if it.runeword and T.runeword(it.rw_id or 0):
            title = T.runeword(it.rw_id)["n"]
            return (f"{it.pname}'s " if it.pname else "") + title, base
        if q == 4:
            p = T.affix("prefix", d.get("prefix", 0) or 0)
            sf = T.affix("suffix", d.get("suffix", 0) or 0)
            title = " ".join(x for x in ((p or {}).get("n"), base, (sf or {}).get("n")) if x)
        elif q in (6, 8):
            n1, n2 = T.rare_name(d.get("name1", 0) or 0), T.rare_name(d.get("name2", 0) or 0)
            if n1 or n2:
                return (f"{it.pname}'s " if it.pname else "") + " ".join(x for x in (n1, n2) if x), base
        elif q == 7:
            u = T.unique(d.get("id", -1))
            if u:
                return (f"{it.pname}'s " if it.pname else "") + u["n"], base
        elif q == 5:
            si = T.setitem(d.get("id", -1))
            if si:
                return (f"{it.pname}'s " if it.pname else "") + si["n"], si.get("sn") or base
        elif q == 1:
            title = f"Low Quality {base}"
        elif q == 3:
            title = f"Superior {base}"
    except Exception:  # noqa: BLE001
        pass
    return (f"{it.pname}'s " if it.pname else "") + title, ""


def quality_class(it: Item) -> str:
    if it.runeword:
        return "q-rw"
    return {1: "q-low", 3: "q-sup", 4: "q-magic", 5: "q-set", 6: "q-rare", 7: "q-unique", 8: "q-craft"}.get(
        it.quality or 2, "q-normal")


def quality_name(it: Item) -> str:
    return "Runeword" if it.runeword else QUALITIES.get(it.quality or 2, "Normal")
