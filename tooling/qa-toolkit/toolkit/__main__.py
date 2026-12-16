"""Offline MacInfo QA assistant. No process launches, downloads, or telemetry."""
import argparse
import contextlib
import csv
import fcntl
import json
import os
import platform
import re
import shutil
import sys
from pathlib import Path
from .journal import Journal, STEPS, axes, outcome, file_hash, write_json
from .report import FIELDS,allowed_field,export,public_fields,save_public_fields

BASE=Path(__file__).resolve().parents[1]
DATA=BASE/"data"
LABELS={"passed":"пройдено","failed":"ошибка","blocked":"блокер","untested":"не проверено",
        "na":"не применимо","partially_tested":"частично проверено","paused":"прерван","interrupted":"прерван","in_progress":"начат",
        "present":"найден","missing":"нет файла","conflict":"конфликт","verified":"локальный хеш совпал",
        "unregistered":"не зарегистрирован","registered":"зарегистрирован","not-required":"не требуется",
        "unsupported":"не поддерживается"}
PROFILE_INFO={
 "classic-early-68k":"classic-early-68k.zip","classic-68k":"classic-68k.zip","classic-ppc":"classic-ppc.zip",
 "classic-fat":"classic-fat.zip","legacy-cheetah":"build26-legacy-cheetah.zip","legacy-puma":"build26-legacy-puma.zip",
 "legacy-jaguar":"build26-legacy-jaguar.zip","legacy-panther":"build26-legacy-panther.zip","legacy-tiger":"build26-legacy-tiger.zip",
 "legacy-leopard":"build26-legacy-leopard.zip","legacy-snow-leopard":"build26-legacy-snow-leopard.zip",
 "legacy-lion":"build26-legacy-lion.zip","legacy-intel":"build26-legacy-intel.zip","big-sur":"build26-big-sur.zip",
 "modern":"modern-universal.zip"
}
PREFIX="MacInfo-0.7.2-"

def label(value):
    return LABELS.get(value,value)

def menu_item(options):
    for i,(_,caption) in enumerate(options,1):
        print(f"  {i}. {caption}")
    reply=input("Номер (Enter = назад): ").strip()
    if not reply:
        return None
    if not reply.isascii() or not reply.isdigit() or len(reply)>4 or not 1<=int(reply)<=len(options):
        print("Нет такого пункта.")
        return None
    return options[int(reply)-1][0]

def data():
    with (DATA/"environments.csv").open(encoding="utf-8-sig",newline="") as f:
        cases={r["environment_id"]:r for r in csv.DictReader(f)}
    lock=json.loads((DATA/"release-lock.json").read_text(encoding="utf-8"))
    return cases,lock

def init_root(path):
    path.mkdir(parents=True,exist_ok=True,mode=0o700)
    for name in ("release","candidates","runs","exports","vault","vault/media"):
        folder=path/name
        if folder.is_symlink() or folder.resolve()!=folder:
            raise ValueError(f"{name}: символьные ссылки не поддерживаются.")
        folder.mkdir(exist_ok=True,mode=0o700)

@contextlib.contextmanager
def lock_root(path):
    fd=os.open(path/".session.lock",os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"w") as f:
        try:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as e:
            raise ValueError("Эта папка уже открыта в другом сеансе Toolkit.") from e
        yield

def choose_mode(case):
    backend=case["backend"]
    if backend.startswith("Rosetta"):
        return "translated"
    if backend.startswith("UTM Apple"):
        return "virtual"
    if backend.startswith("Native physical") or backend=="Physical/community":
        return "physical"
    if "physical" in backend.lower():
        return menu_item([("physical","Физическая машина"),("emulator","Эмулятор")])
    return "emulator"

def verify_one(root,name,lock):
    p=root/"release"/name
    if p.is_symlink() or not p.is_file():
        return None
    expected=lock["sha256"].get(name)
    if not expected or p.stat().st_size != lock["sizes"].get(name):
        return None
    digest=file_hash(p)
    return digest if digest==expected else None

def candidate_hash(root,name):
    if not name or Path(name).name!=name or Path(name).suffix.lower() not in (".zip",".dsk"):
        return None
    p=root/"candidates"/name
    if p.is_symlink() or not p.is_file() or p.stat().st_size==0:
        return None
    return file_hash(p)

def checked_run_hash(root,run,release):
    candidate=run["facts"].get("candidate")
    return candidate_hash(root,candidate) if candidate else verify_one(root,run["artifact"],release)

