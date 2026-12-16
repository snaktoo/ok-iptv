# OK IPTV 订阅

个人自用网络电视源，自动定期检测维护。

## 唯一订阅地址

```
https://cdn.jsdelivr.net/gh/snaktoo/ok-iptv@main/playlists/index.m3u
```

约 404 KB，1990 个频道：

| 分组 | 条数 |
|---|---|
| 虎牙/一起看 | 789 |
| 斗鱼/原创IP | 778 |
| 虎牙/原创 | 243 |
| 斗鱼/一起看 | 135 |
| 央视 + 卫视 | 45 |

斗鱼只保留「一起看」与「原创IP」两类直播房间；芒果TV点播和其它点播分组已下线，不再写入订阅。

## 单分组地址（前缀均同下）

`https://cdn.jsdelivr.net/gh/snaktoo/ok-iptv@main/playlists/`

| 文件 | 内容 |
|---|---|
| `tv.m3u` | 央视+卫视 45 条（7.6 KB，最轻量） |
| `huya_yiqikan.m3u` | 虎牙一起看 GitHub 静态候选 703 条；VPS 房间总目录含 789 个房间 ID |
| `douyu_yuanchuangip.m3u` | 斗鱼原创IP列表 756 个已发现房间（VPS 动态取流） |
| `douyu_yiqikan.m3u` | 斗鱼一起看列表 135 个已发现房间（VPS 动态取流） |
| `huya_yuanchuang.m3u` | 虎牙原创全量房间 200 条（VPS 中转目录） |

## GitHub 镜像（所有播放地址均指向 VPS）

Gitee 对大文件与部分内容拒服务，因此直播主列表在 GitHub 分发；虎牙一起看/原创、斗鱼原创IP/一起看均经 VPS 动态转发。芒果TV点播已下线。

| 地址 | 内容 | 条数 |
|---|---|---|
| `https://cdn.jsdelivr.net/gh/snaktoo/ok-iptv@main/playlists/index.m3u` | 全部合并 | 1990 |
| `https://cdn.jsdelivr.net/gh/snaktoo/ok-iptv@main/playlists/douyu_yuanchuangip.m3u` | 斗鱼原创IP全量房间 | 778 |
| `https://cdn.jsdelivr.net/gh/snaktoo/ok-iptv@main/playlists/douyu_yiqikan.m3u` | 斗鱼一起看全量房间 | 134 |
| `https://cdn.jsdelivr.net/gh/snaktoo/ok-iptv@main/playlists/huya_yuanchuang.m3u` | 虎牙原创全量房间 | 243 |

单订阅 VPS 全量目录：`http://8.148.8.17:18899/hls/10875560/channels.m3u`（源清单共 1,945 个房间 ID（789 虎牙一起看 + 243 虎牙原创 + 778 斗鱼原创IP + 135 斗鱼一起看）。播放时动态请求上游；离线、签名过期或上游限流的房间仍会失败。）。
单分类 VPS 目录：`http://8.148.8.17:18899/hls/10875560/huya_yiqikan.m3u`、`.../huya_yuanchuang.m3u`、`.../douyu_yuanchuangip.m3u`、`.../douyu_yiqikan.m3u`。
小文件（tv/cctv/weishi/huya_yiqikan）也可用 GitHub raw：
`https://raw.githubusercontent.com/snaktoo/ok-iptv/main/playlists/<文件名>`

**注意**：`raw.githubusercontent.com` 在文件较大时会静默截断，主列表请用 jsDelivr。芒果点播下线后 index 仅 404 KB。

## 维护

```bash
python3 scripts/maintain.py            # 重建全部列表（含存活校验）
python3 scripts/maintain.py --push     # 重建并推送
python3 scripts/mk_tv.py               # 只重建 tv.m3u 合并列表
python3 scripts/unify.py huya-merge    # 只重抓虎牙
```

每日 04:20 由 Operit 工作流自动执行。

## 说明与限制

- 虎牙线路需播放器发送 `Referer: https://www.huya.com/`，否则 403。
- 斗鱼地址携带会话令牌，时效短。
- 央视/卫视源来自公开列表，做过 2 次重试存活校验；新结果低于旧值 60% 时保留旧文件，防止网络抖动误删。
- 本仓库仅供个人学习研究使用，内容版权归各原始平台所有。

## 公网中转测试源

公网单房间订阅地址：
`https://cdn.jsdelivr.net/gh/snaktoo/ok-iptv@main/playlists/public_hls.m3u`

当前测试频道为虎牙房间 `10875560`。此公网中转依赖运行中的中继服务，服务重启后临时域名可能变化。
