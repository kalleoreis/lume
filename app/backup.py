from pathlib import Path
from datetime import datetime
import sqlite3, zipfile, json
from flask import current_app
from .models import Setting
def folder():
    s=Setting.query.filter_by(key="backup_folder").first()
    p=Path(s.value if s else current_app.config["BACKUP_DIR"]).expanduser()
    p.mkdir(parents=True,exist_ok=True); return p
def create():
    uri=current_app.config["SQLALCHEMY_DATABASE_URI"]
    source_path=Path(uri.replace("sqlite:///","",1))
    if not source_path.exists(): raise FileNotFoundError("Banco ainda não existe.")
    name="AppFinanceiro_backup_"+datetime.now().strftime("%Y%m%d_%H%M%S")+".zip"
    target=folder()/name; tmp=target.with_suffix(".tmpdb")
    src=sqlite3.connect(str(source_path)); dst=sqlite3.connect(str(tmp))
    try: src.backup(dst)
    finally: dst.close(); src.close()
    try:
        with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED) as z:
            z.write(tmp,"financeiro.db")
            z.writestr("info.json",json.dumps({"app":"App Financeiro","version":"0.1","created":datetime.now().isoformat()}))
    finally: tmp.unlink(missing_ok=True)
    return target
def backups():
    return sorted(folder().glob("AppFinanceiro_backup_*.zip"),reverse=True)
def restore(path):
    with zipfile.ZipFile(path) as z:
        if "financeiro.db" not in z.namelist(): raise ValueError("Backup inválido.")
        data=z.read("financeiro.db")
    mem=sqlite3.connect(":memory:")
    try:
        mem.deserialize(data)
        if mem.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise ValueError("Banco do backup corrompido.")
    finally: mem.close()
    dbpath=Path(current_app.config["SQLALCHEMY_DATABASE_URI"].replace("sqlite:///","",1))
    tmp=dbpath.with_suffix(".restore")
    tmp.write_bytes(data)
    check=sqlite3.connect(str(tmp))
    try:
        if check.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise ValueError("Restauração inválida.")
    finally: check.close()
    tmp.replace(dbpath)
