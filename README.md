# 神州租车门店有车邮箱提醒（30分钟自检测版）

盯住神州租车**指定门店 + 指定租期**的可租车型，一旦出现你想要的车型，立刻发邮件到你的邮箱。

不用注册账号、不用装 App、不用第三方服务，一台最便宜的云服务器就能长期挂着。

---

## 这个项目解决什么问题

热门车型（特斯拉、小鹏、奥迪等）在小城市门店经常显示「无车」。它们不是一直没车，而是**放车的那一瞬间有、几分钟内被订走**。靠手动刷页面：

- 一天要刷几十次，累
- 上班、睡觉时根本刷不到
- 刷到的时候往往已经没了

这个脚本每 30 分钟自动查一次。有车 → 邮件立刻到你手机；没车 → 安静地待着，不打扰。

---

## 特性

| 特性 | 说明 |
|---|---|
| 零第三方依赖 | 只用 Python 3 标准库，不用 pip install 任何东西 |
| 不需要登录 | 用匿名设备标识查询，不涉及你的神州账号 |
| 支持异地还车 | 取车城市和还车城市可以不同 |
| 精确到门店 | 按门店名称关键词锁定，不看别的店 |
| 自定义车型 | 白名单规则写在代码里，改一行就能加品牌/车型 |
| 不重复轰炸 | 同一车型只通知一次，下架后再出现会重新通知 |
| 失效自愈提醒 | cookie 过期会自动发邮件告诉你，不会静默失败 |
| 无人值守 | 一条命令挂后台常驻，电脑/服务器都行，长期有效 |

---

## 最快上手：把这段话发给你的 AI Agent

本项目主要为 **Agent 用户** 设计。你不用懂 Python、不用碰配置，把下面这段发给你的 Agent（Claude Code / Cursor / Codex / 任何能执行命令的 Agent）：

```
帮我部署「神州租车门店有车提醒」，仓库：
https://github.com/AmaosAIGC/shenzhouzuche-stock-alert

请先读 docs/agent-setup.md，然后按清单一步步带我装好。
需要我本人操作的地方（装 Python、抓 cookie、开邮箱 SMTP），一次只让我做一步，
告诉我具体点哪里、复制什么，等我确认再继续。
```

Agent 会读完 [docs/agent-setup.md](docs/agent-setup.md) 里现成的操作清单，带你走完 9 步：
查环境 → 拉代码 → 抓 cookie → 拿邮箱授权码 → 配行程 → 试跑 → 发测试邮件 → 挂后台 → 交接管理方式。
你全程只需要「按 F12 复制一行结果」和「去 QQ 邮箱点几下拿授权码」。

---

## 手动部署（不想用 Agent 的话）

### 跑在哪？两个选择

| 部署位置 | 要求 | 适合 |
|---|---|---|
| **自己的电脑** | 电脑要 24 小时开机（锁屏没事，关机/睡眠就停） | 没有服务器、只是临时盯一段时间 |
| **云服务器** | 最便宜的 1 核 1G 就够，Linux 任意发行版 | 长期挂着，关机也不影响 |

两种位置用的是同一个脚本，区别只是怎么让它「一直跑」。

### 第 1 步：把代码拿到本地

```bash
git clone https://github.com/AmaosAIGC/shenzhouzuche-stock-alert.git
cd shenzhouzuche-stock-alert
cp .env.example .env
```

（Windows 用 `copy .env.example .env`）

### 第 2 步：填 6 个必填项

打开 `.env`，填这几项：

```ini
ZC_USERID=你抓到的userId值
ZC_SZZCUSER=你抓到的szzcuser值
ZC_TK=你抓到的_tk值

SMTP_USER=your@qq.com
SMTP_PASS=你的SMTP授权码
MAIL_TO=your@qq.com
```

- 三个 cookie 怎么拿 → **[docs/get-cookies.md](docs/get-cookies.md)**（2 分钟，一行 JS）
- 授权码怎么拿 → 见下方「QQ 邮箱授权码怎么获取」
- 城市 ID / 日期 / 门店关键词 → 同一个 `.env` 文件里，注释写得很清楚

### 第 3 步：跑一次，确认能查到车

```bash
python3 zc_monitor.py          # Windows: python zc_monitor.py
```

正常输出：

```
[2026-01-15 10:30:00] 门店 北京首都机场T3店｜共 18 款可租｜命中 0 款
```

「命中 0 款」＝接口通了，只是现在没你要的车。退出码对照：0 正常 / 1 配置缺失 / 2 网络异常 / 3 cookie 失效 / 4 门店未匹配。

