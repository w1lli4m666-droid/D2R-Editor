import languages as lang
from languages import tr
import palette as P
from pathlib import Path
import datetime, struct, zipfile, io, os, tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from hero_editor import d2s as D, rules as R, items as I, itemgen as G, itemtext

LIB = Path(__file__).with_name("heroes")
def refresh_language():
    global NAMES, BUILDS, DIFF
    NAMES = dict(zip(D.CLASS_NAMES, tr('亚马逊 法师 死灵法师 圣骑士 野蛮人 德鲁伊 刺客 术士').split()))
    BUILDS = dict(zip("AbyssLock BerserkBarb BlizzSorc BoneNecro DreamDin EchoingStrike EnchantSorc FireWarlock FissureDruid FoHPally FrostNova GoldfindBarb HammerdinNew Javazon LightningSorc Mosaic NovaSorc PoisonNecro StrafeZon SummonNecro TornadoDruid Trapsin Whirlwind".split(),
                      tr('深渊 狂战士 暴风雪 白骨 梦境 回响打击 强化 火焰 火山裂隙 天堂之拳 霜之新星 打钱 祝福之锤 标枪 闪电 马赛克 新星 剧毒 扫射 召唤 龙卷风 陷阱 旋风').split()))
    DIFF = (tr('普通'),tr('噩梦'),tr('地狱'))


refresh_language()

def safe_name(name):
    if not (1 <= len(name) <= 15 and len(name.encode()) < 48 and name[0].isalpha()
            and name[-1].isalpha() and all(c.isalpha() or c in '-_' for c in name)
            and name.count('-')+name.count('_') <= 1 and name.upper() not in ('CON','PRN','AUX','NUL')):
        raise ValueError(tr('角色名请使用 1 至 15 个汉字或字母，中间可使用一个 - 或 _。'))
    return name

def write_copy(dest, data, source, suffix):
    path=Path(dest).resolve()
    if path.suffix.lower()!=suffix or (source and path==source.resolve()):
        raise ValueError(tr('请使用不同的文件名并保留 ')+suffix+tr(' 后缀。'))
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(data)
    try: os.replace(tmp,path)
    finally: tmp.unlink(missing_ok=True)

def button(parent,text,fn,side='left'):
    b=ttk.Button(parent,text=text,command=fn)
    b.pack(side=side,padx=3)
    return b

def row(parent):
    f=ttk.Frame(parent)
    f.pack(fill='x',pady=5)
    return f

def combo(parent,values,index=0,width=11):
    c=ttk.Combobox(parent,values=values,state="readonly",width=width)
    c.current(index)
    c.pack(side='left',padx=5)
    return c

def clear(frame):
    for w in frame.winfo_children(): w.destroy()

