"""Readable item names and property lines (display only; never used for writing).

ItemStatCost descriptions in D2R are printf-style strings ("%+d to Strength",
"%d%% Chance to cast level %d %s on attack"); this module fills them in.
"""
from __future__ import annotations
import languages as lang
from languages import tr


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


def refresh_language():
    global CLASS_LABELS, PROC_EVENTS, AURA_SKILLS, ELEMENTS, SKILL_STATS, _RANGES, _NAMES
    CLASS_LABELS = (tr('亚马逊'), tr('法师'), tr('死灵法师'), tr('圣骑士'), tr('野蛮人'), tr('德鲁伊'), tr('刺客'), tr('术士'))
    PROC_EVENTS = {195: tr('攻击时'), 196: tr('击杀敌人时'), 197: tr('死亡时'), 198: tr('击中时'), 199: tr('升级时'), 201: tr('被击中时')}
    AURA_SKILLS = {98, 99, 100, 102, 103, 104, 105, 108, 109, 110, 113, 114, 115, 118,
                   119, 120, 122, 123, 124, 125, 127, 128, 129, 296, 297, 298, 365, 368, 369, 420, 423, 424, 425, 428}
    ELEMENTS = (tr('物理'), tr('火焰'), tr('闪电'), tr('魔法'), tr('冰冷'), tr('毒素'))
    SKILL_STATS = (97, 107, 151)
    _RANGES = {21: tr('伤害'), 23: tr('伤害'), 159: tr('投掷伤害'), 48: tr('火焰伤害'), 50: tr('闪电伤害'),
               52: tr('魔法伤害'), 54: tr('冰冷伤害')}
    _NAMES = {
        17:tr('增强伤害'), 21:tr('最小伤害'), 22:tr('最大伤害'), 23:tr('副手最小伤害'), 24:tr('副手最大伤害'),
        26:tr('法力恢复'), 36:tr('物理伤害减免百分比'), 48:tr('附加火焰伤害'), 50:tr('附加闪电伤害'),
        52:tr('附加魔法伤害'), 54:tr('附加冰冷伤害'), 57:tr('附加毒素伤害'), 67:tr('移动速度修正'), 68:tr('攻击速度修正'),
        71:tr('物品价值修正'), 82:tr('持续时间'), 83:tr('职业技能等级'), 88:tr('药草持续时间翻倍'), 90:tr('照明颜色'),
        92:tr('等级需求'), 94:tr('等级需求百分比'), 97:tr('非本职业也可使用的技能'), 98:tr('状态'),
        107:tr('指定技能等级（限原职业）'), 109:tr('诅咒抗性'), 126:tr('指定元素技能等级'), 127:tr('所有技能等级'),
        140:tr('额外血迹'), 151:tr('装备时赋予灵气'), 159:tr('投掷最小伤害'), 160:tr('投掷最大伤害'),
        181:tr('能量消解'), 185:tr('额外最小伤害'), 186:tr('额外最大伤害'), 187:tr('破除冰冷免疫'),
        188:tr('职业技能树等级'), 189:tr('破除火焰免疫'), 190:tr('破除闪电免疫'), 191:tr('破除毒素免疫'),
        192:tr('破除物理免疫'), 193:tr('破除魔法免疫'), 200:tr('施放时不消耗聚气'), 204:tr('聚气技能'),
        205:tr('不消耗物品数量'), 206:tr('专精：不消耗数量'), 207:tr('专精：暴击时补充数量'),
        213:tr('专精：攻击速度'), 237:tr('按等级增加毒素吸收'), 291:tr('按时间计算的毒素吸收'),
        324:tr('额外聚气次数'), 337:tr('被动暴击'), 338:tr('被动闪躲'), 339:tr('被动闪避'), 340:tr('被动回避'),
        341:tr('被动法力恢复'), 342:tr('近战专精命中'), 343:tr('近战专精伤害'), 344:tr('近战专精暴击'),
        345:tr('投掷专精命中'), 346:tr('投掷专精伤害'), 347:tr('投掷专精暴击'), 348:tr('武器格挡'),
        349:tr('召唤物抗性'), 357:tr('魔法伤害加成'), 358:tr('敌人魔法抗性修正'),
        365:tr('按等级增加最大魔法伤害'), 366:tr('敌人物理抗性修正'),
    }


refresh_language()

def _label(template):
    return re.sub(r"\s+", " ", _SPEC.sub("", template)).strip(" +−-：:()（）")


