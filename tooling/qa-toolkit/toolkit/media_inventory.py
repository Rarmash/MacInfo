"""Offline local media registry: explicit aliases, no directory walk."""
import hashlib
import json
import re
import stat
from pathlib import Path
from .journal import file_hash, write_json

EXT={"rom":("rom","bin"),"boot":("img","dsk","dc42"),"installer":("iso","img","dmg","toast","dsk"),
     "update":("img","dmg","iso","sit","pkg","bin"),"ipsw":("ipsw",)}
CATALOG=Path(__file__).resolve().parents[1]/"data"/"media-catalog.json"

def load(root,catalog_path=None):
    catalog=json.loads(Path(catalog_path or CATALOG).read_text(encoding="utf-8"))
    slots={x["id"] for r in catalog.values() for x in r["items"]}
    vault=Path(root).resolve()/"vault"
    map_file=vault/"media-map.json"
    if any(p.resolve()!=p for p in (vault,vault/"media",map_file)):
        raise ValueError("Ссылки на папку носителей или реестр не поддерживаются.")
    entries=json.loads(map_file.read_text(encoding="utf-8")) if map_file.exists() else {}
    if not isinstance(entries,dict):
        raise ValueError("Неверный формат локального реестра.")
    for key,item in entries.items():
        if key not in slots or not isinstance(item,dict) or not re.fullmatch(r"[a-f0-9]{64}",str(item.get("sha256"))):
            raise ValueError("Неверная запись в локальном реестре.")
        alias(vault/"media",item.get("relative"),False)
    return catalog,slots,vault,map_file,entries

def alias(root,relative,validate_file=True):
    if (not isinstance(relative,str) or not relative or "\\" in relative or ":" in relative or
        any(x in (".","..","") for x in relative.split("/")) or any(ord(c)<32 for c in relative)):
        raise ValueError("Укажи относительный путь внутри vault/media.")
    p=root/relative
    if validate_file and p.resolve()!=p:
        raise ValueError("Символьные ссылки для носителей не поддерживаются.")
    return p

def register(root,media_id,relative_path,*,catalog_path=None):
    _,slots,vault,map_file,entries=load(root,catalog_path)
    if media_id not in slots:
        raise ValueError("Неизвестный ID носителя.")
    p=alias(vault/"media",relative_path)
    if not p.is_file() or p.stat().st_size==0:
        raise ValueError("В выбранной папке нет непустого обычного файла.")
    # Shared known ROM aliases are intentional; avoid accidentally assigning one
    # file to two distinct slots without first giving it a distinct copy/name.
    if any(k!=media_id and v["relative"]==relative_path for k,v in entries.items()):
        raise ValueError("Этот файл уже зарегистрирован под другим ID.")
    entries[media_id]={"relative":relative_path,"sha256":file_hash(p)}
    write_json(map_file,entries)
    return {"media_id":media_id,"status":"registered"}

def inventory(root,route=None,*,verify=False,catalog_path=None):
    catalog,_,vault,_,entries=load(root,catalog_path)
    if route is not None and route not in catalog:
        raise ValueError("Неизвестный ID маршрута.")
    results={}; cache={}
    for key in ([route] if route else catalog):
        spec=catalog[key]
        items=[]
        for item in spec["items"]:
            ident=item["id"]
            if ident not in cache:
                entry=entries.get(ident); status="missing"
                try:
                    names=[entry["relative"]] if entry else [f'{ident}.{ext}' for ext in EXT[item["kind"]]]
                    options=[p for name in names if (p:=alias(vault/"media",name)).exists()]
                    if len(options)>1 or (options and (not options[0].is_file() or options[0].stat().st_size==0)):
                        status="conflict"
                    elif options:
                        status=("unregistered" if not entry else
                                "present" if not verify else
                                "verified" if file_hash(options[0])==entry["sha256"] else "conflict")
                except (ValueError,OSError,RuntimeError):
                    status="conflict"
                cache[ident]=status
            items.append({**item,"status":cache[ident]})
        required={i["status"] for i in items if i["required"]}
        status=next((x for x in ("conflict","missing","unregistered","present","verified") if x in required),"not-required")
        results[key]={"label":spec["label"],"status":status,"items":items}
    return {"schema_version":1,"routes":results}
