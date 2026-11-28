#!/usr/bin/env python3
"""Экспорт моделей HahGps из панели EXODUS(OS) в репозиторий (models/).

Забирает с панели каталог моделей сервера, оставляет только ключи `hahgps_*`
и раскладывает их в репозиторий так, чтобы по этой папке можно было полностью
восстановить каталог:

    models/manifest.json          — карточки моделей (все поля панели)
    models/<ключ>/model.json      — геометрия (как её отдаёт панель)
    models/<ключ>/textures/*.png  — текстуры модели
    models/README.md              — что это и как восстановить

Запуск (нужна живая сессия панели в session.pkl и SOCKS-прокси на этом хосте):

    python3 models/export.py                 # выгрузить в models/
    python3 models/export.py --check         # только сравнить с репозиторием
    python3 models/export.py --restore       # залить модели из models/ обратно в панель

Источник сессии — `~/.local/share/vmodels-panel/session.pkl` (pickle с
requests.Session после входа в панель). Прокси — `socks5h://127.0.0.1:2080`:
прямой HTTPS к панели с этого хоста не ходит.
"""
from __future__ import annotations

import argparse
import json
import pickle
import re
import sys
import time
import zipfile
from pathlib import Path

import requests

BASE = "https://vedamirs-support.ru"
PROXY = {"http": "socks5h://127.0.0.1:2080", "https": "socks5h://127.0.0.1:2080"}
HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SESSION = Path.home() / ".local/share/vmodels-panel/session.pkl"
PREFIX = "hahgps_"


def session() -> requests.Session:
    s = pickle.loads(SESSION.read_bytes())
    s.proxies = PROXY
    s.headers["User-Agent"] = "Mozilla/5.0"
    return s


def boot(s: requests.Session, server: int) -> tuple[dict, dict]:
    r = s.get(f"{BASE}/minecraft/vmodels/?server={server}", timeout=90)
    r.raise_for_status()
    m = re.search(r'<script id="mcVModelBoot" type="application/json">(.*?)</script>', r.text, re.S)
    if not m:
        raise SystemExit("панель не отдала каталог (сессия истекла?)")
    data = json.loads(m.group(1))
    return data, {"html": r.text}


def csrf(html: str) -> str:
    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    if not m:
        raise SystemExit("на странице панели нет csrf-токена")
    return m.group(1)


def pack_zip(s: requests.Session, info: dict) -> zipfile.ZipFile:
    r = s.get(info["url"], timeout=300)
    r.raise_for_status()
    tmp = Path("/home/dh-s-1/.cache/vmpack-export.zip")
    tmp.write_bytes(r.content)
    return zipfile.ZipFile(tmp)


def model_textures(z: zipfile.ZipFile, model: dict) -> list[str]:
    """Текстуры, на которые реально ссылается геометрия модели."""
    names = set(z.namelist())
    refs = re.findall(r"exodus:item/([A-Za-z0-9_]+)", json.dumps(model.get("textures") or {}))
    out = []
    for tex in dict.fromkeys(refs):
        path = f"assets/exodus/textures/item/{tex}.png"
        if path in names:
            out.append(tex)
    return out


