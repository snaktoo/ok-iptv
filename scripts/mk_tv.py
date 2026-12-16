#!/usr/bin/env python3
"""合并 央视+卫视 为小体积 tv.m3u（Gitee 公开访问友好，<1MB）"""
import os
P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','playlists')
out=['#EXTM3U']
for f,label in [('cctv.m3u','央视'),('weishi.m3u','卫视')]:
    p=os.path.join(P,f)
    if not os.path.exists(p): continue
    lines=open(p,encoding='utf-8',errors='ignore').read().splitlines()
    for i,l in enumerate(lines):
        if l.startswith('#EXTINF'):
            out.append(l)
            if i+1<len(lines) and lines[i+1].startswith('http'): out.append(lines[i+1])
dst=os.path.join(P,'tv.m3u')
open(dst,'w',encoding='utf-8').write('\n'.join(out)+'\n')
print(f'tv.m3u -> {sum(1 for l in out if l.startswith("#EXTINF"))} 条, {os.path.getsize(dst)}B')
