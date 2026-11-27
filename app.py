import os
import json
import threading
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from zalo_bot import TreongonTextBot, TagClient
from task_manager import TASK_MANAGER

app = FastAPI(title="Zeadx Tool Web")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

LOGS = []
LOG_LOCK = threading.Lock()


def add_log(msg):
    with LOG_LOCK:
        LOGS.append(msg)
        if len(LOGS) > 500:
            LOGS.pop(0)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/healthz")
async def healthz():
    return {"ok": True}


@app.get("/api/tasks")
async def api_tasks():
    return TASK_MANAGER.list_tasks()


@app.get("/api/logs")
async def api_logs():
    with LOG_LOCK:
        return LOGS[-200:]


@app.post("/api/stop/{task_id}")
async def api_stop(task_id: int):
    info = TASK_MANAGER.stop_task(task_id)
    if info:
        return {"ok": True, "info": info}
    return JSONResponse({"ok": False, "error": "Not found"}, status_code=404)


@app.post("/api/stop-all")
async def api_stop_all():
    TASK_MANAGER.stop_all()
    return {"ok": True}


@app.post("/api/treongon/start")
async def api_treongon_start(req: Request):
    data = await req.json()
    started = []
    try:
        cookies = json.loads(data["cookie"])
        bot = TreongonTextBot("api", "secret", data["imei"], cookies,
                              float(data.get("delay", 5)),
                              data.get("message_text", ""),
                              data.get("ttl"))
        bot.font_size = int(data.get("font_size", 40))
        bot.color_mode = data.get("color_mode", "y")

        for gid in data.get("group_ids", []):
            gname = data.get("group_names", {}).get(gid, gid)
            task_name = f"Treo Ngôn - {gname[:25]}"
            t = threading.Thread(
                target=bot.spam_messages,
                # SỬA LỖI TẠI ĐÂY: Thay "group" thành 1 (tương đương ThreadType.GROUP)
                args=(gid, 1, None, task_name, add_log),
                daemon=True,
            )
            t.start()
            tid = TASK_MANAGER.add_task(bot, gid, {
                "type": "Treo Ngôn", "group": gname, "gid": gid, "name": task_name
            })
            started.append(tid)
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)
    return {"ok": True, "started": started}


@app.post("/api/fetch-groups")
async def api_fetch_groups(req: Request):
    data = await req.json()
    try:
        cookies = json.loads(data["cookie"])
        client = TagClient(imei=data["imei"], session_cookies=cookies)
        return {"ok": True, "groups": client.fetch_groups()}
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)


@app.post("/api/fetch-members")
async def api_fetch_members(req: Request):
    data = await req.json()
    try:
        cookies = json.loads(data["cookie"])
        client = TagClient(imei=data["imei"], session_cookies=cookies)
        return {"ok": True, "members": client.fetch_group_members(data["group_id"])}
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)


@app.post("/api/nhay/start")
async def api_nhay_start(req: Request):
    data = await req.json()
    started = []
    try:
        cookies = json.loads(data["cookie"])
        client = TagClient(imei=data["imei"], session_cookies=cookies,
                           label=data.get("label", "Acc"))
        colored = bool(data.get("colored"))
        users = data.get("users") or ["@all"]
        for gid in data.get("group_ids", []):
            gname = data.get("group_names", {}).get(gid, gid)
            task_name = f"{client.label} - {gname[:25]}"
            target = (client.loop_send_from_file_colored if colored
                      else client.loop_send_from_file)
            t = threading.Thread(
                target=target,
                args=(gid, data["filename"], float(data.get("delay", 5)),
                      users, task_name, add_log),
                daemon=True,
            )
            t.start()
            tid = TASK_MANAGER.add_task(client, gid, {
                "type": "Nhây Màu" if colored else "Nhây Thường",
                "group": gname, "gid": gid, "label": client.label, "name": task_name,
            })
            started.append(tid)
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)
    return {"ok": True, "started": started}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)