def skill_label(T, sid):
    if lang.pack:
        entry = T.ext.get("skills",{}).get(str(sid),{})
        return entry.get("n") or entry.get("k") or tr("技能 {0}").format(sid)
    if sid == 222:return tr('剧毒花藤')
    if sid == 145:return tr('铁布衫')
    entry = (T.ext.get("skills") or {}).get(str(sid))
    if not entry:
        return tr('未知技能（编号 {0}）').format(sid)
    name = entry.get("n", "")
    if name and any("\u3400" <= char <= "\u9fff" for char in name):
        return name
    return SKILL_LABELS_ZH.get(sid) or entry.get("k") or name or tr('技能 {0}').format(sid)


def tree_label(tabs, param):
    cls, index = divmod(param, 8)
    if cls >= len(CLASS_NAMES) or index >= 3:
        return tr('未知技能树（编号 {0}）').format(param)
    names = (tabs or {}).get(CLASS_NAMES[cls], ())
    name = _label(names[index]) if index < len(names) else ""
    if lang.active=="en":name=name.removeprefix("to ")
    return f"{CLASS_LABELS[cls]} · {name or tr('技能树 {0}').format(index+1)}"


def stat_label(T, sid):
    if T.stat(sid)["s"] == "item_manaafterkill":
        return tr('击杀回复法力')
    if sid in PROC_EVENTS:
        return tr('{0}施展技能').format(PROC_EVENTS[sid])
    if sid in _NAMES:
        return _NAMES[sid]
    stat = T.stat(sid)
    desc = _label(stat.get("ds") or "")
    if desc and (lang.pack or not desc.isascii()):
        return desc
    return tr('属性 {0}（{1}）').format(sid, desc or stat['s'].replace('_', ' '))


def prop_line(T: ItemTables, sid: int, param: int, vals: list[int], skill_tabs: dict | None = None) -> str:
    s = T.stat(sid)
    v = vals[0] if vals else 0
    if s["s"] == "item_manaafterkill":
        return tr('每次击杀回复 {0} 点法力值').format(v)
    if sid in PROC_EVENTS:
        return tr('{0}有 {1}% 几率施展 {2} 级「{3}」').format(PROC_EVENTS[sid], v, param & 63, skill_label(T, param >> 6))
    if sid == 204:
        return tr('{0} 级「{1}」（聚气 {2}/{3} 次）').format(param & 63, skill_label(T, param >> 6), v & 255, v >> 8)
    if sid == 151:
        return tr('装备时赋予 {0} 级「{1}」灵气').format(v, skill_label(T, param))
    if sid in (97, 107):
        return tr('{0:+d}「{1}」技能等级').format(v, skill_label(T, param)) + (tr('（限原职业）') if sid == 107 else "")
    if sid == 83:
        cls = CLASS_LABELS[param] if param < len(CLASS_LABELS) else tr('职业 {0}').format(param)
        return tr('{0:+d} {1}技能等级').format(v, cls)
    if sid == 188:
        return f"{v:+d} {tree_label(skill_tabs, param)}"
    if sid == 126:
        element = ELEMENTS[param] if param < len(ELEMENTS) else tr('元素 {0}').format(param)
        return tr('{0:+d} {1}技能等级').format(v, element)
    if sid == 57 and len(vals) >= 3:
        duration = vals[2]
        lo, hi = (round(n * duration / 256) for n in vals[:2])
        return tr('附加 {0}–{1} 点毒素伤害（持续 {2:g} 秒）').format(lo, hi, duration / 25)
    if sid == 17:
        return tr('{0:+d}% 增强伤害').format(v)
    if sid in _RANGES and len(vals) >= 2:
        lo, hi = vals[:2]
        damage = f"{lo}–{hi}" if lo != hi else str(lo)
        duration = tr('（冰冷持续 {0:g} 秒）').format(vals[2] / 25) if sid == 54 and len(vals) >= 3 else ""
        return tr('附加 {0} 点{1}{2}').format(damage, _RANGES[sid], duration)

    fmt = (s.get("ds") if v >= 0 or not s.get("dn") else s["dn"]) or ""
    d2 = s.get("d2") or ""
    if "Based on Character Level" in d2 or tr('角色等级') in d2 or tr('人物等级') in d2:
        return tr('{0}：每级 {1:+g}').format(stat_label(T, sid), v / 8)
    if fmt and (lang.pack or not fmt.isascii()):
        count = sum(match.group(2) != "%" for match in _SPEC.finditer(fmt))
        desc = _fmt(fmt, vals).strip()
        return ((desc if count else f"{v:+d} {desc}") + (f" {d2}" if d2 else "")).strip()
    suffix = tr('（参数 {0}）').format(param) if param else ""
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
        extra.append(tr('所有抗性 {0:+d}').format(val[39]))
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
            title = tr('低劣')+' '+base
        elif q == 3:
            title = tr('超强')+' '+base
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
