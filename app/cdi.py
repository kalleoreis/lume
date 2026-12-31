"""Atualização automática da taxa CDI pela API pública do Banco Central (SGS).

Série 4389: taxa DI (CDI) anualizada, base 252 dias úteis, em % ao ano.
Não requer chave de API. Se a consulta falhar (sem internet, por exemplo),
mantém a última taxa conhecida salva nas configurações.
"""
import json
import urllib.request
from datetime import date, datetime

from . import db
from .models import SavingsPocket, Setting

BCB_CDI_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.4389/dados/ultimos/1?formato=json"


def _get(key, default=""):
    row = Setting.query.filter_by(key=key).first()
    return row.value if row else default


def _set(key, value):
    row = Setting.query.filter_by(key=key).first()
    if row:
        row.value = str(value)
    else:
        db.session.add(Setting(key=key, value=str(value)))


def cached_cdi():
    """Retorna (taxa_percentual, data_iso) da última consulta, ou (None, None)."""
    rate = _get("cdi_rate")
    ref_date = _get("cdi_date")
    if not rate:
        return None, None
    try:
        return float(rate), ref_date or None
    except ValueError:
        return None, None


def fetch_cdi():
    """Busca a taxa CDI mais recente no Banco Central. Retorna (taxa, data_iso)."""
    request = urllib.request.Request(BCB_CDI_URL, headers={"User-Agent": "AppFinanceiro/1.0"})
    with urllib.request.urlopen(request, timeout=5) as response:
        data = json.loads(response.read().decode("utf-8"))
    item = data[-1]
    rate = float(str(item["valor"]).replace(",", "."))
    ref_date = datetime.strptime(item["data"], "%d/%m/%Y").date().isoformat()
    return rate, ref_date


def update_cdi(force=False):
    """Atualiza a taxa CDI de todas as Caixinhas no máximo uma vez por dia.

    Retorna dict com rate, date e updated (True se buscou uma taxa nova agora).
    Em caso de falha de rede, devolve a última taxa conhecida sem alterar nada.
    """
    today = date.today().isoformat()
    if not force and _get("cdi_checked") == today:
        rate, ref_date = cached_cdi()
        return {"rate": rate, "date": ref_date, "updated": False}
    try:
        rate, ref_date = fetch_cdi()
    except Exception:
        rate, ref_date = cached_cdi()
        return {"rate": rate, "date": ref_date, "updated": False}
    _set("cdi_rate", rate)
    _set("cdi_date", ref_date)
    _set("cdi_checked", today)
    for pocket in SavingsPocket.query.all():
        pocket.annual_cdi_percent = rate
    db.session.commit()
    return {"rate": rate, "date": ref_date, "updated": True}