class HeroPages:
    drop_area = dict(relx=.5, rely=.46, anchor="center", relwidth=.78, height=236)

    def setup_pages(self):
        if not hasattr(self,'sections'):
            self.stash_source=None
            self.stash_dirty=False
            self.sections=[]
            self.records={}
            self.progress_diff=[0,0]
        self.catalog_cache=None
        self.tabs.bind('<<NotebookTabChanged>>',self.visit)
        if hasattr(self.root,'TkdndVersion') and not hasattr(self,'_drop_bound'):
            self._drop_bound=True
            self.root.drop_target_register('DND_Files')
            self.root.dnd_bind('<<DropEnter>>', self.drag_enter)
            self.root.dnd_bind('<<DropLeave>>', self.drag_leave)
            self.root.dnd_bind('<<Drop>>', self.drop)
        self.drop_overlay=None
        for p in (self.stats,self.skills,self.quests,self.wps):
            ttk.Label(p,text=tr('请先拖入 .d2s 存档，或选择人物模板。')).pack()
        self.draw_stash()

    def drag_enter(self,event):
        if self.root.grab_current():
            return 'refuse_drop'
        # Some drag sources only supply the filename on release.
        paths=self.root.tk.splitlist(event.data) if event.data else ()
        if paths and (len(paths)!=1 or Path(paths[0]).suffix.lower() not in ('.d2s','.d2i')):
            return 'refuse_drop'
        if self.drop_overlay is None:
            self.clear_hover()
            prompt=tr('将 .d2s 存档拖入窗口')
            if paths and Path(paths[0]).suffix.lower()=='.d2i':
                prompt=tr('将 .d2i 共享储物箱拖入窗口')
            page=self.tabs.nametowidget(self.tabs.select())
            overlay=tk.Canvas(page,bg='#dce1e7',highlightthickness=0,bd=0)
            self.drop_overlay=overlay
            border=overlay.create_rectangle(0,0,0,0,outline=P.BLUE,width=2,dash=(8,5))
            label=overlay.create_text(0,0,text=prompt,fill=P.INK,
                                      font=('Microsoft YaHei UI',18,'bold'),justify='center')

            def layout(event):
                w,h=event.width,event.height
                overlay.coords(border,2,2,w-2,h-2)
                overlay.coords(label,w/2,h/2)
                overlay.itemconfigure(label,width=max(1,w-40))

            overlay.bind('<Configure>',layout)
            overlay.place(**self.drop_area)
        return 'copy'

    def drag_leave(self,event):
        if self.drop_overlay is not None:
            self.drop_overlay.destroy()
            self.drop_overlay=None
        return 'copy'

    def drop(self,event):
        self.drag_leave(event)
        paths=self.root.tk.splitlist(event.data)
        if len(paths)!=1 or self.root.grab_current():
            self.status.set(tr('请关闭弹窗后一次拖入一个文件。'))
            return 'refuse_drop'
        if Path(paths[0]).suffix.lower() not in ('.d2s','.d2i'):
            self.status.set(tr('仅支持 .d2s 角色和 .d2i 共享储物箱。'))
            return 'refuse_drop'
        self.root.after_idle(lambda:self.run(lambda:self.load_path(paths[0])))
        return 'copy'

    def load_path(self,path):
        src=Path(path)
        if src.suffix.lower()=='.d2i':
            return self.load_stash(src)
        if src.suffix.lower()!='.d2s':
            raise ValueError(tr('请拖入角色 .d2s 或共享储物箱 .d2i。'))
        char=D.parse_file(src)
        self.install(char,src)

    def install(self,char,src=None):
        if not self.confirm_discard(): return False
        if hasattr(self,'tip_timer'): self.clear_hover()
        self.source,self.char,self.changed=src,char,src is None
        self.tabs.select(self.gear)
        self.refresh()
        self.caption()
        for p in (self.quests,self.wps):clear(p)
        if not src:self.status.set(tr('已创建独立副本 · 点击「导出副本」保存人物'))
        return True

    def caption(self):
        c=self.char
        self.path.set(tr('{0}   ·   {1}   ·   等级 {2}   ·   ').format(c.name, NAMES[c.class_name], c.header_level)+(tr('专家') if c.hardcore else tr('普通'))+(tr('   ·   已死亡') if c.died else '')+'   ·   '+(self.source.name if self.source else tr('新建角色')))

    def visit(self,event=None):
        self.clear_hover()
        tab=self.tabs.select()
        if tab==str(self.chron):self.chronicle()
        if self.char and tab in (str(self.quests),str(self.wps)):
            self.progress(tab==str(self.quests))

    def dialog(self,title):
        w=tk.Toplevel(self.root)
        w.withdraw()
        w.transient(self.root)
        w.title(title)
        f=ttk.Frame(w,padding=18)
        f.pack(fill='both',expand=True)
        return w,f

    def templates(self):
        w,f=self.dialog(tr('新建角色与人物模板'))
        ttk.Label(f,text=tr('人物模板'),style='Heading.TLabel').pack(anchor='w')
        line=row(f)
        cls=combo(line,[tr('全部职业'),*NAMES.values()])
        ttk.Label(line,text=tr('选择 1 级空白人物或 D2Emu 的 99 级配装，创建后可继续编辑。')).pack(side='left',padx=6)
        foot=row(f)
        name=tk.StringVar()
        ttk.Label(foot,text=tr('角色名')).pack(side='left')
        ttk.Entry(foot,textvariable=name,width=19).pack(side='left',padx=8)
        hc=tk.BooleanVar()
        ttk.Checkbutton(foot,text=tr('专家模式'),variable=hc).pack(side='left')
        mode=combo(foot,[tr('术士君临'),tr('毁灭之王')],width=10)
        info=tk.StringVar()
        ttk.Label(f,textvariable=info,foreground='#1559a6',wraplength=735).pack(anchor='w',pady=6)
        tree=ttk.Treeview(f,columns=('cls','level','build','name'),show='headings',selectmode='browse')
        for key,label,width in zip(tree['columns'],(tr('职业'),tr('等级'),tr('流派'),tr('原名')),(130,70,200,180)):
            tree.heading(key,text=label)
            tree.column(key,width=width,anchor='w')
        scroll=ttk.Scrollbar(f,command=tree.yview)
        scroll.pack(side='right',fill='y')
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(fill='both',expand=True)
        heroes={}
        for idx,k in enumerate(D.CLASS_NAMES):
            heroes[k]=R.create_from_template((LIB/'blank.bin').read_bytes(),self.data,name=k,class_id=idx,mode=3,hardcore=False)
        for k in BUILDS: heroes[k]=D.parse_file(LIB/(k+'.d2s'))
        def template_info(k):
            c=heroes[k]
            top=sorted(self.data.class_skills(c.class_name),key=lambda s:-c.skills[s['i']])[:4]
            points=[tr('{0} {1} 级').format(itemtext.skill_label(self.data.item_tables, s['id']), c.skills[s['i']]) for s in top if c.skills[s['i']]]
            return tr('{0} · {1} · {2} 级').format(NAMES[c.class_name], BUILDS.get(k, tr('空白角色')), c.header_level),points or [tr('空白角色，初始属性、无装备，可在角色设置中调整等级。')],None
        self.bind_help(tree,lambda e:tree.identify_row(e.y),template_info)
        def select(*_):
            if not tree.selection():return
            k=tree.selection()[0]
            c=heroes[k]
            name.set(c.name)
            hc.set(c.hardcore)
            mode.current(0)
            mode.configure(state='disabled' if k in BUILDS or c.class_id==7 else 'readonly')
            info.set('   ·   '.join(template_info(k)[1]))
        def populate(*_):
            tree.delete(*tree.get_children())
            for k,c in sorted(heroes.items(),key=lambda kv:(kv[1].class_id,kv[1].header_level)):
                if cls.current() in (0,c.class_id+1):
                    tree.insert('','end',iid=k,values=(NAMES[c.class_name],c.header_level,BUILDS.get(k,tr('空白角色')),k))
            tree.selection_set(tree.get_children()[0])
            select()
        def create():
            k=tree.selection()[0]
            c=D.D2S.parse(heroes[k].to_bytes())
            if mode.current()==1:
                c=R.create_from_template((LIB/'blank.bin').read_bytes(),self.data,name=k,class_id=c.class_id,mode=2,hardcore=False)
            c.name=safe_name(name.get().strip())
            c.head[D.OFF_STATUS]=(c.status & ~4) | (4 if hc.get() else 0)
            if self.install(c):w.destroy()
        cls.bind('<<ComboboxSelected>>',populate)
        tree.bind('<<TreeviewSelect>>',select)
        tree.bind('<Double-1>',lambda e:self.run(create))
        button(foot,tr('创建角色'),lambda:self.run(create),'right')
        populate()
        self.center_dialog(w,790,565)

    def profile(self):
        if not self.char:return self.templates()
        w,f=self.dialog(tr('角色设置'))
        c=self.char
        mode_name = {2:tr('毁灭之王'),3:tr('术士君临')}.get(c.mode,c.mode_name)
        ttk.Label(f,text=NAMES[c.class_name]+'   ·   '+mode_name,style='Heading.TLabel').pack(anchor='w')
        fields={}
        for k,v in [(tr('角色名'),c.name),(tr('等级'),c.header_level),(tr('地图种子'),c.map_seed)]:
            line=row(f)
            ttk.Label(line,text=k,width=11).pack(side='left')
            fields[k]=tk.StringVar(value=v)
            ttk.Entry(line,textvariable=fields[k]).pack(side='left',expand=True,fill='x')
        line=row(f)
        ttk.Label(line,text=tr('上次位置'),width=11).pack(side='left')
        d,a=c.last_difficulty
        diff=combo(line,DIFF,d)
        act=combo(line,[tr('第 {0} 幕').format(i + 1) for i in range(5)],min(a,4))
        line=row(f)
        flags=[]
        for label,mask in [(tr('专家模式'),4),(tr('已死亡'),8),(tr('天梯标志'),64)]:
            v=tk.BooleanVar(value=bool(c.status&mask))
            flags.append((v,mask))
            ttk.Checkbutton(line,text=label,variable=v).pack(side='left',padx=6)
        if c.merc_id:
            line=row(f)
            dead=tk.BooleanVar(value=c.merc_dead)
            ttk.Checkbutton(line,text=tr('佣兵已死亡'),variable=dead).pack(side='left')
            ttk.Label(line,text=tr('佣兵经验')).pack(side='left',padx=8)
            xp=tk.StringVar(value=c.merc_xp)
            ttk.Entry(line,textvariable=xp,width=13).pack(side='left')
        ttk.Label(f,text=tr('变更等级时同步经验和资源，按等级差调整剩余点数。')).pack(anchor='w',pady=8)
        def apply():
            new=D.D2S.parse(c.to_bytes())
            if fields[tr('角色名')].get().strip()!=c.name:new.name=safe_name(fields[tr('角色名')].get().strip())
            level=int(fields[tr('等级')].get())
            if level!=c.header_level:
                R.apply_edits(new,self.data,level=level,auto_points=False)
                delta=level-c.header_level
                for k,m,cap in [('StatPoints',5,1023),('SkillPoints',1,255)]:
                    new.set_stat(k,max(0,min(cap,c.get_stat(k)+m*delta)))
            struct.pack_into('<I',new.head,0x9b,int(fields[tr('地图种子')].get()))
            for v,mask in flags:
                new.head[D.OFF_STATUS]=(new.status&~mask)|(mask if v.get() else 0)
            if (diff.current(),act.current())!=c.last_difficulty:new.set_last_difficulty(diff.current(),act.current())
            if c.merc_id:
                new.head[D.OFF_MERC]=(c.head[D.OFF_MERC]&~1)|int(dead.get())
                struct.pack_into('<I',new.head,D.OFF_MERC+10,int(xp.get()))
            self.char=D.D2S.parse(new.to_bytes())
            self.refresh()
            self.visit()
            self.dirty()
            w.destroy()
        button(row(f),tr('应用设置'),lambda:self.run(apply),'right')
        self.center_dialog(w,480,430)


    def progress(self,quest):
        f=self.quests if quest else self.wps
        clear(f)
        d=self.progress_diff[quest]
        c=self.char
        acts=4 if c.mode==1 else 5
        bar=row(f)
        def switch(i):
            self.progress_diff[quest]=i
            self.progress(quest)
        for i,label in enumerate(DIFF):
            b=button(bar,label,lambda i=i:switch(i))
            if i==d:b.state(['disabled'])
        def entries(a):
            if quest:
                return [(s,self.data.t['quest_names'][f'{a}-{s.slot}']) for s in sorted(R.QUEST_SLOTS,key=lambda s:s.log_pos) if s.act==a]
            return [(i,self.data.t['waypoint_names'][str(i)]) for i in range(R.WP_ACT_START[a-1],R.WP_ACT_START[a-1]+R.WP_PER_ACT[a-1])]
        keys=[k for a in range(1,acts+1) for k,_ in entries(a)]
        def on(i,k):return R.quest_done(c,i,k) if quest else c.has_waypoint(i,k)
        def change(ds,targets,value):
            new=D.D2S.parse(c.to_bytes())
            if quest and c.mode==1:raise ValueError(tr('经典模式任务暂时只读。'))
            before=R.earned_points(c,self.data)
            for i in ds:
                if quest:
                    selected={(s.act,s.slot) for s in keys if (value if s in targets else on(i,s))}
                    if len(targets)==len(keys):
                        R.apply_quest_set(new,i,selected)
                    else:
                        for slot in targets:
                            R.set_quest(new,i,slot,value)
                            if value:
                                new.set_quest_word(i,R.PROLOGUE_WORD[slot.act],c.quest_word(i,R.PROLOGUE_WORD[slot.act])|1)
                            if slot.log_pos==6 or (slot.act==4 and slot.log_pos==3):
                                word=R.COMPLETION_WORD.get(slot.act)
                                if word is not None:
                                    new.set_quest_word(i,word,(c.quest_word(i,word)&~1)|int(value))
                else:
                    for k in targets:R.set_waypoint(new,i,k,value)
            if quest:
                R.sync_progression(new)
                after=R.earned_points(new,self.data)
                for name,key,cap in [('SkillPoints','skill',255),('StatPoints','stat',1023)]:
                    delta=after[key]-before[key]
                    if delta:new.set_stat(name,min(cap,max(0,new.get_stat(name)+delta)))
            self.char=D.D2S.parse(new.to_bytes())
            self.dirty()
            if quest:
                self.stat_values['StatPoints'].set(self.char.get_stat('StatPoints'))
                self.skill_points.set(self.char.get_stat('SkillPoints'))
                self.update_skill_summary()
            self.progress(quest)
        def batch(ds,keys,value):
            if quest and c.mode==1: return messagebox.showinfo(tr('任务'),tr('经典模式任务暂时只读。'))
            if messagebox.askyesno(tr('批量修改'),(tr('全部完成') if value else tr('重置'))+tr('所选范围？仅修改编辑中的副本。')):
                self.run(lambda:change(ds,keys,value))
        button(bar,tr('三难度全部完成'),lambda:batch(range(3),keys,True),'right')
        button(bar,tr('当前难度全选'),lambda:batch([d],keys,True),'right')
        button(bar,tr('重置当前难度'),lambda:batch([d],keys,False),'right')
        ttk.Label(f,text=f'{DIFF[d]}    {sum(on(d,k) for k in keys)} / {len(keys)}',style='Heading.TLabel').pack(anchor='w',pady=12)
        body=row(f)
        for a in range(1,acts+1):
            body.columnconfigure(a,weight=1,uniform='acts')
            items=entries(a)
            card=ttk.Labelframe(body,text=tr(' 第 {0} 幕  ·  {1}/{2} ').format(a, sum((on(d, k) for k, _ in items)), len(items)),padding=9)
            card.grid(row=0,column=a,sticky='new',padx=4)
            for k,label in items:
                v=tk.BooleanVar(value=on(d,k))
                b=ttk.Checkbutton(card,text=label,variable=v,command=lambda k=k,v=v:self.run(lambda:change([d],[k],v.get())))
                def explain(_,k=k,a=a,label=label):
                    state=(tr('已完成') if on(d,k) else tr('未完成')) if quest else (tr('已开启') if on(d,k) else tr('未开启'))
                    lines=[tr('{0} · 第 {1} 幕 · {2}').format(DIFF[d], a, state)]
                    if quest:
                        bonus={(1,1):tr('奖励 1 点技能点'),(2,1):tr('奖励 1 点技能点'),(4,1):tr('奖励 2 点技能点'),
                               (3,1):tr('奖励 5 点属性点'),(5,3):tr('奖励所有抗性 +10'),(3,4):tr('生命药剂需在游戏内使用')}
                        lines.append(bonus.get((a,k.slot),tr('切换任务完成状态，不会生成任务物品。')))
                    else:lines.append(tr('初始营地始终开启。') if k==0 else tr('切换此传送点，不会改变任务进度。'))
                    return label,lines,None
                self.bind_help(b,lambda e:True,explain)
                b.var=v
                b.pack(fill='x',pady=7)
                if k==0 or (quest and c.mode==1):b.state(['disabled'])
        ttk.Label(f,text=tr('任务会同步通关进度、抗性和未分配点数。任务物品和生命药剂需在游戏中处理。') if quest else tr('萝格营地始终开启。开启传送点不会自动完成任务。'),foreground='#415978').pack(anchor='w',pady=12)

    def chronicle(self):
        f=self.chron
        clear(f)
        t=self.data.item_tables
        if self.catalog_cache is None:
            self.catalog_cache=[[x for x in G.unique_options(t) if t.unique(x["id"])["sp"]], [x for x in G.set_options(t) if t.setitem(x["id"])["sp"]],G.runeword_options(t)]
        owned={}
        actual={}
        for it in (self.gear_items() if self.block else []):
            key=(2,it.rw_id) if it.runeword else ({7:0,5:1}.get(it.quality),it.qdata.get('id'))
            owned[key]=tr('角色持有')
            actual[key]=it
        for section in self.sections:
            for it in section['items']:
                key=(2,it.rw_id) if it.runeword else ({7:0,5:1}.get(it.quality),it.qdata.get('id'))
                if key not in actual:
                    owned[key]=tr('共享箱持有')
                    actual[key]=it
        bar=row(f)
        source=combo(bar,[tr('共享箱编年史'),tr('现有物品')],0 if any(s['kind']==2 for s in self.sections) else 1,14)
        typ=combo(bar,[tr('全部分类'),tr('防具'),tr('武器'),tr('其他')])
        missing=tk.BooleanVar()
        q=tk.StringVar()
        ttk.Entry(bar,textvariable=q,width=22).pack(side='left',padx=6)
        ttk.Checkbutton(bar,text=tr('只看缺失'),variable=missing,command=lambda:fill()).pack(side='left')
        button(bar,tr('载入共享箱'),lambda:self.run(self.open_stash),'right')
        cards=row(f)
        summary=ttk.Label(f)
        summary.pack(anchor='w',pady=6)
        tree=ttk.Treeview(f,columns=('base','src','time'),height=10)
        for col,title in zip(('#0','base','src','time'),(tr('物品'),tr('底材 / 符文'),tr('来源'),tr('记录时间（本地）'))):
            tree.heading(col,text=title,anchor='w')
            tree.column(col,width=190,anchor='w')
        scroll=ttk.Scrollbar(f,command=tree.yview)
        scroll.pack(side='right',fill='y')
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(fill='both',expand=True)
        selected=tk.IntVar(value=0)
        buttons=[]
        hover_rows={}
        self.bind_help(tree,lambda e:tree.identify_row(e.y),lambda k:self.chronicle_info(*hover_rows[k]))
        def fill(*_):
            self.clear_hover()
            hover_rows.clear()
            found=self.records if source.current()==0 else owned
            tree.delete(*tree.get_children())
            for idx,opts in enumerate(self.catalog_cache):
                total=sum((idx,x['id']) in found for x in opts)
                buttons[idx].configure(text=f"{(tr('暗金'),tr('套装'),tr('符文之语'))[idx]}    {total} / {len(opts)}   {total/len(opts):.0%}")
            i=selected.get()
            for x in sorted(self.catalog_cache[i],key=lambda x:x['n']):
                code=x.get('code','')
                base=x.get('base') or ' '.join(x.get('rune_names',[]))
                if q.get().casefold() not in (x['n']+base+code).casefold():continue
                cat={'armor':1,'weapon':2}.get((t.get(code) or {}).get('c'),3)
                if i!=2 and typ.current() not in (0,cat):continue
                v=found.get((i,x['id']))
                if missing.get() and v:continue
                src,stamp=v if isinstance(v,tuple) else (v or '—','—')
                image=self.item_image(code,22,22) if code else self.item_image(x['runes'][0],22,22)
                uid=tree.insert('','end',text='  '+x['n'],image=image,values=(base,src,stamp),tags=('yes' if v else 'no',))
                hover_rows[uid]=(x,i,actual.get((i,x['id'])) if source.current() else None,src,stamp)
            tree.tag_configure('yes',foreground=P.color((7,5,10)[i]),font=('Microsoft YaHei UI',10,'bold'))
            tree.tag_configure('no',foreground=P.color((7,5,10)[i]))
            typ.configure(state='disabled' if i==2 else 'readonly')
            summary.configure(text=tr('显示 {0} 项   ·   ').format(len(tree.get_children()))+(tr('按本地目录统计，现有物品不代表历史收集记录。') if source.current() else tr('仅显示共享箱编年史记录，来源以游戏编号显示。')))
        for i in range(3):
            b=ttk.Radiobutton(cards,variable=selected,value=i,command=fill,style='Container.TRadiobutton')
            b.pack(side='left',expand=True,fill='x')
            buttons.append(b)
        for box in [typ,source]:box.bind('<<ComboboxSelected>>',fill)
        q.trace_add('write',fill)
        fill()

    def parse_stash(self,blob):
        sections=[]
        records={}
        pos=0
        while pos<len(blob):
            magic,fmt,ver,gold,size,season,kind=struct.unpack_from('<4IHHB',blob,pos)
            if magic!=D.MAGIC or ver!=105 or size<64 or pos+size>len(blob):
                raise ValueError(tr('需要 v105 共享储物箱，或文件数据不完整。'))
            raw=blob[pos:pos+size]
            pos+=size
            items=[]
            error=''
            if kind==2:
                m,version,sets,uniques,words=struct.unpack_from('<I4H',raw,64)
                if m!=0xc0eaedc0 or 84+10*(sets+uniques+words)>size:raise ValueError(tr('编年史数据不完整'))
                off=84
                for group,count in [(1,sets),(0,uniques),(2,words)]:
                    for _ in range(count):
                        key,src,ts=struct.unpack_from('<IHI',raw,off)
                        off+=10
                        when=(datetime.datetime.fromtimestamp(0,datetime.timezone.utc)+datetime.timedelta(minutes=ts)).astimezone().strftime('%Y-%m-%d %H:%M') if 0<ts<100000000 else '—'
                        records[group,key]=(tr('制作') if group==2 else (tr('未知') if src==0x6a5d else tr('来源 #{0}').format(src)),when)
            elif kind in (0,1):
                try:
                    items,end=I.read_list(raw,64,self.data.item_tables)
                    if end!=size or b''.join(x.serialize() for x in items)!=raw[68:]:raise ValueError(tr('额外数据'))
                except (ValueError,struct.error,IndexError) as e:
                    items=[]
                    error=tr('该页仅原样保留 · ')+str(e)
            sections.append(dict(raw=raw,kind=kind,gold=gold,items=items,error=error))
        if not sections:raise ValueError(tr('空文件'))
        return sections,records

    def open_stash(self):
        path=filedialog.askopenfilename(filetypes=[(tr('共享储物箱'),'*.d2i')])
        if path:self.load_stash(Path(path))

    def load_stash(self,src):
        sections,records=self.parse_stash(src.read_bytes())
        if self.stash_dirty and not messagebox.askyesno(tr('切换储物箱'),tr('放弃尚未导出的共享箱修改？')):return
        self.sections,self.records,self.stash_source,self.stash_dirty=sections,records,src,False
        self.draw_stash()
        self.tabs.select(self.stash)
        self.status.set(tr('已载入 {0} · {1} 条编年史记录').format(src.name, len(records)))

    def stash_bytes(self):
        blob=b''.join(s['raw'] for s in self.sections)
        self.parse_stash(blob)
        return blob

    def save_stash(self):
        dest=filedialog.asksaveasfilename(initialfile=self.stash_source.name,defaultextension='.d2i',filetypes=[(tr('共享储物箱'),'*.d2i')])
        if dest:
            write_copy(dest,self.stash_bytes(),self.stash_source,'.d2i')
            self.stash_dirty=False
            self.status.set(tr('已导出共享箱副本 ')+dest)

    def replace_section(self,index,items,gold):
        section=self.sections[index]
        if section['kind']!=0 or section['error'] or not 0<=gold<=2500000:
            raise ValueError(tr('仅可编辑普通箱页，金币范围为 0 到 2500000。'))
        raw=bytearray(section['raw'][:64])+b'JM'+struct.pack('<H',len(items))+b''.join(i.serialize() for i in items)
        struct.pack_into('<IH',raw,12,gold,len(raw))
        check=self.parse_stash(bytes(raw))[0][0]
        if check['error']:raise ValueError(check['error'])
        self.sections[index]=check
        self.stash_dirty=True
        self.status.set(tr('共享箱已修改 · 请单独导出共享箱副本'))
        self.draw_stash(index)

    def draw_stash(self,index=0):
        f=self.stash
        clear(f)
        bar=row(f)
        button(bar,tr('载入共享箱'),lambda:self.run(self.open_stash))
        if not self.sections:
            ttk.Label(bar,text=tr('  可直接拖入 v105 共享储物箱 .d2i，查看物品与编年史。')).pack(side='left')
            return
        button(bar,tr('导出共享箱副本'),lambda:self.run(self.save_stash),'right')
        tabs=[(i,s) for i,s in enumerate(self.sections) if s['kind'] in (0,1)]
        if not tabs:return
        if index not in dict(tabs):index=tabs[0][0]
        s=self.sections[index]
        box=combo(bar,[(tr('堆叠页') if a['kind'] else tr('共享页'))+f' {i+1}' for i,a in tabs],list(dict(tabs)).index(index))
        box.bind('<<ComboboxSelected>>',lambda e:self.draw_stash(tabs[box.current()][0]))
        gold=tk.StringVar(value=s['gold'])
        ttk.Label(bar,text=tr('金币')).pack(side='left')
        ttk.Entry(bar,textvariable=gold,width=10).pack(side='left',padx=5)
        if not s['kind'] and not s['error']:
            button(bar,tr('应用金币'),lambda:self.run(lambda:self.replace_section(index,s['items'],int(gold.get()))))
        ttk.Label(f,text=s['error'] or self.stash_source.name+tr('   ·   {0} 件物品').format(len(s['items']))+(tr('   ·   堆叠页只读') if s['kind'] else '')).pack(anchor='w',pady=8)
        actions=row(f)
        tree=ttk.Treeview(f,columns=('place','qty'),selectmode='browse')
        tree.heading('#0',text=tr('物品'))
        tree.heading('place',text=tr('列 / 行'))
        tree.heading('qty',text=tr('数量'))
        for col in ['place','qty']:tree.column(col,width=90,stretch=False,anchor='center')
        scroll=ttk.Scrollbar(f,command=tree.yview)
        detail=tk.Text(f,width=40,bg='#f4f8fd',fg='#192f45',wrap='char',relief='flat',padx=15,pady=15)
        detail.pack(side='right',fill='y')
        scroll.pack(side='right',fill='y')
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(fill='both',expand=True)
        for q,col in P.COLORS.items():tree.tag_configure(str(q),foreground=col)
        for i,it in enumerate(s['items']):
            tree.insert('','end',iid=str(i),tags=(str(P.quality(it)),),text='  '+itemtext.item_name(self.data.item_tables,it)[0],image=self.item_icon(it,22,22),values=(f'{it.x+1} / {it.y+1}',it.adv or it.quantity or 1))
        def stash_tip(key):
            item=s['items'][int(key)]
            title,lines=self.tooltip_lines(item)
            if item.adv:lines.insert(0,tr('堆叠数量：{0}').format(item.adv))
            return title,lines,P.quality(item)
        self.bind_help(tree,lambda e:tree.identify_row(e.y),stash_tip)
        def chosen():
            if not tree.selection():raise ValueError(tr('请先选中物品。'))
            return s['items'][int(tree.selection()[0])]
        def preview(e):
            if not tree.selection():return
            title,lines=self.tooltip_lines(chosen())
            detail.configure(state='normal',foreground=P.color(P.quality(chosen())))
            detail.delete('1.0','end')
            detail.insert('end','\n\n'.join([title]+lines))
            detail.configure(state='disabled')
        tree.bind('<<TreeviewSelect>>',preview)
        if s['items']:tree.selection_set('0')
        def remove():
            it=chosen()
            if messagebox.askyesno(tr('删除物品'),tr('从共享箱副本删除所选物品？')):
                self.replace_section(index,[x for x in s['items'] if x is not it],s['gold'])
        if not s['kind'] and not s['error']:
            button(actions,tr('复制到个人储物箱'),lambda:self.run(lambda:self.copy_personal(chosen())))
            button(actions,tr('删除选中物品'),lambda:self.run(remove))
            button(actions,tr('导出单件 .d2i'),lambda:self.run(lambda:self.export_item(chosen())))

    def copy_personal(self,it):
        if not self.block:raise ValueError(tr('请先打开角色。'))
        t=self.data.item_tables
        fresh=self.parse_items()
        fresh.add(t,G.duplicate(t,it),I.PAGE_STASH)
        self.char.tail=bytearray(I.checked_tail(t,bytes(self.char.tail),fresh,**self.layout()))
        self.refresh()
        self.dirty()

    def copy_shared(self,it):
        t=self.data.item_tables
        for i,s in enumerate(self.sections):
            if s['kind'] or s['error']:continue
            block=I.ItemBlock([x.copy(uid=n) for n,x in enumerate(s['items'],1)],b'')
            info=t.get(it.code)
            if block.free_slot(t,I.PAGE_STASH,info['w'],info['h']) is not None:
                block.add(t,G.duplicate(t,it),I.PAGE_STASH)
                self.replace_section(i,block.player,s['gold'])
                self.status.set(tr('已复制到共享页 {0}，请另行导出共享箱。').format(i + 1))
                return
        raise ValueError(tr('没有可用的共享箱空间。'))

    def export_item(self,it):
        path=filedialog.asksaveasfilename(defaultextension='.d2i',initialfile=it.code+'.d2i',filetypes=[(tr('单件物品'),'*.d2i')])
        if path:write_copy(path,it.serialize(),self.stash_source,'.d2i')

    def import_item(self,dialog):
        path=filedialog.askopenfilename(parent=dialog.window,filetypes=[(tr('单件物品'),'*.d2i')])
        if not path:return
        blob=Path(path).read_bytes()
        t=self.data.item_tables
        it,end=I.read_item(blob,0,t)
        if end!=len(blob) or it.serialize()!=blob:raise ValueError(tr('需要单件物品文件。'))
        self.add_at(G.duplicate(t,it),dialog.page,dialog.x,dialog.y)
        dialog.window.destroy()

    def share(self):
        if not self.char:raise ValueError(tr('请先打开或创建人物。'))
        path=filedialog.asksaveasfilename(initialfile=self.char.name+'.zip',defaultextension='.zip',filetypes=[(tr('本地分享包'),'*.zip')])
        if not path:return
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
            data=self.char.to_bytes()
            D.D2S.parse(data)
            z.writestr(self.source.name if self.source and self.source.stem==self.char.name else safe_name(self.char.name)+'.d2s',data)
        write_copy(path,buf.getvalue(),None,'.zip')
        self.status.set(tr('已导出本地角色分享包，未上传任何数据。'))
