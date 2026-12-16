"""One atomic local JSON document per attempt; no server or database."""
import hashlib
import json
import os
import re
import stat
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

OUTCOMES=("passed","failed","blocked","untested","na")
AXES=("build","static","launch","functional","stability","physical")
MODES=("emulator","virtual","translated","physical")
SHA=re.compile(r"[0-9a-f]{64}")
RUN_ID=re.compile(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}")
STEPS={
 "prepare":("static","Сверь точную версию, перенос и вилки/Finder-метаданные где применимо; не запускай из ZIP."),
 "finder":("launch","Запусти из Finder. Проверь первое окно, About, активацию и повторный запуск; на OS X/macOS также Dock и Apple Events, если применимо."),
 "fields":("functional","Открой Overview и остальные разделы. Сравни OS/RAM/CPU с независимым источником."),
 "export":("functional","Проверь refresh, Copy Value и обе сводки. Для System 1.0/1.1 проверь длинную сводку после Quit с записываемого загрузочного диска."),
 "quit":("launch","Выйди из приложения. Проверь Finder и завершение процесса, если применимо."),
 "repeat":("stability","Для нагрузки укажи длительность, число повторов и отклонения; без нагрузки оставь «не проверено»."),
 "hardware":("physical","Отметь проверенные реальные устройства/носители; шаг недоступен для виртуальной и переведённой среды."),
}

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def file_hash(p):
    with p.open("rb") as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024**2),b""):
            h.update(block)
    return h.hexdigest()

def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".save-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(value,f,ensure_ascii=False,indent=2)
            f.write("\n"); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)

def merge_status(values):
    keys=set(values)-{"na"}
    return next((s for s in ("failed","blocked","untested","passed") if s in keys),"na")

def axes(run):
    result={}
    for axis in AXES:
        linked=[s["status"] for s in run["steps"].values() if s["axis"]==axis]
        result[axis]=merge_status(linked) if linked else ("na" if axis=="physical" and run["mode"]!="physical" else "untested")
    return result

def outcome(run):
    if run["state"]!="finished":
        return "interrupted" if run["state"]=="paused" else "in_progress"
    category=set(axes(run).values())-{"na"}
    steps={step["status"] for step in run["steps"].values()}
    if "failed" in category:
        return "failed"
    if "blocked" in category:
        return "blocked"
    if "untested" in category:
        return "partially_tested" if "passed" in steps or "passed" in category else "untested"
    return "passed" if "passed" in category else "na"

