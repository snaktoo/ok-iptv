import csv, json, os, re, urllib.request

D='/sdcard/Download/OK_sources/network_live/'
VPS='http://8.148.8.17:18899'
REPO='/root/ok/gitee_ip'
PL=REPO+'/playlists'
os.makedirs(PL, exist_ok=True)

def load_jsonl(p, key=None):
    out={}
    if not os.path.exists(p): return out
    for l in open(p, encoding='utf-8'):
        try:
            d=json.loads(l)
        except Exception: continue
        if not d.get('url'): continue
        k=d.get(key) if key else json.dumps(d, sort_keys=True)
        out[k]=d
    return out

def write(path, entries, header_comment=''):
    with open(path,'w',encoding='utf-8') as f:
        f.write('#EXTM3U\n')
        if header_comment: f.write(f'# {header_comment}\n')
        for e in entries:
            attrs=f'tvg-name="{e["name"]}"'
            if e.get('logo'): attrs+=f' tvg-logo="{e["logo"]}"'
            attrs+=f' group-title="{e["group"]}"'
            f.write(f'#EXTINF:-1 {attrs},{e["name"]}\n{e["url"]}\n')
    return len(entries)

def huya_lists():
    yqk=[]; yc=[]; seen={'一起看':set(),'原创':set()}
    with open(D+'Huya_原创与一起看_房间.tsv',encoding='utf-8',newline='') as source:
        for row in csv.DictReader(source,delimiter='\t'):
            cat=row.get('分类',''); rid=str(row.get('房间号','')).strip()
            if cat not in seen or not rid.isdecimal() or rid in seen[cat]: continue
            seen[cat].add(rid)
            anchor=row.get('主播','').strip(); title=row.get('直播标题','').strip()
            name=f'{anchor} - {title}'.strip(' -')
            entry={'name':name,'group':'虎牙/'+cat,'url':f'{VPS}/hls/{rid}/index.m3u8'}
            (yqk if cat=='一起看' else yc).append(entry)
    n1=write(PL+'/huya_yiqikan.m3u',sorted(yqk,key=lambda x:x['name']),'虎牙 一起看 VPS 全量房间目录')
    n2=write(PL+'/huya_yuanchuang.m3u',sorted(yc,key=lambda x:x['name']),'虎牙 原创 VPS 全量房间目录')
    return n1,n2
def douyu_room_list():
    source=D+'Douyu_芒果TV与原创IP_房间.tsv'; entries=[]; seen=set()
    with open(source,encoding='utf-8',newline='') as f:
        for row in csv.DictReader(f,delimiter='\t'):
            rid=str(row.get('房间号','')).strip()
            if row.get('分类')!='原创IP' or not rid.isdecimal() or rid in seen: continue
            seen.add(rid); anchor=row.get('主播','').strip(); title=row.get('直播标题','').strip()
            entries.append({'name':f'{anchor} - {title}'.strip(' -'),'group':'斗鱼/原创IP','url':f'{VPS}/hls/{rid}/index.m3u8'})
    return write(PL+'/douyu_yuanchuangip.m3u',sorted(entries,key=lambda x:x['name']),'斗鱼 原创IP 全量房间目录 VPS 中转')
def douyu_together_list():
    src=D+'douyuyqk.m3u'
    entries=parse_m3u(open(src,encoding='utf-8',errors='ignore').read())
    out=[]; seen=set()
    for x in entries:
        if x.get('raw_group')!='一起看': continue
        m=re.search(r'/douyu/(\d+)(?:$|[?#])',x.get('url',''))
        if not m or m.group(1) in seen: continue
        seen.add(m.group(1))
        out.append({'name':x['name'],'group':'斗鱼/一起看','url':f'{VPS}/hls/{m.group(1)}/index.m3u8'})
    return write(PL+'/douyu_yiqikan.m3u', sorted(out,key=lambda x:x['name']), '斗鱼 一起看（VPS中转）')
# 芒果TV点播只保留以下分类，其余全部丢弃
KEEP_GROUPS={'电影','动漫'}
def douyu_vod_list():
    recs=load_jsonl('/root/ok/journal.jsonl')
    es=[{'name':f'{d["name"]} [{d["w"]}x{d["ht"]}]','group':f'斗鱼芒果/{d["group"]}','url':d['url']} for d in recs.values() if d.get('name') and d.get('group') in KEEP_GROUPS]
    return write(PL+'/douyu_mangotv_vod.m3u', sorted(es,key=lambda x:(x['group'],x['name'])), '斗鱼 芒果TV 点播 超清')

def parse_m3u(text):
    out=[]; cur=None
    for line in text.splitlines():
        line=line.strip()
        if line.startswith('#EXTINF'):
            name=line.split(',')[-1].strip()
            logo=re.search(r'tvg-logo="([^"]+)"', line)
            grp=re.search(r'group-title="([^"]+)"', line)
            cur={'name':name,'logo':logo.group(1) if logo else '','raw_group':grp.group(1) if grp else ''}
        elif line.startswith('http') and cur:
            cur['url']=line; out.append(cur); cur=None
    return out

