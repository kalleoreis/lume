from pathlib import Path
from datetime import date, datetime
from functools import wraps
from flask import Blueprint,render_template,request,redirect,url_for,flash,session,current_app
from werkzeug.utils import secure_filename
from . import db
from .models import User,Account,Setting,Category,Transaction,CreditCard,CardPurchase,CardInstallment,CardPayment,SavingsPocket,PocketMovement
from .finance import to_cents,brl,account_balances,pocket_balance,estimated_yield_cents
from .backup import create,backups,restore,folder
from .cdi import update_cdi

bp=Blueprint("main",__name__)
TYPES={"checking":"Conta Corrente","digital":"Conta Digital","savings":"Caixinha · Reserva","wallet":"Carteira · Dinheiro"}
METHODS={"pix":"PIX","debit":"Cartão de Débito","cash":"Dinheiro","transfer":"Transferência Bancária","boleto":"Boleto","other":"Outro"}
DEFAULT_CATEGORIES=[
("Salário","income"),("Renda extra","income"),("Investimentos e rendimentos","income"),("Reembolso","income"),("Outras receitas","income"),
("Moradia","expense"),("Alimentação","expense"),("Transporte","expense"),("Saúde","expense"),("Educação","expense"),("Lazer","expense"),("Compras","expense"),("Contas e serviços","expense"),("Impostos e taxas","expense"),("Outras despesas","expense")]

def val(k,d=""):
    x=Setting.query.filter_by(key=k).first(); return x.value if x else d
def setval(k,v):
    x=Setting.query.filter_by(key=k).first()
    if x: x.value=str(v)
    else: db.session.add(Setting(key=k,value=str(v)))
    db.session.commit()
def auth(): return bool(session.get("uid")) and session.get("boot_id")==current_app.config.get("BOOT_ID")
def start_session(user):
    session.clear(); session["uid"]=user.id; session["boot_id"]=current_app.config.get("BOOT_ID"); session["welcome_name"]=user.username
def protected(fn):
    @wraps(fn)
    def w(*a,**kw):
        if not auth(): return redirect(url_for("main.login"))
        return fn(*a,**kw)
    return w

@bp.app_context_processor
def globals_(): return {"theme":val("theme","dark"),"types":TYPES,"methods":METHODS,"money":brl,"authenticated":auth()}
@bp.route("/")
def index():
    if not User.query.first(): return redirect(url_for("main.setup"))
    return redirect(url_for("main.dashboard" if auth() else "main.login"))
@bp.route("/setup",methods=["GET","POST"])
def setup():
    if User.query.first(): return redirect(url_for("main.login"))
    if request.method=="POST":
        u=request.form.get("username","").strip()
        if not u: flash("Informe o seu nome.","error")
        else:
            user=User(username=u,password_hash=""); db.session.add(user); db.session.commit()
            start_session(user); return redirect(url_for("main.dashboard"))
    return render_template("setup.html")
@bp.route("/login",methods=["GET","POST"])
def login():
    if auth(): return redirect(url_for("main.dashboard"))
    if not User.query.first(): return redirect(url_for("main.setup"))
    if request.method=="POST":
        nome=request.form.get("username","").strip().casefold()
        user=next((u for u in User.query.all() if u.username.casefold()==nome),None)
        if user:
            start_session(user); return redirect(url_for("main.dashboard"))
        flash("Nome não encontrado. Use o mesmo nome do primeiro acesso.","error")
    return render_template("login.html",users=User.query.order_by(User.username).all())

@bp.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        nome=request.form.get("username","").strip()
        if not nome:
            flash("Informe o nome do novo usuário.","error")
        elif any(u.username.casefold()==nome.casefold() for u in User.query.all()):
            flash("Já existe um usuário com esse nome. Selecione-o na aba Entrar.","error")
        else:
            user=User(username=nome,password_hash=""); db.session.add(user); db.session.commit()
            start_session(user); return redirect(url_for("main.dashboard"))
    return render_template("register.html")
@bp.post("/logout")
@protected
def logout(): session.clear(); return redirect(url_for("main.login"))