### 第 4 步：挂后台常驻

**这就是全部 —— 不需要 cron，不需要计划任务。**

Linux / macOS：
```bash
nohup python3 zc_monitor.py --loop 1800 > /dev/null 2>&1 &
```

Windows（pythonw 无黑窗口）：
```cmd
start "" pythonw zc_monitor.py --loop 1800
```

`1800` = 每 30 分钟查一次。日志在同目录 `monitor.log`。

停止：`pkill -f zc_monitor.py`（Windows：任务管理器结束 `pythonw.exe`）

### 进阶：想用系统定时任务（可选）

Linux 想用 crontab 也行：

```bash
sudo bash install.sh     # 装到 /root/zc-monitor 并挂 */30 crontab
```

`install.sh` 会检查配置是否填全，没填全就不会挂任务，所以可以反复执行。

---

## QQ 邮箱授权码怎么获取

**授权码不是你的 QQ 登录密码**，是单独生成的一串 16 位字母。

1. 电脑浏览器登录 QQ 邮箱（mail.qq.com，网页版即可）
2. 顶部「设置」→「账号」（新版入口可能是「账号与安全」→「安全设置」）
3. 找到「POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV服务」
4. 「IMAP/SMTP服务」右边点「开启」
5. 按提示用手机发一条短信验证
6. 验证通过后页面弹出 **16 位授权码**，复制下来填到 `.env` 的 `SMTP_PASS`

其他邮箱：

| 邮箱 | SMTP_HOST | 入口 |
|---|---|---|
| QQ | `smtp.qq.com` | 设置 → 账号 → POP3/IMAP/SMTP服务 |
| 163 | `smtp.163.com` | 设置 → POP3/SMTP/IMAP |
| Gmail | `smtp.gmail.com` | 需先开两步验证，再生成「应用专用密码」 |

端口统一 `465`（SSL）。

---

## 邮件长什么样

命中时会收到这样一封 HTML 邮件：

```
主题：【有车】北京首都机场T3店 出现 2 款目标车型

有车了 —— 北京首都机场T3店
取车：2027-01-01 10:00
还车：2027-01-02 10:00

品牌      车型            规格              日均      总价
小鹏      小鹏P7+         纯电/5座          ¥188/日   ¥376
奥迪      奥迪A7L         燃油/5座          ¥358/日   ¥716

该门店共 22 款车可租，命中 2 款。检查时间 2026-01-15 10:30:00
去下单 → https://m.zuche.com/#/rent/list
```

> 上面是示例数据，字段与真实邮件完全一致，门店/车型/价格/时间均为示例。

另外两种邮件的主题：

- `【盯车】cookie 失效，需要更新` —— 按 docs/get-cookies.md 重抓一次
- `【盯车】门店没查到` —— `DEPT_KEYWORD` 写得和实际门店名对不上

---

## 工作原理

```
常驻循环（每 30 分钟 / --loop 1800）
        │
        ▼
  zc_monitor.py
        │  POST data={"pickupCityId":..., "pickupTime":...}
        ▼
  m.zuche.com 车型查询接口（chooseCar/v3）
        │  返回：门店列表 → 每店可租车型 + 价格
        ▼
  按「门店关键词」定位目标门店
        │
  按「车型白名单」筛选
        │
  有新车型出现？
        ├── 是 → SMTP SSL（465）发邮件
        └── 否 → 只写日志，不发邮件
```

几个关键点：

1. **只读**。整个项目只有查询，没有任何下单、支付、占位动作。
2. **不登录**。用的是页面自动生成的匿名设备标识（3 个 cookie），不含实名信息。
3. **鉴权只要 3 个 cookie**：`userId` / `szzcuser` / `_tk`。少一个就返回 `code=5 请先登录`。
4. **异地还车**靠 `RETURN_CITY_ID` 传不同城市实现，接口原生支持，不需要特殊参数。

---

## 配置项说明

`/root/zc-monitor/.env` 全部字段：

