#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
神州租车 · 门店有车邮箱提醒
------------------------------
定时查询指定取车门店、指定租期的可租车型，命中白名单车型时发邮件通知。

零第三方依赖：只用 Python 3 标准库（urllib + smtplib）。
鉴权方式：匿名设备 cookie（不需要注册/登录神州账号）。

配置全部通过 .env 注入（install.sh 会自动生成模板），见 README。
"""
import json
import os
import smtplib
import ssl
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from email.header import Header
from email.mime.text import MIMEText
from email.utils import formataddr

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_dotenv():
    """读同目录 .env 并注入环境变量（已存在的环境变量优先，不覆盖）

    自带解析而不依赖 shell 的 source / Windows 的 set，
    这样 Linux、macOS、Windows 三端行为完全一致。
    """
    path = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(path):
        return
    try:
        with open(path, encoding="utf-8-sig") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1]
                os.environ.setdefault(k, v)
    except OSError:
        pass


load_dotenv()

# ---------------- 行程参数 ----------------
PICKUP_CITY_ID = os.environ.get("PICKUP_CITY_ID", "1")     # 取车城市 ID，见 docs/cities.md
RETURN_CITY_ID = os.environ.get("RETURN_CITY_ID", "1")     # 还车城市 ID，与取车不同即为异地还车
PICKUP_TIME = os.environ.get("PICKUP_TIME", "2027-01-01 10:00")
RETURN_TIME = os.environ.get("RETURN_TIME", "2027-01-02 10:00")
PICKUP_LAT = os.environ.get("PICKUP_LAT", "39.904030")     # 取车城市纬度（用于门店排序）
PICKUP_LON = os.environ.get("PICKUP_LON", "116.407526")    # 取车城市经度（用于门店排序）
DEPT_KEYWORD = os.environ.get("DEPT_KEYWORD", "")          # 门店名关键词，如「火车站」；留空则看第一家店

# ---------------- 车型白名单 ----------------
# 命中任意一条规则即触发提醒；想只看某个具体车型就改这里
MODEL_RULES = [
    ("特斯拉", lambda n: "特斯拉" in n or "Model3" in n.replace(" ", "") or "ModelY" in n.replace(" ", "")),
    ("小鹏", lambda n: "小鹏" in n),
    ("奥迪", lambda n: "奥迪" in n),
]

# ---------------- 匿名设备 cookie（必填，自行获取） ----------------
# 获取方法见 docs/get-cookies.md，填到 .env 里，不要写死在代码中、不要提交到 git
COOKIES = {
    "userId": os.environ.get("ZC_USERID", ""),
    "szzcuser": os.environ.get("ZC_SZZCUSER", ""),
    "_tk": os.environ.get("ZC_TK", ""),
}

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")

# ---------------- 邮件 ----------------
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.qq.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "465"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
MAIL_TO = os.environ.get("MAIL_TO") or SMTP_USER

STATE_FILE = os.path.join(BASE_DIR, "last_alert.json")
LOG_FILE = os.path.join(BASE_DIR, "monitor.log")
BJ = timezone(timedelta(hours=8))


def now_str():
    return datetime.now(BJ).strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    line = "[%s] %s" % (now_str(), msg)
    # 注意：Windows 计划任务用 pythonw.exe 运行，此时 sys.stdout 是 None，
    # 直接 print 会抛 AttributeError 把整个脚本打死 —— 所以必须包起来。
    try:
        print(line, flush=True)
    except Exception:  # noqa: BLE001
        pass
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def query():
    """调用神州租车 H5 车型查询接口，返回原始 JSON"""
    payload = {
        "pickupCityId": PICKUP_CITY_ID,
        "returnCityId": RETURN_CITY_ID,
        "pickupTime": PICKUP_TIME,
        "returnTime": RETURN_TIME,
        "entrance": 1,
        "holidaysWaitingFlag": 0,
        "userChooseLat": PICKUP_LAT,
        "userChooseLon": PICKUP_LON,
    }
    body = "data=" + urllib.parse.quote(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    cookie = "; ".join("%s=%s" % (k, v) for k, v in COOKIES.items())
    req = urllib.request.Request(
        "https://m.zuche.com/api/gw.do?uri=/resource/carrctapi/order/chooseCar/v3",
        data=body.encode("utf-8"),
        method="POST",
        headers={
            "User-Agent": UA,
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Origin": "https://m.zuche.com",
            "Referer": "https://m.zuche.com/",
            "Accept": "application/json, text/plain, */*",
            "Cookie": cookie,
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def pick_dept(data):
    """在返回的门店列表里按关键词定位目标门店"""
    depts = (data.get("content") or {}).get("deptHangModels") or []
    if not DEPT_KEYWORD:
        return depts[0] if depts else None
    for d in depts:
        if DEPT_KEYWORD in (d.get("deptName") or ""):
            return d
    return None


def match_models(dept):
    """按白名单规则筛选车型"""
    hits = []
    for m in dept.get("models") or []:
        name = m.get("modelName") or ""
        for label, fn in MODEL_RULES:
            if fn(name):
                hits.append({
                    "brand": label,
                    "name": name,
                    "desc": m.get("modelDesc"),
                    "daily": m.get("dailyPrice"),
                    "total": m.get("packagePrice"),
                    "bookable": m.get("bookFlag"),
                })
                break
    return hits


def send_mail(subject, html):
    """发 HTML 邮件；QQ/163 等用 465 SSL"""
    if not (SMTP_USER and SMTP_PASS):
        log("邮件未配置（SMTP_USER/SMTP_PASS 为空），跳过发送")
        return False
    msg = MIMEText(html, "html", "utf-8")
    msg["Subject"] = Header(subject, "utf-8")
    msg["From"] = formataddr((str(Header("神州盯车", "utf-8")), SMTP_USER))
    msg["To"] = MAIL_TO
    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx, timeout=30) as s:
            s.login(SMTP_USER, SMTP_PASS)
            s.sendmail(SMTP_USER, [MAIL_TO], msg.as_string())
        log("邮件已发送 -> %s: %s" % (MAIL_TO, subject))
        return True
    except Exception as e:  # noqa: BLE001
        log("邮件发送失败: %s" % e)
        return False


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def save_state(st):
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


def should_alert(key, hours=6):
    """同一个告警原因 N 小时内只发一次，避免常驻模式下每 30 分钟轰炸"""
    last = load_state().get(key)
    if last:
        try:
            t = datetime.strptime(last, "%Y-%m-%d %H:%M:%S").replace(tzinfo=BJ)
            if datetime.now(BJ) - t < timedelta(hours=hours):
                return False
        except ValueError:
            pass
    return True


def mark_alert(key):
    st = load_state()
    st[key] = now_str()
    save_state(st)


def preflight():
    """启动前自检，把「配置没填」和「cookie 过期」区分开"""
    missing = [k for k, v in COOKIES.items() if not v]
    if missing:
        log("缺少 cookie：%s —— 请按 docs/get-cookies.md 获取后填入 .env" % ", ".join(missing))
        return False
    if not DEPT_KEYWORD:
        log("提示：DEPT_KEYWORD 为空，将按返回顺序取第一家门店")
    return True


def main():
    if not preflight():
        return 1

    try:
        data = query()
    except Exception as e:  # noqa: BLE001
        log("请求异常: %s" % e)
        send_mail("【盯车】查询失败", "<p>查询接口异常：%s</p><p>%s</p>" % (e, now_str()))
        return 2

    if data.get("code") != 1:
        code = str(data.get("code"))
        msg = data.get("msg")
        log("接口返回异常 code=%s msg=%s" % (code, msg))
        if code == "5" and should_alert("auth_alert_at"):
            send_mail(
                "【盯车】cookie 失效，需要更新",
                "<p>接口返回 code=5「请先登录」，说明 3 个 cookie 已失效。</p>"
                "<p>%s</p><p>请按 docs/get-cookies.md 重新获取 ZC_USERID / ZC_SZZCUSER / ZC_TK，更新 .env。</p>" % now_str(),
            )
            mark_alert("auth_alert_at")
        return 3

    dept = pick_dept(data)
    if not dept:
        log("未找到目标门店（关键词「%s」）" % DEPT_KEYWORD)
        if should_alert("dept_alert_at", hours=24):
            send_mail(
                "【盯车】门店没查到",
                "<p>接口正常，但门店列表里没有含「%s」的店。</p><p>%s</p>" % (DEPT_KEYWORD, now_str()),
            )
            mark_alert("dept_alert_at")
        return 4

    models = dept.get("models") or []
    hits = match_models(dept)
    log("门店 %s｜共 %d 款可租｜命中 %d 款" % (dept.get("deptName"), len(models), len(hits)))

    state = load_state()
    prev = set(state.get("hit_names") or [])
    cur = set(h["name"] for h in hits)
    new_hits = [h for h in hits if h["name"] not in prev]

    # 有新车型出现才发（避免同一款车每 30 分钟轰炸一次）
    if hits and (new_hits or not prev):
        rows = "".join(
            "<tr><td>%s</td><td><b>%s</b></td><td>%s</td><td>¥%s/日</td><td>¥%s</td></tr>"
            % (h["brand"], h["name"], h["desc"], h["daily"], h["total"]) for h in hits
        )
        html = (
            "<h3>有车了 —— %s</h3>"
            "<p>取车：%s<br>还车：%s</p>"
            "<table border=1 cellpadding=6 cellspacing=0 style='border-collapse:collapse'>"
            "<tr><th>品牌</th><th>车型</th><th>规格</th><th>日均</th><th>总价</th></tr>%s</table>"
            "<p>该门店共 %d 款车可租，命中 %d 款。检查时间 %s</p>"
            "<p><a href='https://m.zuche.com/#/rent/list'>去下单</a></p>"
        ) % (dept.get("deptName"), PICKUP_TIME, RETURN_TIME, rows, len(models), len(hits), now_str())
        send_mail("【有车】%s 出现 %d 款目标车型" % (dept.get("deptName"), len(hits)), html)
        save_state({"hit_names": sorted(cur), "alerted_at": now_str()})
    elif prev and not hits:
        log("之前出现的车型已下架，状态清零")
        save_state({"hit_names": [], "alerted_at": now_str()})

    return 0


def run_once():
    """跑一次，返回退出码；异常兜底，保证常驻模式不会因为一次失败就死掉"""
    try:
        return main()
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        import traceback
        log("未捕获异常: %r" % (exc,))
        log(traceback.format_exc())
        return 9


if __name__ == "__main__":
    argv = sys.argv[1:]

    # --loop [秒数]：常驻模式，最简单的一种部署方式，不需要 cron / 计划任务
    #   用法：python3 zc_monitor.py --loop 1800
    if "--loop" in argv:
        idx = argv.index("--loop")
        interval = 1800
        if idx + 1 < len(argv):
            try:
                interval = max(60, int(argv[idx + 1]))
            except ValueError:
                interval = 1800
        log("常驻模式启动：每 %d 秒检查一次（Ctrl+C 退出）" % interval)
        while True:
            run_once()
            try:
                time.sleep(interval)
            except KeyboardInterrupt:
                log("收到 Ctrl+C，退出")
                sys.exit(0)
    else:
        sys.exit(run_once())