def release_options(case,profile):
    opts=[(PREFIX+PROFILE_INFO[profile],"Индивидуальный ZIP")]
    if profile== "classic-early-68k":
        opts.append((PREFIX+"classic-early-68k-400k.dsk","Compact MFS, 400 КиБ"))
    elif profile=="classic-fat":
        opts.append((PREFIX+"classic-fat-800k.dsk","Classic Fat HFS, 800 КиБ"))
    elif not profile.startswith("classic-") and "Universal" in case["distribution_retest"]:
        opts.append((PREFIX+"build26-universal.zip","Universal OS X/macOS (экспериментальный)"))
    return opts

def choose_case(cases):
    pick=input("ID сценария, фрагмент модели/ОС (Enter = показать P0): ").strip().casefold()
    if pick in cases:
        return cases[pick]
    matches=[r for r in cases.values() if (pick in " ".join(r.values()).casefold() if pick else r["priority"]=="P0")]
    if not matches:
        print("Нет совпадений; полный список в data/environments.csv.")
        return None
    if len(matches)>24:
        print(f"Найдено {len(matches)}. Уточни запрос или введи ID из CSV.")
        return None
    return menu_item([(r, f'{r["environment_id"]} · {r["os_candidate"]} · {r["app_architecture"]}') for r in matches])

def start_new(root, journal, cases, release, old=None):
    if old:
        case=old["case"]; profile=old["profile"]; artifact=old["artifact"]; mode=old["mode"]
    else:
        case=choose_case(cases)
        if case is None:
            return
        profile=menu_item([(p,p) for token in case["standalone_profiles"].split(";")
                           if (p:=token.split(" (")[0]) in PROFILE_INFO])
        if profile is None:
            return
        artifact=menu_item(release_options(case,profile))
        if artifact is None:
            return
        mode=choose_mode(case)
        if mode is None:
            return
    facts={}
    candidate=input("Enter: файл v0.7.2 из release; либо имя ZIP/DSK нового кандидата из candidates: ").strip()
    if candidate:
        sha=candidate_hash(root,candidate)
        if not sha:
            print("Кандидат не найден: укажи имя обычного ZIP или DSK в папке candidates.")
            return
        version=input("Версия кандидата (например 0.7.3 или 0.7.3-beta1): ").strip()
        build=input("Номер build: ").strip()
        commit=input("Полный SHA исходного коммита: ").strip().lower()
        if not re.fullmatch(r"[0-9]+(\.[0-9]+){1,3}([+-][A-Za-z0-9.-]{1,28})?",version) or not re.fullmatch(r"[0-9]{1,8}",build) or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}",commit):
            print("Уточни версию, build и полный SHA коммита.")
            return
        facts.update(candidate=candidate,app_version=version,app_build=build,source_commit=commit)
        artifact="local-candidate"
        print("Записан локальный SHA-256 кандидата, а не проверка опубликованного релиза.")
    else:
        if artifact=="local-candidate":
            artifact=menu_item(release_options(case,profile))
            if artifact is None:
                return
        sha=verify_one(root,artifact,release)
    facts["delivery_case"]=old["facts"].get("delivery_case",old["artifact"]) if old and candidate else artifact
    if not sha:
        print(f"Нет проверенного файла {artifact} в Local-QA/release. Можно записать блокер, но поставить «пройдено» нельзя.")
        if input("Записать блокер? [д/Н] ").strip().lower() not in ("д","y"):
            return
    if sha:
        print("Факты записываются только локально. Не вводи серийный номер, UUID, имя аккаунта.")
        for field,prompt in (("os","Точная версия ОС + build/Finder (обязательно)"),("model","Модель гостя или физического Mac"),
                             ("backend","Реальная версия эмулятора/UTM или native/Rosetta"),
                             ("arch","Наблюдавшийся срез процесса (можно оставить пустым до проверки)"),
                             ("setup","RAM/ROM ID/носитель или иная важная настройка")):
            facts[field]=input(prompt+": ").strip()[:300]
            if field=="os" and not facts[field]:
                print("Уточни точную версию ОС в госте; прогон пока не записан.")
                return
    if not candidate:
        facts.update(source_tag="v0.7.2",app_version="0.7.2",app_build="26",source_commit=release["source_commit"])
    run=journal.create(case,profile,artifact,sha,mode,facts,retest_of=old["id"] if old else None)
    if not sha:
        journal.mark(run,"prepare","blocked","Файл релиза отсутствует или не совпадает с опубликованным SHA-256.")
        for key in run["steps"]:
            if key!="prepare":
                journal.mark(run,key,"untested")
        journal.finish(run)
        print(f"Блокер сохранён: {run['id']}.")
        return
    wizard(journal,run)

