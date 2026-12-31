import uuid
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config
db = SQLAlchemy()
def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["BOOT_ID"]=uuid.uuid4().hex
    if test_config: app.config.update(test_config)
    db.init_app(app)
    from .routes import bp
    app.register_blueprint(bp)
    with app.app_context():
        from .models import User, Setting, CreditCard
        db.create_all()
        _migrate_pocket_parent_optional()
        _migrate_pocket_institution()
        for k,v in {"theme":"dark","backup_folder":str(Config.BACKUP_DIR),"daily_backup":"1","last_backup":""}.items():
            if not Setting.query.filter_by(key=k).first():
                db.session.add(Setting(key=k,value=v))
        if not CreditCard.query.first():
            db.session.add(CreditCard(name="Ourocard",brand="Visa",last_four="9007",limit_cents=1590000,closing_day=31,due_day=7))
        db.session.commit()
    return app

def _migrate_pocket_parent_optional():
    """Bancos antigos exigiam conta vinculada na Caixinha; torna o vínculo opcional."""
    if db.engine.dialect.name != "sqlite":
        return
    with db.engine.connect() as conn:
        cols = conn.exec_driver_sql("PRAGMA table_info(savings_pocket)").fetchall()
        parent = next((c for c in cols if c[1] == "parent_account_id"), None)
        if not parent or not parent[3]:  # já é opcional
            return
        conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
        conn.exec_driver_sql("PRAGMA legacy_alter_table=ON")
        conn.exec_driver_sql("ALTER TABLE savings_pocket RENAME TO savings_pocket_old")
        conn.exec_driver_sql(
            "CREATE TABLE savings_pocket ("
            "id INTEGER NOT NULL PRIMARY KEY, name VARCHAR(100) NOT NULL, "
            "parent_account_id INTEGER REFERENCES account(id), "
            "opening_balance_cents INTEGER NOT NULL, annual_cdi_percent NUMERIC(8,4) NOT NULL, "
            "cdi_multiplier NUMERIC(5,2) NOT NULL, active BOOLEAN NOT NULL, "
            "notes TEXT, created_at DATETIME NOT NULL)"
        )
        conn.exec_driver_sql(
            "INSERT INTO savings_pocket (id,name,parent_account_id,opening_balance_cents,"
            "annual_cdi_percent,cdi_multiplier,active,notes,created_at) "
            "SELECT id,name,parent_account_id,opening_balance_cents,annual_cdi_percent,"
            "cdi_multiplier,active,notes,created_at FROM savings_pocket_old"
        )
        conn.exec_driver_sql("DROP TABLE savings_pocket_old")
        conn.commit()
        conn.exec_driver_sql("PRAGMA foreign_keys=ON")


def _migrate_pocket_institution():
    """Adiciona a instituição da Caixinha; as existentes eram do Mercado Pago."""
    if db.engine.dialect.name != "sqlite":
        return
    with db.engine.connect() as conn:
        cols = [c[1] for c in conn.exec_driver_sql("PRAGMA table_info(savings_pocket)").fetchall()]
        if cols and "institution" not in cols:
            conn.exec_driver_sql(
                "ALTER TABLE savings_pocket ADD COLUMN institution VARCHAR(80) "
                "NOT NULL DEFAULT 'Mercado Pago'"
            )
            conn.commit()