def pocket_balances():
    result={}
    for pocket in SavingsPocket.query.all():
        result[pocket.id]=pocket_balance(pocket,pocket.movements)
    return result

def apply_pocket_cash_effects(balances):
    for movement in PocketMovement.query.all():
        pocket=movement.pocket
        if pocket.parent_account_id not in balances: continue
        if movement.kind=="deposit":
            balances[pocket.parent_account_id]-=movement.amount_cents
        elif movement.kind=="withdrawal":
            balances[pocket.parent_account_id]+=movement.amount_cents
    return balances

@bp.route("/dashboard")
@protected
def dashboard():
    accounts=Account.query.filter_by(active=True).order_by(Account.name).all()
    txs=Transaction.query.order_by(Transaction.occurred_on,Transaction.id).all()
    balances=apply_pocket_cash_effects(account_balances(accounts,txs))
    pb=pocket_balances()
    total=sum(balances.values())+sum(pb.values())
    today=date.today()
    month=[t for t in txs if t.occurred_on.year==today.year and t.occurred_on.month==today.month]
    income=sum(t.amount_cents for t in month if t.kind=="income")
    income+=sum(m.amount_cents for m in PocketMovement.query.filter_by(kind="yield_real").all()
                if m.occurred_on.year==today.year and m.occurred_on.month==today.month)
    expense=sum(t.amount_cents for t in month if t.kind=="expense")
    expense+=sum(i.amount_cents for i in CardInstallment.query.filter_by(due_month=date(today.year,today.month,1)).all())
    return render_template("dashboard.html",welcome_name=session.pop("welcome_name",None),accounts=accounts,balances=balances,pocket_total=brl(sum(pb.values())),total=brl(total),
        tx_count=len(txs),income=brl(income),expense=brl(expense),month_net=brl(income-expense))
@bp.route("/accounts")
@protected
def accounts():
    all_accounts=Account.query.order_by(Account.active.desc(),Account.name).all()
    balances=apply_pocket_cash_effects(account_balances(all_accounts,Transaction.query.all()))
    return render_template("accounts.html",accounts=all_accounts,balances=balances)
@bp.route("/accounts/new",methods=["GET","POST"])
@bp.route("/accounts/<int:aid>/edit",methods=["GET","POST"])
@protected
def account_form(aid=None):
    a=Account.query.get_or_404(aid) if aid else None
    if request.method=="POST":
        name=request.form.get("name","").strip(); typ=request.form.get("account_type","")
        if not name: flash("Informe o nome da conta.","error")
        elif typ not in TYPES: flash("Tipo de conta inválido.","error")
        else:
            try:
                raw_balance=request.form.get("balance","").strip()
                cents=0 if raw_balance in ("","0","0,00","0.00") else to_cents(raw_balance)
                if a:
                    a.name=name; a.institution=request.form.get("institution","").strip(); a.account_type=typ
                    a.notes=request.form.get("notes","")
                    # Saldo Inicial só pode ser alterado se ainda não houver movimentações nessa conta.
                    if not Transaction.query.filter((Transaction.account_id==a.id)|(Transaction.destination_account_id==a.id)).first():
                        a.balance_cents=cents
                else:
                    db.session.add(Account(name=name,institution=request.form.get("institution","").strip(),account_type=typ,balance_cents=cents,notes=request.form.get("notes","")))
                db.session.commit(); flash("Conta salva.","success"); return redirect(url_for("main.accounts"))
            except ValueError as e: flash(str(e),"error")
    return render_template("account_form.html",a=a)
@bp.post("/accounts/<int:aid>/toggle")
@protected
def toggle(aid):
    a=Account.query.get_or_404(aid); a.active=not a.active; db.session.commit()
    return redirect(url_for("main.accounts"))

@bp.route("/transactions")
@protected
def transactions():
    query=Transaction.query.filter(Transaction.kind.in_(["income","expense","transfer"])).order_by(Transaction.occurred_on.desc(),Transaction.id.desc())
    kind=request.args.get("kind","")
    if kind in ("income","expense","transfer"): query=query.filter_by(kind=kind)
    return render_template("transactions.html",items=query.limit(500).all(),selected_kind=kind)
