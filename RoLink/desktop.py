import json
import os
import subprocess
import sys
import time
from pathlib import Path
import gi
gi.require_version("Gtk","4.0")
gi.require_version("Adw","1")
from gi.repository import Adw, Gtk, Gdk, GLib
from setup_local import ROOT, STATE, prepare

app = Adw.Application(application_id="local.rolink.Desktop")
image = os.environ.get("ROLINK_IMAGE")
command = [image,"--mcp"] if image else [str(ROOT/".venv/bin/python"),str(ROOT/"server.py")]
css = b"""
window { background: #f7f5f0; color: #302f2b; }
.brand {font-weight: 750; font-size: 28px; letter-spacing: -1px;}
.subtitle {color: #68645d; font-size: 14px;}
.card {background:#fffefa; border-radius:18px; padding:20px; box-shadow:0 2px 6px #49361d0a;}
.tag {color:#985033; font-weight:700; font-size:12px; letter-spacing:1px;}
.title {font-size:21px; font-weight:650;}
button {border-radius:11px; padding:10px 16px; transition:background 180ms ease-in-out; background:#ece8e1; color:#35312e;}
button:hover {background:#ded8ce;}
button.primary {background:#b55331;color:white;}
button.primary:hover {background:#9f4427;}
headerbar {background:transparent; box-shadow:none;}
"""

def label(text,style="subtitle"):
    w=Gtk.Label(label=text,xalign=0,wrap=True,selectable=True)
    w.add_css_class(style)
    return w


def box(horizontal=False, card=False):
    b=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL if horizontal else Gtk.Orientation.VERTICAL,spacing=12)
    if card: b.add_css_class("card")
    return b


def status():
    try:
        s=json.loads((STATE/"status").read_text())
        if 0<=time.time()-s["at"]<2.5: return s
    except (OSError,ValueError,KeyError):
        pass
    return {}


def activate(app):
    if app.get_active_window():
        app.get_active_window().present()
        return
    prepare()
    provider=Gtk.CssProvider()
    provider.load_from_data(css)
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(),provider,800)
    win=Adw.ApplicationWindow(application=app,title="RoLink",default_width=610,default_height=680)
    page=box()
    page.set_margin_start(28)
    page.set_margin_end(28)
    page.set_margin_bottom(28)
    page.append(Adw.HeaderBar())
    page.append(label("RoLink","brand"))
    page.append(label("Roblox Studio   /   Локальное подключение"))
    panel=box(card=True)
    page.append(panel)
    panel.append(label("ПОДКЛЮЧЕНИЕ","tag"))
    project=label("Поиск Studio…","title")
    info=label("")
    panel.append(project)
    panel.append(info)
    row=box(True)
    panel.append(row)
    notice=label("")
    def connect(*_):
        (STATE/"paused").unlink(missing_ok=True)
        if not (status().get("listener") or status().get("stdio")):
            args=[image,"--standalone"] if image else command+["--standalone"]
            with (STATE/"listener.log").open("a") as log:
                subprocess.Popen(args,stdout=log,stderr=log,stdin=subprocess.DEVNULL,start_new_session=True)
        notice.set_text("Ожидаю запрос от плагина Studio")
    def stop(*_):
        (STATE/"paused").touch()
        notice.set_text("Опрос Studio остановлен. Для возобновления нажмите «Подключить».")
    def run(args,success):
        def job():
            try:
                p=subprocess.run(args,capture_output=True,text=True,timeout=25)
                msg=success if not p.returncode else "Не удалось выполнить действие. "+p.stderr[-240:]
            except OSError:
                msg="Команда не найдена. Проверьте установку Codex."
            except subprocess.TimeoutExpired:
                msg="Время ожидания истекло. Проверьте результат."
            GLib.idle_add(notice.set_text,msg)
        import threading
        threading.Thread(target=job,daemon=True).start()
    def button(parent,text,callback,primary=False):
        btn=Gtk.Button(label=text)
        if primary: btn.add_css_class("primary")
        btn.connect("clicked",callback)
        parent.append(btn)
    button(row,"Подключить",connect,True)
    button(row,"Остановить",stop)
    tools=box(True)
    page.append(tools)
    button(tools,"Установить плагин",lambda *_:run(["/usr/bin/python3",str(ROOT/"setup_local.py"),"--install"],"Плагин установлен. Заново откройте place."))
    button(tools,"Подключить Codex",lambda *_:run(["codex","mcp","add","rolink","--",*command],"RoLink добавлен. Откройте новый сеанс Codex."))
    page.append(notice)
    history=box(card=True)
    history.append(label("ОПЕРАЦИИ","tag"))
    page.append(history)
    log=label("Здесь появятся планы и результаты")
    reveal=Gtk.Revealer(transition_duration=300,transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN)
    reveal.set_child(log)
    history.append(reveal)
    def detail(item):
        parts=[]
        for action in item["preview"]:
            props=action.get("props",action)
            name=props.get("Name") or action.get("name") or action.get("kind") or action.get("id","")
            verb={"create":"Создать","set":"Изменить","script":"Обновить код","delete":"Удалить",
                  "play":"Запустить","group":"Сгруппировать"}.get(action.get("op"),"Деталь")
            text=f"{verb} · {name}"
            if "Position" in props: text+="   ("+", ".join(f"{v:g}" for v in props["Position"])+")"
            if "Size" in props: text+="   "+" × ".join(f"{v:g}" for v in props["Size"])
            parts.append(text)
        if item["count"]>len(parts): parts.append(f"Ещё {item['count']-len(parts)} · полный план в Codex")
        return "\n".join(parts)
    previous=None
    def refresh():
        nonlocal previous
        s=status()
        ps=s.get("projects",[])
        project.set_text("\n".join(("●  " if p["session"]==s.get("selected") else "")+p["title"]+"  ·  "+p["session"][:8] for p in ps) or "Нет активных проектов")
        msg="Сервер работает" if s.get("listener") else "Сервер остановлен"
        msg+="   ·   MCP "+("stdio запущен" if s.get("stdio") else "ожидает Codex")
        if not ps and s.get("listener"): msg+="\nОткройте тестовый place или нажмите RoLink в Studio."
        info.set_text(s.get("error") or msg)
        try:
            lines=(STATE/"history").read_text().splitlines()[-10:]
            if previous!=lines:
                rows=[]
                for line in reversed(lines):
                    item=json.loads(line)
                    rows.append(f'{item["time"]}   {item["status"]} · {item["title"]} ({item["count"]})\n'+detail(item))
                log.set_text("\n\n".join(rows))
                previous=lines
        except (OSError,ValueError): pass
        reveal.set_reveal_child(True)
        return True
    scroll=Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
    scroll.set_child(page)
    win.set_content(scroll)
    win.present()
    GLib.timeout_add(750,refresh)
    refresh()
    if "--smoke" in sys.argv: GLib.timeout_add(1300,app.quit)

app.connect("activate",activate)
app.run([sys.argv[0]])
