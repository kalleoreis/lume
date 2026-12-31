from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def to_cents(value):
    try:
        raw=str(value).strip().replace("R$","").replace(" ","")
        amount=Decimal(raw.replace(".","").replace(",","."))
    except (InvalidOperation,AttributeError):
        raise ValueError("Valor monetário inválido.")
    if not amount.is_finite() or amount <= 0:
        raise ValueError("Informe um valor maior que zero.")
    return int((amount*100).quantize(Decimal("1"),rounding=ROUND_HALF_UP))

def brl(cents):
    s=f"{Decimal(cents)/100:,.2f}".replace(",","X").replace(".",",").replace("X",".")
    return "R$ "+s

def account_balances(accounts, transactions):
    balances={a.id:a.balance_cents for a in accounts}
    for t in transactions:
        if t.kind=="income" and t.account_id in balances:
            balances[t.account_id]+=t.amount_cents
        elif t.kind=="expense" and t.account_id in balances:
            balances[t.account_id]-=t.amount_cents
        elif t.kind=="card_payment" and t.account_id in balances:
            balances[t.account_id]-=t.amount_cents
        elif t.kind=="transfer":
            if t.account_id in balances: balances[t.account_id]-=t.amount_cents
            if t.destination_account_id in balances: balances[t.destination_account_id]+=t.amount_cents
    return balances


def pocket_balance(pocket, movements):
    balance=pocket.opening_balance_cents
    for m in movements:
        if m.kind in ("deposit","yield_real","transfer_in"):
            balance+=m.amount_cents
        elif m.kind in ("withdrawal","transfer_out"):
            balance-=m.amount_cents
    return balance

def estimated_yield_cents(balance_cents, annual_cdi_percent, multiplier, days):
    """Estimativa composta usando taxa anual CDI informada manualmente; não é rendimento garantido."""
    if balance_cents<=0 or days<=0:
        return 0
    annual_cdi=float(annual_cdi_percent)/100
    if annual_cdi<=0:
        return 0
    annual_effective=(1+annual_cdi)**float(multiplier)-1
    daily=(1+annual_effective)**(1/365)-1
    return int(round(balance_cents*((1+daily)**days-1)))
