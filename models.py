"""The database tables. Each class is one table."""
from django.conf import settings
from django.db import models


class Customer(models.Model):
    name = models.CharField(max_length=100)
    city = models.CharField("home city", max_length=60)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Transaction(models.Model):
    class Status(models.TextChoices):
        APPROVED = "approved", "Approved"
        REVIEW = "review", "Review"
        BLOCKED = "blocked", "Blocked"

    # PROTECT stops a customer being deleted while they have transactions
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="transactions")
    amount = models.PositiveIntegerField("amount in rupees")
    merchant = models.CharField("paid to", max_length=60)
    city = models.CharField(max_length=60)
    device = models.CharField(max_length=60)
    time = models.DateTimeField(db_index=True)
    score = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=10, choices=Status, default=Status.APPROVED)

    class Meta:
        ordering = ["-time"]

    def __str__(self):
        return f"Transaction {self.pk}"


class RiskReason(models.Model):
    """One rule that added points to a transaction."""
    transaction = models.ForeignKey(Transaction, on_delete=models.CASCADE, related_name="reasons")
    name = models.CharField(max_length=60)
    points = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} (+{self.points})"


class Alert(models.Model):
    """Created for every transaction that is not approved automatically."""
    class Decision(models.TextChoices):
        FRAUD = "fraud", "Fraud"
        SAFE = "safe", "Safe"

    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE, related_name="alert")
    decision = models.CharField(max_length=5, choices=Decision, blank=True,
                                help_text="Empty means the alert is still open.")
    notes = models.TextField(max_length=500, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Alert for transaction {self.transaction_id}"
