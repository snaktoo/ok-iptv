import json, os, re, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

REPO='/root/ok/gitee_ip'
PL=REPO+'/playlists'
EPG='/sdcard/Download/OK_EPG_Plus.m3u'

def parse(p):
    out=[];cur=None
    for l in open(p,encoding='utf-8',errors='ignore'):
        l=l.strip()
        if l.startswith('#EXTINF'):
            cur={'name':re.sub(r'\s*\[\d+x\d+\]\s*$','',l.split(',')[-1].strip()),'grp':(re.search(r'group-title="([^"]*)"',l).group(1) if 'group-title="' in l else '')}
        elif l.startswith('http') and cur:
            cur['url']=l; out.append(cur); cur=None
    return out

def alive(u,t=8):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=t)
        b=r.read(400).decode('utf-8','ignore')
        return r.status==200 and ('#EXTM3U' in b or 'EXT-X-' in b)
    except Exception: return False

def add_epg_extras():
    if not os.path.exists(EPG): return 0,0
    ep=parse(EPG)
    with ThreadPoolExecutor(max_workers=8) as ex:
        ok=[x for x,f in zip(ep, ex.map(lambda x: alive(x['url']), ep)) if f]
    added=[0,0]
    for idx,(fn,grpname) in enumerate([('cctv.m3u','央视'),('weishi.m3u','卫视')]):
        p=PL+'/'+fn
        lines=[l.rstrip('\n') for l in open(p,encoding='utf-8')] if os.path.exists(p) else ['#EXTM3U']
        have={l.split(',')[-1] for l in lines if l.startswith('#EXTINF')}
        add=[]
        for x in ok:
            tgt=(grpname=='央视' and ('央视' in x['name'] or x['grp'] in ('央视频道','体育','华语影视','综艺音乐'))) or (grpname=='卫视' and '卫视' in x['name'])
            if not tgt or x['name'] in have: continue
            add.append(f'#EXTINF:-1 tvg-name="{x["name"]}" group-title="{grpname}-特色",{x["name"]}\n{x["url"]}')
        if add: open(p,'w',encoding='utf-8').write('\n'.join(lines+add)+'\n')
        added[idx]=len(add)
    return tuple(added)

def count(fn):
    p=PL+'/'+fn
    return sum(1 for l in open(p,encoding='utf-8',errors='ignore') if l.startswith('#EXTINF')) if os.path.exists(p) else 0

def rebuild_index():
    files=['huya_yiqikan.m3u','huya_yuanchuang.m3u','douyu_yuanchuangip.m3u','douyu_yiqikan.m3u','cctv.m3u','weishi.m3u']
    total=0
    with open(PL+'/index.m3u','w',encoding='utf-8') as f:
        f.write('#EXTM3U\n')
        for fn in files:
            p=PL+'/'+fn
            if not os.path.exists(p): continue
            for line in open(p,encoding='utf-8',errors='ignore'):
                line=line.rstrip('\n')
                if line and not line.startswith('#EXTM3U') and not line.startswith('# '):
                    f.write(line+'\n'); total+= (1 if line.startswith('#EXTINF') else 0)
    return total

def mirror():
    import shutil
    dst='/sdcard/Download/OK_sources/gitee_ip'
    os.makedirs(dst+'/playlists', exist_ok=True)
    for fn in os.listdir(PL):
        if fn.endswith('.m3u'): shutil.copy2(PL+'/'+fn, dst+'/playlists/'+fn)
    for fn in ['README.md','status.json']:
        p=REPO+'/'+fn
        if os.path.exists(p): shutil.copy2(p, dst+'/'+fn)
    return True

def main():
    import time
    os.makedirs(PL, exist_ok=True)
    import make_lists as M
    c={}
    c['huya_yiqikan'],c['huya_yuanchuang']=M.huya_lists()
    c['douyu_yuanchuangip']=M.douyu_room_list()
    c['douyu_yiqikan']=M.douyu_together_list()
    import build_tv; build_tv.main()
    add_epg_extras()
    for k,fn in [('cctv','cctv.m3u'),('weishi','weishi.m3u')]: c[k]=count(fn)
    total=rebuild_index()
    st={'generated':time.strftime('%Y-%m-%d %H:%M:%S'),'counts':c,'index_total':total,
        'files':{fn:count(fn) for fn in ['huya_yiqikan.m3u','huya_yuanchuang.m3u','douyu_yuanchuangip.m3u','douyu_yiqikan.m3u','cctv.m3u','weishi.m3u','index.m3u']}}
    json.dump(st, open(REPO+'/status.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
    print(json.dumps(st, ensure_ascii=False))
    mirror()
    if '--push' in sys.argv:
        subprocess.run(['git','-C',REPO,'add','-A'])
        msg='auto update '+st['generated']
        subprocess.run(['git','-C',REPO,'commit','-m',msg])
        print(subprocess.run(['git','-C',REPO,'push'],capture_output=True,text=True).stdout)

if __name__=='__main__': main()