def export(server: int, check: bool) -> int:
    s = session()
    data, page = boot(s, server)
    defs = [d for d in data["defs"] if d["model_key"].startswith(PREFIX)]
    z = pack_zip(s, data["pack"])
    print(f"панель: {data['pack']['models']} моделей в паке, hahgps: {len(defs)}")

    models_dir = HERE          # models/<ключ>/model.json, models/<ключ>/textures/
    manifest = []
    changed = 0
    for d in sorted(defs, key=lambda x: x["model_key"]):
        key = d["model_key"]
        src = z.read(f"assets/exodus/models/item/{key}.json")
        model = json.loads(src)
        texs = model_textures(z, model)
        out = models_dir / key
        (out / "textures").mkdir(parents=True, exist_ok=True)
        model_path = out / "model.json"
        payload = json.dumps(model, ensure_ascii=False, indent=1) + "\n"
        # Сравниваем разобранный JSON, а не текст: панель отдаёт компактную
        # запись, в репозитории она переформатирована с отступами.
        if not model_path.exists() or json.loads(model_path.read_text(encoding="utf-8")) != model:
            changed += 1
            if not check:
                model_path.write_text(payload, encoding="utf-8")
        for tex in texs:
            blob = z.read(f"assets/exodus/textures/item/{tex}.png")
            path = out / "textures" / f"{tex}.png"
            if not path.exists() or path.read_bytes() != blob:
                changed += 1
                if not check:
                    path.write_bytes(blob)
        card = dict(d)
        card.pop("preview", None)          # превью панели — ссылки на её статику
        card["textures"] = texs
        manifest.append(card)

    manifest_path = HERE / "manifest.json"
    payload = json.dumps(manifest, ensure_ascii=False, indent=1) + "\n"
    if not manifest_path.exists() or json.loads(manifest_path.read_text(encoding="utf-8")) != manifest:
        changed += 1
        if not check:
            manifest_path.write_text(payload, encoding="utf-8")

    print(f"{'изменений' if check else 'обновлено'}: {changed}")
    if check and changed:
        return 1
    return 0


def restore(server: int) -> None:
    s = session()
    data, page = boot(s, server)
    token = csrf(page["html"])
    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    s.headers["Referer"] = f"{BASE}/minecraft/vmodels/?server={server}"
    for card in manifest:
        key = card["model_key"]
        model_path = HERE / "models" / key / "model.json"
        tex_paths = [HERE / "models" / key / "textures" / f"{t}.png" for t in card["textures"]]
        missing = [str(p) for p in tex_paths if not p.exists()]
        if missing:
            print(f"  {key}: нет текстур {missing}")
            continue
        offset = card.get("offset") or [0, 0, 0]
        hit = card.get("hitbox_offset") or [0, 0, 0]
        rot = card.get("hitbox_rotate") or [0, 0, 0]
        form = {
            "csrfmiddlewaretoken": token, "server": str(server), "action": "save",
            "name": card.get("name") or key, "model_key": key,
            "display_item": card["display_item"],
            "custom_model_data": str(card["custom_model_data"]),
            "allowed_faces": card.get("allowed_faces") or ["FLOOR"],
            "rotate_to_face": "1" if card.get("rotate_to_face") else "0",
            "offset_x": f"{offset[0]}", "offset_y": f"{offset[1]}", "offset_z": f"{offset[2]}",
            "hitbox_ox": f"{hit[0]}", "hitbox_oy": f"{hit[1]}", "hitbox_oz": f"{hit[2]}",
            "hitbox_yaw": f"{rot[0]}", "hitbox_pitch": f"{rot[1]}", "hitbox_roll": f"{rot[2]}",
            "collision": "1" if card.get("collision") else "0",
            "sit_points": json.dumps(card.get("sit_points") or []),
        }
        files = [("source", (f"{key}.json", model_path.read_bytes(), "application/json"))]
        for p in tex_paths:
            files.append(("textures", (p.name, p.read_bytes(), "image/png")))
        r = s.post(f"{BASE}/minecraft/vmodels/save/?server={server}", data=form, files=files, timeout=120)
        ok = r.status_code in (200, 302) and f"model={key}" in r.url
        print(f"  {'OK  ' if ok else 'FAIL'} {key}")
        time.sleep(0.4)


def main() -> int:
    ap = argparse.ArgumentParser(description="Модели HahGps: экспорт из панели и восстановление")
    ap.add_argument("--server", type=int, default=1, help="1 — BUILD, 2 — DEV")
    ap.add_argument("--check", action="store_true", help="не писать, только сверить с models/")
    ap.add_argument("--restore", action="store_true", help="залить models/ обратно в панель")
    args = ap.parse_args()
    if args.restore:
        restore(args.server)
        return 0
    return export(args.server, args.check)


if __name__ == "__main__":
    sys.exit(main())