@bp.route("/transactions/new",methods=["GET","POST"])
@bp.route("/transactions/<int:tid>/edit",methods=["GET","POST"])
@protected
def transaction_form(tid=None):
    t=Transaction.query.get_or_404(tid) if tid else None
    accounts=Account.query.filter_by(active=True).order_by(Account.name).all()
    categories=Category.query.filter_by(active=True).order_by(Category.name).all()
    if request.method=="POST":
        kind=request.form.get("kind","")
        description=request.form.get("description","").strip()
        try:
            amount=to_cents(request.form.get("amount",""))
            occurred=date.fromisoformat(request.form.get("occurred_on",""))
            aid=int(request.form.get("account_id","0"))
            account=Account.query.filter_by(id=aid,active=True).first()
            dest_id=None; cat_id=None
            if kind not in ("income","expense","transfer"): raise ValueError("Tipo de movimentação inválido.")
            if not description: raise ValueError("Informe uma descrição.")
            if not account: raise ValueError("Selecione uma conta ativa.")
            if kind=="transfer":
                dest_id=int(request.form.get("destination_account_id","0"))
                dest=Account.query.filter_by(id=dest_id,active=True).first()
                if not dest or dest.id==account.id: raise ValueError("Escolha uma conta de destino diferente da origem.")
            else:
                cat_id=int(request.form.get("category_id","0"))
                cat=Category.query.filter_by(id=cat_id,active=True).first()
                if not cat or (cat.kind not in (kind,"both")): raise ValueError("Selecione uma categoria válida para esse lançamento.")
            method=request.form.get("payment_method","")
            if kind=="expense" and method not in METHODS: raise ValueError("Selecione uma forma de pagamento válida.")
            if kind!="expense": method=""
            if not t: t=Transaction(); db.session.add(t)
            t.kind=kind; t.amount_cents=amount; t.description=description; t.occurred_on=occurred
            t.account_id=account.id; t.destination_account_id=dest_id; t.category_id=cat_id
            t.payment_method=method; t.notes=request.form.get("notes","").strip()
            db.session.commit(); flash("Movimentação salva.","success"); return redirect(url_for("main.transactions"))
        except (ValueError,TypeError) as e:
            db.session.rollback(); flash(str(e) or "Confira os dados informados.","error")
    return render_template("transaction_form.html",t=t,accounts=accounts,categories=categories,today=date.today().isoformat())
@bp.post("/transactions/<int:tid>/delete")
@protected
def transaction_delete(tid):
    t=Transaction.query.get_or_404(tid); db.session.delete(t); db.session.commit()
    flash("Movimentação excluída. Os saldos foram recalculados.","success")
    return redirect(url_for("main.transactions"))

@bp.route("/categories",methods=["GET","POST"])
@protected
def categories():
    if request.method=="POST":
        name=request.form.get("name","").strip(); kind=request.form.get("kind","")
        if not name or kind not in ("income","expense","both"): flash("Informe nome e tipo válidos.","error")
        elif Category.query.filter_by(name=name).first(): flash("Já existe uma categoria com esse nome.","error")
        else: db.session.add(Category(name=name,kind=kind)); db.session.commit(); flash("Categoria criada.","success")
        return redirect(url_for("main.categories"))
    return render_template("categories.html",items=Category.query.order_by(Category.active.desc(),Category.name).all())
@bp.post("/categories/<int:cid>/toggle")
@protected
def category_toggle(cid):
    c=Category.query.get_or_404(cid); c.active=not c.active; db.session.commit()
    return redirect(url_for("main.categories"))

@bp.route("/settings",methods=["GET","POST"])
@protected
def settings():
    if request.method=="POST":
        theme=request.form.get("theme","dark"); setval("theme",theme if theme in ("dark","light") else "dark")
        path=request.form.get("backup_folder","").strip()
        try:
            Path(path).expanduser().mkdir(parents=True,exist_ok=True); setval("backup_folder",str(Path(path).expanduser().resolve()))
        except OSError: flash("Não foi possível acessar a pasta informada.","error"); return redirect(url_for("main.settings"))
        setval("daily_backup","1" if request.form.get("daily") else "0")
        flash("Configurações salvas.","success"); return redirect(url_for("main.settings"))
    return render_template("settings.html",backup_folder=val("backup_folder"),daily=val("daily_backup","1")=="1")
