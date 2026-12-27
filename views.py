from collections import Counter
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from . import services
from .forms import DecisionForm, TransactionForm
from .models import Customer, Transaction
from .scoring import BLOCK_FROM, REVIEW_FROM


@login_required
def dashboard(request):
    # The chart covers the 24 hours up to the newest transaction, so it
    # still has something to show when nothing was added today.
    newest = Transaction.objects.first()
    end = newest.time if newest else timezone.now()
    start = end - timedelta(hours=24)
    recent = list(services.transactions().filter(time__gte=start, time__lte=end))

    return render(request, "scorer/dashboard.html", {
        "total": len(recent),
        "end": end,
        "counts": Counter(t.status for t in recent),
        "alerts": services.open_alerts(),
        "dots": _chart_dots(recent, start),
        "hours": _chart_hours(start),
        "night": _chart_night(start),
        "reasons": _reason_bars(recent),
        "review_from": REVIEW_FROM,
        "block_from": BLOCK_FROM,
    })


@login_required
def transaction_list(request):
    transactions = services.transactions()
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")

    if query:
        match = (Q(customer__name__icontains=query) | Q(merchant__icontains=query)
                 | Q(city__icontains=query))
        if query.isdecimal() and len(query) < 16:
            match |= Q(id=int(query))
        transactions = transactions.filter(match)
    if status in Transaction.Status.values:
        transactions = transactions.filter(status=status)

    page = Paginator(transactions, 20).get_page(request.GET.get("page"))
    return render(request, "scorer/transactions.html", {
        "page": page, "query": query, "status": status,
        "statuses": [("", "All"), *Transaction.Status.choices],
    })


@login_required
def new_transaction(request):
    if request.method == "POST":
        form = TransactionForm(request.POST)
        if form.is_valid():
            txn = services.create_transaction(**form.cleaned_data)
            messages.success(request, f"Transaction {txn.id} scored {txn.score} out of 100.")
            return redirect("transaction_detail", txn_id=txn.id)
    else:
        form = TransactionForm(initial={"time": timezone.localtime()})

    return render(request, "scorer/new_transaction.html", {
        "form": form,
        "customers": services.example_values(Customer.objects.all()),
    })


@login_required
def transaction_detail(request, txn_id):
    txn = get_object_or_404(services.transactions(), id=txn_id)
    alert = getattr(txn, "alert", None)

    if request.method == "POST" and alert:
        form = DecisionForm(request.POST)
        if alert.decision:
            messages.error(request, f"This was already marked as {alert.decision}.")
        elif form.is_valid():
            services.close_alert(alert, user=request.user, **form.cleaned_data)
            messages.success(request, f"Transaction {txn.id} marked as {alert.decision}.")
            return redirect("alerts")
        else:
            messages.error(request, "Choose Fraud or Safe. Notes can be up to 500 characters.")

    return render(request, "scorer/transaction_detail.html", {
        "txn": txn,
        "alert": alert,
        "usual": services.usual_behaviour(txn),
        "review_from": REVIEW_FROM,
        "block_from": BLOCK_FROM,
    })


@login_required
def alert_list(request):
    return render(request, "scorer/alerts.html", {
        "alerts": services.open_alerts(),
        "reviewed": services.reviewed_alerts(),
    })


# ---- Chart helpers: turn times and scores into positions in percent ----

DAY = 24 * 60 * 60


def _left(time, start):
    return round((time - start).total_seconds() / DAY * 100, 2)


def _chart_dots(transactions, start):
    dots = []
    for txn in sorted(transactions, key=lambda t: t.time):
        left = _left(txn.time, start)
        # Dots with the same score at nearly the same time stack upwards
        level = 0
        while any(d["txn"].score == txn.score and d["level"] == level
                  and abs(d["left"] - left) < 1.4 for d in dots):
            level += 1
        dots.append({"txn": txn, "left": left, "level": level, "lift": level * 5})
    return dots


def _chart_hours(start):
    first = timezone.localtime(start).replace(minute=0, second=0, microsecond=0)
    hours = [first + timedelta(hours=h) for h in range(1, 25)]
    return [
        {"left": _left(h, start), "label": h.strftime("%I %p").lstrip("0")}
        for h in hours if h.hour % 3 == 0 and 2 < _left(h, start) < 97
    ]


def _chart_night(start):
    """The midnight to 5 AM bands, which can touch both ends of the chart."""
    midnight = timezone.localtime(start).replace(hour=0, minute=0, second=0, microsecond=0)
    bands = []
    for day in (0, 1):
        begin = max(_left(midnight + timedelta(days=day), start), 0)
        end = min(_left(midnight + timedelta(days=day, hours=5), start), 100)
        if end > begin:
            bands.append({"left": begin, "width": round(end - begin, 2)})
    return bands


def _reason_bars(transactions):
    counts = Counter(r.name for t in transactions for r in t.reasons.all())
    highest = max(counts.values(), default=1)
    return [
        {"name": name, "count": count, "width": round(count / highest * 100)}
        for name, count in counts.most_common()
    ]