class Journal:
    def __init__(self,root):
        self.runs=Path(root).resolve()/"runs"

    def path(self,ident):
        if not RUN_ID.fullmatch(ident):
            raise ValueError("Недопустимый ID прогона.")
        path=self.runs/ident/"run.json"
        if path.resolve()!=path:
            raise ValueError("Журнал не поддерживает символьные ссылки.")
        return path

    def read(self,ident):
        data=json.loads(self.path(ident).read_text(encoding="utf-8"))
        try:
            if (not isinstance(data,dict) or data["schema"]!=1 or data["id"]!=ident or
                data["mode"] not in MODES or data["state"] not in ("active","paused","finished") or
                not all(isinstance(data[k],str) for k in ("artifact","profile")) or
                not isinstance(data["case"]["environment_id"],str) or not isinstance(data["facts"],dict) or
                not all(isinstance(k,str) and isinstance(v,str) for k,v in data["facts"].items()) or
                (data["retest_of"] is not None and not RUN_ID.fullmatch(data["retest_of"])) or
                (data["artifact_sha256"] is not None and not SHA.fullmatch(data["artifact_sha256"])) or
                not all(isinstance(data[k],list) for k in ("events","evidence")) or
                not all(isinstance(x,dict) for x in data["evidence"])):
                raise ValueError()
            expected={k for k in STEPS if k!="hardware" or data["mode"]=="physical"}
            if set(data["steps"])!=expected:
                raise ValueError()
            for k,step in data["steps"].items():
                if (step["axis"]!=STEPS[k][0] or step["status"] not in OUTCOMES or
                    type(step["answered"]) is not bool or not isinstance(step["note"],str) or
                    (not step["answered"] and (step["status"]!="untested" or data["state"]=="finished")) or
                    (step["status"]=="passed" and not data["artifact_sha256"])):
                    raise ValueError()
            for item in data["evidence"]:
                if (not isinstance(item.get("file"),str) or not isinstance(item.get("sha256"),str) or
                    not SHA.fullmatch(item["sha256"]) or type(item.get("bytes")) is not int or
                    not 0<=item["bytes"]<=16*1024**2):
                    raise ValueError()
        except (ValueError,TypeError,KeyError,AttributeError):
            raise ValueError(f"Повреждён журнал {ident}; оригинал не заменён.") from None
        return data

    def save(self,run):
        path=self.path(run["id"])
        if path.exists() and self.read(run["id"])["state"]=="finished":
            raise ValueError("Завершённый прогон нельзя перезаписать.")
        write_json(path,run)

    def list(self):
        return [self.read(x.parent.name) for x in sorted(self.runs.glob("*/run.json"),reverse=True) if RUN_ID.fullmatch(x.parent.name)]

    def event(self,run,name,**detail):
        run["events"].append({"at":now(),"event":name,**detail})
        self.save(run)

    def create(self,case,profile,artifact,sha,mode,facts,retest_of=None):
        if mode not in MODES or (sha is not None and not SHA.fullmatch(sha)):
            raise ValueError("Некорректный режим или SHA-256.")
        ident=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+uuid.uuid4().hex[:8]
        self.path(ident).parent.mkdir(parents=True,exist_ok=False,mode=0o700)
        run={"schema":1,"id":ident,"created":now(),"case":dict(case),"profile":profile,
             "artifact":artifact,"artifact_sha256":sha,"mode":mode,"facts":facts,"retest_of":retest_of,
             "state":"active","steps":{k:{"axis":axis,"status":"untested","answered":False,"note":""}
                                      for k,(axis,_) in STEPS.items() if k!="hardware" or mode=="physical"},
             "events":[],"evidence":[]}
        self.event(run,"create")
        return run

    def mark(self,run,key,status,note="",*,source="operator"):
        if source not in ("operator","automatic") or run["state"]!="active" or key not in run["steps"] or status not in OUTCOMES or run["steps"][key]["answered"]:
            raise ValueError("Недопустимый или ранее записанный шаг.")
        if status=="passed" and not run["artifact_sha256"]:
            raise ValueError("Шаг нельзя зачесть без SHA-256 артефакта.")
        if status in ("failed","blocked") and not note.strip():
            raise ValueError("Для ошибки или блокера нужна короткая причина.")
        run["steps"][key].update(status=status,answered=True,note=note.strip(),at=now(),source=source)
        self.event(run,"step",step=key,status=status,source=source)

    def pause(self,run):
        if run["state"]!="active":
            raise ValueError("Прогон не активен.")
        run["state"]="paused"; self.event(run,"pause")

    def resume(self,run):
        if run["state"]=="finished":
            raise ValueError("Завершённый прогон не перезаписывается.")
        run["state"]="active"; self.event(run,"resume")

    def finish(self,run):
        if run["state"]!="active" or any(not s["answered"] for s in run["steps"].values()):
            raise ValueError("Остались шаги без отметки.")
        run["state"]="finished"; self.event(run,"finish")

    def attach(self,run,path):
        if run["state"]!="active":
            raise ValueError("Прикрепить файл можно только к активному прогону.")
        path=Path(path).expanduser()
        ext=path.suffix.lower()
        if ext not in (".png",".txt",".log") or not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError("Принимаются только обычные файлы PNG, TXT и LOG.")
        with path.open("rb") as f:
            contents=f.read(16*1024**2+1)
        if len(contents)>16*1024**2:
            raise ValueError("Лимит вложения 16 МиБ.")
        if ext==".png":
            if not contents.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError("Нужен PNG.")
        else:
            try: contents.decode("utf-8")
            except UnicodeDecodeError as e: raise ValueError("Лог должен быть текстом UTF-8.") from e
            if b"\x00" in contents:
                raise ValueError("В текстовом файле найдены бинарные данные.")
        folder=self.path(run["id"]).parent/"evidence"
        if folder.is_symlink():
            raise ValueError("Ссылка вместо каталога вложений.")
        folder.mkdir(exist_ok=True,mode=0o700)
        name=uuid.uuid4().hex[:12]+ext
        with (folder/name).open("xb") as f:
            f.write(contents)
        run["evidence"].append({"file":f"evidence/{name}","sha256":hashlib.sha256(contents).hexdigest(),"bytes":len(contents)})
        self.event(run,"attach",kind=ext)

    def verify_evidence(self,run):
        folder=self.path(run["id"]).parent
        invalid=[]
        for item in run["evidence"]:
            ref=item.get("file","")
            if not re.fullmatch(r"evidence/[0-9a-f]{12}\.(?:png|txt|log)",ref):
                invalid.append("invalid"); continue
            path=folder/ref
            try:
                if path.resolve()!=path or not path.is_file() or path.stat().st_size!=item["bytes"] or file_hash(path)!=item["sha256"]:
                    invalid.append(ref)
            except (OSError,ValueError,RuntimeError):
                invalid.append(ref)
        return invalid
