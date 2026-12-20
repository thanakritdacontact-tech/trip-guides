"""Shared, static Thai travel book renderer. All destination data lives under trips/."""
from pathlib import Path
import datetime as dt, json, re, shutil
from html import escape
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_text('utf8'))
e=lambda x:escape(str(x),quote=True)
def parts(rows,n):
    return [rows[i:i+n] for i in range(0,len(rows),n)]
def link(url,title):
    if not url:return e(title)
    if urlsplit(url).scheme not in ('https','http') or not urlsplit(url).netloc:raise ValueError(url)
    return f'<a href="{e(url)}" rel="noopener noreferrer" target="_blank">{e(title)}</a>'
def get(key):
    if key=='assets' or not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',key):raise ValueError(key)
    return ROOT/'trips'/key
def shell(title,body,home=False):
    prefix='' if home else '../'
    return f'''<!DOCTYPE html><html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#f6f1e3"><meta name="referrer" content="no-referrer">
<title>{e(title)}</title><link rel="stylesheet" href="{prefix}assets/style.css">
<script defer src="{prefix}assets/reader.js"></script></head><body>{body}</body></html>'''
def catalog(output,items):
    covers=''
    for key,t,dates,n in items:
        name=t['title'];cover=t['cover']
        gallery=''.join(f'<img src="{key}/{e(pic)}" alt="{e(cap)}">' for pic,cap in cover[:3])
        if not gallery:gallery=f'<b class="lettering">{e(t["subtitle"])}</b>'
        covers+=f'''<a class="volume" href="{key}/"><div class="collage">{gallery}</div>
<div class="about"><small>{e(t["country"])}　 /　{e(t["subtitle"])}</small><h2>{e(name)}</h2>
<p>{e(t["tagline"])}</p><div class="time">{dates} · {n} วัน</div><b>เปิดคู่มือ　→</b></div></a>'''
    (output/'index.html').write_text(shell('สมุดเที่ยว',f'''<main class="shelf">
<div class="stamp">TRAVEL　 /　 COLLECTION</div><h1>สมุดเที่ยว</h1>
<div class="volumes">{covers}</div></main>''',True),'utf8')
def build(key,out):
    path=get(key)
    def load(name):return read(path/(name+'.json'))
    t=load('trip');days=load('itinerary');food=load('restaurants');shops=load('shopping')
    loc=load('locations');notes=load('notes');sources=load('sources')
    assert days and len(days)>=1 and t['title'].strip()
    start=dt.date.fromisoformat(t['start'])
    weekdays='จันทร์ อังคาร พุธ พฤหัสบดี ศุกร์ เสาร์ อาทิตย์'.split()
    months='ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.'.split()
    def date(i):
        d=start+dt.timedelta(i)
        return f'{d.day} {months[d.month-1]} {d.year}'
    def day(i):return weekdays[(start.weekday()+i)%7]+' '+date(i)
    n=len(days);dates=date(0) if n==1 else date(0)+' – '+date(n-1)
    label=e(t["subtitle"]).upper();dest=out/key;dest.mkdir(parents=True)
    def photo(pic,title):
        if not pic:return ''
        assert re.fullmatch(r'images/[a-zA-Z0-9_.-]+\.(?:webp|jpg|jpeg|png)',pic),pic
        assert (path/pic).is_file() and not (path/pic).is_symlink(),pic
        target=dest/pic
        if not target.exists():
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(path/pic,target)
        return f'<img src="{e(pic)}" alt="{e(title)}" tabindex="0" role="button">'
    def gallery(pics,style=''):
        if not pics:return ''
        return f'<div class="photos {style}">'+''.join(f'<figure>{photo(p,c)}<figcaption>{e(c)}</figcaption></figure>' for p,c in pics)+'</div>'
    def inline(r):
        if 'restaurant' in r:
            name=r['restaurant'];return {**food[name],'title':name,**r}
        return r
    def mapped(r):
        return loc[r['location']] if r.get('location') else {}
    def row(rec):
        r=inline(rec);a=mapped(r);ref=link(r.get('ref'),'ดูข้อมูล ↗') if r.get('ref') else ''
        return f'''<div class="item"><strong>{e(r["time"])}</strong><div><h3>{link(a.get('url'),r['title'])}</h3><p>{e(r['body'])} {ref}</p></div></div>'''
    def card(r):
        a=mapped(r);caption=r.get('caption','')
        title='ภาพประกอบ' if any(k in caption for k in ['ประกอบ','ตัวอย่าง']) else r.get('time','')
        native=a.get('name',r.get('cn',''))
        refs=' · '.join(link(r[k],name) for k,name in [('ref','รีวิว'),('source','ที่มาภาพ')] if r.get(k))
        return f'''<article class="card"><div class="pic">{photo(r.get('pic'),caption or r['title'])}<span>{e(title)}</span></div>
<div class="desc"><h3>{link(a.get('url'),r['title'])}</h3><div class="native">{e(native)}</div><p>{e(r['body'])}</p><small>{refs}</small></div></article>'''
    sheets=[]
    def sheet(code,head,title,body,style=''):
        assert code not in [a[0] for a in sheets]
        sheets.append((code,title,f'<div class="kicker">{e(head)}</div><h2>{e(title)}</h2>'+body,style))
    def notes_page(j):
        block=notes[j]
        for z,group in enumerate(parts(block['items'],7 if len(block['items'])!=8 else 8)):
            html=''.join(f'<div class="box"><h3>{link(r[2] if len(r)>2 else "",r[0])}</h3><p>{e(r[1])}</p></div>' for r in group)
            sheet(f'note{j+1}-{z}',block['section'],block['title'],f'<div class="notes">{html}</div>')
    for z,group in enumerate(parts(list(enumerate(days)),8)):
        routes=''.join(f'<a class="route" href="#day{i+1}"><b>{date(i)[:-5]}</b><strong>{e(r["title"])}</strong><em>{e(r["tag"])}</em></a>' for i,r in group)
        intro=f'''<div class="center"><small>{label}　 /　{e(t["country"])}</small>
<h1>{e(t["title"])} <span>{n} วัน {n-1} คืน</span></h1>
<b class="highlight">{dates}</b><p>{e(t["tagline"])}</p></div>
{gallery(t['cover'],'cover')}<h3 class="tape">ภาพรวมทริป</h3>{routes}
<div class="callout">{e(t['note'])}</div>'''
        sheets.append(('cover' if z==0 else 'cover'+str(z),t['title'],intro,'front'))
    for j in range(min(2,len(notes))):notes_page(j)
    for i,r in enumerate(days):
        assert r['stops'],f'Day {i+1} has no stops'
        first=6 if len(r['stops'])<=7 else (len(r['stops'])+1)//2
        groups=parts(r['stops'],min(7,first if len(r['stops'])>7 else 7))
        for z,g in enumerate(groups):
            more='' if z==0 else '-'+str(z+1)
            here=f'day{i+1}'+more
            head=f'DAY {i+1:02}   /   {day(i)}'
            name=r['title']+(' · ต่อ' if z else '')
            route=''.join(row(a) for a in g)
            nav=[]
            if z+1<len(groups):nav.append(f'<a href="#day{i+1}-{z+2}">เส้นทางต่อ →</a>')
            if r.get('meals'):nav.append(f'<a href="#eat{i+1}">ร้านอาหารวันนี้ →</a>')
            if i+1<n:nav.append(f'<a href="#day{i+2}">วันที่ {i+2} →</a>')
            tip=r.get('tip','')
            body=f'''<p class="summary">{e(r["summary"])}</p>{gallery(r.get('continuationPhotos',r['photos']) if z else r['photos'])}
            <div class="schedule">{route}</div>'''
            if tip and z==len(groups)-1:body+='<div class="callout">'+e(tip)+'</div>'
            sheet(here,head,name,body+'<div class="related">'+'　'.join(nav)+'</div>','daily')
    def cards(code,tag,name,rows,style=''):
        for j,group in enumerate(parts(rows,9)):
            chunk=''.join(card(v) for v in group)
            sheet(code+('-'+str(j+1) if j else ''),tag,name+(' · ต่อ' if j else ''),f'<div class="grid">{chunk}</div>',style)
    for i,r in enumerate(days):
        rows=[{**food[k],'title':k,'time':time} for time,k in r.get('meals',[])]
        cards(f'eat{i+1}',f'FOOD GUIDE   /   DAY {i+1:02}',day(i),rows)
    cards('shop','SHOPPING   /   STORES','ร้านค้าและจุดซื้อของฝาก',shops['stores'])
    for j,tag in enumerate(dict.fromkeys(g['time'] for g in shops['gifts'])):
        cards('goods'+str(j+1),'SHOPPING   /   WHAT TO BUY',tag,[g for g in shops['gifts'] if g['time']==tag],'goods')
    if 'prices' in shops:
        p=shops['prices'];tab='<table>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in r)+'</tr>' for r in [p['head']]+p['rows'])+'</table>'
        sheet('prices','SHOPPING   /   PRICE CHECK',p['title'],gallery(p['photos'])+tab+f'<p class="callout">{e(p["note"])}</p>'+''.join(f'<div class="box">{e(x)}</div>' for x in p['tips']))
    for j in range(2,len(notes)):notes_page(j)
    for j,group in enumerate(parts(sources,72)):
        rows=''.join('<div>'+link(o['url'],f'{j*72+k+1:03}  '+urlsplit(o['url']).netloc.removeprefix('www.'))+'</div>' for k,o in enumerate(group))
        sheet('sources'+str(j+1),f'REFERENCES   /   {j+1:02}','ข้อมูล รีวิว และที่มาภาพ',f'<p class="summary">{e(t["updated"])} · แตะชื่อเว็บไซต์เพื่อเปิดต้นทาง</p><div class="sources">{rows}</div>')
    options=''.join(f'<option value="{code}">{i:02} · {e(title)}</option>' for i,(code,title,*_) in enumerate(sheets,1))
    contents=''.join(f'''<section id="{code}" class="sheet {style}"><div class="content">{html}</div>
<footer><a href="#cover">กลับหน้าปก</a> <span>{label}　 /　{i:02}</span></footer></section>''' for i,(code,title,html,style) in enumerate(sheets,1))
    controls=f'''<header><nav><a href="../">‹ ทุกทริป</a><select id="jump" aria-label="สารบัญ">{options}</select>
<button id="share">แชร์</button><a class="download" href="guide.pdf" download="{key}.pdf">PDF ↓</a></nav></header>'''
    body=controls+f'<main>{contents}</main><dialog><button aria-label="ปิด">×</button><img alt=""><p></p></dialog><output hidden></output>'
    (dest/'index.html').write_text(shell(t['title']+' • '+dates,body),'utf8')
    return (key,t,dates,n),len(sheets)
