from datetime import datetime
from . import db

class User(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    username=db.Column(db.String(80),unique=True,nullable=False)
    password_hash=db.Column(db.String(255),nullable=False)
    created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)

class Account(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),nullable=False)
    institution=db.Column(db.String(100))
    account_type=db.Column(db.String(30),nullable=False)
    balance_cents=db.Column(db.Integer,nullable=False,default=0)  # saldo de abertura
    active=db.Column(db.Boolean,nullable=False,default=True)
    notes=db.Column(db.Text)
    created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)

class Setting(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    key=db.Column(db.String(100),unique=True,nullable=False)
    value=db.Column(db.Text,nullable=False)

class Category(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(80),nullable=False,unique=True)
    kind=db.Column(db.String(20),nullable=False)  # income, expense, both
    active=db.Column(db.Boolean,nullable=False,default=True)
    created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)

class Transaction(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    kind=db.Column(db.String(20),nullable=False)  # income, expense, transfer
    amount_cents=db.Column(db.Integer,nullable=False)
    description=db.Column(db.String(180),nullable=False)
    occurred_on=db.Column(db.Date,nullable=False)
    payment_method=db.Column(db.String(30))
    account_id=db.Column(db.Integer,db.ForeignKey("account.id"),nullable=True)
    destination_account_id=db.Column(db.Integer,db.ForeignKey("account.id"),nullable=True)
    category_id=db.Column(db.Integer,db.ForeignKey("category.id"),nullable=True)
    notes=db.Column(db.Text)
    created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    updated_at=db.Column(db.DateTime,default=datetime.utcnow,onupdate=datetime.utcnow,nullable=False)
    account=db.relationship("Account",foreign_keys=[account_id])
    destination_account=db.relationship("Account",foreign_keys=[destination_account_id])
    category=db.relationship("Category")


class CreditCard(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),nullable=False)
    brand=db.Column(db.String(40),default="Visa")
    last_four=db.Column(db.String(4),nullable=False)
    limit_cents=db.Column(db.Integer,nullable=False,default=0)
    closing_day=db.Column(db.Integer,nullable=False,default=31)
    due_day=db.Column(db.Integer,nullable=False,default=7)
    active=db.Column(db.Boolean,nullable=False,default=True)
    created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)

class CardPurchase(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    card_id=db.Column(db.Integer,db.ForeignKey("credit_card.id"),nullable=False)
    description=db.Column(db.String(180),nullable=False)
    purchase_date=db.Column(db.Date,nullable=False)
    total_cents=db.Column(db.Integer,nullable=False)
    installments_count=db.Column(db.Integer,nullable=False,default=1)
    category_id=db.Column(db.Integer,db.ForeignKey("category.id"),nullable=True)
    notes=db.Column(db.Text)
    created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    card=db.relationship("CreditCard")
    category=db.relationship("Category")

class CardInstallment(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    purchase_id=db.Column(db.Integer,db.ForeignKey("card_purchase.id"),nullable=False)
    number=db.Column(db.Integer,nullable=False)
    due_month=db.Column(db.Date,nullable=False) # primeiro dia do mês da fatura
    amount_cents=db.Column(db.Integer,nullable=False)
    purchase=db.relationship("CardPurchase",backref=db.backref("installments",cascade="all, delete-orphan"))

class CardPayment(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    card_id=db.Column(db.Integer,db.ForeignKey("credit_card.id"),nullable=False)
    invoice_month=db.Column(db.Date,nullable=False)
    account_id=db.Column(db.Integer,db.ForeignKey("account.id"),nullable=False)
    amount_cents=db.Column(db.Integer,nullable=False)
    paid_on=db.Column(db.Date,nullable=False)
    notes=db.Column(db.Text)
    card=db.relationship("CreditCard")
    account=db.relationship("Account")
    transaction_id=db.Column(db.Integer,db.ForeignKey("transaction.id"),nullable=True)
    transaction=db.relationship("Transaction")


class SavingsPocket(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),nullable=False)
    institution=db.Column(db.String(80),nullable=False,default="Mercado Pago")
    parent_account_id=db.Column(db.Integer,db.ForeignKey("account.id"),nullable=True)
    opening_balance_cents=db.Column(db.Integer,nullable=False,default=0)
    annual_cdi_percent=db.Column(db.Numeric(8,4),nullable=False,default=0)
    cdi_multiplier=db.Column(db.Numeric(5,2),nullable=False,default=1.20)
    active=db.Column(db.Boolean,nullable=False,default=True)
    notes=db.Column(db.Text)
    created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    parent_account=db.relationship("Account")

class PocketMovement(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    pocket_id=db.Column(db.Integer,db.ForeignKey("savings_pocket.id"),nullable=False)
    kind=db.Column(db.String(20),nullable=False) # deposit, withdrawal, yield_real
    amount_cents=db.Column(db.Integer,nullable=False)
    occurred_on=db.Column(db.Date,nullable=False)
    description=db.Column(db.String(180),nullable=False)
    notes=db.Column(db.Text)
    created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    pocket=db.relationship("SavingsPocket",backref=db.backref("movements",cascade="all, delete-orphan"))
