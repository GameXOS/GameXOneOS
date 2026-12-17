"""English GameXOS Telegram bot. Python 3.10+, no dependencies."""
import json, logging, os, pathlib, re, time, urllib.request
REPO="GameXOS/OneiOS"
GITHUB="https://github.com/"+REPO
API="https://api.github.com/repos/"+REPO
CHANNEL=os.getenv("TELEGRAM_CHANNEL","@gamexos")
TOKEN=os.getenv("TELEGRAM_BOT_TOKEN","")
STATE=pathlib.Path(os.getenv("BOT_STATE","bot-state.json"))
COMMANDS={"start":"Welcome and menu","download":"Latest matching APK and image","devices":"Supported devices","updates":"Recent releases","status":"Latest build status","report":"Report a problem","help":"Show commands"}
logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
def request(url,data=None,timeout=25):
    headers={"User-Agent":"GameXOS-Bot/1.0","Accept":"application/json"}
    if data is not None: headers["Content-Type"]="application/json"
    req=urllib.request.Request(url,data=None if data is None else json.dumps(data).encode(),headers=headers)
    with urllib.request.urlopen(req,timeout=timeout) as response: return json.load(response)
def tg(method,**data):
    result=request("https://api.telegram.org/bot"+TOKEN+"/"+method,data,55)
    if not result.get("ok"): raise RuntimeError("Telegram request failed")
    return result["result"]
def send(chat,message,buttons=()):
    args={"chat_id":chat,"text":message,"link_preview_options":{"is_disabled":True}}
    if buttons: args["reply_markup"]={"inline_keyboard":[[{"text":text,"url":url}] for text,url in buttons]}
    tg("sendMessage",**args)
cache={}
def cached(url,ttl=180):
    now=time.monotonic()
    if url not in cache or now-cache[url][0]>ttl: cache[url]=(now,request(url))
    return cache[url][1]
def releases():
    return [r for r in cached(API+"/releases?per_page=30") if not r.get("draft") and r["tag_name"].startswith("gamexos-")]
def asset(r,suffix):
    return next((a for a in r["assets"] if a["name"].endswith(suffix)),None)
def pair(items):
    systems=[]
    for r in items:
        m=re.fullmatch(r"gamexos-system-a37-(\d+)",r["tag_name"])
        if m and asset(r,".img.gz"): systems.append((int(m[1]),r))
    for v,s in sorted(systems,key=lambda x:x[0],reverse=True):
        managers=[r for r in items if re.fullmatch(r"gamexos-manager-"+str(v)+r"(?:-[a-z0-9-]+)?",r["tag_name"]) and asset(r,".apk")]
        if managers: return v,max(managers,key=lambda r:r.get("published_at") or ""),s
    return None
def download(chat):
    p=pair(releases())
    if not p: return send(chat,"No matching release is available.",[("Releases",GITHUB+"/releases")])
    v,m,s=p
    send(chat,f"GameXOS Experimental {v}\n\nExperimental software. Physical-device compatibility is not guaranteed. Use matching releases.",[("Manager APK",asset(m,".apk")["browser_download_url"]),("System image",asset(s,".img.gz")["browser_download_url"]),("Release notes and checksums",s["html_url"])])
def command(chat,text):
    name=text.split()[0].split("@")[0].lstrip("/").lower()
    if name in ("start","help"):
        send(chat,"Welcome to GameXOS Assistant!\n\n"+"\n".join("/"+k+" — "+v for k,v in COMMANDS.items()),[("Official channel","https://t.me/gamexos"),("GitHub",GITHUB)])
    elif name=="download": download(chat)
    elif name=="devices":
        p=pair(releases())
        a=asset(p[2],"GameXOS-devices.json") if p else None
        if not a: return send(chat,"Device list unavailable.",[("Releases",GITHUB+"/releases")])
        devices=cached(a["browser_download_url"],600)
        for mode,title in [("guest-image","Experimental full-image profiles"),("ui-on-original-guest","Experimental UI-only profiles")]:
            rows=[d["device"]+" ("+d["model"]+"*)" for d in devices if d["mode"]==mode]
            message=title+f" — {len(rows)}\n\n"
            for row in rows:
                if len(message)+len(row)>3800:
                    send(chat,message); message=title+"\n\n"
                message+=row+"\n"
            send(chat,message)
        send(chat,"Profile support does not guarantee a successful boot. UI-only devices cannot use the full GameXOS image.")
    elif name=="updates":
        items=releases()[:5]
        send(chat,"Recent GameXOS releases",[(r["tag_name"],r["html_url"]) for r in items])
    elif name=="status":
        runs=cached(API+"/actions/runs?per_page=10")["workflow_runs"]
        relevant=[r for r in runs if "gamexos" in r["name"].lower() and "telegram" not in r["name"].lower()]
        if not relevant: return send(chat,"No recent GameXOS build found.")
        r=relevant[0]
        send(chat,r["name"]+"\nStatus: "+(r.get("conclusion") or r["status"]),[("GitHub Actions",r["html_url"])])
    elif name=="report":
        send(chat,"Report reproducible problems on GitHub. Remove personal details, passwords and tokens from screenshots or logs.",[("Report an issue",GITHUB+"/issues/new")])
    else: send(chat,"Unknown command. Use /help.")
def save(seen):
    STATE.parent.mkdir(parents=True,exist_ok=True)
    tmp=STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(sorted(seen)),encoding="utf-8")
    tmp.replace(STATE)
def announce():
    items=releases()
    # Only new matching manager/system release pairs, never unrelated assets.
    p=pair(items)
    if not p: return
    key=str(p[1]["id"])+":"+str(p[2]["id"])
    if not STATE.exists():
        save({key}); return
    seen=set(json.loads(STATE.read_text()))
    if key not in seen:
        send(CHANNEL,f"New GameXOS Experimental {p[0]} release!\nExperimental software — check device compatibility and release notes.",[("Manager APK",asset(p[1],".apk")["browser_download_url"]),("System image",p[2]["html_url"])])
        seen.add(key); save(seen)
def main():
    if not TOKEN: raise SystemExit("Set TELEGRAM_BOT_TOKEN in your hosting environment.")
    tg("setMyCommands",commands=[{"command":k,"description":v} for k,v in COMMANDS.items()])
    offset=0; next_check=0
    while True:
        try:
            if time.monotonic()>=next_check:
                try: announce()
                except Exception as e: logging.warning("Release check failed: %s",type(e).__name__)
                next_check=time.monotonic()+300
            for update in tg("getUpdates",offset=offset,timeout=25,allowed_updates=["message"]):
                offset=update["update_id"]+1
                m=update.get("message",{})
                text=m.get("text","")
                if m.get("chat",{}).get("type")!="private" or not text.startswith("/"): continue
                try: command(m["chat"]["id"],text)
                except Exception as e:
                    logging.warning("Command failed: %s",type(e).__name__)
                    send(m["chat"]["id"],"Temporarily unavailable. Please try again later.")
        except Exception as e:
            logging.warning("Polling failed: %s",type(e).__name__)
            time.sleep(15)
if __name__=="__main__": main()
