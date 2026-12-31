from pathlib import Path
import os
ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("APP_FINANCEIRO_DATA_DIR", ROOT / "data"))
BACKUPS = Path(os.environ.get("APP_FINANCEIRO_BACKUP_DIR", ROOT / "backups"))
DATA.mkdir(parents=True, exist_ok=True)
BACKUPS.mkdir(parents=True, exist_ok=True)
class Config:
    SECRET_KEY = os.environ.get("APP_FINANCEIRO_SECRET_KEY", "local-dev-key-change-before-release")
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + str(DATA / "financeiro.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    BACKUP_DIR = BACKUPS
