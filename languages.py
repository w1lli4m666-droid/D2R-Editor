"""Offline display locales. Save serialization never depends on the selected language."""
import ctypes
import json
import sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from hero_editor.config import app_home

NAMES = {'en':'English', 'ko':'한국어', 'ja':'日本語', 'zh-CN':'简体中文', 'zh-TW':'繁體中文'}
AUTO = dict(zip(NAMES, ['Follow Windows', 'Windows 설정 사용', 'Windows に合わせる', '跟随 Windows', '跟隨 Windows']))
# Hong Kong bauhinia at toolbar resolution.
HONG_KONG = (
    '................',
    '.......####.....',
    '......####......',
    '.....##.##......',
    '.....####...##..',
    '.##...###.#####.',
    '#####..#.###.##.',
    '##.####.###...##',
    '#####..#.......#',
    '.###..##.####...',
    '...#.###..####..',
    '....####...#.#..',
    '...##.##...###..',
    '..#####...###...',
    '...###....##....',
    '................',
)
choice = 'auto'
active = 'en'
pack = {}


def windows_language():
    if sys.platform != 'win32':
        return 'en'
    kernel = ctypes.windll.kernel32
    buf = ctypes.create_unicode_buffer(85)
    if kernel.LCIDToLocaleName(kernel.GetUserDefaultUILanguage(), buf, len(buf), 0):
        return buf.value
    return 'en'


def resolve(name):
    parts = name.lower().replace('_','-').split('-')
    if parts[0]=='zh':
        if 'hant' in parts or ('hans' not in parts and {'tw','mo','hk'} & set(parts)):
            return 'zh-TW'
        return 'zh-CN'
    return parts[0] if parts[0] in NAMES else 'en'


def select(code, save=True):
    global choice, active, pack
    code = code if code in NAMES else 'auto'
    new = resolve(windows_language()) if code=='auto' else code
    path = Path(__file__).with_name('locales') / (new+'.json')
    contents = {} if new=='zh-CN' else json.loads(path.read_text('utf8'))
    if save:
        pref = app_home() / 'language.txt'
        pref.write_text(code, 'utf8')
    choice, active, pack = code, new, contents


def tr(text):
    return pack.get('ui',{}).get(text,text)


def translate_tables(data):
    if not pack:
        return data
    tables = data.t
    for name in ('waypoint_names','quest_names','skill_tabs'):
        tables[name].update(pack[name])
    items = tables['item_tables']
    for group, labels in pack['names'].items():
        rows = items.get(group) if group in ('items','stats') else items['ext'].get(group)
        if not rows:
            continue
        for key, fields in labels.items():
            if isinstance(rows, list):
                row = rows[int(key)] if int(key)<len(rows) else None
            else:
                row = rows.get(key)
            if isinstance(row,dict):
                for field, value in fields.items():
                    if isinstance(value,str) and (value or field!='n'):
                        row[field]=value
    tables['skills']=items['ext']['skills']
    return data


def flag(root,code):
    # Small raster flags drawn by Tk so Windows emoji font support isn't needed.
    img=tk.PhotoImage(master=root,width=28,height=20)
    img.put('#bcc8da',to=(0,0,28,20))
    red,blue,white='#cf1736','#183f89','#ffffff'
    for y in range(18):
        for x in range(26):
            a,b=x-12.5,y-8.5
            r=a*a+b*b
            c=white
            if code=='en':
                c=red if int(y*13/18)%2==0 else white
                if y<10 and x<12:
                    c=white if x%3==1 and y%3==1 else blue
            elif code=='ja':
                if r<31:c=red
            elif code=='ko':
                if r<22:
                    c=red if b<0 else blue
                    if (a+2.3)**2+b*b<5.4:c=red
                    if (a-2.3)**2+b*b<5.4:c=blue
                elif 10<abs(a)+abs(b)<16 and abs(abs(a)-abs(b)-2)<4 and int(abs(a)+abs(b))%2:
                    c='#171717'
            elif code=='zh-CN':
                c='#e22b24'
                if (x-4)**2+(y-4)**2<=5 or (x,y) in ((8,1),(10,3),(10,6),(8,8)):
                    c='#ffde43'
            elif code=='zh-TW':
                c=white if 5<=x<21 and 1<=y<17 and HONG_KONG[y-1][x-5]=='#' else '#de2910'
            img.put(c,(x+1,y+1))
    return img


def toolbar(parent,callback):
    b=ttk.Menubutton(parent,text=' '+NAMES[active],compound='left',padding=(6,5))
    b.icons={k:flag(parent,k) for k in NAMES}
    b.selection=tk.StringVar(master=parent,value=choice)
    menu=tk.Menu(b,tearoff=False,background='white',foreground='#192f45')
    for code,label in [('auto',AUTO[active]),*NAMES.items()]:
        menu.add_radiobutton(label='  '+label,variable=b.selection,value=code,
                             image=b.icons.get(code,''),compound='left',command=lambda k=code:callback(k))
        if code=='auto':menu.add_separator()
    b.configure(menu=menu,image=b.icons[active])
    b.pack(side='right',padx=3)
    return b


try:
    preferred = (app_home()/'language.txt').read_text('utf8').strip()
except (OSError,UnicodeError):
    preferred = 'auto'
select(preferred,save=False)
