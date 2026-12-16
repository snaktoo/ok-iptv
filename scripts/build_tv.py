import json, os, re, urllib.request
from concurrent.futures import ThreadPoolExecutor

PL='/root/ok/gitee_ip/playlists'
os.makedirs(PL, exist_ok=True)
SRC=['https://iptv-org.github.io/iptv/countries/cn.m3u',
     'https://raw.githubusercontent.com/vbskycn/iptv/master/tv/iptv4.m3u',
     'https://raw.githubusercontent.com/zbefine/iptv/main/iptv.m3u',
     'https://raw.githubusercontent.com/YueChan/Live/main/IPTV.m3u']
WS_ORDER=['湖南卫视','浙江卫视','江苏卫视','东方卫视','北京卫视','安徽卫视','山东卫视','天津卫视','重庆卫视','广东卫视','深圳卫视','四川卫视','湖北卫视','河南卫视','河北卫视','辽宁卫视','黑龙江卫视','吉林卫视','江西卫视','东南卫视','广西卫视','云南卫视','贵州卫视','陕西卫视','甘肃卫视','青海卫视','宁夏卫视','新疆卫视','山西卫视','海南卫视','西藏卫视','内蒙古卫视','兵团卫视','厦门卫视','延边卫视','三沙卫视','中原卫视']

def parse(text):
    out=[]; cur=None
    for line in text.splitlines():
        line=line.strip()
        if line.startswith('#EXTINF'):
            cur={'name':line.split(',')[-1].strip(),'logo':(re.search(r'tvg-logo="([^"]+)"',line).group(1) if re.search(r'tvg-logo="([^"]+)"',line) else '')}
        elif line.startswith('http') and cur:
            cur['url']=line; out.append(cur); cur=None
    return out

def chan(nm):
    m=re.search(r'(?i)cctv[\-\s_]?(\d{1,2}|4k|8k|5\+|5plus)', nm)
    if m:
        v=m.group(1).upper().replace('5PLUS','5+')
        return ('cctv', 'CCTV-'+v, int(re.sub(r'\D','',v) or 99))
    m=re.search(r'([\u4e00-\u9fa5]{2,4}卫视)', nm)
    if m:
        c=m.group(1)
        return ('ws', c, WS_ORDER.index(c) if c in WS_ORDER else 99)
    return (None,None,99)

def _probe(u, t):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'}), timeout=t)
        b=r.read(500).decode('utf-8','ignore')
        return r.status==200 and ('#EXTM3U' in b or 'EXT-X-' in b)
    except Exception:
        return False

def alive(u, t=10, tries=2):
    for i in range(tries):
        if _probe(u, t): return True
    return False

def main():
    items=[]
    for u in SRC:
        try:
            t=urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'}), timeout=40).read().decode('utf-8','ignore')
        except Exception as e:
            print('src fail',u,type(e).__name__); continue
        got=parse(t)
        for it in got:
            if not it.get('url','').startswith('http'): continue
            kind,name,order=chan(it['name'])
            if kind: items.append({'kind':kind,'ch':name,'order':order,'name':it['name'],'url':it['url'],'logo':it.get('logo','')})
    print('候选条目',len(items))
    seen=set(); uniq=[]
    for it in items:
        if it['url'] in seen: continue
        seen.add(it['url']); uniq.append(it)
    print('去重后',len(uniq))
    with ThreadPoolExecutor(max_workers=16) as ex:
        flags=list(ex.map(lambda x: alive(x['url']), uniq))
    good=[x for x,ok in zip(uniq,flags) if ok]
    print('存活',len(good))
    per={}
    for it in good:
        per.setdefault((it['kind'],it['ch'],it['order']),[]).append(it)
    cctv=[]; ws=[]
    for (kind,ch,order),lst in per.items():
        e={'name':ch,'group':'央视' if kind=='cctv' else '卫视','url':lst[0]['url'],'logo':lst[0].get('logo','')}
        (cctv if kind=='cctv' else ws).append((order,ch,e))
    def write(path, rows, comment):
        rows=sorted(rows, key=lambda r:(r[0],r[1]))
        with open(path,'w',encoding='utf-8') as f:
            f.write('#EXTM3U\n# '+comment+'\n')
            for _,_,e in rows:
                logo=f' tvg-logo="{e["logo"]}"' if e.get('logo') else ''
                f.write(f'#EXTINF:-1 tvg-name="{e["name"]}"{logo} group-title="{e["group"]}",{e["name"]}\n{e["url"]}\n')
        return len(rows)
    def guard(path, rows, comment):
        old=sum(1 for l in open(path,encoding='utf-8',errors='ignore') if l.startswith('#EXTINF')) if os.path.exists(path) else 0
        new=len(rows)
        if old and new < old*0.6:
            print(f'GUARD: {os.path.basename(path)} 新结果 {new} < 旧值 {old} 的 60%，保留旧文件')
            return old
        return write(path, rows, comment)
    n1=guard(PL+'/cctv.m3u',cctv,'央视 CCTV - 多源合并 + 存活校验')
    n2=guard(PL+'/weishi.m3u',ws,'省级卫视 - 多源合并 + 存活校验')
    json.dump({'cctv':n1,'weishi':n2}, open('/root/ok/tv_counts.json','w'))
    print('cctv',n1,'weishi',n2)

if __name__=='__main__': main()
