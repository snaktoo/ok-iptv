import csv, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from threading import local
from streamlink import Streamlink

D='/sdcard/Download/OK_sources/network_live/'
HUYA_TSV=D+'Huya_原创与一起看_房间.tsv'
HUYA_J='/root/ok/huya.jsonl'
HUYA_M3U=D+'OK_Huya_Live.m3u'
UNIFIED=D+'OK_Unified.m3u'
state=local()

def _cli():
    if not hasattr(state,'c'):
        state.c=Streamlink(); state.c.set_option('http-timeout',8)
    return state.c

def huya_one(row):
    url=row.get('官方房间') or ''
    rec={'cat':row.get('分类',''),'rid':row.get('房间号',''),'anchor':row.get('主播',''),'title':row.get('直播标题',''),'url':None,'err':None,'q':''}
    try:
        st=_cli().streams(url)
        pick=[k for k in st if k=='al_source'] or [k for k in st if k.endswith('_source')] or list(st)[:1]
        if not pick: rec['err']='no_stream'; return rec
        rec['url']=st[pick[0]].to_url(); rec['q']=pick[0]
    except Exception as e:
        rec['err']=type(e).__name__
    return rec

def crawl_huya(workers=8, limit=0):
    rows=list(csv.DictReader(open(HUYA_TSV,encoding='utf-8'),delimiter='\t'))
    if limit: rows=rows[:limit]
    done=set()
    if os.path.exists(HUYA_J):
        for l in open(HUYA_J,encoding='utf-8'):
            try: done.add(json.loads(l)['rid'])
            except Exception: pass
    todo=[r for r in rows if r.get('房间号') not in done]
    print(f'虎牙 total={len(rows)} todo={len(todo)}', flush=True)
    ok=0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for i,rec in enumerate(ex.map(huya_one, todo),1):
            with open(HUYA_J,'a',encoding='utf-8') as f: f.write(json.dumps(rec,ensure_ascii=False)+'\n')
            if rec['url']: ok+=1
            if i%100==0: print(f'{i}/{len(todo)} ok={ok}', flush=True)
    write_huya_m3u()
    print(f'虎牙本轮 ok={ok}/{len(todo)}', flush=True)

def write_huya_m3u():
    recs={}
    if os.path.exists(HUYA_J):
        for l in open(HUYA_J,encoding='utf-8'):
            try:
                d=json.loads(l)
                if d.get('url'): recs[d['rid']]=d
            except Exception: pass
    with open(HUYA_M3U,'w',encoding='utf-8') as f:
        f.write('#EXTM3U\n')
        for x in sorted(recs.values(), key=lambda y:(y['cat'],y['anchor'])):
            f.write(f'#EXTINF:-1 tvg-name="{x["anchor"]}" group-title="直播/虎牙/{x["cat"]}",{x["anchor"]} - {x["title"]}\n{x["url"]}\n')
    print(f'写入 {HUYA_M3U} 房间={len(recs)}', flush=True)
    return recs

def build_unified():
    parts=['#EXTM3U']
    n=0
    for path in [HUYA_M3U, D+'Douyu_原创IP_房间直播.m3u', D+'Douyu_MangoTV_超清.m3u']:
        if not os.path.exists(path): continue
        for line in open(path,encoding='utf-8',errors='ignore'):
            line=line.rstrip('\n')
            if line.startswith('#EXTM3U') or not line: continue
            if line.startswith('#EXTINF'):
                n+=1
            parts.append(line)
    open(UNIFIED,'w',encoding='utf-8').write('\n'.join(parts)+'\n')
    print(f'写入 {UNIFIED} 条目={n}', flush=True)

if __name__=='__main__':
    cmd=sys.argv[1] if len(sys.argv)>1 else 'all'
    if cmd=='huya': crawl_huya(limit=int(sys.argv[2]) if len(sys.argv)>2 else 0)
    elif cmd=='merge': build_unified()
    elif cmd=='huya-merge':
        crawl_huya(limit=int(sys.argv[2]) if len(sys.argv)>2 else 0); build_unified()
    else: build_unified()
