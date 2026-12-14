import languages as lang
from languages import tr
import skill_help
import palette as P
from pathlib import Path
from collections import Counter
import json
import os
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from hero_editor import d2s as D, items as I, itemgen as G, itemtext, rules
from hero_editor import gamedata, gameart
from hero_editor.config import Settings

def refresh_language():
    global PAGES, CLASSES
    PAGES = {tr('物品栏'): I.PAGE_INVENTORY, tr('个人储物箱'): I.PAGE_STASH, tr('赫拉迪克方块'): I.PAGE_CUBE}
    CLASSES = dict(zip(itemtext.CLASS_NAMES, (tr('亚马逊'), tr('法师'), tr('死灵法师'), tr('圣骑士'), tr('野蛮人'), tr('德鲁伊'), tr('刺客'), tr('术士'))))


refresh_language()

ITEM_ART_DIR = Path(__file__).resolve().with_name("item-art")


from heropages import HeroPages,button as action_button

class Editor(HeroPages):
    def __init__(self, root):
        self.root = root
        root.geometry("1380x820")
        root.minsize(920, 640)
        self.settings = Settings.load()
        self.data = self.local_data()
        self.char = self.source = self.block = None
        self.changed = False
        self.images = {}
        self.bundled_art = json.loads((ITEM_ART_DIR / "index.json").read_text("utf-8"))
        self.art_key = None
        self.art = {}
        self.activity = None
        self.build_window()
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.load_art()
        self.poll()

    def build_window(self):
        root=self.root
        root.title(tr("暗黑破坏神 II · 本地存档编辑器"))
        self.path = tk.StringVar()
        self.status = tk.StringVar(value=tr('等待打开存档'))
        top = ttk.Frame(root, padding=14)
        top.pack(fill="x")
        self.language_button=lang.toolbar(top,lambda k:self.run(lambda:self.switch_language(k)))
        for label, action in ((tr('打开存档'), self.open), (tr('人物模板'), self.templates), (tr('角色设置'),self.profile), (tr('导出副本'), self.save), (tr('导出分享包'), self.share),
                              (tr('导入本机游戏资源'), self.extract),):
            ttk.Button(top, text=label, command=lambda fn=action: self.run(fn)).pack(side="left", padx=(0, 6))
        ttk.Label(root, textvariable=self.path, padding=(16, 0, 16, 10)).pack(anchor="w")
        ttk.Label(root,textvariable=self.status,padding=(16,6),foreground="#415978").pack(side="bottom",fill="x")
        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=10)
        self.gear, self.stats, self.skills = [ttk.Frame(self.tabs, padding=12) for _ in range(3)]
        self.chron,self.wps,self.quests,self.stash=[ttk.Frame(self.tabs,padding=12) for _ in range(4)]
        for tab, label in zip((self.gear,self.chron,self.skills,self.stats,self.wps,self.quests,self.stash), (tr('装备与物品'),tr('编年史'),tr('技能'),tr('角色属性'),tr('传送点'),tr('任务'),tr('共享储物箱'))):
            self.tabs.add(tab, text=label)
        self.tooltip=self.tip_timer=self.hover_uid=None
        self.setup_pages()
        home=ttk.Frame(self.gear,style="Card.TFrame",cursor="hand2")
        home.place(**self.drop_area)
        actions=ttk.Frame(home,style="Card.TFrame")
        actions.place(relx=.5,rely=.5,anchor="center")
        for area in (home,actions):
            area.bind("<Button-1>",lambda event:self.run(self.open))
        for label,fn in [(tr('打开角色存档'),self.open),(tr('新建 / 人物模板'),self.templates),(tr('载入共享储物箱'),self.open_stash)]:
            ttk.Button(actions,text=label,style="Home.TButton",cursor="hand2",
                       command=lambda fn=fn:self.run(fn)).pack(side="left",padx=6)

    def switch_language(self, code):
        import heropages, skill_help
        if code==lang.choice:
            return
        lang.select(code)
        tab=self.tabs.index('current')
        area=self.container.get() if self.block else None
        self.clear_hover()
        pending={k:v.get() for k,v in self.stat_values.items()} if self.char else {}
        points=self.skill_points.get() if self.char else None
        for module in (heropages,skill_help,itemtext,P):
            module.refresh_language()
        refresh_language()
        self.data=self.local_data()
        for child in self.root.winfo_children():
            child.destroy()
        self.build_window()
        if self.char:
            self.refresh()
            self.caption()
            for key,value in pending.items():
                self.stat_values[key].set(value)
            self.skill_points.set(points)
            if area and self.block:
                self.container.set(area)
                self.fill_gear()
        self.tabs.select(tab)

    def run(self, fn):
        try:
            fn()
        except Exception as exc:
            messagebox.showerror(tr('操作未完成'), str(exc), parent=self.root)

    def confirm_discard(self):
        return not self.changed or messagebox.askyesno(tr('放弃修改'), tr('当前修改还未导出。要放弃吗？'))

    def close(self):
        if self.confirm_discard() and (not self.stash_dirty or messagebox.askyesno(tr('关闭'),tr('放弃尚未导出的共享箱修改？'))):
            self.root.destroy()

    def open(self):
        path = filedialog.askopenfilename(filetypes=[(tr('D2R 角色存档'), "*.d2s")])
        if path:self.load_path(path)

    def save(self):
        if self.char is None:
            return
        name = filedialog.asksaveasfilename(initialfile=self.char.name+".d2s", defaultextension=".d2s",
                                            filetypes=[(tr('D2R 角色存档'), "*.d2s")])
        if not name:
            return
        dest = Path(name).resolve()
        if (self.source and dest == self.source.resolve()) or dest.suffix.lower() != ".d2s":
            raise ValueError(tr('请选择一个不同路径的 .d2s 文件来导出副本。'))
        payload = self.char.to_bytes()
        D.D2S.parse(payload)
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(payload)
        try:
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)
        self.changed = False
        self.status.set(tr('已导出 {0}').format(dest))

    def parse_items(self):
        if self.char:
            return I.ItemBlock.parse(bytes(self.char.tail), self.data.item_tables, **self.layout())

    def layout(self):
        return dict(expansion=self.char.mode >= D.MODE_LOD, has_merc=bool(self.char.merc_id))

    def load_art(self):
        try:
            self.art_key = gamedata.build_key(self.settings.game_dir)
            self.art = gameart.load_manifest(self.settings.cache_dir, self.art_key) or {}
        except gamedata.ExtractionError:
            self.art = {}

    def image(self, kind, key, width=32, height=32):
        ident = (kind, str(key), width, height)
        if ident not in self.images:
            rel = self.art.get(kind, {}).get(str(key))
            data = None
            if rel:
                data = gameart.art_dir(self.settings.cache_dir, self.art_key) / rel
            elif kind == "items" and (file := self.bundled_art.get(str(key))):
                data = ITEM_ART_DIR / file
            try:
                img = tk.PhotoImage(master=self.root, file=data) if data and data.is_file() else None
                if img is not None:
                    step = max(1, (img.width() + width - 1) // width, (img.height() + height - 1) // height)
                    img = img.subsample(step, step)
            except tk.TclError:
                img = None
            self.images[ident] = img
        return self.images[ident]

    def local_data(self):
        try:
            key = gamedata.build_key(self.settings.game_dir)
            cached = gamedata.load_cache(self.settings.cache_dir, key)
            if cached and cached.get("item_tables"):
                return lang.translate_tables(gamedata.GameData(cached))
        except gamedata.ExtractionError:
            pass
        return lang.translate_tables(gamedata.GameData())

    def extract(self):
        if self.activity or gameart.status().get("running"):
            return
        path = filedialog.askdirectory(title=tr('选择包含 .build.info 的 D2R 游戏安装目录'))
        if not path:
            return
        key = gamedata.build_key(path)
        self.settings.game_dir = path
        self.settings.save()
        fallback = self.data.t
        def tables():
            try:
                return gamedata.extract(path, self.settings.cache_dir)
            except gamedata.ExtractionError:
                return fallback
        if gameart.start_background(path, self.settings.cache_dir, key, tables):
            self.activity = "local"
            self.status.set(tr('正在读取本机游戏贴图…'))

    def poll(self):
        if self.activity == "local" and not gameart.status().get("running"):
            self.activity = None
            status = gameart.status()
            self.load_art()
            data = self.local_data()
            if self.char:
                try:
                    block = I.ItemBlock.parse(bytes(self.char.tail), data.item_tables, **self.layout())
                except I.ItemParseError:
                    pass
                else:
                    self.data, self.block = data, block
            else:
                self.data = data
            self.refresh_images()
            self.status.set(status.get("error") or tr('已导入 {0} 张物品图和 {1} 个技能图标').format(status.get('items', 0), status.get('skills', 0)))
        self.root.after(300, self.poll)

    def refresh_images(self):
        self.images = {key: img for key, img in self.images.items() if img and key[0] != "fallback"}
        if self.char:
            self.fill_gear()
            self.show_skill_image()

    def refresh(self):
        for frame in (self.gear, self.stats, self.skills):
            for child in frame.winfo_children():
                child.destroy()
        try:
            self.block = self.parse_items()
        except I.ItemParseError as exc:
            self.block = None
            self.draw_stats()
            self.draw_skills()
            ttk.Label(self.gear, text=tr('物品区无法解析：{0}').format(exc)).pack(anchor="w")
            return
        self.draw_stats()
        self.draw_skills()
        self.draw_gear()
        self.status.set(tr('读取成功 · {0} 件角色物品，{1} 件佣兵物品').format(len(self.block.player), len(self.block.merc_items)))

    def draw_stats(self):
        self.stat_values = {}
        self.stat_read = {}
        buttons = ttk.Frame(self.stats)
        buttons.pack(fill="x", pady=(0, 12))
        ttk.Button(buttons, text=tr('应用属性修改'), command=lambda: self.run(self.apply_stats)).pack(side="right")
        ttk.Button(buttons, text=tr('重置属性'), command=lambda: self.run(lambda: self.reset_character(False))).pack(side="right", padx=8)
        panels = ttk.Frame(self.stats)
        panels.pack(fill="x")
        for i, weight in enumerate((3, 2, 1)):
            panels.columnconfigure(i, weight=weight)
        groups = [
            (tr('属性与资源'), tuple((name, label, sid) for name, label, sid in (
                ("Strength",tr('力量'),0), ("Dexterity",tr('敏捷'),2), ("Vitality",tr('体力'),3), ("Energy",tr('精力'),1),
                ("StatPoints",tr('未分配属性点'),None), ("HP",tr('生命'),7), ("MaxHP",tr('最大生命'),7),
                ("Mana",tr('法力'),9), ("MaxMana",tr('最大法力'),9), ("Stamina",tr('耐力'),11), ("MaxStamina",tr('最大耐力'),11),
                ("Level",tr('等级'),None), ("Gold",tr('随身金币'),None), ("StashedGold",tr('储物箱金币'),None)))),
            (tr('抗性与速度'), tuple((None,label,sid) for sid,label in (
                (39,tr('火焰抗性')),(41,tr('闪电抗性')),(43,tr('冰冷抗性')),(45,tr('毒素抗性')),
                (105,tr('快速施法')),(99,tr('快速打击恢复')),(102,tr('快速格挡')),(93,tr('攻击速度')),(96,tr('跑步／行走速度'))))),
            (tr('寻获加成'), ((None,tr('魔法物品寻获率'),80),(None,tr('额外金币'),79))),
        ]
        for col, (title, rows) in enumerate(groups):
            card = ttk.Labelframe(panels, text=title, padding=10)
            card.grid(row=0, column=col, sticky="new", padx=(0, 10 if col < 2 else 0))
            card.columnconfigure(0, weight=1)
            headers = (tr('属性'), tr('基础'), tr('装备'), tr('任务'), tr('合计')) if col == 0 else (
                (tr('属性'), tr('装备'), tr('任务'), tr('合计')) if col == 1 else (tr('属性'), tr('合计')))
            for j, label in enumerate(headers):
                ttk.Label(card, text=label).grid(row=0, column=j, sticky="w", padx=4, pady=(0, 5))
            for i, (name,label,sid) in enumerate(rows, 1):
                stat_label=ttk.Label(card,text=label)
                stat_label.grid(row=i,column=0,sticky="w",padx=4,pady=3)
                def stat_info(_,title=label,key=name or sid,stat=name):
                    lines=[skill_help.STAT_HELP.get(key,tr('减少受到的')+title+tr('伤害。此处未扣除难度惩罚。'))]
                    if stat:lines.append(tr('编辑基础值后点击「应用属性修改」。'))
                    else:lines.append(tr('此处按装备、护身符及任务的直接加成估算。'))
                    return title,lines,None
                self.bind_help(stat_label,lambda e:True,stat_info)
                if name:
                    fixed = name in ("HP","MaxHP","Mana","MaxMana","Stamina","MaxStamina")
                    old = self.char.get_stat(name)
                    var = tk.StringVar(value=str(old // 256 if fixed else old))
                    self.stat_values[name] = var
                    spin=ttk.Spinbox(card, textvariable=var, from_=0, to=9999999, width=8)
                    spin.grid(row=i,column=1,padx=4,pady=2)
                    def shift_step(event,v=var):
                        part=event.widget.identify(event.x,event.y)
                        if part in ('uparrow','downarrow'):
                            v.set(str(max(0,int(v.get() or 0)+(5 if part=='uparrow' else -5))))
                            return "break"
                    spin.bind("<Shift-Button-1>",shift_step)
                values = []
                for j in range(2 if name else 1, len(headers)):
                    label_widget = ttk.Label(card, width=7 if j == len(headers)-1 else 6,
                                             foreground="#1559a6" if j == len(headers)-1 else "#415978")
                    label_widget.grid(row=i,column=j,padx=3,sticky="e")
                    values.append(label_widget)
                self.stat_read[name or sid] = (sid, values)
        ttk.Label(buttons,text=tr('Shift + 点击箭头可一次调整 5 点')).pack(side="left")
        self.update_stat_totals()
        for var in self.stat_values.values():
            var.trace_add("write", lambda *_: self.update_stat_totals())

    def update_stat_totals(self):
        worn = Counter()
        if self.block:
            for item in self.block.player:
                if not ((item.mode == I.MODE_EQUIPPED and item.body not in (11,12)) or
                        (item.mode == I.MODE_STORED and item.page == I.PAGE_INVENTORY
                         and self.data.item_tables.is_a(item.code,"char"))):
                    continue
                for sid, _, values in item.props + (item.rw_props or []):
                    worn[sid] += values[0]
        reward = rules.quest_rewards_summary(self.char)["res"]
        for name,(sid,labels) in self.stat_read.items():
            gear = worn[sid] if sid is not None and self.block else None
            quest = reward if sid in (39,41,43,45) else 0
            try:
                base = int(self.stat_values[name].get()) if isinstance(name,str) else 0
                total = base + (gear or 0) + quest
            except ValueError:
                total = None
            suffix = "%" if not isinstance(name, str) else ""
            values = [f"{gear:+d}" if gear is not None else "—", f"{quest:+d}" if quest else "—",
                      f"{total}{suffix}" if total is not None else "—"]
            for widget,text in zip(labels, values[-len(labels):]):
                widget.configure(text=text)

    def apply_stats(self):
        clone = D.D2S.parse(self.char.to_bytes())
        fields = dict(Level="level", Strength="strength", Dexterity="dexterity", Vitality="vitality",
                      Energy="energy", Gold="gold", StashedGold="stashed_gold", StatPoints="stat_points")
        edits = {}
        pools = {}
        for name, var in self.stat_values.items():
            raw = clone.get_stat(name)
            value = int(var.get())
            if name in fields:
                if value != raw:
                    edits[fields[name]] = value
            elif value != raw // 256:
                pools[name] = value * 256
        if not edits and not pools:
            return
        if edits:
            rules.apply_edits(clone, self.data, auto_points=False, **edits)
        for name,value in pools.items():
            clone.set_stat(name,value)
        self.char = clone
        self.redraw_page(self.stats, self.draw_stats)
        self.update_skill_summary()
        self.dirty()

    def redraw_page(self, page, draw):
        for child in page.winfo_children():
            child.destroy()
        draw()

    def reset_character(self, skills):
        title = tr('技能') if skills else tr('属性')
        if not messagebox.askyesno(tr('重置{0}').format(title), tr('将{0}恢复至职业初始状态并返还点数？').format(title), parent=self.root):
            return
        clone = D.D2S.parse(self.char.to_bytes())
        (rules.reset_skills if skills else rules.reset_stats)(clone, self.data)
        self.char = clone
        self.redraw_page(self.skills if skills else self.stats, self.draw_skills if skills else self.draw_stats)
        self.dirty()

    def draw_skills(self):
        self.clear_hover()
        self.skill_rows = self.data.class_skills(self.char.class_name)
        top = ttk.Frame(self.skills)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text=tr('未分配技能点')).pack(side="left")
        self.skill_points = tk.StringVar(value=str(self.char.get_stat("SkillPoints")))
        ttk.Spinbox(top, from_=0, to=255, textvariable=self.skill_points, width=5).pack(side="left", padx=6)
        self.skill_summary = ttk.Label(top)
        self.skill_summary.pack(side="left", padx=8)
        ttk.Button(top, text=tr('应用点数'), command=lambda: self.run(self.apply_skill_points)).pack(side="left")
        ttk.Button(top, text=tr('重置技能'), command=lambda: self.run(lambda: self.reset_character(True))).pack(side="right")
        self.skill_canvas = tk.Canvas(self.skills, background="#ffffff", highlightthickness=0, height=450)
        self.skill_canvas.bind("<Configure>", lambda event: self.show_skill_image())
        ttk.Label(top,text=tr('左键 +1\u3000右键 −1\u3000按住 Shift 每次调整 20 级'),foreground='#415978').pack(side='left',padx=10)
        self.skill_canvas.pack(fill="both",expand=True)
        self.bind_help(self.skill_canvas,self.skill_at,self.skill_info)
        self.skill_index = None
        self.update_skill_summary()
        self.show_skill_image()

    def update_skill_summary(self):
        earned = rules.earned_points(self.char, self.data)
        self.skill_summary.configure(text=tr('等级点 {0} · 任务点 {1} · 已用 {2}').format(earned['level_skill'], earned['quest_skill'], sum(self.char.skills)))

    def skill_icon(self,sk,limit):
        image=self.image('skills',sk['id'],limit,limit)
        if image:return image
        cls=self.char.class_name.lower()
        tree=sk['tree']
        sheet=('sheet',cls,tree)
        if sheet not in self.images:
            pages={
                'amazon':('Bow and Crossbow','Passive and Magic','Javelin and Spear'),
                'sorceress':('Fire','Lightning','Cold'),
                'necromancer':('Curses','Poison and Bone','Summoning'),
                'paladin':('Combat','Offensive Auras','Defensive Auras'),
                'barbarian':('Combat','Masteries','Warcries'),
                'druid':('Summoning','Shape Shifting','Elemental'),
                'assassin':('Traps','Shadow Disciplines','Martial Arts'),
                'warlock':('Demon','Eldritch','Chaos')}
            path=Path(__file__).with_name('skill-panels')/(cls+'-'+pages[cls][tree]+'.png')
            self.images[sheet]=tk.PhotoImage(master=self.root,file=path)
        atlas=self.images[sheet]
        key=('skill-tile',sk['id'],limit)
        if key not in self.images:
            cx=round(atlas.width()*(.198,.501,.802)[sk['col']-1])
            cy=round(atlas.height()*(.087,.247,.407,.574,.735,.896)[sk['row']-1])
            half=round(atlas.width()*.079)
            step=max(1,(2*half+limit-1)//limit)
            tile=tk.PhotoImage(master=self.root)
            tile.tk.call(str(tile),'copy',str(atlas),'-from',cx-half,cy-half,cx+half,cy+half,'-subsample',step,step)
            self.images[key]=tile
        return self.images[key]

    def show_skill_image(self):
        canvas=self.skill_canvas
        canvas.delete('all')
        width=max(canvas.winfo_width(),660)
        height=max(canvas.winfo_height(),350)
        panel=width/3
        data=self.data.item_tables.ext.get('skills',{})
        tabs=self.data.t.get('skill_tabs',{})
        cls=self.char.class_id
        positions={}
        stride=(height-54)/6
        half=min(41,stride/2-4)
        edge=min(65,(panel-24)/6-5)
        for tree in range(3):
            left=tree*panel
            canvas.create_rectangle(left+4,2,left+panel-4,height-4,fill='#f6f9fd',outline='#d5e0eb')
            canvas.create_rectangle(left+5,3,left+panel-5,38,fill='#eaf2fc',outline='')
            title=itemtext.tree_label(tabs,cls*8+tree)
            if cls==7 and not lang.pack:title=tr('术士 · ')+(tr('恶魔'),tr('邪术'),tr('混沌'))[tree]
            if cls==3 and tree==0 and not lang.pack:title=tr('圣骑士 · 战斗技能')
            canvas.create_text(left+panel/2,20,text=title,width=panel-22,justify="center",fill='#1e4671',font=('Microsoft YaHei UI',11,'bold'))
            for sk in self.skill_rows:
                if sk['tree']==tree:
                    positions[sk['i']]=(left+12+(panel-24)*(sk['col']-.5)/3,44+stride*(sk['row']-.5))
        ids={data.get(str(sk['id']),{}).get('k'):sk['i'] for sk in self.skill_rows}
        for sk in self.skill_rows:
            tx,ty=positions[sk['i']]
            for name in data.get(str(sk['id']),{}).get('req',[]):
                src=ids.get(name)
                if src in positions and self.skill_rows[src]['tree']==sk['tree']:
                    x,y=positions[src]
                    canvas.create_line(x,y,tx,ty,fill='#6495c9' if self.char.skills[src] else '#becddd',width=2)
        for sk in self.skill_rows:
            i=sk['i']
            x,y=positions[i]
            n=self.char.skills[i]
            tag=f'skill-{i}'
            name=itemtext.skill_label(self.data.item_tables,sk['id'])
            chosen=i==self.skill_index
            canvas.create_rectangle(x-edge,y-half,x+edge,y+half,fill='#e2f0ff' if n else '#ffffff',
                                    outline='#1559a6' if chosen else '#7ca9d5' if n else '#ccd9e7',width=2 if chosen else 1,tags=tag)
            image=self.skill_icon(sk,36 if half>=28 else 24 if half>=21 else 18)
            canvas.create_image(x,y-9,image=image,tags=tag)
            canvas.create_text(x,y+half-12,text=name,fill='#153f72' if n else '#273d52',
                               font=('Microsoft YaHei UI',-max(10,min(14,int((edge*2-5)/max(len(name)*(.56 if name.isascii() else 1),1)))),'bold' if n else 'normal'),tags=tag)
            bx=x+edge-13
            by=y-half+11
            canvas.create_oval(bx-11,by-10,bx+11,by+10,fill='#175da9' if n else '#edf2f8',outline='',tags=tag)
            canvas.create_text(bx,by,text=str(n),fill='white' if n else '#53667b',font=('Microsoft YaHei UI',-12,'bold'),tags=tag)
            canvas.tag_bind(tag,'<Button-1>',lambda event,j=i:self.run(lambda:self.adjust_skill(j,1,bool(event.state&1))))
            canvas.tag_bind(tag,'<Button-3>',lambda event,j=i:self.run(lambda:self.adjust_skill(j,-1,bool(event.state&1))))

    def adjust_skill(self,i,step,boost=False):
        self.clear_hover()
        old=self.char.skills[i]
        new=max(0,min(rules.SKILL_MAX,old+step*(20 if boost else 1)))
        if old==new:return
        points=int(self.skill_points.get())
        if not 0<=points<=255:raise ValueError(tr('未分配技能点应在 0 至 255 之间。'))
        levels=list(self.char.skills)
        levels[i]=new
        rules.set_skills(self.char,self.data,levels,auto_points=False)
        left=points-(new-old)
        self.char.set_stat('SkillPoints',max(0,min(255,left)))
        self.skill_points.set(self.char.get_stat('SkillPoints'))
        self.skill_index=i
        self.update_skill_summary()
        self.show_skill_image()
        self.dirty()
        name=itemtext.skill_label(self.data.item_tables,self.skill_rows[i]['id'])
        note=tr(' · 超出剩余点数，已按自定义等级编辑') if left<0 else tr(' · 技能点已达上限') if left>255 else ''
        self.status.set(tr('{0}   {1} → {2} 级   ·   未分配 {3} 点{4}   ·   导出副本后保存').format(name, old, new, self.skill_points.get(), note))

    def apply_skill_points(self):
        self.clear_hover()
        self.char.set_stat("SkillPoints", int(self.skill_points.get()))
        self.dirty()

    def skill_info(self,i):
        sk=self.skill_rows[i]
        sid=sk['id']
        t=self.data.item_tables
        data=t.ext['skills']
        names={data[str(s['id'])]['k']:itemtext.skill_label(t,s['id']) for s in self.skill_rows}
        req=[names.get(x,x) for x in data[str(sid)].get('req',[])]
        n=self.char.skills[i]
        lines=[lang.pack.get('help',{}).get(str(sid)) or skill_help.HELP[sid],tr('当前 {0} 级   ·   需求角色等级 {1}').format(n, sk['rl']),tr('前置技能：')+((', ' if lang.active=='en' else '、').join(req) or tr('无'))]
        if n>20:lines.append(tr('已超过常规技能上限 20 级'))
        lines.extend([tr('左键 +1   ·   右键 −1'),tr('Shift + 左键 +20   ·   Shift + 右键 −20')])
        return itemtext.skill_label(t,sid),lines,None

    def bind_help(self,widget,identify,describe):
        def motion(event):
            key=identify(event)
            token=(widget,key)
            if key is None or key=='':
                self.clear_hover()
                return
            if token==self.hover_uid:return
            self.clear_hover()
            self.hover_uid=token
            def show():
                self.tip_timer=None
                if token!=self.hover_uid or not widget.winfo_exists():return
                title,lines,quality=describe(key)
                self.show_text_hover(title,lines,event.x_root,event.y_root,quality,parent=widget.winfo_toplevel())
            self.tip_timer=self.root.after(320,show)
        widget.bind('<Motion>',motion,add='+')
        for seq in ('<Leave>','<MouseWheel>','<ButtonPress>','<Destroy>','<Unmap>','<KeyPress>'):
            widget.bind(seq,lambda e:self.clear_hover(),add='+')

    def skill_at(self,event):
        for tag in self.skill_canvas.gettags('current'):
            if tag.startswith('skill-'):return int(tag[6:])

    def chronicle_info(self,row,kind,actual,source,stamp):
        t=self.data.item_tables
        q=(7,5,10)[kind]
        lines=[]
        if kind==2:
            lines.append(tr('符文顺序：')+' → '.join(row['rune_names']))
        else:
            lines.append(tr('底材：')+row['base'])
            if row.get('set'):lines.append(tr('所属套装：')+row['set'])
            if row.get('rl'):lines.append(tr('需求等级：{0}').format(row['rl']))
        lines.append(tr('未收集') if source=='—' else source+(' · '+stamp if stamp!='—' else ''))
        if actual:
            _,detail=self.tooltip_lines(actual)
            lines+=[tr('当前持有物品的属性'),*detail]
        else:
            try:
                if kind==2:
                    bases=G.runeword_bases(t,row['id'])
                    if not bases:raise ValueError()
                    base=bases[0]['code']
                    lines.append(tr('示例底材：')+t.name(base))
                    example=G.build_runeword(t,row['id'],base)
                else:
                    example=(G.build_unique if kind==0 else G.build_set)(t,row['id'])
                _,detail=self.tooltip_lines(example)
                lines+=[tr('示例属性（按最高值预览）'),*detail]
            except (ValueError,KeyError,IndexError):
                info=(t.unique,t.setitem,t.runeword)[kind](row['id']) or {}
                details=[]
                for prop in info.get('props',[]):
                    try:
                        props,_=G.props_from_rows(t,[prop],G.Roll())
                        details.extend(itemtext.prop_lines(t,props,self.data.t.get('skill_tabs')))
                    except (ValueError,KeyError,IndexError):continue
                lines+=[tr('部分示例属性'),*details] if details else [tr('暂无可预览的词条')]
        return row['n'],lines,q


    def draw_gear(self):
        ttk.Label(self.gear, text=tr('单击物品编辑 · 右键空格添加 · 悬停查看详情')).pack(anchor="e", pady=(0, 6))
        left = ttk.Frame(self.gear)
        left.pack(fill="both", expand=True)
        switcher = ttk.Frame(left)
        switcher.pack(fill="x", pady=(0, 8))
        self.container = tk.StringVar(value="overview")
        for key, title in (("overview", tr('总览')), ("character", tr('角色装备')), ("stash", tr('个人储物箱')), ("extras", tr('方块与佣兵'))):
            ttk.Radiobutton(switcher, text=title, value=key, variable=self.container,
                            command=self.paint_gear, style="Container.TRadiobutton").pack(side="left", padx=(0, 14))
        self.canvas = tk.Canvas(left, background="#ffffff", highlightthickness=0, width=540, height=500)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda event: self.paint_gear())
        self.canvas.bind("<ButtonPress-1>", self.start_pick)
        self.canvas.bind("<ButtonRelease-1>", lambda event: self.run(lambda: self.finish_pick(event)))
        self.canvas.bind("<Button-3>", lambda event: self.run(lambda: self.open_catalog(event)))
        self.canvas.bind("<Motion>", self.hover)
        self.canvas.bind("<Leave>", lambda event: self.clear_hover())
        self.clear_hover()
        self.pick = None
        self.uid = None

        self.fill_gear()

    def gear_items(self):
        return self.block.player + self.block.merc_items

    def item_location(self, item):
        if self.block.owner(item.uid) == "merc" or (item.mode == I.MODE_STORED and item.page == I.PAGE_CUBE):
            return "extras"
        if item.mode == I.MODE_STORED and item.page == I.PAGE_STASH:
            return "stash"
        return "character"

    def select_item(self, uid, reveal=False):
        self.uid = uid
        if reveal and uid is not None and self.container.get() != "overview":
            self.container.set(self.item_location(self.selected()))
        self.paint_gear()

    def fill_gear(self):
        if self.block is not None:
            self.select_item(self.uid)

    def grid_text(self, x, y, w, h, text, color, *, heading=False, slot=False):
        """Fit translated text using actual Tk bounds, including font fallback."""
        c = self.canvas
        node = c.create_text(x+w/2, y+h/2, text=text, fill=color, justify="center",
                             tags="grid_text")
        def fits(value, size):
            c.itemconfigure(node, text=value,
                            font=("Microsoft YaHei UI", -size, "bold" if heading else "normal"))
            l,t,r,b = c.bbox(node)
            return l >= x+1 and r <= x+w-1 and t >= y+1 and b <= y+h-1

        for size in range(14 if heading else 13, 8 if slot else 9, -1):
            if fits(text, size):
                return
            if h >= 30:
                if " " in text and fits(text.replace(" ", "\n"), size):
                    return
                if " " not in text and not text.isascii():
                    mid = (len(text)+1)//2
                    if fits(text[:mid]+"\n"+text[mid:], size):
                        return
        # A one-cell ring or amulet can be narrower than its full name.
        for n in range(min(len(text)-1, w//4), 0, -1):
            if fits(text[:n]+("…" if n>1 else ""), 10):
                return
        c.delete(node)

    def paint_gear(self):
        c = self.canvas
        self.clear_hover()
        c.delete("all")
        self.hits, self.drop_grids = [], []
        view = self.container.get()
        width = max(c.winfo_width(), 280)
        height = max(c.winfo_height(), 240)
        cell = max(18, min(45, (width - 30) // 10, (height - 56) // (10 if view == "stash" else 12)))
        if view == "overview":
            vertical = (height-113)//12 if self.block.merc_items else min((height-78)//10, (height-130)//8)
            cell = max(12, min(40, (width - 50) // 24, vertical))
        origin = (width - cell * 10) // 2
        player = self.block.player

        def label(x, y, text, limit=None):
            if limit:
                self.grid_text(x, y, limit, 24, text, "#244564", heading=True)
                return
            c.create_text(x, y, text=text, fill="#244564", anchor="nw",
                          font=("Microsoft YaHei UI", 10, "bold"))

        def grid(items, x, y, cols, rows, title, page=None, belt=False):
            label(x, y, title, 4*cell+12 if view=="overview" and (belt or page==I.PAGE_CUBE) else None)
            y += 26
            for yy in range(rows):
                for xx in range(cols):
                    c.create_rectangle(x + xx * cell, y + yy * cell, x + (xx+1)*cell,
                                       y + (yy+1)*cell, fill="#f3f6fa", outline="#cdd8e4")
            if page is not None:
                self.drop_grids.append((page, x, y, cols, rows, cell))
            for it in items:
                info = self.data.item_tables.get(it.code) or {}
                xx, yy = (it.x % 4, 3 - it.x // 4) if belt else (it.x, it.y)
                w, h = (1, 1) if belt else (info.get("w", 1), info.get("h", 1))
                if 0 <= xx < cols and 0 <= yy < rows:
                    self.paint_item(it, x+xx*cell, y+yy*cell, min(w, cols-xx)*cell, min(h, rows-yy)*cell)

        def slots(items, layout, x, y):
            by_slot = {it.body: it for it in items if it.mode == I.MODE_EQUIPPED}
            for body, xx, yy, w, h, text in layout:
                left, top = x + xx * cell, y + yy * cell
                it = by_slot.get(body)
                if it:
                    self.paint_item(it, left, top, w*cell, h*cell)
                else:
                    c.create_rectangle(left, top, left+w*cell, top+h*cell, fill="#f3f6fa", outline="#cdd8e4")
                    self.grid_text(left, top, w*cell, h*cell, text, "#556b81", slot=True)

        def stored(page):
            return [it for it in player if it.mode == I.MODE_STORED and it.page == page]

        def draw_extras(origin, stacked=False):
            limit = 4*cell+12 if stacked else None
            belt = [it for it in player if it.mode == I.MODE_BELT]
            grid(belt, origin, 12, 4, 4, tr('腰带'), belt=True)
            cube_y = 45+4*cell if stacked else 12
            cube_x = origin if stacked else origin+5*cell
            if self.block.has_cube():
                grid(stored(I.PAGE_CUBE), cube_x, cube_y, 3, 4, tr('赫拉迪克方块'), I.PAGE_CUBE)
            else:
                label(cube_x, cube_y, tr('无方块'), limit)
            merc_y = 78+8*cell if stacked else 48+4*cell
            label(origin, merc_y, tr('佣兵装备'), limit)
            if self.block.merc_items:
                layout = ((1,0,0,2,1,tr('头部')), (4,2,0,2,3,tr('武器')),
                          (3,0,1,2,2,tr('护甲')), (5,0,3,2,1,tr('副手')))
                slots(self.block.merc_items, layout, origin, merc_y+24)
            else:
                label(origin, merc_y+24, tr('暂无装备'), limit)

        def draw_character(origin):
            label(origin, 10, tr('当前装备'))
            self.grid_text(origin+8*cell, 10, 2*cell+6, 24, tr('备用武器'), "#244564", heading=True)
            slots(player, ((1,3,0,2,2,tr('头部')), (2,5,1,1,1,tr('项链')), (4,0,1,2,4,tr('主手')),
                  (3,3,2,2,3,tr('护甲')), (5,6,1,2,4,tr('副手')), (10,0,5,2,1,tr('手套')),
                  (9,6,5,2,1,tr('鞋子')), (6,2,5,1,1,tr('戒指')), (8,3,5,2,1,tr('腰带')),
                  (7,5,5,1,1,tr('戒指')), (11,8,0,2,3,tr('备用主手')), (12,8,3,2,3,tr('备用副手'))), origin, 34)
            grid(stored(I.PAGE_INVENTORY), origin, 44+6*cell, 10, 4, tr('随身物品栏'), I.PAGE_INVENTORY)

        if view == "overview":
            left = max(8, (width - 24*cell - 33) // 2)
            draw_character(left)
            draw_extras(left+10*cell+16, stacked=True)
            grid(stored(I.PAGE_STASH), left+14*cell+33, 12, 10, 10, tr('个人储物箱'), I.PAGE_STASH)
        elif view == "stash":
            grid(stored(I.PAGE_STASH), origin, 12, 10, 10, tr('个人储物箱'), I.PAGE_STASH)
        elif view == "extras":
            draw_extras(origin)
        else:
            draw_character(origin)

    def paint_item(self, it, x, y, w, h):
        color=P.color(P.quality(it))
        c = self.canvas
        active = it.uid == self.uid
        c.create_rectangle(x+1, y+1, x+w-1, y+h-1, fill="#d8ebff" if active else "#e7eef5",
                           outline="#1559a6" if active else color, width=2 if active else 1)
        title = itemtext.item_name(self.data.item_tables, it)[0]
        art = self.item_icon(it, w-4, h-4)
        if art:
            c.create_image(x+w/2, y+h/2, image=art)
        else:
            self.grid_text(x, y, w, h, title, color)
        self.hits.append((it.uid, x, y, x+w, y+h))

    def start_pick(self, event):
        self.pick = None
        for uid, x1, y1, x2, y2 in reversed(self.hits):
            if x1 <= event.x < x2 and y1 <= event.y < y2:
                self.select_item(uid)
                self.pick = (event.x, event.y, event.x-x1, event.y-y1)
                break

    def finish_pick(self, event):
        start, self.pick = self.pick, None
        if start is None:
            return
        if abs(start[0]-event.x)+abs(start[1]-event.y) < 8:
            item = self.item_at(event.x, event.y)
            if item and item.uid == self.uid:
                return self.edit_properties()
            return
        if self.selected().mode != I.MODE_STORED:
            return
        for page, x, y, cols, rows, cell in self.drop_grids:
            if x <= event.x < x+cols*cell and y <= event.y < y+rows*cell:
                col = (event.x-x)//cell - start[2]//cell
                row = (event.y-y)//cell - start[3]//cell
                self.edit_item("move", page=page, x=col, y=row)
                return

    def selected(self):
        if self.uid is None:
            return None
        return next((it for it in self.gear_items() if it.uid == self.uid), None)

    def edit_properties(self):
        item = self.selected()
        if item:
            self.clear_hover()
            return PropertyEditor(self, item)

    def edit_item(self, op, *, page=None, x=None, y=None, props=None, runeword=None, sockets=None, ethereal=None, draft=None):
        item = self.selected()
        if not item:
            return
        table = self.data.item_tables
        fresh = self.parse_items()
        uid = item.uid
        deleted, touched, edited = (), (), ()
        focus = item
        if op == "delete":
            if not messagebox.askyesno(tr('删除物品'), tr('从编辑中的副本删除这件物品？'),
                                       parent=self.root.grab_current() or self.root):
                return
            fresh.delete(uid)
            deleted = (uid,)
        elif op in ("base", "props"):
            new = draft if draft is not None else item
            if op == "props":
                if props != new.props:
                    new = G.set_props(table, new, props, allow_any=True)
                if runeword is not None and runeword != item.rw_props:
                    if not item.runeword:
                        raise ValueError(tr('这件装备没有符文之语词条区。'))
                    for sid, param, values in runeword:
                        G.validate_stat(table, sid, param, values)
                    new = I.reencode(table, new.copy(rw_props=sorted(runeword, key=lambda stat: stat[0])))
            if sockets is not None and sockets != (item.sockets or 0):
                new = G.set_sockets(table, new, sockets)
            if ethereal is not None and ethereal != item.ethereal:
                new = G.set_ethereal(table, new, ethereal)
            if item.serialize() == new.serialize():
                return
            focus = fresh.replace(uid, new)
            edited = (uid,)
        else:
            if page is None:
                page = I.PAGE_STASH
            if op == "copy":
                focus = fresh.add(table, G.duplicate(table, item), page)
            else:
                focus = fresh.move(table, uid, page, x, y)
                touched = (uid,)
        tail = I.checked_tail(table, bytes(self.char.tail), fresh, deleted_uids=deleted,
                              touched_uids=touched, edited_uids=edited, **self.layout())
        self.char.tail = bytearray(tail)
        self.block = self.parse_items()
        hit = next((candidate for candidate in self.gear_items() if candidate.serialize() == focus.serialize()), None)
        self.select_item(hit.uid if hit and op != "delete" else None, reveal=True)
        self.dirty()
        return True

    def center_dialog(self, window, width, height):
        x = self.root.winfo_x() + (self.root.winfo_width() - width) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - height) // 2
        window.geometry(f"{width}x{height}+{x}+{y}")
        window.deiconify()
        window.wait_visibility()
        window.grab_set()

    def item_image(self, code, width, height, gfx=None, special=None):
        keys = tuple(key for key in (special, f"{code}:{gfx}" if gfx is not None else None, code) if key is not None)
        art = next((img for key in keys if (img := self.image("items", key, width, height))), None)
        if art:
            return art
        ident = ("fallback", code, width, height)
        if ident not in self.images:
            size = min(width, height, 30)
            img = tk.PhotoImage(master=self.root, width=size, height=size)
            category = (self.data.item_tables.get(code) or {}).get("c")
            color = {"weapon":"#aec5d9", "armor":"#c7ac80"}.get(category, "#9bcbb9")
            center = size // 2
            for y in range(size):
                for x in range(size):
                    if abs(x-center)+abs(y-center) in (center-2, center-1) or (x == center and abs(y-center) < center//2):
                        img.put(color, (x,y))
            self.images[ident] = img
        return self.images[ident]

    def item_icon(self, item, width, height):
        kind = {5: "set", 7: "unique"}.get(item.quality)
        special = f"{kind}:{item.qdata['id']}" if kind and "id" in item.qdata else None
        return self.item_image(item.code, width, height, item.gfx, special)

    def set_identified(self, item, value):
        flags = item.flags | I.F_IDENTIFIED if value else item.flags & ~I.F_IDENTIFIED
        return I.reencode(self.data.item_tables, item.copy(flags=flags)) if flags != item.flags else item

    def can_edit(self, item):
        return bool(item and item.exact and item.quality in (2, 3, 4, 5, 6, 7, 8))

    def item_at(self, x, y):
        for uid, x1, y1, x2, y2 in reversed(self.hits):
            if x1 <= x < x2 and y1 <= y < y2:
                return self.block.by_uid(uid)
        return None

    def open_catalog(self, event):
        self.clear_hover()
        if self.item_at(event.x, event.y):
            return
        for page, x, y, cols, rows, cell in self.drop_grids:
            if x <= event.x < x+cols*cell and y <= event.y < y+rows*cell:
                return ItemCatalog(self, page, (event.x-x)//cell, (event.y-y)//cell)

    def add_at(self, item, page, x, y):
        table = self.data.item_tables
        fresh = self.parse_items()
        placed = fresh.add(table, item, page, position=(x, y))
        self.char.tail = bytearray(I.checked_tail(table, bytes(self.char.tail), fresh, **self.layout()))
        self.block = self.parse_items()
        selected = next(it for it in self.block.player if it.serialize() == placed.serialize())
        self.select_item(selected.uid, reveal=True)
        self.dirty()

    def tooltip_lines(self, item):
        table = self.data.item_tables
        title, base = itemtext.item_name(table, item)
        lines = [base] if base else []
        if item.defense is not None:
            lines.append(tr('防御 {0}').format(item.defense))
        if item.dur is not None:
            lines.append(tr('耐久 {0} / {1}').format(item.dur, item.max_dur))
        if item.quantity is not None:
            lines.append(tr('数量 {0}').format(item.quantity))
        if item.ethereal:
            lines.append(tr('无形'))
        if item.sockets:
            lines.append(tr('镶孔 {0} / {1}').format(len(item.children), item.sockets))
            lines.extend(itemtext.item_name(table, child)[0] for child in item.children)
        lines.extend(itemtext.prop_lines(table, item.props + (item.rw_props or []), self.data.t.get("skill_tabs")))
        return title, lines

    def clear_hover(self):
        if self.tip_timer is not None:
            self.root.after_cancel(self.tip_timer)
            self.tip_timer = None
        if self.tooltip is not None:
            self.tooltip.destroy()
            self.tooltip = None
        self.hover_uid = None

    def hover(self, event):
        item = self.item_at(event.x, event.y)
        if item is None or item.uid != self.hover_uid:
            self.clear_hover()
        if item is not None and item.uid != self.hover_uid:
            self.hover_uid = item.uid
            self.tip_timer = self.root.after(420, lambda: self.show_hover(item, event.x_root, event.y_root))

    def show_hover(self, item, x, y):
        self.tip_timer = None
        title, lines = self.tooltip_lines(item)
        self.show_text_hover(title, lines, x, y, P.quality(item))

    def show_text_hover(self, title, lines, x, y, quality=None, parent=None):
        if self.tooltip is not None:self.tooltip.destroy()
        window = tk.Toplevel(parent or self.root)
        window.withdraw()
        window.overrideredirect(True)
        window.attributes("-topmost", True)
        window.bind("<Enter>", lambda event: self.clear_hover())
        self.tooltip = window
        frame = tk.Frame(window, bg="#ffffff", highlightbackground="#acbccc", highlightthickness=1, padx=13, pady=10)
        frame.pack()
        color = P.color(quality) if quality is not None else P.BLUE
        frame.configure(highlightbackground=color)
        tk.Label(frame, text=title, background="white", foreground=color, wraplength=340,font=("Microsoft YaHei UI",11,"bold")).pack()
        if quality is not None:tk.Label(frame,text=P.LABELS.get(quality,tr('普通')),background="white",foreground=color).pack(pady=(1,4))
        if lines:
            tk.Label(frame, text="\n".join(lines), background="white", foreground=color, wraplength=340).pack()
        window.update_idletasks()
        left = min(x+18, self.root.winfo_screenwidth()-window.winfo_reqwidth()-6)
        bottom = y+18+window.winfo_reqheight()
        top = y+18 if bottom <= self.root.winfo_screenheight() else y-window.winfo_reqheight()-12
        if top<0 or left<x<left+window.winfo_reqwidth():
            left=max(0,x-window.winfo_reqwidth()-16)
            top=min(y+12,max(0,self.root.winfo_screenheight()-window.winfo_reqheight()-8))
        window.geometry(f"+{max(0,left)}+{max(0,top)}")
        window.deiconify()


    def dirty(self):
        self.caption()
        self.changed = True
        self.update_stat_totals()
        self.status.set(tr('修改已应用 · 点「导出副本」写入 .d2s'))



class ItemCatalog:
    @property
    def KINDS(self):
        return {tr('全部'): None, tr('基础物品'): "base", tr('符文'): "rune", tr('暗金'): "unique", tr('套装'): "set", tr('符文之语'): "runeword"}

    def __init__(self, editor, page, x, y):
        self.editor, self.page, self.x, self.y = editor, page, x, y
        self.table = editor.data.item_tables
        self.window = tk.Toplevel(editor.root)
        self.window.withdraw()
        self.window.title(tr('添加物品'))
        self.window.transient(editor.root)
        self.entries = self.catalog()
        self.previews = {}
        self.hover_row = None
        self.hover_job = None
        frame = ttk.Frame(self.window, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=tr('添加物品   ·   第 {0} 列，第 {1} 行').format(x + 1, y + 1), style="Heading.TLabel").pack(anchor="w")
        filters = ttk.Frame(frame)
        filters.pack(fill="x", pady=12)
        self.query = tk.StringVar()
        self.kind = tk.StringVar(value=tr('全部'))
        ttk.Label(filters, text=tr('名称或代码')).pack(side="left", padx=(0, 8))
        search = ttk.Entry(filters, textvariable=self.query)
        search.pack(side="left", fill="x", expand=True)
        ttk.Label(filters, text=tr('类型')).pack(side="left", padx=(16, 8))
        kind = ttk.Combobox(filters, textvariable=self.kind, values=list(self.KINDS), state="readonly", width=16)
        kind.pack(side="left")

        footer = ttk.Frame(frame)
        footer.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(footer, text=tr('取消'), command=self.window.destroy).pack(side="right")
        action_button(footer,tr('导入单件 .d2i'),lambda:editor.run(lambda:editor.import_item(self)),"right")
        self.add_button = ttk.Button(footer, text=tr('添加物品'), command=lambda: editor.run(self.add))
        self.add_button.pack(side="right", padx=8)
        self.count = ttk.Label(footer)
        self.count.pack(side="left")

        body = ttk.Panedwindow(frame, orient="horizontal")
        body.pack(fill="both", expand=True)
        list_area, preview = ttk.Frame(body, width=475), ttk.Frame(body, width=255, padding=12)
        body.add(list_area, weight=3)
        body.add(preview, weight=2)
        self.rows = ttk.Treeview(list_area, columns=("type",), show="tree headings", selectmode="browse")
        for q,col in P.COLORS.items():self.rows.tag_configure(str(q),foreground=col)
        self.rows.heading("#0", text=tr('物品'))
        self.rows.heading("type", text=tr('类别'))
        self.rows.column("type", width=95, stretch=False)
        scroll = ttk.Scrollbar(list_area, command=self.rows.yview)
        self.rows.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.rows.pack(fill="both", expand=True)
        self.art = ttk.Label(preview)
        self.art.pack(anchor="center", pady=12)
        self.name = ttk.Label(preview, style="Heading.TLabel", wraplength=220)
        self.name.pack(anchor="w")
        self.info = ttk.Label(preview, wraplength=225, justify="left")
        self.info.pack(anchor="w", pady=6)
        self.details = tk.Text(preview, background="#ffffff", foreground="#192f45",
                               relief="flat", padx=5, pady=5, width=25, wrap="word", height=9)
        self.details.pack(side="bottom", fill="both", expand=True, pady=(8, 0))
        self.base = ttk.Combobox(preview, state="readonly", width=23)
        self.base.bind("<<ComboboxSelected>>", lambda event: self.show_base())
        self.rows.bind("<<TreeviewSelect>>", lambda event: self.show_entry())
        self.rows.bind("<Motion>", self.hover)
        self.rows.bind("<Leave>", lambda event: self.stop_hover())
        self.window.bind("<Destroy>", lambda event: self.stop_hover() if event.widget is self.window else None)
        self.rows.bind("<Double-Button-1>", lambda event: editor.run(self.add) if self.rows.identify_row(event.y) else None)
        self.query.trace_add("write", lambda *_: self.filter())
        kind.bind("<<ComboboxSelected>>", lambda event: self.filter())
        self.window.bind("<Escape>", lambda event: self.window.destroy())
        self.filter()
        editor.center_dialog(self.window, 800, 520)
        search.focus_set()

    def fits(self, code):
        block, table = self.editor.block, self.table
        info = table.get(code)
        return (info is not None and (code != I.CUBE_CODE or not block.has_cube())
                and block.fits(table, self.page, self.x, self.y, info["w"], info["h"]))

    def catalog(self):
        t = self.table
        entries = [dict(kind="rune" if len(code) == 3 and code[0] == "r" and code[1:].isdigit() else "base",
                        n=t.name(code), code=code)
                   for code in t.items if I.addable(t, code)[0]]
        entries.extend(dict(kind="base", n=t.name(code) + tr('（魔法）'), code=code, magic=True)
                       for code in t.items if t.get(code)["sp"]
                       and any(t.is_a(code, kind) for kind in ("char", "jewl", "amul", "ring")))
        for options in (G.unique_options(t), G.set_options(t)):
            entries.extend(row for row in options if row["id"] > 0)
        for word in G.runeword_options(t):
            bases = G.runeword_bases(t, word["id"]) if word["id"] is not None else []
            entries.append(dict(word, kind="runeword", bases=bases, code=bases[0]["code"] if bases else ""))
        return sorted(entries, key=lambda row: row["n"].casefold())

    def filter(self):
        words = self.query.get().casefold().split()
        kind = self.KINDS[self.kind.get()]
        self.stop_hover()
        self.rows.delete(*self.rows.get_children())
        for i, row in enumerate(self.entries):
            names = f"{row['n']} {row['code']} {row.get('base', '')} {row.get('set', '')}".casefold()
            if (kind is None or kind == row["kind"]) and all(word in names for word in words):
                label = next(name for name, key in self.KINDS.items() if key == row["kind"])
                self.rows.insert("", "end", iid=str(i), text=row["n"], values=(label,),tags=(str(P.category(row)),))
        visible = self.rows.get_children()
        self.count.configure(text=tr('{0} 项 · 选中后查看所需空间').format(len(visible)))
        if visible:
            self.rows.selection_set(visible[0])
        self.show_entry()

    def selected(self):
        selection = self.rows.selection()
        return self.entries[int(selection[0])] if selection else None

    def show_entry(self):
        row = self.selected()
        self.name.configure(text=row["n"] if row else tr('没有匹配的物品'))
        self.base.pack_forget()
        if row and row.get("bases"):
            self.base.configure(values=[base["n"] for base in row["bases"]])
            self.base.current(next((i for i, base in enumerate(row["bases"]) if self.fits(base["code"])), 0))
            self.base.pack(anchor="w")
        self.show_base()

    def code(self, row):
        return row["bases"][max(0, self.base.current())]["code"] if row.get("bases") else row["code"]

    def describe(self, row, code):
        lines = []
        if meta := self.table.get(code):
            lines.append(tr('{0} · {1} · {2} × {3} 格').format(self.table.name(code), code, meta['w'], meta['h']))
        if row.get("set"):
            lines.append(tr('所属套装：{0}').format(row['set']))
        if row.get("rune_names"):
            lines.append(tr('符文顺序：') + " → ".join(row["rune_names"]))
        if row.get("rl"):
            lines.append(tr('需求等级：{0}').format(row['rl']))
        if not row.get("ok", True) or not code:
            return lines + [tr('当前数据无法创建此物品。')], None
        key = (row["kind"], row.get("id"), code, row.get("magic"))
        if key not in self.previews:
            try:
                self.previews[key] = self.build(row, code)
            except (ValueError, KeyError) as exc:
                self.previews[key] = str(exc)
        item = self.previews[key]
        if isinstance(item, str):
            return lines + [tr('无法生成：{0}').format(item)], None
        _, props = self.editor.tooltip_lines(item)
        bonuses = self.table.ext.get("gems", {}).get(code, {})
        for context, label in (("weapon", tr('武器镶嵌')), ("helm", tr('护甲／头盔镶嵌')), ("shield", tr('盾牌镶嵌'))):
            if context in bonuses:
                try:
                    socket_props, _ = G.props_from_rows(self.table, bonuses[context], G.Roll())
                except ValueError:
                    continue
                effects = itemtext.prop_lines(self.table, socket_props, self.editor.data.t.get("skill_tabs"))
                if effects:
                    props.extend([label + "：", *effects])
        return lines + props, item

    def show_base(self):
        row = self.selected()
        code = self.code(row) if row else ""
        lines, item = self.describe(row, code) if row else ([], None)
        tint=P.color(P.category(row)) if row else P.INK
        self.name.configure(foreground=tint)
        self.details.configure(foreground=tint)
        fits = bool(item and self.fits(code))
        self.add_button.configure(state="normal" if fits else "disabled")
        self.info.configure(text=tr('当前格可放入') if fits else tr('当前格放不下或物品暂不可创建') if row else "")
        self.preview_image = self.editor.item_icon(item, 100, 105) if item else (
            self.editor.item_image(code, 100, 105) if code else "")
        self.art.configure(image=self.preview_image)
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", "\n".join(lines))
        self.details.configure(state="disabled")
        self.preview_item = item

    def stop_hover(self):
        if self.hover_job is not None:
            self.editor.root.after_cancel(self.hover_job)
        self.hover_job = self.hover_row = None
        self.editor.clear_hover()

    def hover(self, event):
        index = self.rows.identify_row(event.y)
        if index == self.hover_row:
            return
        self.stop_hover()
        if index:
            self.hover_row = index
            row = self.entries[int(index)]
            code = self.code(row) if self.selected() is row else row["code"]
            def show():
                self.hover_job = None
                lines, _ = self.describe(row, code)
                self.editor.show_text_hover(row["n"], lines, event.x_root, event.y_root, quality=P.category(row), parent=self.window)
            self.hover_job = self.editor.root.after(400, show)

    def build(self, row, code):
        if row["kind"] == "unique":
            item = G.build_unique(self.table, row["id"])
        elif row["kind"] == "set":
            item = G.build_set(self.table, row["id"])
        elif row["kind"] == "runeword":
            item = G.build_runeword(self.table, row["id"], code)
        elif row.get("magic"):
            affixes = [row for row in G.affix_options(self.table, code, "prefix") if row["ok"]]
            if affixes:
                item = G.build_magic(self.table, code, prefix=affixes[0]["id"])
            else:
                suffixes = [row for row in G.affix_options(self.table, code, "suffix") if row["ok"]]
                if not suffixes:
                    raise ValueError(tr('找不到此底材可用的魔法词缀。'))
                item = G.build_magic(self.table, code, suffix=suffixes[0]["id"])
        else:
            item = I.build_item(self.table, code)
        return item

    def add(self):
        row = self.selected()
        item = self.describe(row, self.code(row))[1] if row else None
        if item and self.fits(item.code):
            self.editor.add_at(item, self.page, self.x, self.y)
            self.window.destroy()



class PropertyEditor:
    def __init__(self, editor, item):
        self.editor = editor
        self.item = item
        self.table = editor.data.item_tables
        self.skill_tabs = editor.data.t.get("skill_tabs")
        self.groups = {tr('装备词条'): list(item.props)}
        if item.runeword:
            self.groups[tr('符文之语词条')] = list(item.rw_props or [])
        self.options = {option["id"]: itemtext.stat_label(self.table, option["id"]) for option in G.editable_stats(self.table)
                        if option["id"] != 511}
        for group in self.groups.values():
            for sid, _, _ in group:
                self.options.setdefault(sid, itemtext.stat_label(self.table, sid))
        self.ids = sorted(self.options, key=lambda sid: (self.options[sid], sid))
        self.index = None

        self.window = tk.Toplevel(editor.root)
        self.window.title(tr('物品编辑'))
        self.window.withdraw()
        self.window.minsize(690, 450)
        self.window.transient(editor.root)

        outer = ttk.Frame(self.window, padding=16)
        outer.pack(fill="both", expand=True)
        title = itemtext.item_name(self.table, item)[0]
        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 12))
        self.heading=ttk.Label(header,text=title,wraplength=305,style="Heading.TLabel",foreground=P.color(P.quality(item)))
        self.heading.pack(side="left")
        ttk.Button(header, text=tr('应用'), state="normal" if item.exact else "disabled",
                   command=lambda: editor.run(self.apply)).pack(side="right")
        ttk.Button(header, text=tr('取消'), command=self.window.destroy).pack(side="right", padx=6)
        def act(op):
            if editor.edit_item(op, page=PAGES[destination.get()]):
                self.window.destroy()
        for label, op in ((tr('删除物品'), "delete"), (tr('复制'), "copy")):
            enabled = op != "copy" or item.exact
            ttk.Button(header, text=label, state="normal" if enabled else "disabled",
                       command=lambda op=op: editor.run(lambda: act(op))).pack(side="right", padx=3)

        footer = ttk.Frame(outer)
        footer.pack(side="bottom", fill="x", pady=(10, 0))
        action_button(footer,tr('导出单件 .d2i'),lambda:editor.run(lambda:editor.export_item(item)),"right")
        if editor.sections:
            action_button(footer,tr('复制到共享箱'),lambda:editor.run(lambda:editor.copy_shared(item)),"right")
        destination = ttk.Combobox(footer, values=list(PAGES), state="readonly", width=20)
        destination.current(1)
        ttk.Label(footer, text=tr('目标位置')).pack(side="left", padx=(0, 5))
        destination.pack(side="left")
        ttk.Button(footer, text=tr('移动'), state="normal" if item.mode == I.MODE_STORED else "disabled",
                   command=lambda: editor.run(lambda: act("move"))).pack(side="left", padx=6)

        self.identified = tk.BooleanVar(value=bool(item.flags & I.F_IDENTIFIED))
        self.gfx = item.gfx
        self.sockets = self.ethereal = None
        if not editor.can_edit(item):
            ttk.Checkbutton(outer, text=tr('已鉴定'), variable=self.identified,
                            state="normal" if item.exact else "disabled").pack(anchor="w")
            ttk.Label(outer, image=editor.item_icon(item, 100, 135)).pack(pady=10)
            _, lines = editor.tooltip_lines(item)
            ttk.Label(outer, text="\n".join(lines) or tr('无额外词条'), foreground=P.color(P.quality(item)),justify="left", wraplength=420).pack()
            editor.center_dialog(self.window, 790, 460)
            return
        setup = ttk.Frame(outer)
        setup.pack(fill="x", pady=(0, 10))
        basic = ttk.Labelframe(setup, text=tr('基础物品与外观'), padding=8)
        basic.pack(side="left", fill="both", expand=True, padx=(0, 8))
        quality = ttk.Labelframe(setup, text=tr('品质与词缀'), padding=8)
        quality.pack(side="left", fill="both", expand=True)
        ttk.Label(basic, text=f"{self.table.name(item.code)} · {item.code}").pack(anchor="w")
        flags = ttk.Frame(basic)
        flags.pack(fill="x", pady=(5, 0))
        ttk.Checkbutton(flags, text=tr('已鉴定'), variable=self.identified,
                        command=self.refresh_card).pack(side="left", padx=(0, 8))
        if self.table.get(item.code)["c"] in ("armor", "weapon"):
            self.sockets = tk.StringVar(value=str(item.sockets or 0))
            self.ethereal = tk.BooleanVar(value=item.ethereal)
            ttk.Label(flags, text=tr('镶孔数')).pack(side="left")
            ttk.Spinbox(flags, from_=0, to=6, width=4, textvariable=self.sockets).pack(side="left", padx=5)
            ttk.Checkbutton(flags, text=tr('无形'), variable=self.ethereal,
                            command=self.refresh_card).pack(side="left", padx=5)
            self.sockets.trace_add("write", lambda *_: self.refresh_card())
        styles = [n for n in range(8) if f"{item.code}:{n}" in editor.bundled_art]
        self.style_buttons = {}
        if item.gfx is not None and styles and item.quality not in (5, 7):
            gallery = ttk.Frame(basic)
            gallery.pack(fill="x", pady=(5, 0))
            ttk.Label(gallery, text=tr('外观')).pack(side="left", padx=(0, 5))
            for n in styles:
                image = editor.item_image(item.code, 29, 29, n)
                button = ttk.Button(gallery, image=image, text=str(n+1), compound="left",
                                    command=lambda n=n: self.choose_style(n))
                button.pack(side="left", padx=2)
                self.style_buttons[n] = button
            self.mark_style()
        self.quality_names = {1:tr('低劣'), 2:tr('普通'), 3:tr('超强'), 4:tr('魔法'), 5:tr('套装'), 6:tr('稀有'),
                              7:tr('暗金'), 8:tr('手工'), 9:tr('淬炼')}
        self.quality_ids = (2,3,4) if item.quality in (2,3,4) and not item.runeword and not item.class_affix else (item.quality,)
        if item.quality == 4 and (self.table.is_a(item.code, "char") or self.table.is_a(item.code, "ring")
                                  or self.table.is_a(item.code, "amul") or self.table.is_a(item.code, "jewl")):
            self.quality_ids = (4,)
        self.quality_picker = ttk.Combobox(quality, state="readonly", width=31,
                                           values=[self.quality_names[q] for q in self.quality_ids])
        self.quality_picker.pack(fill="x")
        self.quality_picker.current(self.quality_ids.index(item.quality))
        self.quality_picker.bind("<<ComboboxSelected>>", lambda event: editor.run(self.change_quality))
        self.affix_panel = ttk.Frame(quality)
        self.affix_panel.pack(fill="x", pady=(5, 0))
        self.fill_affixes()

        body = ttk.Panedwindow(outer, orient="horizontal")
        body.pack(fill="both", expand=True)
        left = ttk.Labelframe(body, text=tr('物品词条'), width=312, padding=8)
        right = ttk.Frame(body, width=440, padding=(14, 0, 0, 0))
        body.add(left, weight=2)
        body.add(right, weight=3)
        card = ttk.Frame(body, width=265, style="Card.TFrame", padding=12)
        body.add(card, weight=2)
        ttk.Label(card, text=tr('装备预览'), style="Card.TLabel").pack(anchor="w")
        self.art_image = editor.item_icon(item, 115, 110)
        self.card_image = ttk.Label(card, image=self.art_image, style="Card.TLabel")
        self.card_image.pack(pady=12)
        self.card_title = ttk.Label(card, text=title, wraplength=205, style="Item.TLabel")
        self.card_title.pack()
        self.card_lines = tk.Text(card, background="#f4f8fd", foreground="#192f45",
                                  relief="flat", borderwidth=0, padx=4, width=20, wrap="word")
        self.card_lines.pack(fill="both", expand=True, pady=(8, 0))
        self.group = tk.StringVar(value=tr('装备词条'))
        selector = ttk.Combobox(left, state="readonly", textvariable=self.group, values=list(self.groups))
        selector.pack(fill="x", pady=(0, 8))
        selector.bind("<<ComboboxSelected>>", lambda event: self.show_group())
        toolbar = ttk.Frame(left)
        toolbar.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(toolbar, text=tr('添加词条 ＋'), command=self.new_row).pack(side="left")
        ttk.Button(toolbar, text=tr('删除选中词条'), command=self.remove).pack(side="right")
        self.rows = ttk.Treeview(left, show="tree", selectmode="browse")
        self.rows.column("#0", width=230)
        scroll = ttk.Scrollbar(left, command=self.rows.yview)
        scroll.pack(side="right", fill="y")
        self.rows.configure(yscrollcommand=scroll.set)
        self.rows.pack(fill="both", expand=True)
        self.rows.bind("<<TreeviewSelect>>", self.select)

        ttk.Label(right, text=tr('选择词条类型'), style="Heading.TLabel").pack(anchor="w", pady=(0, 6))
        counts = Counter(self.options.values())
        labels = [f"{self.options[sid]}（{sid}）" if counts[self.options[sid]] > 1 else self.options[sid]
                  for sid in self.ids]
        self.picker = ttk.Combobox(right, values=labels, state="readonly", height=17, width=36)
        self.picker.pack(fill="x")
        self.picker.bind("<<ComboboxSelected>>", lambda event: self.fields())
        self.caption = ttk.Label(right, text="", wraplength=400)
        self.caption.pack(anchor="w", pady=8)
        self.fields_frame = ttk.Frame(right)
        self.fields_frame.pack(fill="x")
        self.preview = ttk.Label(right, text="", wraplength=390)
        self.preview.pack(anchor="w", pady=10)
        self.add_button = ttk.Button(right, command=lambda: editor.run(self.update_row))
        self.add_button.pack(anchor="w")
        self.show_group()
        editor.center_dialog(self.window, 1120, 676)

    def choose_style(self, style):
        self.gfx = style
        self.mark_style()
        self.refresh_card()

    def mark_style(self):
        for n, button in self.style_buttons.items():
            button.configure(text=f"✓ {n+1}" if n == self.gfx else str(n+1))

    def fill_affixes(self):
        for child in self.affix_panel.winfo_children():
            child.destroy()
        if self.item.quality != 4:
            if self.item.quality in (6, 8):
                active = [self.table.affix("prefix" if i % 2 == 0 else "suffix", index)
                          for i, index in enumerate(self.item.qdata.get("affixes", ())) if index]
                ttk.Label(self.affix_panel, text=" · ".join(row["n"] for row in active if row),
                          wraplength=362).pack(anchor="w")
            return
        self.affix_choices = {}
        for kind, label in (("prefix",tr('魔法前缀')), ("suffix",tr('魔法后缀'))):
            current = self.item.qdata.get(kind, 0)
            options = [(0,tr('无'))] + [(r["id"], r["n"]) for r in G.affix_options(self.table,self.item.code,kind) if r["ok"]]
            if current and all(i != current for i,_ in options):
                stored = self.table.affix(kind,current)
                options.append((current,stored["n"] if stored else tr('词缀 {0}').format(current)))
            row = ttk.Frame(self.affix_panel)
            row.pack(fill="x", pady=2)
            ttk.Label(row,text=label,width=8).pack(side="left")
            picker = ttk.Combobox(row, state="readonly", values=[n for _,n in options], width=24)
            picker.pack(side="left",fill="x",expand=True)
            picker.current(next(i for i,(key,_) in enumerate(options) if key==current))
            picker.bind("<<ComboboxSelected>>",lambda event:self.editor.run(self.change_affixes))
            self.affix_choices[kind]=(picker,options)

    def commit_current_row(self):
        if self.picker.current() >= 0:
            value = self.read_fields()
            if self.index is None or self.current[self.index] != value:
                self.update_row()

    def change_affixes(self):
        chosen = {kind:options[picker.current()][0] for kind,(picker,options) in self.affix_choices.items()}
        try:
            self.commit_current_row()
            changed = {kind for kind in chosen if chosen[kind] != self.item.qdata.get(kind,0)}
            if not changed:
                return
            keep = self.groups[tr('装备词条')]
            new = G.reaffix(self.table, self.item.copy(props=keep), **chosen)
            affected = set()
            for kind in changed:
                for idx in (self.item.qdata.get(kind,0), chosen[kind]):
                    if idx and (affix := self.table.affix(kind, idx)):
                        generated, _ = G.props_from_rows(self.table, affix["mods"], G.Roll())
                        affected.update((sid,param) for sid,param,_ in generated)
            merged = [p for p in keep if p[:2] not in affected]
            merged.extend(p for p in new.props if p[:2] in affected)
            self.item = new
            self.groups[tr('装备词条')] = sorted(merged,key=lambda p:p[0])
            self.show_group()
        except ValueError:
            self.fill_affixes()
            raise

    def change_quality(self):
        quality = self.quality_ids[self.quality_picker.current()]
        if quality == self.item.quality:
            return
        try:
            self.commit_current_row()
            item = self.item
            base = G.new_item(self.table, item.code, quality, ilvl=item.ilvl or 1)
            new = item.copy(quality=quality,qdata=base.qdata)
            if quality == 4:
                for kind in ("prefix","suffix"):
                    options = [r for r in G.affix_options(self.table,item.code,kind) if r["ok"]]
                    if options:
                        generated = G.reaffix(self.table,new,**{kind:options[0]["id"]})
                        new = generated
                        self.groups[tr('装备词条')] = G.merge_props(
                            self.table,self.groups[tr('装备词条')],generated.props)
                        break
                else:
                    raise ValueError(tr('此底材没有可用的魔法词缀。'))
            self.item = new
            self.fill_affixes()
            self.show_group()
        except ValueError:
            self.quality_picker.current(self.quality_ids.index(self.item.quality))
            raise

    @property
    def current(self):
        return self.groups[self.group.get()]

    def show_group(self, index=None):
        self.rows.delete(*self.rows.get_children())
        self.rows.tag_configure("quality",foreground=P.color(P.quality(self.item)))
        for i, (sid, param, values) in enumerate(self.current):
            line = itemtext.prop_line(self.table, sid, param, values, self.skill_tabs)
            self.rows.insert("", "end", iid=str(i), text=line,tags=("quality",))
        if index is None and self.current:
            index = 0
        if index is None:
            self.new_row()
        else:
            self.rows.selection_set(str(index))
            self.load_row(index)

    def select(self, event):
        selected = self.rows.selection()
        if selected:
            self.load_row(int(selected[0]))

    def load_row(self, index):
        self.index = index
        sid, param, values = self.current[index]
        if sid not in self.ids:
            self.ids.append(sid)
            self.picker.configure(values=(*self.picker["values"], itemtext.stat_label(self.table, sid)))
        self.picker.current(self.ids.index(sid))
        self.fields(param, values)

    def new_row(self):
        self.index = None
        self.rows.selection_remove(*self.rows.selection())
        self.picker.set("")
        self.fields()

    def fields(self, param=None, vals=None):
        for child in self.fields_frame.winfo_children():
            child.destroy()
        self.preview.configure(text="")
        self.entries = []
        self.layer_choices = []
        self.layer_picker = None
        self.skill_level = None
        self.parameter = tk.StringVar(value=str(param or 0))
        pick = self.picker.current()
        self.add_button.configure(text=tr('加入列表') if self.index is None else tr('更新这一行'),
                                  state="normal" if pick >= 0 else "disabled")
        if pick < 0:
            self.refresh_card()
            self.caption.configure(text=tr('展开下拉栏，从 {0} 个可用类型中选择。').format(len(self.ids)))
            return
        sid = self.ids[pick]
        self.caption.configure(text=itemtext.stat_label(self.table, sid))
        packed_skill = sid in itemtext.PROC_EVENTS or sid == 204
        param_max = G.stat_range(self.table, sid)[2]

        def row_for(label):
            row = ttk.Frame(self.fields_frame)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=label, width=15, wraplength=135).pack(side="left")
            return row

        def input_row(label, variable, lo, hi):
            row = row_for(label)
            ttk.Spinbox(row, textvariable=variable, from_=lo, to=hi, width=10).pack(side="left", padx=5)
            ttk.Label(row, text=tr('{0} 至 {1}').format(lo, hi)).pack(side="left")
            variable.trace_add("write", lambda *_: self.show_preview())

        def select_layer(label, choices, selected, fallback):
            self.layer_choices = sorted(choices, key=lambda choice: choice[1])
            if selected is not None and all(key != selected for key, _ in self.layer_choices):
                self.layer_choices.append((selected, fallback))
            if not self.layer_choices:
                self.layer_choices.append((0, fallback))
            row = row_for(label)
            self.layer_picker = ttk.Combobox(row, state="readonly", width=25,
                                             values=[name for _, name in self.layer_choices])
            self.layer_picker.pack(side="left", fill="x", expand=True)
            self.layer_picker.current(next((i for i, (key, _) in enumerate(self.layer_choices) if key == selected), 0))
            self.layer_picker.bind("<<ComboboxSelected>>", lambda event: self.show_preview())

        if packed_skill or sid in itemtext.SKILL_STATS:
            skill_id = (param >> 6 if packed_skill else param) if param is not None else None
            limit = param_max >> 6 if packed_skill else param_max
            entries = [(n, itemtext.skill_label(self.table, n))
                       for key in self.table.ext.get("skills", {}) if (n := int(key)) <= limit
                       and (sid != 151 or n in itemtext.AURA_SKILLS)]
            counts = Counter(name for _, name in entries)
            skills = [(n, f"{name}（{n}）" if counts[name] > 1 else name) for n, name in entries]
            select_layer(tr('灵气') if sid == 151 else tr('技能'), skills, skill_id,
                         itemtext.skill_label(self.table, skill_id) if skill_id is not None else tr('未知技能'))
        elif sid == 83:
            select_layer(tr('职业'), list(enumerate(itemtext.CLASS_LABELS)), param, tr('职业 {0}').format(param))
        elif sid == 188:
            trees = [(cls * 8 + tab, itemtext.tree_label(self.skill_tabs, cls * 8 + tab))
                     for cls in range(len(itemtext.CLASS_LABELS)) for tab in range(3)]
            select_layer(tr('技能树'), trees, param, tr('技能树 {0}').format(param))
        elif sid == 126:
            select_layer(tr('元素'), list(enumerate(itemtext.ELEMENTS)), param, tr('元素 {0}').format(param))
        elif param_max:
            input_row(tr('参数编号'), self.parameter, 0, param_max)

        if packed_skill:
            self.skill_level = tk.StringVar(value=str(param & 63 if param is not None else 1))
            input_row(tr('技能等级'), self.skill_level, 0, 63)

        names = {17:(tr('最小增伤'), tr('最大增伤')), 48:(tr('最小火焰伤害'), tr('最大火焰伤害')),
                 50:(tr('最小闪电伤害'), tr('最大闪电伤害')), 52:(tr('最小魔法伤害'), tr('最大魔法伤害')),
                 54:(tr('最小冰冷伤害'), tr('最大冰冷伤害'), tr('持续帧数')),
                 57:(tr('最小毒素速率'), tr('最大毒素速率'), tr('持续帧数'))}
        if sid == 204:
            packed = vals[0] if vals is not None else 257
            for label, value in ((tr('剩余次数'), packed & 255), (tr('最大次数'), packed >> 8)):
                var = tk.StringVar(value=str(value))
                self.entries.append(var)
                input_row(label, var, 0, 255)
        else:
            for i, stat in enumerate((sid, *I.STAT_GROUPS.get(sid, ()))):
                lo, hi, _ = G.stat_range(self.table, stat)
                label = names.get(sid, ())
                default = 5 if sid in itemtext.PROC_EVENTS else 1
                value = vals[i] if vals is not None else max(lo, min(hi, default))
                var = tk.StringVar(value=str(value))
                self.entries.append(var)
                title = tr('触发概率 (%)') if sid in itemtext.PROC_EVENTS else tr('灵气等级') if sid == 151 else tr('加成等级') if sid in (83, 97, 107, 126, 127, 188) else tr('数值')
                input_row(label[i] if i < len(label) else title, var, lo, hi)
        self.show_preview()

    def read_fields(self):
        sid = self.ids[self.picker.current()]
        param = (self.layer_choices[self.layer_picker.current()][0]
                 if self.layer_picker is not None else int(self.parameter.get()))
        if self.skill_level is not None:
            level = int(self.skill_level.get())
            if not 0 <= level <= 63:
                raise ValueError(tr('技能等级须在 0 至 63 之间。'))
            param = (param << 6) | level
        values = [int(entry.get()) for entry in self.entries]
        if sid == 204:
            current, maximum = values
            if not 0 <= current <= maximum <= 255:
                raise ValueError(tr('聚气次数须满足 0 ≤ 剩余次数 ≤ 最大次数 ≤ 255。'))
            values = [(maximum << 8) | current]
        G.validate_stat(self.table, sid, param, values)
        return sid, param, values


    def show_preview(self):
        try:
            sid, param, values = self.read_fields()
            text = itemtext.prop_line(self.table, sid, param, values, self.skill_tabs)
        except ValueError:
            text = ""
        self.preview.configure(text=text)
        self.refresh_card((sid, param, values) if text else None)

    def refresh_card(self, row=None):
        groups = {name: list(rows) for name, rows in self.groups.items()}
        if row:
            rows = groups[self.group.get()]
            if self.index is None:
                rows.append(row)
            else:
                rows[self.index] = row
        draft = self.item.copy(gfx=self.gfx, props=groups[tr('装备词条')], rw_props=groups.get(tr('符文之语词条')))
        title, lines = self.editor.tooltip_lines(draft)
        self.art_image = self.editor.item_icon(draft, 115, 110)
        self.card_image.configure(image=self.art_image)
        tint=P.color(P.quality(draft))
        self.heading.configure(text=title,foreground=tint)
        self.card_title.configure(text=title,foreground=tint)
        self.preview.configure(foreground=tint)
        self.card_lines.configure(foreground=tint)
        lines.insert(0,P.LABELS.get(P.quality(draft),tr('普通'))+" · "+(tr('已鉴定') if self.identified.get() else tr('未鉴定')))
        if self.ethereal is not None and self.ethereal.get() != self.item.ethereal:
            lines.insert(1, tr('无形状态将启用') if self.ethereal.get() else tr('无形状态将关闭'))
        if self.sockets is not None and self.sockets.get().isdigit():
            sockets = int(self.sockets.get())
            if sockets != (self.item.sockets or 0):
                lines.insert(1, tr('应用后镶孔数：{0}').format(sockets))
        self.card_lines.configure(state="normal")
        self.card_lines.delete("1.0", "end")
        self.card_lines.insert("1.0", "\n".join(lines))
        self.card_lines.configure(state="disabled")

    def update_row(self):
        value = self.read_fields()
        if any((sid, param) == value[:2] and i != self.index
               for i, (sid, param, _) in enumerate(self.current)):
            raise ValueError(tr('已有相同类型及参数的词条，请修改已有行。'))
        if self.index is None:
            self.current.append(value)
            index = len(self.current) - 1
        else:
            index = self.index
            self.current[index] = value
        self.show_group(index)

    def remove(self):
        if self.index is not None:
            index = self.index
            self.current.pop(index)
            self.show_group(min(index, len(self.current)-1) if self.current else None)

    def apply(self):
        if not self.item.exact:
            self.window.destroy()
            return
        draft = self.editor.set_identified(self.item.copy(gfx=self.gfx), self.identified.get())
        if not self.editor.can_edit(self.item):
            self.editor.edit_item("base", draft=draft)
        else:
            self.commit_current_row()
            draft = I.reencode(self.table, draft)
            self.editor.edit_item("props", props=self.groups[tr('装备词条')], runeword=self.groups.get(tr('符文之语词条')),
                                  sockets=int(self.sockets.get()) if self.sockets is not None else None,
                                  ethereal=self.ethereal.get() if self.ethereal is not None else None,
                                  draft=draft)
        self.window.destroy()



def main():
    from tkinterdnd2 import TkinterDnD
    root = TkinterDnD.Tk()
    P.theme(root)
    app=Editor(root)
    import sys
    if len(sys.argv)==2 and Path(sys.argv[1]).suffix.lower() in (".d2s",".d2i"):
        root.after_idle(lambda:app.run(lambda:app.load_path(sys.argv[1])))
    root.mainloop()


if __name__ == "__main__":
    main()
