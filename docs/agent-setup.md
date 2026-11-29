# 让 AI Agent 帮你装（推荐）

这个项目本来就是写给 Agent 用的。你不需要懂 Python、不需要懂 cookie、不需要碰配置文件 ——
把下面那段话发给你自己的 Agent（Claude Code / Cursor / Codex / 任意能执行命令的 Agent），它会一步步带你装完。

---

## 你要发给 Agent 的一句话

```
帮我部署「神州租车门店有车提醒」，仓库：
https://github.com/AmaosAIGC/shenzhouzuche-stock-alert

请先读仓库里的 docs/agent-setup.md，然后按里面的清单一步步带我装好。
凡是需要我本人操作的（装 Python、抓 cookie、开邮箱 SMTP），请一次只让我做一步，
告诉我具体点哪里、要复制什么，等我确认后再继续。
```

就这一句。剩下的它会自己看。

---

## 给 Agent 的执行清单

> 如果你是被派来干活的 Agent，直接照下面走。每一步都有「成功判据」，达不到就别往下走。

### Step 0 · 确认运行环境

```bash
python3 -V || python -V
```

- **成功判据**：输出 `Python 3.8` 或更高
- **失败**：让用户装 Python
  - Windows：https://www.python.org/downloads/ ，安装时**必须勾选 "Add python.exe to PATH"**，装完重开终端
  - macOS：`brew install python3`
  - Ubuntu/Debian：`sudo apt install -y python3`

### Step 1 · 拉代码

```bash
git clone https://github.com/AmaosAIGC/shenzhouzuche-stock-alert.git
cd shenzhouzuche-stock-alert
```

没有 git 就让用户下载 zip 解压，或者用 `curl -L -o zc.zip https://github.com/AmaosAIGC/shenzhouzuche-stock-alert/archive/refs/heads/main.zip` 再解压。

- **成功判据**：当前目录能看到 `zc_monitor.py`、`.env.example`

### Step 2 · 生成配置文件

```bash
cp .env.example .env      # Windows: copy .env.example .env
```

- **成功判据**：`.env` 文件存在
- **注意**：`.env` 已在 `.gitignore` 里，不会被提交

### Step 3 · 帮用户拿到 3 个 cookie（需要引导用户动手）

⚠️ 这一步 Agent 做不了，必须让用户在他的浏览器里操作。**一次只说一件事。**

告诉用户（照着说就行）：

> 1. 用电脑上的 Chrome 或 Edge 打开这个网址：https://m.zuche.com/#/rent
> 2. 按键盘 F12，会弹出一个面板，点顶部的 **Console（控制台）** 标签
> 3. 把下面这一行复制粘贴进去，按回车：
>
> ```js
> document.cookie.split('; ').filter(s => /^(userId|szzcuser|_tk)=/.test(s)).join('\n')
> ```
>
> 4. 屏幕上会出来三行字，把那三行完整的发给我就行

用户发回来之后，Agent 把三个值填进 `.env`：

```ini
ZC_USERID=<userId= 后面那一段>
ZC_SZZCUSER=<szzcuser= 后面那一段>
ZC_TK=<_tk= 后面那一段>
```

**只复制等号后面的值**，不要把 `userId=` 这几个字也复制进去。

- **成功判据**：`.env` 里这三行都不为空、且不含 `userId=` 前缀
- **用户说 Console 粘贴不了**：让他在控制台里先输入 `allow pasting` 回车，再粘贴
- **用户说没反应/看不懂**：改用 F12 → Application（应用）→ 左侧 Cookies → `https://m.zuche.com`，在列表里找 `userId` / `szzcuser` / `_tk` 三行，复制 Value 列

### Step 4 · 帮用户拿到邮箱 SMTP 授权码（同样要引导）

⚠️ 这是最容易卡住的一步，**说清楚"授权码不是登录密码"**。

告诉用户：

> 用 QQ 邮箱的话这样拿授权码（163 邮箱流程类似，只是入口在「设置 → POP3/SMTP/IMAP」）：
>
> 1. 电脑浏览器登录 QQ 邮箱（mail.qq.com，网页版就行，不用装客户端）
> 2. 点顶部「设置」→「账号」（新版可能叫「账号与安全」→「安全设置」）
> 3. 往下找「POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV服务」
> 4. 找到「IMAP/SMTP服务」，点右边的「开启」
> 5. 按提示用手机发一条短信验证（QQ 会告诉你发什么内容到哪个号码）
> 6. 验证通过后，页面会弹出一串 **16 位字母**，这就是授权码
> 7. 把这串授权码发给我（它就是密码，但**不是**你的 QQ 登录密码）

Agent 拿到后填进 `.env`：

```ini
SMTP_HOST=smtp.qq.com
SMTP_PORT=465
SMTP_USER=用户的完整QQ邮箱@qq.com
SMTP_PASS=那串16位授权码
MAIL_TO=用户的完整QQ邮箱@qq.com
```

- **成功判据**：`SMTP_USER` 和 `SMTP_PASS` 都不为空
- **用户用 163**：`SMTP_HOST=smtp.163.com`，端口同样 465，授权码在「设置 → POP3/SMTP/IMAP」里开启
- **用户用 Gmail**：需要开两步验证 + 应用专用密码，`SMTP_HOST=smtp.gmail.com`，端口 465