@bp.route("/backups")
@protected
def backup_list(): return render_template("backups.html",items=backups())
@bp.post("/backups/create")
@protected
def backup_create():
    try: p=create(); flash("Backup criado: "+p.name,"success")
    except Exception as e: flash("Falha ao criar backup: "+str(e),"error")
    return redirect(url_for("main.backup_list"))
@bp.post("/backups/restore/<filename>")
@protected
def backup_restore(filename):
    p=folder()/secure_filename(filename)
    try:
        create(); restore(p); session.clear()
        flash("Backup restaurado. Entre novamente.","success"); return redirect(url_for("main.login"))
    except Exception as e: flash("Falha ao restaurar: "+str(e),"error")
    return redirect(url_for("main.backup_list"))


def month_date(y,m):
    return date(y,m,1)

def invoice_totals(card_id, month):
    installments=CardInstallment.query.join(CardPurchase).filter(
        CardPurchase.card_id==card_id,CardInstallment.due_month==month).all()
    total=sum(i.amount_cents for i in installments)
    paid=sum(p.amount_cents for p in CardPayment.query.filter_by(card_id=card_id,invoice_month=month).all())
    return total,paid,max(0,total-paid)

@bp.route("/cards")
@protected
def cards():
    items=CreditCard.query.order_by(CreditCard.active.desc(),CreditCard.name).all()
    current=date.today().replace(day=1)
    summary={}
    for c in items:
        outstanding=sum(invoice_totals(c.id, m)[2] for m in sorted({i.due_month for i in CardInstallment.query.join(CardPurchase).filter(CardPurchase.card_id==c.id).all()}))
        summary[c.id]={"outstanding":outstanding,"available":max(0,c.limit_cents-outstanding)}
    return render_template("cards.html",items=items,summary=summary)

@bp.route("/cards/new",methods=["GET","POST"])
@bp.route("/cards/<int:cid>/edit",methods=["GET","POST"])
@protected
def card_form(cid=None):
    c=CreditCard.query.get_or_404(cid) if cid else None
    if request.method=="POST":
        name=request.form.get("name","").strip()
        last=request.form.get("last_four","").strip()
        try:
            limit=to_cents(request.form.get("limit",""))
            closing=int(request.form.get("closing_day","31")); due=int(request.form.get("due_day","7"))
            if not name or len(last)!=4 or not last.isdigit(): raise ValueError("Informe o nome do cartão e os quatro últimos dígitos.")
            if not 1<=closing<=31 or not 1<=due<=31: raise ValueError("Os dias de fechamento e vencimento devem ficar entre 1 e 31.")
            if not c: c=CreditCard(); db.session.add(c)
            c.name=name; c.brand=request.form.get("brand","Visa"); c.last_four=last
            c.limit_cents=limit; c.closing_day=closing; c.due_day=due
            db.session.commit(); flash("Cartão salvo.","success"); return redirect(url_for("main.cards"))
        except (ValueError,TypeError) as e: flash(str(e),"error")
    return render_template("card_form.html",c=c)

@bp.route("/cards/purchases")
@protected
def card_purchases():
    items=CardPurchase.query.order_by(CardPurchase.purchase_date.desc(),CardPurchase.id.desc()).all()
    return render_template("card_purchases.html",items=items)