def wizard(journal,run):
    print(f"\nПрогон {run['id']} · {run['profile']} · {run['mode']}")
    try:
        for key,step in run["steps"].items():
            if step["answered"]:
                continue
            print(f"\n[{key}] {STEPS[key][1]}")
            while True:
                answer=input("1 пройдено / 2 ошибка / 3 блокер / 4 не проверено / 5 не применимо / Ф файл / Enter пауза: ").strip().lower()
                if not answer:
                    journal.pause(run)
                    print("Прогресс сохранён. Продолжение доступно из меню.")
                    return
                if answer in ("ф","f"):
                    path=input("Путь к выбранному PNG/TXT/LOG (Enter = назад): ").strip()
                    if path:
                        try:
                            journal.attach(run,path)
                            print("Локальная копия добавлена; в отчёт она не попадёт.")
                        except (OSError,ValueError) as e:
                            print("Вложение не добавлено.",str(e) if isinstance(e,ValueError) else "")
                    continue
                new={"1":"passed","2":"failed","3":"blocked","4":"untested","5":"na"}.get(answer)
                if new is None:
                    print("Выбери один из вариантов.")
                    continue
                if new=="passed" and not run["artifact_sha256"]:
                    print("Сначала нужен проверенный архив v0.7.2.")
                    continue
                if key=="finder" and new=="passed":
                    arch=input("Как подтверждён исполняемый срез (для Universal также выбранный payload)? ").strip()[:300]
                    if not arch:
                        print("Без доказательства маршрута запуск можно отметить как «не проверено».")
                        continue
                    run["facts"]["launch_witness"]=arch
                note=input("Краткая заметка (только локально): ").strip()[:1000]
                if key in ("repeat","hardware") and new=="passed" and not note:
                    print("Укажи выполненную нагрузку или фактически проверенное устройство.")
                    continue
                try:
                    journal.mark(run,key,new,note)
                except ValueError as e:
                    print(e)
                    continue
                break
        journal.finish(run)
        print(f"Записано: {label(outcome(run))}. Статусы: "+", ".join(f"{k}={label(v)}" for k,v in axes(run).items()))
    except (KeyboardInterrupt,EOFError):
        journal.pause(run)
        print("\nСохранён прерванный прогон.")

def choose_run(journal,mode):
    entries=[r for r in journal.list() if mode=="all" or (mode=="resume")==(r["state"]!="finished")]
    if not entries:
        print("Подходящих прогонов нет.")
        return None
    if len(entries)>18:
        custom=input("Enter = показать последние 18; либо введи ID: ").strip()
        if custom:
            return next((r for r in entries if r["id"]==custom),None)
    return menu_item([(r,f'{r["id"]} · {r["case"]["environment_id"]} · {label(outcome(r))}') for r in entries[:18]])

def assets_command(directory,root):
    from .asset_verify import verify_assets
    result=verify_assets(directory)
    for item in result.get("items",[]):
        print(f'  {item.get("name",item.get("file","артефакт"))}: {label(item.get("status","untested"))}')
        message=item.get("detail",item.get("message",item.get("reason")))
        if message:
            print(f"    {message}")
    counts={key:sum(i["status"]==key for i in result["items"]) for key in ("passed","failed","blocked")}
    print("Итог статической проверки:",label(result["status"]),
          f"· пройдено {counts['passed']} из {len(result['items'])} · ошибки {counts['failed']} · блокеры {counts['blocked']}")
    write_json(root/"last-assets-check.private.json",result)
    return {"passed":0,"failed":1,"blocked":2}[result["status"]]

def doctor(root):
    free=shutil.disk_usage(root).free//(1024**3)
    print(f"Python {platform.python_version()}, {platform.system()} {platform.machine()}, свободно {free} ГиБ.")
    print("На Apple Silicon ожидается macOS + arm64. Другие хосты могут проверять файлы и отчёты, но не подтверждают runtime.")
    print("UTM:", "приложение найдено" if Path("/Applications/UTM.app").is_dir() or (Path.home()/"Applications/UTM.app").is_dir() else "не найден по стандартным путям (для MVP не требуется)")
    print("Toolkit не устанавливает эмуляторы, не открывает приложения и не скачивает файлы.")