WS_MAP={
 'HunanTV':'湖南卫视','ZhejiangTV':'浙江卫视','JiangsuTV':'江苏卫视','DragonTV':'东方卫视',
 'BeijingSatelliteTV':'北京卫视','AnhuiTV':'安徽卫视','ShandongTV':'山东卫视','TianjinTV':'天津卫视',
 'ChongqingTV':'重庆卫视','GuangdongTV':'广东卫视','ShenzhenTV':'深圳卫视','SichuanTV':'四川卫视',
 'HubeiTV':'湖北卫视','HenanTV':'河南卫视','HebeiTV':'河北卫视','LiaoningTV':'辽宁卫视',
 'HeilongjiangTV':'黑龙江卫视','JilinTV':'吉林卫视','JiangxiTV':'江西卫视','FujianTV':'东南卫视',
 'GuangxiTV':'广西卫视','YunnanTV':'云南卫视','GuizhouTV':'贵州卫视','ShaanxiTV':'陕西卫视',
 'GansuTV':'甘肃卫视','QinghaiTV':'青海卫视','NingxiaTV':'宁夏卫视','XinjiangTV':'新疆卫视',
 'ShanxiTV':'山西卫视','HainanTV':'海南卫视','TibetTV':'西藏卫视','NeiMongolTV':'内蒙古卫视',
 'BingtuanSatelliteTV':'兵团卫视','XiamenTV':'厦门卫视','YanbianTV':'延边卫视',
}

def _alive(url, timeout=8):
    try:
        r=urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=timeout)
        body=r.read(400).decode('utf-8','ignore')
        return r.status==200 and ('#EXTM3U' in body or 'EXT-X-' in body)
    except Exception:
        return False

def cctv_weishi():
    from concurrent.futures import ThreadPoolExecutor
    url='https://iptv-org.github.io/iptv/countries/cn.m3u'
    text=urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=40).read().decode('utf-8','ignore')
    items=[]
    cur=None
    for line in text.splitlines():
        line=line.strip()
        if line.startswith('#EXTINF'):
            tid=re.search(r'tvg-id="([^"]+)"', line)
            logo=re.search(r'tvg-logo="([^"]+)"', line)
            nm=line.split(',')[-1].strip()
            cur={'tid':re.sub(r'\.cn$', '', (tid.group(1) if tid else '').split('@')[0]),'logo':logo.group(1) if logo else '','name':nm}
        elif line.startswith('http') and cur:
            cur['url']=line; items.append(cur); cur=None
    cctv=[]; ws=[]; seen=set()
    for it in items:
        if not it.get('url'): continue
        tid=it['tid']
        m=re.match(r'(?i)^(CCTV\d+|CCTV4K|CCTV8K|CCTV5Plus)$', tid)
        if m:
            key='CCTV-'+re.sub(r'(?i)cctv','',tid).replace('5Plus','5+')
            if key in seen: continue
            seen.add(key); cctv.append({'name':key,'logo':it['logo'],'group':'央视','url':it['url']})
        elif tid in WS_MAP:
            cn=WS_MAP[tid]
            if cn in seen: continue
            seen.add(cn); ws.append({'name':cn,'logo':it['logo'],'group':'卫视','url':it['url']})
    def alive(it): return _alive(it['url'])
    with ThreadPoolExecutor(max_workers=10) as ex:
        cctvA=[x for x,ok in zip(cctv, ex.map(alive, cctv)) if ok]
        wsA=[x for x,ok in zip(ws, ex.map(alive, ws)) if ok]
    def num(n):
        m=re.search(r'(\d+)', n['name'])
        return (int(m.group(1)) if m else 99, n['name'])
    n1=write(PL+'/cctv.m3u', sorted(cctvA,key=num), '央视 CCTV - iptv-org(CC0) 已存活校验')
    n2=write(PL+'/weishi.m3u', sorted(wsA,key=lambda x:x['name']), '省级卫视 - iptv-org(CC0) 已存活校验')
    print(f'央视候选{len(cctv)} 存活{len(cctvA)} | 卫视候选{len(ws)} 存活{len(wsA)}', flush=True)
    return n1,n2

def build_index(counts):
    files=[('huya_yiqikan.m3u','虎牙/一起看'),('huya_yuanchuang.m3u','虎牙/原创'),('douyu_yuanchuangip.m3u','斗鱼/原创IP'),('douyu_yiqikan.m3u','斗鱼/一起看'),('cctv.m3u','央视'),('weishi.m3u','卫视')]
    with open(PL+'/index.m3u','w',encoding='utf-8') as f:
        f.write('#EXTM3U\n')
        for fn,_ in files:
            p=PL+'/'+fn
            if not os.path.exists(p): continue
            for line in open(p,encoding='utf-8',errors='ignore'):
                line=line.rstrip('\n')
                if line and not line.startswith('#EXTM3U') and not line.startswith('# '):
                    f.write(line+'\n')
    st={'counts':counts,'generated':__import__('time').strftime('%Y-%m-%d %H:%M:%S')}
    json.dump(st, open(REPO+'/status.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
    return sum(counts.values())

if __name__=='__main__':
    counts={}
    counts['huya_yiqikan'],counts['huya_yuanchuang']=huya_lists()
    counts['douyu_yuanchuangip']=douyu_room_list()
    counts['douyu_yiqikan']=douyu_together_list()
    counts['cctv'],counts['weishi']=cctv_weishi()
    total=build_index(counts)
    print('counts',counts,'index total',total)