@bp.route("/cards/purchases/new",methods=["GET","POST"])
@protected
def card_purchase_form():
    cards=CreditCard.query.filter_by(active=True).all()
    categories=Category.query.filter_by(active=True).filter(Category.kind.in_(["expense","both"])).order_by(Category.name).all()
    if request.method=="POST":
        try:
            card=CreditCard.query.filter_by(id=int(request.form.get("card_id","0")),active=True).first()
            if not card: raise ValueError("Selecione um cartão ativo.")
            desc=request.form.get("description","").strip()
            if not desc: raise ValueError("Informe a descrição da compra.")
            purchase_date=date.fromisoformat(request.form.get("purchase_date",""))
            total=to_cents(request.form.get("total",""))
            count=int(request.form.get("installments_count","1"))
            if not 1<=count<=48: raise ValueError("O número de parcelas deve ficar entre 1 e 48.")
            cat=Category.query.filter_by(id=int(request.form.get("category_id","0")),active=True).first() if request.form.get("category_id") else None
            existing_months={i.due_month for i in CardInstallment.query.join(CardPurchase).filter(CardPurchase.card_id==card.id).all()}
            committed=sum(invoice_totals(card.id,m)[2] for m in existing_months)
            if total>max(0,card.limit_cents-committed): raise ValueError("A compra ultrapassa o limite disponível do cartão.")
            # O fechamento é no último dia: compras feitas no mês entram na fatura desse mês.
            first=date(purchase_date.year,purchase_date.month,1)
            purchase=CardPurchase(card_id=card.id,description=desc,purchase_date=purchase_date,total_cents=total,installments_count=count,category_id=cat.id if cat else None,notes=request.form.get("notes",""))
            db.session.add(purchase); db.session.flush()
            quotient,remainder=divmod(total,count)
            for n in range(1,count+1):
                y=first.year+(first.month-1+n-1)//12
                m=(first.month-1+n-1)%12+1
                amount=quotient+(1 if n<=remainder else 0)
                db.session.add(CardInstallment(purchase_id=purchase.id,number=n,due_month=date(y,m,1),amount_cents=amount))
            db.session.commit(); flash(f"Compra registrada em {count} parcela(s).","success")
            return redirect(url_for("main.card_purchases"))
        except (ValueError,TypeError) as e: db.session.rollback(); flash(str(e),"error")
    return render_template("card_purchase_form.html",cards=cards,categories=categories,today=date.today().isoformat())

@bp.route("/cards/invoices")
@protected
def invoices():
    cards=CreditCard.query.filter_by(active=True).all()
    result=[]
    for c in cards:
        months=sorted({i.due_month for i in CardInstallment.query.join(CardPurchase).filter(CardPurchase.card_id==c.id).all()},reverse=True)
        for m in months:
            total,paid,remaining=invoice_totals(c.id,m)
            result.append({"card":c,"month":m,"total":total,"paid":paid,"remaining":remaining})
    result.sort(key=lambda x:(x["month"],x["card"].name),reverse=True)
    return render_template("invoices.html",items=result)

@bp.route("/cards/invoices/<int:cid>/<int:year>/<int:month>/pay",methods=["GET","POST"])
@protected
def invoice_pay(cid,year,month):
    card=CreditCard.query.get_or_404(cid); m=date(year,month,1)
    total,paid,remaining=invoice_totals(card.id,m)
    accounts=Account.query.filter_by(active=True).order_by(Account.name).all()
    if request.method=="POST":
        try:
            amount=to_cents(request.form.get("amount",""))
            account=Account.query.filter_by(id=int(request.form.get("account_id","0")),active=True).first()
            paid_on=date.fromisoformat(request.form.get("paid_on",""))
            if not account: raise ValueError("Selecione a conta usada para o pagamento.")
            if amount>remaining: raise ValueError("O pagamento não pode superar o saldo restante da fatura.")
            tx=Transaction(kind="card_payment",amount_cents=amount,description=f"Pagamento fatura {card.name} • {m.strftime('%m/%Y')}",occurred_on=paid_on,account_id=account.id,notes="Pagamento de fatura de cartão; não é uma nova despesa.")
            db.session.add(tx); db.session.flush()
            db.session.add(CardPayment(card_id=card.id,invoice_month=m,account_id=account.id,amount_cents=amount,paid_on=paid_on,notes=request.form.get("notes",""),transaction_id=tx.id))
            db.session.commit(); flash("Pagamento registrado. O saldo da conta foi reduzido sem duplicar as despesas.","success")
            return redirect(url_for("main.invoices"))
        except (ValueError,TypeError) as e: db.session.rollback(); flash(str(e),"error")
    return render_template("invoice_pay.html",card=card,month=m,total=total,paid=paid,remaining=remaining,accounts=accounts,today=date.today().isoformat())

