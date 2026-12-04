"""Payment sandbox provider interface and local simulator implementation."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
from uuid import uuid4


@dataclass(frozen=True)
class SandboxOrderResult:
    """Normalized sandbox order metadata returned by a payment adapter."""

    provider: str
    provider_order_id: str
    is_sandbox: bool


@dataclass(frozen=True)
class SandboxVerifyResult:
    """Normalized server-side verification result."""

    provider_payment_id: str
    payment_status: str
    verified_at: datetime


class PaymentSandboxProvider(ABC):
    """Abstract interface for authorized payment sandbox providers (no real money)."""

    @abstractmethod
    def create_order(self, *, amount_minor: int, currency: str) -> SandboxOrderResult:
        """Create a sandbox order identifier."""

    @abstractmethod
    def verify_payment(
        self,
        *,
        provider_order_id: str,
        outcome: str,
    ) -> SandboxVerifyResult:
        """Verify payment status server-side without trusting client-only state."""


class LocalSandboxProvider(PaymentSandboxProvider):
    """Built-in zero-cost local sandbox simulator for academic testing and demos."""

    provider_name = "local_sandbox"

    def create_order(self, *, amount_minor: int, currency: str) -> SandboxOrderResult:
        _ = (amount_minor, currency)
        return SandboxOrderResult(
            provider=self.provider_name,
            provider_order_id=f"sbx_ord_{uuid4().hex[:16]}",
            is_sandbox=True,
        )

    def verify_payment(
        self,
        *,
        provider_order_id: str,
        outcome: str,
    ) -> SandboxVerifyResult:
        _ = provider_order_id
        status_map = {
            "captured": "captured",
            "authorized": "authorized",
            "failed": "failed",
        }
        resolved_status = status_map.get(outcome, "failed")
        return SandboxVerifyResult(
            provider_payment_id=f"sbx_pay_{uuid4().hex[:16]}",
            payment_status=resolved_status,
            verified_at=datetime.now(timezone.utc),
        )


def get_sandbox_provider(provider_name: str = "local_sandbox") -> PaymentSandboxProvider:
    """Resolve supported sandbox provider adapter."""
    if provider_name not in {"local_sandbox", "razorpay_sandbox"}:
        raise ValueError(f"Unsupported sandbox provider: {provider_name}")
    # Both use the deterministic non-monetary sandbox adapter unless live sandbox keys are wired.
    provider = LocalSandboxProvider()
    if provider_name == "razorpay_sandbox":
        provider.provider_name = "razorpay_sandbox"
    return provider


def compute_webhook_signature(raw_body: bytes, secret: str) -> str:
    """Compute HMAC-SHA256 hex digest for sandbox webhook verification."""
    return hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()


def verify_webhook_signature(raw_body: bytes, signature: str | None, secret: str) -> bool:
    """Verify HMAC-SHA256 webhook signature using constant-time comparison."""
    if not signature or not secret:
        return False
    expected = compute_webhook_signature(raw_body, secret)
    return hmac.compare_digest(expected, signature.strip())

