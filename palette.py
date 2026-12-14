import languages as lang
from languages import tr
from tkinter import ttk

INK='#192f45'
BLUE='#1559a6'
COLORS={1:'#626670',2:'#26384b',3:'#344f66',4:'#2249c0',5:'#087241',6:'#826000',7:'#874714',8:'#b63c06',9:'#7034a0',10:'#875016'}
def refresh_language():
    global LABELS
    LABELS={1:tr('低劣'),2:tr('普通'),3:tr('超强'),4:tr('魔法'),5:tr('套装'),6:tr('稀有'),7:tr('暗金'),8:tr('手工'),9:tr('淬炼'),10:tr('符文之语')}


refresh_language()

def quality(item):
    return 10 if item.runeword else item.quality or 2

def category(row):
    return 4 if row.get('magic') else {'unique':7,'set':5,'runeword':10}.get(row.get('kind'),2)

def color(key):
    return COLORS.get(key,INK)

def theme(root):
    root.option_add("*Font", ("Microsoft YaHei UI",10))
    root.option_add("*TCombobox*Listbox.background",'#ffffff')
    root.option_add("*TCombobox*Listbox.foreground",INK)
    root.option_add("*TCombobox*Listbox.selectBackground",BLUE)
    root.option_add("*TCombobox*Listbox.selectForeground",'white')
    root.option_add("*Text.Font",("Microsoft YaHei UI",10))
    root.configure(background='white')
    st=ttk.Style(root)
    st.theme_use('clam')
    st.configure('.',background='#ffffff',foreground=INK,fieldbackground='#ffffff',bordercolor='#cdd8e4',
                 lightcolor='#ffffff',darkcolor='#e1e9f2',selectbackground=BLUE,selectforeground='white',
                 font=('Microsoft YaHei UI',10),arrowcolor='#375371',insertcolor=INK)
    st.configure('TButton',background='#f3f7fc',padding=(9,5),bordercolor='#c6d5e5',relief='flat')
    st.map('TButton',background=[('pressed','#ccdef3'),('active','#e0edfc')],foreground=[('disabled','#758599'),('active',BLUE)])
    st.configure('Home.TButton',background=BLUE,foreground='white',padding=(15,9),
                 bordercolor=BLUE,lightcolor=BLUE,darkcolor=BLUE)
    st.map('Home.TButton',background=[('pressed','#0c3971'),('active','#104887')],
           foreground=[('active','white'),('pressed','white')])
    st.configure('TNotebook',background='#f0f4f9',borderwidth=1)
    st.configure('TNotebook.Tab',background='#f0f4f9',padding=(13,7),foreground='#40566f')
    st.map('TNotebook.Tab',padding=[('selected',(13,7))],expand=[('selected',(0,0,0,0))],background=[('selected',BLUE),('active','#e1ecfa')],foreground=[('selected','white'),('active',BLUE)])
    for kind in ('TCheckbutton','TRadiobutton'):
        st.configure(kind,indicatorbackground='white',indicatorforeground=BLUE)
        st.map(kind,background=[('active','#eaf3ff')],foreground=[('disabled','#697a8b'),('selected',BLUE)])
    st.configure('Container.TRadiobutton',padding=(5,6))
    st.configure('Heading.TLabel',font=('Microsoft YaHei UI',14,'bold'))
    st.configure('TLabelframe.Label',foreground='#215383',font=('Microsoft YaHei UI',10,'bold'))
    st.configure('Treeview',background='#ffffff',fieldbackground='#ffffff',foreground=INK,rowheight=29)
    st.map('Treeview',background=[('selected','#dcecff')],foreground=[('selected','#123d6b')])
    st.configure('Treeview.Heading',background='#ebf2fa',foreground='#254766',padding=5)
    st.configure('Card.TFrame',background='#f4f8fd')
    st.configure('Card.TLabel',background='#f4f8fd')
    st.configure('Item.TLabel',background='#f4f8fd',foreground='#173d67',font=('Microsoft YaHei UI',13,'bold'))
    for kind in ('TCombobox','TEntry','TSpinbox'):
        st.configure(kind,padding=4,foreground=INK,fieldbackground='white',background='#edf3fa')
        st.map(kind,fieldbackground=[('disabled','#edf1f6'),('readonly','#ffffff')],foreground=[('disabled','#657080'),('readonly',INK)])