@bp.post("/cards/<int:cid>/toggle")
@protected
def card_toggle(cid):
    c=CreditCard.query.get_or_404(cid); c.active=not c.active; db.session.commit()
    return redirect(url_for("main.cards"))


@bp.route("/pockets")
@protected
def pockets():
    cdi=update_cdi()
    items=SavingsPocket.query.order_by(SavingsPocket.active.desc(),SavingsPocket.name).all()
    balances=pocket_balances()
    today=date.today()
    estimates={}
    for pocket in items:
        bal=balances[pocket.id]
        estimates[pocket.id]=estimated_yield_cents(bal,pocket.annual_cdi_percent,pocket.cdi_multiplier,30)
    return render_template("pockets.html",items=items,balances=balances,estimates=estimates,cdi=cdi)

@bp.post("/pockets/cdi/update")
@protected
def pocket_cdi_update():
    cdi=update_cdi(force=True)
    if cdi["rate"] is not None:
        flash(f"Taxa CDI atualizada: {cdi['rate']:.2f}% ao ano (Banco Central, referência {cdi['date']}).".replace(".",","),"success")
    else:
        flash("Não foi possível consultar o Banco Central agora. Verifique a internet e tente de novo.","error")
    return redirect(url_for("main.pockets"))

@bp.route("/pockets/new",methods=["GET","POST"])
@bp.route("/pockets/<int:pid>/edit",methods=["GET","POST"])
@protected
def pocket_form(pid=None):
    pocket=SavingsPocket.query.get_or_404(pid) if pid else None
    accounts=Account.query.filter_by(active=True).filter(Account.account_type.in_(["digital","checking"])).order_by(Account.name).all()
    if request.method=="POST":
        try:
            name=request.form.get("name","").strip()
            institution=request.form.get("institution","").strip() or "Mercado Pago"
            parent_raw=request.form.get("parent_account_id","none")
            account=None if parent_raw in ("","none") else Account.query.filter_by(id=int(parent_raw),active=True).first()
            opening_raw=request.form.get("opening_balance","").strip()
            opening=0 if opening_raw in ("","0","0,00","0.00") else to_cents(opening_raw)
            cdi=float(request.form.get("annual_cdi_percent","0").replace(",","."))
            multiplier=float(request.form.get("cdi_multiplier_percent","120").replace(",","."))
            if not name: raise ValueError("Informe um nome para a Caixinha.")
            if parent_raw not in ("","none") and not account: raise ValueError("Selecione uma conta válida ou a opção sem conta vinculada.")
            if cdi<0 or cdi>100: raise ValueError("Informe uma taxa CDI anual válida entre 0 e 100%.")
            if multiplier<=0 or multiplier>1000: raise ValueError("O percentual remunerado do CDI deve ficar entre 0 e 1.000%.")
            if pocket:
                has_movements=PocketMovement.query.filter_by(pocket_id=pocket.id).first()
                new_parent_id=account.id if account else None
                if has_movements and new_parent_id!=pocket.parent_account_id:
                    raise ValueError("O vínculo com a conta não pode ser trocado depois de registrar movimentações.")
                pocket.name=name; pocket.institution=institution; pocket.parent_account_id=new_parent_id
                pocket.annual_cdi_percent=cdi
                pocket.cdi_multiplier=multiplier/100
                pocket.notes=request.form.get("notes","")
            else:
                pocket=SavingsPocket(name=name,institution=institution,parent_account_id=account.id if account else None,opening_balance_cents=opening,annual_cdi_percent=cdi,cdi_multiplier=multiplier/100,notes=request.form.get("notes",""))
                db.session.add(pocket)
            db.session.commit(); flash("Caixinha salva.","success"); return redirect(url_for("main.pockets"))
        except (ValueError,TypeError) as e: db.session.rollback(); flash(str(e),"error")
    return render_template("pocket_form.html",pocket=pocket,accounts=accounts,cdi=update_cdi())