| 变量 | 必填 | 说明 |
|---|---|---|
| `ZC_USERID` | ✅ | 匿名 cookie，见 docs/get-cookies.md |
| `ZC_SZZCUSER` | ✅ | 匿名 cookie |
| `ZC_TK` | ✅ | 匿名 cookie |
| `SMTP_USER` | ✅ | 发件邮箱，例如 `12345@qq.com` |
| `SMTP_PASS` | ✅ | SMTP 授权码（**不是**邮箱登录密码） |
| `MAIL_TO` | ✅ | 收件邮箱，可留空＝发给 SMTP_USER |
| `PICKUP_CITY_ID` | ✅ | 取车城市 ID，见 [docs/cities.md](docs/cities.md) |
| `RETURN_CITY_ID` | ✅ | 还车城市 ID，与取车不同＝异地还车 |
| `PICKUP_TIME` | ✅ | 取车时间，`"YYYY-MM-DD HH:MM"`，**必须带引号** |
| `RETURN_TIME` | ✅ | 还车时间，同上 |
| `PICKUP_LAT` / `PICKUP_LON` | ✅ | 取车城市经纬度（用于门店近→远排序），见 cities.md |
| `DEPT_KEYWORD` | ⬜ | 门店名关键词，如 `首都机场`、`火车站`、`高铁站`；留空取第一家 |
| `SMTP_HOST` / `SMTP_PORT` | ⬜ | 默认 `smtp.qq.com` / `465`，163 改成 `smtp.163.com` |

> 值里带空格的一定要加英文引号，否则 `source` 会把它当命令执行。

---

## 自定义车型白名单

打开 `zc_monitor.py`，找到这一段（约第 40 行）：

```python
MODEL_RULES = [
    ("特斯拉", lambda n: "特斯拉" in n or "Model3" in n.replace(" ", "") or "ModelY" in n.replace(" ", "")),
    ("小鹏",   lambda n: "小鹏" in n),
    ("奥迪",   lambda n: "奥迪" in n),
]
```

每行是 `(邮件里显示的品牌名, 判断函数)`，只要函数返回 True 就算命中。例子：

```python
# 只盯特斯拉 Model Y
MODEL_RULES = [
    ("ModelY", lambda n: "ModelY" in n.replace(" ", "")),
]

# 盯任何新能源品牌
MODEL_RULES = [
    ("新能源", lambda n: any(k in n for k in ["特斯拉", "小鹏", "蔚来", "理想", "极氪", "比亚迪"])),
]

# 价格敏感：只看 10 万级以下车型（改用 modelDesc 判断也行，需要自己扩展）
MODEL_RULES = [
    ("经济型", lambda n: any(k in n for k in ["轩逸", "朗逸", "科鲁泽", "雷凌"])),
]
```

改完不用重装，下一轮 cron 自动生效。

**注意**：车型名是平台返回的原始名称，可能有空格或全半角差异，判断函数里用 `.replace(" ", "")` 先去掉空格更稳。

---

## 修改检测频率

常驻模式改启动参数里的秒数就行，停掉旧的再开新的：

```bash
pkill -f zc_monitor.py
nohup python3 zc_monitor.py --loop 900 > /dev/null 2>&1 &   # 900 秒 = 15 分钟
```

- 每 10 分钟：`--loop 600`
- 每 5 分钟：`--loop 300`
- 每 1 小时：`--loop 3600`

（用 crontab 的话就改 `*/30` 那个数字。）

⚠️ **不建议低于 5 分钟**。频率太高对平台不友好，也可能触发风控。30 分钟对「放车几分钟被抢」的场景已经够用，因为脚本发现后会立刻邮件推送。

---

## 想同时盯多个行程怎么办

复制一份目录，改个名字，各自配 `.env`，分别挂常驻：

```bash
cp -r shenzhouzuche-stock-alert zuche-2
cd zuche-2 && cp .env.example .env     # 然后按新行程填
nohup python3 zc_monitor.py --loop 1800 > /dev/null 2>&1 &
```

两份都在跑，各盯各的行程，互不干扰（日志、状态文件都在各自目录里）。

---

## 常见问题

**Q：跑出来 `code=5 请先登录`？**
三个 cookie 有一个没填、填错或已过期。重新按 docs/get-cookies.md 抓一次。注意只复制等号右边的值。

**Q：`code=6 请求来源不正确`？**
少了 `Origin` / `Referer` 头。本脚本已内置，如果你自己改过请求头要补回来。

**Q：门店没查到？**
`DEPT_KEYWORD` 必须和平台返回的门店名子串完全一致。先把 `DEPT_KEYWORD` 留空跑一次，邮件/日志里会显示实际返回的门店名，照着填。

**Q：邮件发不出去？**
1. QQ 邮箱要用 **授权码**（16 位），不是登录密码
2. 必须先在 QQ 邮箱「设置 → 账户」里开启 POP3/SMTP 服务
3. 服务器 25 端口通常被封，本项目用 465 SSL，不受影响
4. 手动测一段：`python3 -c "import socket;socket.create_connection(('smtp.qq.com',465),5);print('port ok')"`

