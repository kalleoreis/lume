from pathlib import Path
import os
ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("APP_FINANCEIRO_DATA_DIR", ROOT / "data"))
BACKUPS = Path(os.environ.get("APP_FINANCEIRO_BACKUP_DIR", ROOT / "backups"))
DATA.mkdir(parents=True, exist_ok=True)
BACKUPS.mkdir(parents=True, exist_ok=True)
def _secret_key():
    # Chave de sessão própria de cada instalação: gerada na primeira
    # abertura e guardada em data/ (fora do GitHub), nunca no código.
    env = os.environ.get("APP_FINANCEIRO_SECRET_KEY")
    if env:
        return env
    key_file = DATA / ".secret_key"
    if key_file.exists():
        return key_file.read_text().strip()
    import secrets
    key = secrets.token_hex(32)
    key_file.write_text(key)
    return key

class Config:
    SECRET_KEY = _secret_key()
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + str(DATA / "financeiro.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    BACKUP_DIR = BACKUPS