@bp.route("/pockets/<int:pid>/movement",methods=["GET","POST"])
@protected
def pocket_movement(pid):
    pocket=SavingsPocket.query.get_or_404(pid)
    if request.method=="POST":
        try:
            kind=request.form.get("kind","")
            if kind not in ("deposit","withdrawal","yield_real"): raise ValueError("Tipo de movimentação inválido.")
            amount=to_cents(request.form.get("amount",""))
            occurred=date.fromisoformat(request.form.get("occurred_on",""))
            description=request.form.get("description","").strip() or {"deposit":"Aporte","withdrawal":"Retirada","yield_real":"Rendimento real"}[kind]
            current=pocket_balance(pocket,pocket.movements)
            if kind=="withdrawal" and amount>current: raise ValueError("A retirada supera o saldo disponível na Caixinha.")
            if kind=="deposit" and pocket.parent_account:
                # Validar saldo da conta vinculada antes de aportar.
                account=pocket.parent_account
                accounts=Account.query.filter_by(active=True).all()
                base_bal=account_balances(accounts,Transaction.query.all())
                apply_pocket_cash_effects(base_bal)
                wallet=base_bal.get(account.id,0)
                if kind=="deposit" and amount>wallet: raise ValueError("Saldo insuficiente na conta principal para esse aporte.")
            destination=request.form.get("destination","account")
            target=None
            if kind=="withdrawal" and destination.startswith("pocket:"):
                target=SavingsPocket.query.filter_by(id=int(destination.split(":",1)[1])).first()
                if not target or target.id==pocket.id: raise ValueError("Escolha outra Caixinha de destino válida.")
            notes=request.form.get("notes","")
            if target:
                db.session.add(PocketMovement(pocket_id=pocket.id,kind="transfer_out",amount_cents=amount,occurred_on=occurred,description=description if request.form.get("description","").strip() else f"Transferência para {target.name}",notes=notes))
                db.session.add(PocketMovement(pocket_id=target.id,kind="transfer_in",amount_cents=amount,occurred_on=occurred,description=f"Transferência de {pocket.name}",notes=notes))
                db.session.commit(); flash(f"Transferência registrada para a Caixinha {target.name}.","success")
            else:
                db.session.add(PocketMovement(pocket_id=pocket.id,kind=kind,amount_cents=amount,occurred_on=occurred,description=description,notes=notes))
                db.session.commit(); flash("Movimentação da Caixinha registrada.","success")
            return redirect(url_for("main.pockets"))
        except (ValueError,TypeError) as e: db.session.rollback(); flash(str(e),"error")
    current=pocket_balance(pocket,pocket.movements)
    others=SavingsPocket.query.filter(SavingsPocket.id!=pocket.id).order_by(SavingsPocket.name).all()
    amount_value=f"{current//100},{current%100:02d}" if request.args.get("all")=="1" and current>0 else ""
    return render_template("pocket_movement_form.html",pocket=pocket,today=date.today().isoformat(),current=current,others=others,selected_kind=request.args.get("kind","deposit"),amount_value=amount_value)

@bp.post("/pockets/<int:pid>/toggle")
@protected
def pocket_toggle(pid):
    pocket=SavingsPocket.query.get_or_404(pid); pocket.active=not pocket.active; db.session.commit()
    return redirect(url_for("main.pockets"))

@bp.post("/pockets/<int:pid>/delete")
@protected
def pocket_delete(pid):
    pocket=SavingsPocket.query.get_or_404(pid)
    current=pocket_balance(pocket,pocket.movements)
    if current!=0:
        flash("Para excluir, a Caixinha precisa estar com saldo atual zero. Use Retirar · Transferir para tirar todo o dinheiro primeiro; se quiser preservar o histórico, desative-a.","error")
        return redirect(url_for("main.pockets"))
    # A exclusão só é permitida sem saldo pendente. O histórico dessa Caixinha será removido.
    PocketMovement.query.filter_by(pocket_id=pocket.id).delete()
    db.session.delete(pocket); db.session.commit()
    flash("Caixinha excluída. O histórico específico dela também foi removido.","success")
    return redirect(url_for("main.pockets"))
