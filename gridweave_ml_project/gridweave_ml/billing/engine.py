"""AUTOMATED BILLING from assigned energy.

invoice subtotal = sum(delivered kWh in period) x contract price   (money in Decimal, rounded to paise)
tax              = subtotal x tax%        total = subtotal + tax

`reconcile()` compares our draft with the invoice the backend produced, so any mismatch between the ML
pipeline's energy ledger and the backend's billing engine is caught automatically.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

PAISE = Decimal("0.01")


def money(x) -> Decimal:
    return Decimal(str(x)).quantize(PAISE, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class InvoiceDraft:
    contract_id: int
    period_start: date
    period_end: date
    kwh_billed: Decimal
    price_per_kwh: Decimal
    subtotal: Decimal
    tax_percent: Decimal
    tax_amount: Decimal
    total: Decimal

    def as_dict(self) -> dict:
        return {k: (float(v) if isinstance(v, Decimal) else str(v)) for k, v in asdict(self).items()}


def compute_invoice(contract_id: int, delivered_kwh: pd.Series, price_per_kwh: float, period_start: date,
                    period_end: date, tax_percent: float = 18.0) -> InvoiceDraft:
    """delivered_kwh: hourly delivered energy (index UTC hour start). Period is inclusive of both dates (UTC days)."""
    start = pd.Timestamp(period_start, tz="UTC")
    end = pd.Timestamp(period_end, tz="UTC") + pd.Timedelta(days=1)
    kwh = Decimal(str(round(float(delivered_kwh.loc[(delivered_kwh.index >= start) & (delivered_kwh.index < end)].sum()), 4)))
    price = Decimal(str(price_per_kwh))
    subtotal = money(kwh * price)
    tax_pct = Decimal(str(tax_percent))
    tax = money(subtotal * tax_pct / Decimal(100))
    return InvoiceDraft(contract_id, period_start, period_end, kwh.quantize(Decimal("0.001")), price, subtotal, tax_pct, tax, subtotal + tax)


def explain(local: dict, backend: dict, diff: dict, kwh_tol: float, money_tol: float) -> list[str]:
    """Plain-language hints about WHY the two invoices differ."""
    hints = []
    if abs(diff["kwh"]) > kwh_tol:
        more = "more" if diff["kwh"] > 0 else "less"
        hints.append(f"Energy differs: the backend billed {abs(diff['kwh']):.1f} kWh {'less' if diff['kwh'] > 0 else 'more'} than the ML ledger "
                     f"(ledger has {more} energy). The two systems counted different readings: check the billing period boundaries "
                     "(inclusive last day, UTC vs local date), readings edited or deleted in the database, or readings outside the contract dates.")
    if backend.get("price") is not None and abs(local["price"] - float(backend["price"])) > 1e-6:
        hints.append(f"Price differs: ledger uses Rs {local['price']}/kWh, backend used Rs {backend['price']}/kWh "
                     "(was the contract renegotiated after the readings were assigned?).")
    sub = float(backend["subtotal"]) if backend.get("subtotal") else 0.0
    if sub > 0 and backend.get("tax") is not None:
        implied = float(backend["tax"]) / sub * 100
        if abs(implied - local["tax_percent"]) > 0.01:
            hints.append(f"Tax rate differs: the backend charged about {implied:.2f} % but the ML side assumed {local['tax_percent']:.2f} %. "
                         f"Set GW_TAX_PERCENT={implied:.2f} in .env.")
    if not hints and abs(diff["total"]) > money_tol:
        hints.append("Same energy, price and tax rate but a different total: a rounding rule differs (per hour vs on the total).")
    return hints


def reconcile(draft: InvoiceDraft, backend_invoice: dict, kwh_tol: float = 0.5, money_tol: float = 1.0) -> dict:
    """Compare a local draft with the backend's InvoiceOut. Tolerances absorb rounding / timezone edge hours."""
    b = backend_invoice
    diff = {
        "kwh": float(draft.kwh_billed) - float(b["kwh_billed"]),
        "subtotal": float(draft.subtotal) - float(b["subtotal"]),
        "tax": float(draft.tax_amount) - float(b["tax_amount"]),
        "total": float(draft.total) - float(b["total"]),
    }
    ok = abs(diff["kwh"]) <= kwh_tol and abs(diff["total"]) <= money_tol
    local = {"kwh": float(draft.kwh_billed), "price": float(draft.price_per_kwh), "subtotal": float(draft.subtotal),
             "tax_percent": float(draft.tax_percent), "tax": float(draft.tax_amount), "total": float(draft.total)}
    backend = {"kwh": float(b["kwh_billed"]), "price": b.get("price_per_kwh"), "subtotal": float(b["subtotal"]),
               "tax_percent": b.get("tax_percent"), "tax": float(b["tax_amount"]), "total": float(b["total"])}
    return {"contract_id": draft.contract_id, "backend_invoice_id": b.get("id"), "invoice_number": b.get("invoice_number"),
            "match": bool(ok), "local": local, "backend": backend, "diff": {k: round(v, 4) for k, v in diff.items()},
            "hints": [] if ok else explain(local, backend, diff, kwh_tol, money_tol)}


def previous_month(today: date) -> tuple[date, date]:
    first_this = today.replace(day=1)
    last_prev = first_this - pd.Timedelta(days=1)
    return last_prev.replace(day=1), last_prev
