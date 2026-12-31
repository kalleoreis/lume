from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config
db = SQLAlchemy()
def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config: app.config.update(test_config)
    db.init_app(app)
    from .routes import bp
    app.register_blueprint(bp)
    with app.app_context():
        from .models import User, Setting, CreditCard
        db.create_all()
        for k,v in {"theme":"dark","backup_folder":str(Config.BACKUP_DIR),"daily_backup":"1","last_backup":""}.items():
            if not Setting.query.filter_by(key=k).first():
                db.session.add(Setting(key=k,value=v))
        if not CreditCard.query.first():
            db.session.add(CreditCard(name="Ourocard",brand="Visa",last_four="9007",limit_cents=1590000,closing_day=31,due_day=7))
        db.session.commit()
    return app
