import json, re, sys, time, os
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright

TSV='/sdcard/Download/OK_sources/network_live/Douyu_芒果TV与原创IP_房间.tsv'
OUT='/sdcard/Download/OK_sources/network_live/Douyu_原创IP_房间直播.m3u'
J='/root/ok/rooms.jsonl'
CHROME='/root/.cache/ms-playwright/chromium-1234/chrome-linux/chrome'

def load_rooms():
    rows=[]; seen=set()
    for line in open(TSV,encoding='utf-8',errors='ignore'):
        f=line.rstrip('\n').split('\t')
        if len(f)<5: continue
        m=re.search(r'douyu\.com/(\d+)$', f[4].strip())
        if not m: continue
        rid=m.group(1)
        if rid in seen: continue
        seen.add(rid); rows.append((f[0], rid, f[2], f[3]))
    return rows

def grab(room):
    cat, rid, anchor, title = room
    hit=[]
    try:
        with sync_playwright() as w:
            br=w.chromium.launch(executable_path=CHROME, args=['--no-sandbox','--mute-audio','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage'])
            ctx=br.new_context(); page=ctx.new_page()
            page.on('request', lambda r: hit.append(r.url) if re.search(r'\.(flv|m3u8)\?', r.url) else None)
            page.goto(f'https://www.douyu.com/{rid}', wait_until='domcontentloaded', timeout=25000)
            for _ in range(8):
                page.wait_for_timeout(1200)
                if hit: break
            br.close()
    except Exception as e:
        return {'rid':rid,'cat':cat,'anchor':anchor,'title':title,'url':None,'err':str(e)[:50]}
    return {'rid':rid,'cat':cat,'anchor':anchor,'title':title,'url':(hit[0] if hit else None),'err':None if hit else 'no_stream'}

def main(limit=0):
    rooms=load_rooms()
    if limit: rooms=rooms[:limit]
    done=set()
    if os.path.exists(J):
        for l in open(J,encoding='utf-8'):
            try: done.add(json.loads(l)['rid'])
            except Exception: pass
    todo=[r for r in rooms if r[1] not in done]
    print(f'rooms={len(rooms)} todo={len(todo)}', flush=True)
    rec=[]
    if True:
        with ThreadPoolExecutor(max_workers=5) as ex:
            futs=[ex.submit(grab, r) for r in todo]
            for i,fu in enumerate(futs,1):
                d=fu.result(); rec.append(d)
                with open(J,'a',encoding='utf-8') as f: f.write(json.dumps(d,ensure_ascii=False)+'\n')
                if i%25==0: print(f'{i}/{len(todo)} ok={sum(1 for x in rec if x["url"])}', flush=True)
    all_rec=[]
    if os.path.exists(J):
        for l in open(J,encoding='utf-8'):
            try: all_rec.append(json.loads(l))
            except Exception: pass
    good=[x for x in all_rec if x['url']]
    with open(OUT,'w',encoding='utf-8') as f:
        f.write('#EXTM3U\n')
        for x in sorted(good, key=lambda y:(y['cat'], y['anchor'])):
            f.write(f'#EXTINF:-1 tvg-name="{x["anchor"]}" group-title="{x["cat"]}",{x["anchor"]} - {x["title"]}\n{x["url"]}\n')
    print(f'写入 {OUT} 房间={len(good)}', flush=True)

if __name__=='__main__':
    main(int(sys.argv[1]) if len(sys.argv)>1 else 0)