### Step 5 · 配行程（问用户要 4 个信息）

只需要问这 4 个：

| 问什么 | 对应变量 | 说明 |
|---|---|---|
| 哪个城市取车？ | `PICKUP_CITY_ID` | 城市 ID 查 `docs/cities.md`，表里没有就用 README 里的一行命令查 |
| 哪个城市还车？ | `RETURN_CITY_ID` | 和取车一样就是同城，不一样就是异地还车 |
| 什么时候取车 / 还车？ | `PICKUP_TIME` / `RETURN_TIME` | 格式 `"2027-01-01 10:00"`，**引号不能少** |
| 门店名用哪个关键词？ | `DEPT_KEYWORD` | 例如「火车站」「高铁站」「机场」，脚本会锁定名字里含这个词的那家店 |

再补两个：`PICKUP_LAT` / `PICKUP_LON` 填取车城市的坐标（`docs/cities.md` 表里直接抄）。

- **成功判据**：`.env` 里没有留空的必填项
- **不知道填什么**：可以先用城市表里随便一个跑通，之后再改

### Step 6 · 试跑一次，确认能查到车

```bash
python3 zc_monitor.py      # Windows: python zc_monitor.py
```

- **成功输出（退出码 0）**：
  ```
  [2026-01-15 10:30:00] 门店 北京首都机场T3店｜共 18 款可租｜命中 0 款
  ```
  说明接口通了。命中 0 款＝现在确实没你要的车，正常。

- **退出码 1** → 还有配置没填，回去看 Step 3/4/5
- **退出码 2** → 网络问题，检查能不能打开 https://m.zuche.com
- **退出码 3** → cookie 失效或填错，重做 Step 3
- **退出码 4** → 门店关键词对不上，把 `DEPT_KEYWORD` 清空再跑一次，看日志里返回的真实门店名

**门店没匹配怎么办？** 把 `DEPT_KEYWORD` 留空跑一次，输出里会显示返回的门店名，照着那个名字里的几个字改。

### Step 7 · 发出第一封测试邮件

```bash
python3 -c "import smtplib,ssl;from email.mime.text import MIMEText;m=MIMEText('测试','plain','utf-8');m['Subject']='盯车测试';s=smtplib.SMTP_SSL('smtp.qq.com',465,context=ssl.create_default_context());s.login('用户的邮箱','授权码');s.sendmail('用户的邮箱',['用户的邮箱'],m.as_string());print('ok')"
```

- **成功判据**：输出 `ok`，且用户邮箱收到「盯车测试」
- **报 `Authentication failed`** → 授权码错了，或者没开 SMTP 服务
- **报 `Connection refused` / 超时** → 465 端口被墙，换 `SMTP_PORT=587` 试试

### Step 8 · 挂到后台常驻（最简单的方式）

**不需要 cron，不需要计划任务。** 直接开常驻循环：

Linux / macOS：
```bash
nohup python3 zc_monitor.py --loop 1800 > /dev/null 2>&1 &
echo "已启动，PID=$!"
```

Windows（用 pythonw，无黑窗口）：
```cmd
start "" pythonw zc_monitor.py --loop 1800
```

- `1800` = 每 30 分钟查一次（最小 60，不建议小于 300）
- 日志在同目录 `monitor.log`，随时 `tail -f monitor.log`（Windows 用 `type monitor.log`）看

- **成功判据**：`monitor.log` 里出现「常驻模式启动：每 1800 秒检查一次」

### Step 9 · 告诉用户怎么管理

给用户说清楚这三件事：

```
启动：  python3 zc_monitor.py --loop 1800 &      （Windows: start "" pythonw zc_monitor.py --loop 1800）
停止：  pkill -f zc_monitor.py                   （Windows: 任务管理器结束 pythonw.exe）
看日志：tail -f monitor.log
改配置：编辑 .env 后重启进程
```

---

## 常见坑（Agent 必读）

| 坑 | 说明 |
|---|---|
| `.env` 里时间没加引号 | `PICKUP_TIME="2027-01-01 10:00"`，引号必须有，否则解析出错 |
| cookie 复制带了 `userId=` 前缀 | 只要等号右边的值 |
| 授权码当成 QQ 登录密码 | 授权码是 16 位单独生成的，密码登不了 SMTP |
| 用的是手机浏览器 | 手机没法按 F12，必须让用户用**电脑**抓 cookie |
| Windows 直接用 `python` 跑后台 | 会弹黑窗口，任务栏别关；用 `pythonw` 才干净 |
| 让用户自己改 `.env` | 别让用户动手，Agent 直接改，改完告诉用户改了什么 |
| 一次给用户 5 步 | 用户会崩。**一次一步**，等确认 |

---

## 用户需要懂多少？

零。他只需要：
1. 打开一个网页，按 F12，复制一行代码的结果
2. 去 QQ 邮箱设置里点几下，拿 16 位授权码
3. 告诉你取车还车城市和日期

剩下的全是 Agent 的活。