**Q：能不能查异地还车？**
能。`PICKUP_CITY_ID` 和 `RETURN_CITY_ID` 填不同城市即可。注意异地还车时可选门店会变少，返回里的 `notSuitDeptTips` 非空说明有门店不支持异地还入。

**Q：会不会被神州封号？**
本项目不登录你的账号，只用匿名游客会话，每 30 分钟一次请求，频率极低。但这是第三方非公开接口，平台随时可能改规则，**不建议高频、不建议商业用途**。

**Q：支持 Windows 吗？**
原生支持。装好 Python 后直接 `python zc_monitor.py` 就能跑，挂后台用 `start "" pythonw zc_monitor.py --loop 1800`（无黑窗口）。`.env` 由脚本自己解析，不依赖 shell，Windows / macOS / Linux 行为完全一致。

**Q：日志在哪？**
- 每次检查：`/root/zc-monitor/monitor.log`
- cron 的执行输出：`/root/zc-monitor/cron.log`
- 上次通知的车型状态：`/root/zc-monitor/last_alert.json`

**Q：怎么彻底卸载？**

常驻模式：

```bash
pkill -f zc_monitor.py
rm -rf shenzhouzuche-stock-alert      # 或者你放代码的那个目录
```

用 crontab 装的（Linux）：

```bash
crontab -l | grep -v zc-monitor | crontab -
rm -rf /root/zc-monitor
```

---

## 🔒 关于隐私与去敏（重要）

本仓库是在原作者自用版本基础上**完整去敏**后开源的，具体处理如下：

| 项目 | 原状 | 现在 |
|---|---|---|
| 匿名 cookie | 原开发者自己的 `userId` / `szzcuser` / `_tk` 硬编码在代码里 | **已全部删除**，改为从 `.env` 读取，留空则脚本直接报「缺少 cookie」并退出 |
| SMTP 授权码 | 真实授权码写在安装脚本里 | **已全部删除**，模板里是空值 |
| 邮箱地址 | 真实 QQ 邮箱 | **已删除**，示例用 `your@qq.com` |
| 具体行程 | 作者个人的真实行程（某城市→某城市、某个具体日期） | **已换成通用示例** |
| 日志 / 状态文件 | 会包含真实查询记录 | **已加入 `.gitignore`**，永不提交 |
| `.env` | — | **已加入 `.gitignore`**，只提供 `.env.example` 模板 |

**你可以验证**：全仓库搜不到任何真实 cookie、邮箱、授权码。所有示例值都是明显的占位符（`your@qq.com`、`AbCdEf_1a2b3c4d`）。

你自己填进 `.env` 的内容**不会**被提交（`.gitignore` 已覆盖）。请务必不要把 `.env` 手动 `git add` 上去。

---

## 目录结构

```
shenzhouzuche-stock-alert/
├── zc_monitor.py          # 主程序（查库存 + 筛选 + 发邮件 + --loop 常驻）
├── install.sh             # 可选：Linux 装成系统服务式 crontab
├── .env.example           # 配置模板（复制成 .env 后填写）
├── .gitignore             # 忽略 .env / 日志 / 状态文件
├── LICENSE                # MIT
├── README.md              # 本文件
└── docs/
    ├── agent-setup.md     # ⭐ 给 AI Agent 的 9 步执行清单
    ├── get-cookies.md     # 怎么拿到 3 个匿名 cookie
    └── cities.md          # 城市 ID 对照表（47 个常用城市 ID + 自行查询任意城市的方法）
```

---

## 免责声明

- 本项目仅供**个人自用**，用于减少手动刷页面的时间成本。
- 项目调用的是神州租车面向消费者页面的公开查询接口，**不绕过任何付费、风控或权限限制**，不涉及登录凭据、不涉及下单支付。
- 接口属于第三方非公开 API，平台可能随时调整、限流或下线，本项目不保证长期可用。
- 请勿用于高频轮询、批量爬取、数据转卖等行为；因此产生的任何后果由使用者自行承担。
- 与神州租车官方无任何关联，未获得其授权或背书。
- 提醒只是提醒，**能否租到以下单页面实时结果为准**。

---

## License

[MIT](LICENSE)

---

## 致谢

接口参数与字段结构来自对神州租车 H5 页面的抓包分析。感谢所有把「盯库存」这件事做得更省力的人。
