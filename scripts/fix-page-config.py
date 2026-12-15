# -*- coding: utf-8 -*-
"""修复 DataRoom 3.0 页面 CONFIG：补充 pageConfig、图表 transform 等字段。

用法：
    python fix-page-config.py

前提：
    - DataRoom 容器（默认名称 dataroom）正在运行
    - H2 Console 可访问（默认 http://127.0.0.1:8081/dataroom-db）
    - 宿主机可执行 docker 命令

注意：
    PAGE_CODE / LAYOUT 按实际页面调整；脚本只更新指定页面的 CONFIG。
"""

import csv
import http.cookiejar
import json
import os
import re
import subprocess
import tempfile
import urllib.parse
import urllib.request

CONTAINER = "dataroom"
H2_CONSOLE = "http://127.0.0.1:8081/dataroom-db/"
H2_JDBC = "jdbc:h2:file:/db/dataroom"
H2_USER = "root"
H2_PASSWORD = "123456"

PAGE_CODE = "btc_quant"
PAGE_WIDTH = 1920
PAGE_HEIGHT = 1080
BG_COLOR = "#f5f7fa"

# 6 个图表的 (x, y, w, h) 像素布局，按 chartList 顺序
LAYOUT = [
    (20, 20, 920, 320),
    (980, 20, 920, 320),
    (20, 360, 920, 320),
    (980, 360, 920, 320),
    (20, 700, 920, 360),
    (980, 700, 920, 360),
]


def docker(*args):
    result = subprocess.run(["docker", *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "docker 命令失败")
    return result.stdout


def export_config():
    """通过 H2 Shell 把页面 CONFIG 导出为 CSV，再复制到宿主机读取。"""
    ensure_h2_jar = (
        "test -f /tmp/h2-1.4.200.jar || "
        "(cd /tmp && unzip -o -j /app/dataRoom/dataroom-server.jar "
        "'BOOT-INF/lib/h2-1.4.200.jar' -d /tmp >/dev/null)"
    )
    sql = (
        "CALL CSVWRITE('/tmp/page_config.csv', "
        "'SELECT CONFIG FROM BIG_SCREEN_PAGE WHERE CODE=''{0}''', 'charset=UTF-8')"
    ).format(PAGE_CODE)
    docker("exec", CONTAINER, "sh", "-c", ensure_h2_jar)
    docker("exec", CONTAINER, "sh", "-c",
           "java -cp /tmp/h2-1.4.200.jar org.h2.tools.Shell "
           "-url 'jdbc:h2:file:/db/dataroom' -user {0} -password {1} -sql \"{2}\""
           .format(H2_USER, H2_PASSWORD, sql))
    with tempfile.TemporaryDirectory() as tmp:
        local_csv = os.path.join(tmp, "page_config.csv")
        docker("cp", "{0}:/tmp/page_config.csv".format(CONTAINER), local_csv)
        with open(local_csv, encoding="utf-8-sig") as fh:
            rows = list(csv.reader(fh))
    text = rows[-1][0] if rows else ""
    if not text:
        raise RuntimeError("未读取到页面 CONFIG，请检查 PAGE_CODE 是否正确")
    return json.loads(text)


def build_config(config):
    config["pageConfig"] = {
        "w": PAGE_WIDTH,
        "h": PAGE_HEIGHT,
        "bgColor": BG_COLOR,
        "opacity": 1,
        "fitMode": "auto",
        "autofill": True,
        "resolutionRatio": "16:9",
    }
    config.setdefault("globalVariable", [])
    config.setdefault("interactions", [])
    config.setdefault("dataScripts", {})
    for index, chart in enumerate(config.get("chartList", [])):
        if index >= len(LAYOUT):
            break
        x, y, w, h = LAYOUT[index]
        chart["x"], chart["y"], chart["w"], chart["h"] = x, y, w, h
        chart["transform"] = "translate({0}px, {1}px)".format(x, y)
    return config


def h2_console_sql(sql):
    cookie_jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(cookie_jar))
    html = opener.open(H2_CONSOLE, timeout=15).read().decode("utf-8", "ignore")
    match = re.search(r"jsessionid=([a-f0-9]+)", html)
    if not match:
        raise RuntimeError("无法获取 H2 Console 会话")
    jsessionid = match.group(1)
    login_data = urllib.parse.urlencode({
        "driver": "org.h2.Driver",
        "url": H2_JDBC,
        "user": H2_USER,
        "password": H2_PASSWORD,
    }).encode()
    opener.open(H2_CONSOLE + "login.do?jsessionid=" + jsessionid,
                login_data, timeout=15).read()
    query = urllib.parse.urlencode({"sql": sql}).encode()
    return opener.open(H2_CONSOLE + "query.do?jsessionid=" + jsessionid,
                       query, timeout=30).read().decode("utf-8", "ignore")


def main():
    config = build_config(export_config())
    payload = json.dumps(config, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("'", "''")
    for table in ("BIG_SCREEN_PAGE", "BIG_SCREEN_PAGE_PREVIEW"):
        h2_console_sql(
            "UPDATE {0} SET CONFIG = '{1}' WHERE CODE = '{2}'"
            .format(table, payload, PAGE_CODE))
        print("已更新", table)
    print("完成，请在浏览器按 Ctrl+F5 强制刷新。")


if __name__ == "__main__":
    main()