def media_command(root,route=None,verify=False):
    from .media_inventory import inventory
    result=inventory(root,route,verify=verify)
    for key,s in result["routes"].items():
        print(f'{key}: {label(s["status"])} · {s["label"]}')
        if route:
            for i in s["items"]:
                print(f'  {i["id"]} · {label(i["status"])} · {"нужно" if i["required"] else "по ситуации"} · {i["label"]}')

def media_menu(root):
    from .media_inventory import register
    cases,_=data()
    chosen=choose_case(cases)
    if not chosen:
        return
    route=chosen["environment_id"]
    media_command(root,route)
    action=menu_item([("register","Зарегистрировать имеющийся файл"),("verify","Пересчитать локальные хеши выбранного маршрута")])
    if action=="verify":
        media_command(root,route,True)
    elif action=="register":
        media=input("ID носителя: ").strip()
        relative=input("Имя файла относительно vault/media, можно подпапку: ").strip()
        print(label(register(root,media,relative)["status"]))
        media_command(root,route)

def report_command(journal,root,cases,release):
    location=export(journal,root/"exports",cases,PROFILE_INFO,release["sha256"])
    print(f"Создано exports/{location.name}: report.md, matrix.csv, report.json. Перед отправкой просмотри их.")

def edit_public_fields(journal,run):
    existing=public_fields(journal,run,PROFILE_INFO)
    hints={"execution_arch":"Фактическая архитектура процесса (например ARM64)",
           "selected_payload":"Фактически открывшийся профиль (например modern)",
           "hardware_model":"Точный Model Identifier без серийного номера (например Mac17,9) или известная модель Classic"}
    if run["steps"]["finder"]["status"]!="passed":
        print("Профиль публикуется только для подтверждённого запуска из Finder.")
    print("Enter оставляет текущее значение, знак - очищает поле. Журнал и доказательства не меняются.")
    edits={}
    for field in FIELDS:
        if field=="selected_payload" and run["steps"]["finder"]["status"]!="passed":
            continue
        while True:
            text=input(f'{hints[field]} [{existing[field] or "пусто"}]: ').strip()
            if not text:
                break
            if text=="-" or allowed_field(field,text,PROFILE_INFO):
                edits[field]="" if text=="-" else text
                break
            print("Значение не распознано. Введи только одно значение без пояснений или оставь пустым.")
    if edits:
        save_public_fields(journal,run,edits,PROFILE_INFO)
        print("Публичные поля сохранены отдельно от исходного прогона.")


def native_pilot(root,journal,cases,release,mode):
    from . import pilot
    try:
        run,target,recorder,started=pilot.begin(root,journal,cases,release,mode)
    except pilot.PilotError as error:
        print("Пилот не запущен:",error.reason)
        return 130 if error.status=="interrupted" else 2
    print(f"Прогон {run['id']} · приватная проверенная копия: {target.bundle}",flush=True)
    if mode=="assisted":
        recorder.finish("prepared",pilot.time.monotonic()-started)
        print("Открой эту копию из Finder вручную. Сейчас отмечаются только наблюдения оператора.")
        wizard(journal,run)
        return 0
    try:
        result=pilot.with_interrupts(lambda stop:pilot.automate(pilot.NativeBackend(),target,
                                                                recorder.observe,stop=stop))
        if result["status"]=="passed":
            journal.event(run,"automatic_process_only",source="automatic",cycles=result["completed_cycles"],
                          execution_arch="ARM64")
            # Deliberately do not mark Finder, UI, functional, physical or stability.
        recorder.data["process_cycles_duration_ms"]=round(result["elapsed_seconds"]*1000)
        recorder.finish(result["status"],pilot.time.monotonic()-started)
        print(f"Автоматические циклы: {result['completed_cycles']}/3 · {result['status']}")
        print(f"Длительность: {recorder.data['automatic_duration_ms']/1000:.2f} с; "
              f"ручных действий в циклах: {result['manual_actions_during_automation']}.")
        sources=sorted({x["architecture_source"] for x in recorder.data["observations"]
                        if x["action"]=="architecture_confirmed"})
        if sources:
            print("Источники архитектуры живого процесса:",", ".join(sources))
        if result["reason"]:
            print("Причина:",result["reason"],"Неизвестный или чужой процесс не завершался.")
            probes=[x for x in recorder.data["observations"] if x["action"]=="architecture_probe"]
            if probes:
                last=probes[-1]
                print("Последняя проверка архитектуры:",
                      f"AppKit {last['appkit_bridge']} ({last['appkit_cpu_type']}), "
                      f"libproc {last['libproc_status']} ({last['libproc_cpu_type']}, errno={last['libproc_errno']}).")
            print("Если тестовая копия осталась открыта, проверь её по показанному пути и закрой вручную.")
        print("Процесс не доказывает готовность окна. Ручные проверки можно продолжить через пункт 5.")
        return {"passed":0,"failed":1,"blocked":2,"interrupted":130}[result["status"]]
    finally:
        if run["state"]=="active":
            journal.pause(run)


