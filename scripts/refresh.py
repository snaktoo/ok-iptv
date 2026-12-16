import json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import mgtv, build_m3u as B, rooms as R

FILM_M3U='/sdcard/Download/OK_sources/network_live/Douyu_MangoTV_超清.m3u'
ROOM_M3U='/sdcard/Download/OK_sources/network_live/Douyu_原创IP_房间直播.m3u'

def resolve_film(item):
    h=item['h']
    try:
        parts=h.split('.')
        vcode = h if (len(parts)==3 and len(parts[1])>=8) else mgtv.vcode_from_mv(h)
        if not vcode: return None, 'no_vcode'
        s=mgtv.best_hls(vcode)
        if not s: return None, 'no_source'
        r=urllib.request.urlopen('http://disp.titan.mgtv.com'+s['url'], timeout=20).read().decode()
        return (json.loads(r)['info'], int(s.get('videoWidth') or 0), int(s.get('videoHeight') or 0)), None
    except Exception as e:
        return None, str(e)[:40]

def refresh_films(limit=0, workers=12):
    items=[]
    seen=set()
    for l in open('/root/ok/journal.jsonl', encoding='utf-8'):
        d=json.loads(l)
        if d.get('url') and d['key'] not in seen:
            seen.add(d['key']); items.append(d)
    if limit: items=items[:limit]
    print(f'刷新电影 {len(items)} 条', flush=True)
    ok=0; fail=0; out=[]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs={ex.submit(resolve_film, d): d for d in items}
        for i,fu in enumerate(futs,1):
            d=futs[fu]; val,err=fu.result()
            if val:
                d=dict(d); d['url'],d['w'],d['ht']=val[0],val[1],val[2]; out.append(d); ok+=1
            else: fail+=1
            if i%100==0: print(f'{i}/{len(items)} ok={ok} fail={fail}', flush=True)
    if limit:
        print('限量模式，不覆写总表'); return
    with open(FILM_M3U,'w',encoding='utf-8') as f:
        f.write('#EXTM3U\n'); last=None
        for x in sorted(out, key=lambda y:(y['group'], y['name'])):
            if x['group']!=last: f.write(f'\n# ===== {x["group"]} =====\n'); last=x['group']
            f.write(f'#EXTINF:-1 tvg-name="{x["name"]}" group-title="{x["group"]}",{x["name"]} [{x["w"]}x{x["ht"]}]\n{x["url"]}\n')
    print(f'写入 {FILM_M3U} 条目={len(out)} 失败={fail}', flush=True)

def refresh_rooms(limit=0, workers=5):
    rmap={}
    for l in open('/root/ok/rooms.jsonl', encoding='utf-8'):
        d=json.loads(l)
        if d.get('url'): rmap[d['rid']]=d
    rooms=[(d['cat'], d['rid'], d['anchor'], d['title']) for d in rmap.values()]
    if limit: rooms=rooms[:limit]
    print(f'刷新房间 {len(rooms)} 个', flush=True)
    out=[]; fail=0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for i,res in enumerate(ex.map(R.grab, rooms),1):
            if res.get('url'): out.append(res)
            else: fail+=1
            if i%50==0: print(f'{i}/{len(rooms)} ok={len(out)} fail={fail}', flush=True)
    if limit:
        print('限量模式，不覆写总表'); return
    with open(ROOM_M3U,'w',encoding='utf-8') as f:
        f.write('#EXTM3U\n')
        for x in sorted(out, key=lambda y:(y['cat'], y['anchor'])):
            f.write(f'#EXTINF:-1 tvg-name="{x["anchor"]}" group-title="{x["cat"]}",{x["anchor"]} - {x["title"]}\n{x["url"]}\n')
    print(f'写入 {ROOM_M3U} 房间={len(out)} 失败={fail}', flush=True)

if __name__=='__main__':
    what=sys.argv[1] if len(sys.argv)>1 else 'films'
    lim=int(sys.argv[2]) if len(sys.argv)>2 else 0
    if what=='films': refresh_films(limit=lim)
    else: refresh_rooms(limit=lim)
