#!/bin/bash
# 神州租车门店有车邮箱提醒 —— 安装脚本
# 用法：sudo bash install.sh
# 作用：把 zc_monitor.py 装到 /root/zc-monitor，生成 .env 模板，试跑一次，
#      邮件配置齐全后自动挂上「每 30 分钟」的 crontab。
set -euo pipefail

DIR="${ZC_DIR:-/root/zc-monitor}"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> 检查 python3"
command -v python3 >/dev/null || { echo "缺少 python3，请先 apt install -y python3"; exit 1; }
python3 -V

echo "==> 安装到 $DIR"
mkdir -p "$DIR"
cp "$SRC/zc_monitor.py" "$DIR/zc_monitor.py"
chmod +x "$DIR/zc_monitor.py"

cat > "$DIR/run.sh" <<SHEOF
#!/bin/bash
# .env 由 zc_monitor.py 自己解析（跨平台统一），这里不做 source，避免引号/空格踩坑
exec python3 $DIR/zc_monitor.py
SHEOF
chmod +x "$DIR/run.sh"

if [ ! -f "$DIR/.env" ]; then
  echo "==> 生成 .env 模板（需要你填写 cookie 与邮箱）"
  cp "$SRC/.env.example" "$DIR/.env" 2>/dev/null || {
    echo "  缺少 .env.example，跳过"; }
else
  echo "==> 已存在 $DIR/.env，保留不动"
fi

echo "==> 试跑一次"
set +e
"$DIR/run.sh"
RC=$?
set -e
echo "==> 试跑退出码: $RC"
echo "    (0=正常  1=配置缺失  2=网络异常  3=cookie失效  4=门店未匹配)"

HAS_MAIL=0
grep -q "^SMTP_USER=.\+" "$DIR/.env" 2>/dev/null && grep -q "^SMTP_PASS=.\+" "$DIR/.env" 2>/dev/null && HAS_MAIL=1
HAS_CK=0
grep -q "^ZC_USERID=.\+" "$DIR/.env" 2>/dev/null && grep -q "^ZC_SZZCUSER=.\+" "$DIR/.env" 2>/dev/null && grep -q "^ZC_TK=.\+" "$DIR/.env" 2>/dev/null && HAS_CK=1

if [ "$HAS_CK" = "1" ] && [ "$HAS_MAIL" = "1" ]; then
  echo "==> 配置齐全，安装 crontab（每 30 分钟）"
  ( crontab -l 2>/dev/null | grep -v "zc-monitor/run.sh" ; \
    echo "*/30 * * * * $DIR/run.sh >> $DIR/cron.log 2>&1" ) | crontab -
  crontab -l | grep zc-monitor
  echo "==> 完成。定时任务已生效，日志：$DIR/monitor.log"
else
  echo "==> 配置还没填全，定时任务暂不安装"
  [ "$HAS_CK" = "0" ] && echo "    缺 cookie：请按 docs/get-cookies.md 获取，填 $DIR/.env 的 ZC_USERID / ZC_SZZCUSER / ZC_TK"
  [ "$HAS_MAIL" = "0" ] && echo "    缺邮箱：请填 SMTP_USER / SMTP_PASS / MAIL_TO"
  echo "    填完重新执行本脚本即可自动挂定时任务"
fi