def interactive(root,cases,release):
    journal=Journal(root)
    for run in journal.list():
        if run["state"]=="active":
            journal.pause(run)
    while True:
        print("\nMacInfo QA Toolkit 1.1 + Native Pilot r2 · офлайн · релиз v0.7.2 (build 26)")
        try:
            action=menu_item([("doctor","Готовность компьютера"),("assets","Проверить файлы релиза"),
                               ("media","Инвентарь ROM и гостевых носителей"),("new","Новый пошаговый прогон"),
                               ("resume","Продолжить прерванный прогон"),("retest","Повторить завершённый прогон"),
                               ("export","Экспортировать сводку на английском"),("journal","Просмотреть журнал"),
                               ("fields","Уточнить публичные поля прогона"),
                               ("native-assisted","Modern ARM64: подготовить сопровождаемый прогон"),
                               ("native-auto","Modern ARM64: запустить три автоматических цикла")])
            if not action:
                return
            if action=="doctor":
                doctor(root)
            elif action=="assets":
                assets_command(root/"release",root)
            elif action=="media":
                media_menu(root)
            elif action=="new":
                start_new(root,journal,cases,release)
            elif action=="resume":
                run=choose_run(journal,"resume")
                if run:
                    if not run["artifact_sha256"] or checked_run_hash(root,run,release)!=run["artifact_sha256"]:
                        print("Архив не совпадает с начатым прогоном. Восстанови его или начни новый прогон.")
                        continue
                    journal.resume(run)
                    wizard(journal,run)
            elif action=="retest":
                run=choose_run(journal,"retest")
                if run:
                    start_new(root,journal,cases,release,old=run)
            elif action=="export":
                report_command(journal,root,cases,release)
            elif action=="fields":
                run=choose_run(journal,"all")
                if run:
                    edit_public_fields(journal,run)
            elif action in ("native-assisted","native-auto"):
                native_pilot(root,journal,cases,release,"assisted" if action=="native-assisted" else "automated")
            elif action=="journal":
                run=choose_run(journal,"all")
                if run:
                    for key,step in run["steps"].items():
                        print(f'{key}: {label(step["status"])} {step["note"]}')
                    failures=journal.verify_evidence(run)
                    print("Вложения:",len(run["evidence"]),"; повреждены или отсутствуют:",len(failures))
        except (KeyboardInterrupt,EOFError):
            print("\nВыход.")
            return
        except (OSError,ValueError) as e:
            print("Не удалось продолжить:", str(e) if isinstance(e,ValueError) else e.strerror)

def main():
    if sys.version_info<(3,10):
        print("Нужен Python 3.10+.",file=sys.stderr)
        return 2
    p=argparse.ArgumentParser(description="MacInfo QA Toolkit, автономный MVP.")
    p.add_argument("--workspace",type=Path,default=BASE/"Local-QA")
    p.add_argument("command",choices=("menu","doctor","assets","media","report","native-assisted","native-auto"),nargs="?",default="menu")
    p.add_argument("--directory",type=Path,help="Локальная папка файлов релиза для assets.")
    p.add_argument("--route",help="ID маршрута для media.")
    p.add_argument("--verify",action="store_true",help="Пересчитать хеши зарегистрированных носителей.")
    opt=p.parse_args()
    root=opt.workspace.expanduser().resolve()
    try:
        init_root(root)
        cases,release=data()
        with lock_root(root):
            if opt.command=="menu":
                interactive(root,cases,release)
            elif opt.command=="doctor":
                doctor(root)
            elif opt.command=="assets":
                return assets_command(opt.directory or root/"release",root)
            elif opt.command=="media":
                media_command(root,opt.route,opt.verify)
            elif opt.command in ("native-assisted","native-auto"):
                return native_pilot(root,Journal(root),cases,release,
                                    "assisted" if opt.command=="native-assisted" else "automated")
            else:
                report_command(Journal(root),root,cases,release)
    except (ValueError,OSError) as e:
        print("Ошибка Toolkit:",str(e) if isinstance(e,ValueError) else e.strerror,file=sys.stderr)
        return 2
    return 0
if __name__=="__main__":
    raise SystemExit(main())
