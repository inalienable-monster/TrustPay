"""QR Payment Payload & Payment Server Violation Inspector.

Analyzes QR payment payloads (UPI URIs, payment links, merchant strings) and
payment server endpoints/configurations to detect active security, compliance,
and integrity violations and forecast future operational or fraud issues.
"""

from __future__ import annotations

import ipaddress
import re
import ssl
import time
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import parse_qs, urlparse

URL_SHORTENERS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "rb.gy",
    "is.gd",
    "ow.ly",
    "cutt.ly",
    "shorturl.at",
}

SOCIAL_ENGINEERING_TERMS = (
    "refund",
    "kyc",
    "claim",
    "prize",
    "lottery",
    "urgent",
    "verify-account",
    "support-desk",
    "cashback-claim",
    "winner",
)

VPA_PATTERN = re.compile(r"^[a-zA-Z0-9._-]{2,64}@[a-zA-Z0-9.-]{2,32}$")


class InspectionValidationError(ValueError):
    """Raised when an inspection request payload is invalid."""


def _verdict_from_score(score: float) -> str:
    if score >= 75.0:
        return "SAFE"
    if score >= 45.0:
        return "CAUTION"
    return "UNSAFE"


def _is_ip_literal(host: str | None) -> bool:
    if not host:
        return False
    clean = host.strip("[]")
    try:
        ipaddress.ip_address(clean)
        return True
    except ValueError:
        return False


def _add_violation(
    violations: list[dict[str, Any]],
    *,
    code: str,
    severity: str,
    title: str,
    description: str,
    remediation: str,
    penalty: int,
) -> int:
    violations.append(
        {
            "code": code,
            "severity": severity,
            "title": title,
            "description": description,
            "remediation": remediation,
            "penalty": penalty,
        }
    )
    return penalty


def _build_qr_predictions(violations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    codes = {v["code"] for v in violations}
    predictions: list[dict[str, Any]] = []

    if codes & {"QR_DANGEROUS_SCHEME", "QR_URL_SHORTENER", "QR_IP_LITERAL_HOST", "QR_SUSPICIOUS_SOCIAL_ENGINEERING"}:
        predictions.append(
            {
                "issue_code": "PRED_PHISHING_CREDENTIAL_THEFT",
                "title": "Phishing & Credential Harvesting Escalation",
                "likelihood": "HIGH",
                "timeframe": "Immediate (next 1-24 hours)",
                "impact": "Customers scanning this QR may be redirected to spoofed checkout pages, causing account takeover and fraud chargebacks.",
                "preventive_action": "Block masked/shortened/IP-literal QR destinations and enforce domain allowlisting.",
            }
        )

    if codes & {"QR_AMOUNT_TAMPERING", "QR_CURRENCY_MISMATCH", "QR_MERCHANT_NAME_MISMATCH"}:
        predictions.append(
            {
                "issue_code": "PRED_SETTLEMENT_CHARGEBACK_DISPUTE",
                "title": "Payment Amount Tampering & Chargeback Spike",
                "likelihood": "HIGH",
                "timeframe": "Short-term (1-7 days)",
                "impact": "Mismatched payee, currency, or amount fields lead to disputed settlements and merchant reconciliation failures.",
                "preventive_action": "Lock dynamic QR amounts server-side and verify signed merchant metadata before rendering QR.",
            }
        )

    if codes & {"QR_MISSING_TX_REF", "QR_UNSIGNED_DYNAMIC_CALLBACK"}:
        predictions.append(
            {
                "issue_code": "PRED_REPLAY_DUPLICATE_PAYMENT",
                "title": "Replay Attack & Duplicate Settlement Risk",
                "likelihood": "MEDIUM",
                "timeframe": "Medium-term (7-30 days)",
                "impact": "Without unique transaction references and cryptographic signatures, attackers or retries can trigger duplicate debits.",
                "preventive_action": "Require unique `tr`/`tid` references and HMAC/PKI `sign` parameters on dynamic QR callbacks.",
            }
        )

    if codes & {"QR_INSECURE_HTTP", "QR_INVALID_OR_MISSING_VPA", "QR_MISSING_MERCHANT_CODE"}:
        predictions.append(
            {
                "issue_code": "PRED_MITM_AND_UNVERIFIED_ROUTING",
                "title": "Channel Interception & Unverified Payee Routing",
                "likelihood": "MEDIUM",
                "timeframe": "Short-term (1-14 days)",
                "impact": "Unencrypted HTTP links or unverified VPAs expose payment intent to tampering and misrouted funds.",
                "preventive_action": "Mandate HTTPS/UPI-signed payloads and verified merchant category codes (`mc`).",
            }
        )

    if not predictions:
        predictions.append(
            {
                "issue_code": "PRED_LOW_RESIDUAL_QR_RISK",
                "title": "No Immediate Structural QR Risk Forecasted",
                "likelihood": "LOW",
                "timeframe": "Ongoing (30+ days)",
                "impact": "QR payload conforms to expected payee, integrity, and transport checks.",
                "preventive_action": "Continue periodic QR signature rotation and monitor abnormal scan velocity.",
            }
        )

    return predictions


def _build_server_predictions(violations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    codes = {v["code"] for v in violations}
    predictions: list[dict[str, Any]] = []

    if codes & {"SERVER_NO_TLS", "SERVER_DEPRECATED_TLS", "SERVER_TLS_CERT_ERROR"}:
        predictions.append(
            {
                "issue_code": "PRED_TLS_DOWNGRADE_DATA_EXPOSURE",
                "title": "Transport Interception & Cardholder Data Exposure",
                "likelihood": "HIGH",
                "timeframe": "Immediate (next 1-48 hours)",
                "impact": "Weak, expired, or missing TLS allows man-in-the-middle interception of tokens and payment payloads.",
                "preventive_action": "Enforce TLS 1.2/1.3 with valid CA-signed certificates and HSTS preload.",
            }
        )

    if codes & {"SERVER_HIGH_LATENCY", "SERVER_ELEVATED_ERROR_RATE", "SERVER_UNREACHABLE"}:
        predictions.append(
            {
                "issue_code": "PRED_GATEWAY_TIMEOUT_DOUBLE_CHARGE",
                "title": "Checkout Timeout Cascade & Duplicate Retry Charges",
                "likelihood": "HIGH",
                "timeframe": "Short-term (1-7 days)",
                "impact": "High latency and elevated 5xx rates cause client retries, abandoned checkouts, and out-of-sync ledger states.",
                "preventive_action": "Scale gateway workers, enforce idempotency keys, and configure circuit-breaker failover.",
            }
        )

    if codes & {"SERVER_NON_PCI_COMPLIANT", "SERVER_MISSING_SECURITY_HEADERS", "SERVER_TEST_OR_DEPRECATED_PATH"}:
        predictions.append(
            {
                "issue_code": "PRED_COMPLIANCE_AUDIT_SUSPENSION",
                "title": "PCI-DSS Compliance Failure & Acquirer Throttling",
                "likelihood": "MEDIUM",
                "timeframe": "Medium-term (7-30 days)",
                "impact": "Missing security headers, test endpoints in production, or non-PCI posture risk regulatory fines and processor suspension.",
                "preventive_action": "Complete PCI-DSS attestation, remove sandbox/deprecated routes, and enforce strict CSP/HSTS headers.",
            }
        )

    if not predictions:
        predictions.append(
            {
                "issue_code": "PRED_STABLE_SERVER_POSTURE",
                "title": "Gateway Infrastructure Operating Within Safe Thresholds",
                "likelihood": "LOW",
                "timeframe": "Ongoing (30+ days)",
                "impact": "TLS, latency, error rate, and compliance indicators are healthy.",
                "preventive_action": "Maintain automated certificate renewal and synthetic latency probes.",
            }
        )

    return predictions


def inspect_qr_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Inspect a QR payment string (UPI URI or URL) for violations & future risks."""
    if not isinstance(payload, dict):
        raise InspectionValidationError("Request body must be a JSON object.")

    raw_qr = str(payload.get("qr_payload") or "").strip()
    if not raw_qr:
        raise InspectionValidationError("Field 'qr_payload' is required.")
    if len(raw_qr) > 4096:
        raise InspectionValidationError("Field 'qr_payload' exceeds 4096 characters.")

    expected_merchant = str(payload.get("expected_merchant") or "").strip()
    expected_currency = str(payload.get("expected_currency") or "").strip().upper()
    expected_amount_raw = payload.get("expected_amount")
    expected_amount: float | None = None
    if expected_amount_raw not in (None, ""):
        try:
            expected_amount = float(expected_amount_raw)
        except (TypeError, ValueError) as exc:
            raise InspectionValidationError("Field 'expected_amount' must be numeric.") from exc

    parsed = urlparse(raw_qr)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    query_params = {k.lower(): v[0] for k, v in parse_qs(parsed.query, keep_blank_values=True).items() if v}

    violations: list[dict[str, Any]] = []
    penalty = 0

    if scheme in {"javascript", "data", "vbscript", "file"}:
        penalty += _add_violation(
            violations,
            code="QR_DANGEROUS_SCHEME",
            severity="HIGH",
            title="Dangerous Executable QR Scheme",
            description=f"QR payload uses '{scheme}:' scheme which can execute scripts or access local files.",
            remediation="Reject non-payment schemes immediately and allow only verified 'upi://' or 'https://' links.",
            penalty=45,
        )
    elif scheme == "http":
        penalty += _add_violation(
            violations,
            code="QR_INSECURE_HTTP",
            severity="HIGH",
            title="Unencrypted HTTP Payment Link",
            description="QR points to a plaintext 'http://' endpoint without TLS transport encryption.",
            remediation="Upgrade payment endpoint to HTTPS with a valid TLS certificate.",
            penalty=35,
        )
    elif scheme not in {"upi", "https"}:
        penalty += _add_violation(
            violations,
            code="QR_UNRECOGNIZED_FORMAT",
            severity="MEDIUM",
            title="Non-Standard QR Payment Format",
            description=f"QR scheme '{scheme or 'raw-text'}' is not a standard UPI or HTTPS payment URI.",
            remediation="Verify QR adheres to UPI/EMVCo/HTTPS payment specifications.",
            penalty=20,
        )

    if host and host in URL_SHORTENERS:
        penalty += _add_violation(
            violations,
            code="QR_URL_SHORTENER",
            severity="HIGH",
            title="Obfuscated URL Shortener Detected",
            description=f"QR destination '{host}' hides the final payment domain behind a URL shortener.",
            remediation="Expand and verify the canonical merchant domain; disallow public URL shorteners.",
            penalty=30,
        )

    if _is_ip_literal(host):
        penalty += _add_violation(
            violations,
            code="QR_IP_LITERAL_HOST",
            severity="HIGH",
            title="Raw IP Address Used as Payment Host",
            description=f"QR points to IP address '{host}' instead of a verified merchant domain.",
            remediation="Route payments exclusively through CA-verified domain names.",
            penalty=30,
        )

    lowered_text = raw_qr.lower()
    matched_terms = [t for t in SOCIAL_ENGINEERING_TERMS if t in lowered_text]
    if matched_terms:
        penalty += _add_violation(
            violations,
            code="QR_SUSPICIOUS_SOCIAL_ENGINEERING",
            severity="MEDIUM",
            title="Social-Engineering Keywords in QR Payload",
            description=f"Suspicious lure terms detected in QR parameters: {', '.join(matched_terms)}.",
            remediation="Flag QR for manual merchant verification before allowing customer settlement.",
            penalty=20,
        )

    if scheme == "upi":
        vpa = query_params.get("pa", "").strip()
        if not vpa or not VPA_PATTERN.match(vpa):
            penalty += _add_violation(
                violations,
                code="QR_INVALID_OR_MISSING_VPA",
                severity="HIGH",
                title="Missing or Malformed UPI Payee Address (VPA)",
                description=f"UPI 'pa' parameter '{vpa or 'empty'}' is missing or does not match valid VPA syntax.",
                remediation="Require a valid 'pa=handle@bank' payee address.",
                penalty=30,
            )

        if not query_params.get("mc"):
            penalty += _add_violation(
                violations,
                code="QR_MISSING_MERCHANT_CODE",
                severity="LOW",
                title="Missing Merchant Category Code (mc)",
                description="UPI QR lacks a 'mc' merchant category code, indicating an unverified or peer-to-peer VPA.",
                remediation="Use a registered merchant VPA with a valid 4-digit MCC ('mc').",
                penalty=10,
            )

        if not query_params.get("tr") and not query_params.get("tid"):
            penalty += _add_violation(
                violations,
                code="QR_MISSING_TX_REF",
                severity="LOW",
                title="Missing Transaction Reference (tr/tid)",
                description="UPI QR does not include a unique 'tr' or 'tid' reference for idempotency tracking.",
                remediation="Embed a unique server-generated 'tr' reference in every dynamic QR.",
                penalty=10,
            )

        if query_params.get("url") and not query_params.get("sign"):
            penalty += _add_violation(
                violations,
                code="QR_UNSIGNED_DYNAMIC_CALLBACK",
                severity="MEDIUM",
                title="Unsigned Dynamic QR Callback URL",
                description="QR includes an external 'url' callback without a cryptographic 'sign' parameter.",
                remediation="Sign dynamic UPI QR payloads with the PSP private key ('sign').",
                penalty=20,
            )

    qr_amount_str = query_params.get("am")
    if qr_amount_str is not None and qr_amount_str != "":
        try:
            qr_amount = float(qr_amount_str)
            if qr_amount <= 0:
                penalty += _add_violation(
                    violations,
                    code="QR_AMOUNT_TAMPERING",
                    severity="HIGH",
                    title="Invalid Non-Positive QR Amount",
                    description=f"QR specifies amount '{qr_amount_str}' which is <= 0.",
                    remediation="Enforce strictly positive transaction amounts.",
                    penalty=30,
                )
            elif expected_amount is not None and abs(qr_amount - expected_amount) > 0.01:
                penalty += _add_violation(
                    violations,
                    code="QR_AMOUNT_TAMPERING",
                    severity="HIGH",
                    title="QR Amount Mismatch (Possible Tampering)",
                    description=f"QR amount ({qr_amount:.2f}) does not match expected invoice amount ({expected_amount:.2f}).",
                    remediation="Reject tampered QR and regenerate invoice-locked payment request.",
                    penalty=30,
                )
        except ValueError:
            penalty += _add_violation(
                violations,
                code="QR_AMOUNT_TAMPERING",
                severity="HIGH",
                title="Malformed QR Amount Field",
                description=f"QR amount '{qr_amount_str}' is not a valid number.",
                remediation="Sanitize and validate numeric 'am' values.",
                penalty=30,
            )

    qr_currency = query_params.get("cu", "").upper()
    if expected_currency and qr_currency and qr_currency != expected_currency:
        penalty += _add_violation(
            violations,
            code="QR_CURRENCY_MISMATCH",
            severity="MEDIUM",
            title="QR Currency Code Mismatch",
            description=f"QR currency '{qr_currency}' differs from expected '{expected_currency}'.",
            remediation="Ensure QR currency matches checkout currency.",
            penalty=15,
        )

    qr_payee_name = query_params.get("pn", "").strip()
    if expected_merchant and qr_payee_name:
        if expected_merchant.lower() not in qr_payee_name.lower() and qr_payee_name.lower() not in expected_merchant.lower():
            penalty += _add_violation(
                violations,
                code="QR_MERCHANT_NAME_MISMATCH",
                severity="MEDIUM",
                title="Payee Name Mismatch",
                description=f"QR payee name '{qr_payee_name}' does not match expected merchant '{expected_merchant}'.",
                remediation="Verify payee identity; possible QR sticker swap or spoofing.",
                penalty=20,
            )

    safe_score = round(max(0.0, 100.0 - penalty), 2)
    verdict = _verdict_from_score(safe_score)
    predicted_issues = _build_qr_predictions(violations)

    return {
        "inspection_type": "QR",
        "qr_payload_preview": raw_qr[:160],
        "safe_score": safe_score,
        "verdict": verdict,
        "violation_count": len(violations),
        "violations": violations,
        "predicted_issues": predicted_issues,
        "parsed_fields": {
            "scheme": scheme or "unknown",
            "host": host or None,
            **query_params,
        },
    }


def _probe_server(url: str) -> dict[str, Any]:
    """Perform a short-timeout HEAD/GET probe on a payment server URL."""
    probe_result: dict[str, Any] = {
        "probed": True,
        "reachable": False,
        "status_code": None,
        "latency_ms": None,
        "tls_error": None,
        "missing_headers": [],
    }
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "TrustPay-Inspector/1.0"})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            probe_result["reachable"] = True
            probe_result["status_code"] = resp.status
            probe_result["latency_ms"] = elapsed_ms
            headers = {k.lower(): v for k, v in resp.headers.items()}
            required_headers = [
                "strict-transport-security",
                "x-content-type-options",
                "x-frame-options",
            ]
            probe_result["missing_headers"] = [h for h in required_headers if h not in headers]
    except urllib.error.HTTPError as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        probe_result["reachable"] = True
        probe_result["status_code"] = exc.code
        probe_result["latency_ms"] = elapsed_ms
    except urllib.error.URLError as exc:
        reason = exc.reason
        if isinstance(reason, ssl.SSLError):
            probe_result["tls_error"] = str(reason)
        else:
            probe_result["network_error"] = str(reason)
    except Exception as exc:  # pragma: no cover - defensive fallback
        probe_result["network_error"] = str(exc)
    return probe_result


def inspect_payment_server(payload: dict[str, Any]) -> dict[str, Any]:
    """Inspect a payment server endpoint & telemetry for violations & future risks."""
    if not isinstance(payload, dict):
        raise InspectionValidationError("Request body must be a JSON object.")

    server_url = str(payload.get("server_url") or "").strip()
    if not server_url:
        raise InspectionValidationError("Field 'server_url' is required.")
    if len(server_url) > 1024:
        raise InspectionValidationError("Field 'server_url' exceeds 1024 characters.")

    parsed = urlparse(server_url)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    port = parsed.port
    path = parsed.path.lower()

    if scheme not in {"http", "https"} or not host:
        raise InspectionValidationError("Field 'server_url' must be a valid http:// or https:// URL.")

    live_probe = bool(payload.get("live_probe", False))
    tls_version = str(payload.get("tls_version") or "TLSv1.3").strip()
    pci_dss_compliant = payload.get("pci_dss_compliant", True)
    security_headers_present = payload.get("security_headers_present", True)

    latency_ms: float | None = None
    if payload.get("latency_ms") not in (None, ""):
        try:
            latency_ms = float(payload["latency_ms"])
        except (TypeError, ValueError) as exc:
            raise InspectionValidationError("Field 'latency_ms' must be numeric.") from exc

    error_rate_percent: float | None = None
    if payload.get("error_rate_percent") not in (None, ""):
        try:
            error_rate_percent = float(payload["error_rate_percent"])
        except (TypeError, ValueError) as exc:
            raise InspectionValidationError("Field 'error_rate_percent' must be numeric.") from exc

    violations: list[dict[str, Any]] = []
    penalty = 0
    probe_summary: dict[str, Any] = {"probed": False}

    if live_probe:
        probe_summary = _probe_server(server_url)
        if probe_summary.get("tls_error"):
            penalty += _add_violation(
                violations,
                code="SERVER_TLS_CERT_ERROR",
                severity="HIGH",
                title="TLS Certificate Verification Failed",
                description=f"Live TLS handshake failed: {probe_summary['tls_error']}",
                remediation="Install a valid CA-signed certificate matching the server hostname.",
                penalty=35,
            )
        elif not probe_summary.get("reachable"):
            penalty += _add_violation(
                violations,
                code="SERVER_UNREACHABLE",
                severity="HIGH",
                title="Payment Server Unreachable",
                description=f"Live probe could not reach endpoint ({probe_summary.get('network_error', 'timeout')}).",
                remediation="Verify DNS, firewall rules, and gateway process health.",
                penalty=35,
            )
        else:
            if latency_ms is None and probe_summary.get("latency_ms") is not None:
                latency_ms = float(probe_summary["latency_ms"])
            if probe_summary.get("missing_headers"):
                security_headers_present = False

    if scheme == "http":
        penalty += _add_violation(
            violations,
            code="SERVER_NO_TLS",
            severity="HIGH",
            title="Plaintext HTTP Payment Endpoint",
            description="Payment server accepts unencrypted HTTP traffic without TLS.",
            remediation="Disable HTTP and enforce HTTPS (TLS 1.2+) across all payment endpoints.",
            penalty=40,
        )

    if tls_version.upper() in {"TLSV1", "TLSV1.0", "TLSV1.1", "SSLV3"}:
        penalty += _add_violation(
            violations,
            code="SERVER_DEPRECATED_TLS",
            severity="HIGH",
            title=f"Deprecated TLS Protocol ({tls_version})",
            description=f"Server negotiates '{tls_version}', which violates PCI-DSS transport requirements.",
            remediation="Disable TLS 1.0/1.1 and enforce TLS 1.2 or TLS 1.3.",
            penalty=30,
        )

    if _is_ip_literal(host):
        penalty += _add_violation(
            violations,
            code="SERVER_IP_LITERAL_HOST",
            severity="MEDIUM",
            title="Direct IP Host Instead of Verified Domain",
            description=f"Payment server is addressed by raw IP '{host}' rather than a signed domain.",
            remediation="Bind gateway endpoints to a DNS domain with valid TLS SANs.",
            penalty=20,
        )

    if port is not None and port not in {80, 443, 8443}:
        penalty += _add_violation(
            violations,
            code="SERVER_NON_STANDARD_PORT",
            severity="LOW",
            title=f"Non-Standard Payment Port ({port})",
            description=f"Server listens on port {port} instead of standard HTTPS port 443.",
            remediation="Expose production payment APIs behind standard port 443.",
            penalty=10,
        )

    if any(seg in path for seg in ("/test", "/sandbox", "/v0/", "/beta")):
        penalty += _add_violation(
            violations,
            code="SERVER_TEST_OR_DEPRECATED_PATH",
            severity="MEDIUM",
            title="Sandbox or Deprecated API Route",
            description=f"Endpoint path '{parsed.path}' references a test, sandbox, or deprecated API version.",
            remediation="Route live payments exclusively through hardened production API versions.",
            penalty=15,
        )

    if security_headers_present is False:
        missing = probe_summary.get("missing_headers") or [
            "Strict-Transport-Security",
            "X-Content-Type-Options",
            "X-Frame-Options",
        ]
        penalty += _add_violation(
            violations,
            code="SERVER_MISSING_SECURITY_HEADERS",
            severity="MEDIUM",
            title="Missing HTTP Security Headers",
            description=f"Gateway response is missing hardened headers: {', '.join(missing)}.",
            remediation="Configure HSTS, X-Content-Type-Options: nosniff, and X-Frame-Options: DENY.",
            penalty=15,
        )

    if latency_ms is not None and latency_ms > 1500.0:
        high = latency_ms > 3000.0
        penalty += _add_violation(
            violations,
            code="SERVER_HIGH_LATENCY",
            severity="HIGH" if high else "MEDIUM",
            title="Elevated Payment Server Latency",
            description=f"Observed latency of {latency_ms:.0f} ms exceeds the 1500 ms SLA threshold.",
            remediation="Optimize upstream gateway pools, connection reuse, and regional routing.",
            penalty=25 if high else 15,
        )

    if error_rate_percent is not None and error_rate_percent > 2.0:
        high = error_rate_percent >= 5.0
        penalty += _add_violation(
            violations,
            code="SERVER_ELEVATED_ERROR_RATE",
            severity="HIGH" if high else "MEDIUM",
            title="Elevated 5xx / Timeout Error Rate",
            description=f"Observed error rate of {error_rate_percent:.2f}% exceeds the 2.0% threshold.",
            remediation="Inspect gateway logs, enable idempotent retries, and fail over unhealthy nodes.",
            penalty=30 if high else 15,
        )

    if pci_dss_compliant is False:
        penalty += _add_violation(
            violations,
            code="SERVER_NON_PCI_COMPLIANT",
            severity="HIGH",
            title="PCI-DSS Compliance Attestation Missing",
            description="Payment server is marked non-compliant with PCI-DSS tokenization/encryption controls.",
            remediation="Enforce card-data tokenization and complete PCI-DSS SAQ/ROC validation.",
            penalty=30,
        )

    safe_score = round(max(0.0, 100.0 - penalty), 2)
    verdict = _verdict_from_score(safe_score)
    predicted_issues = _build_server_predictions(violations)

    return {
        "inspection_type": "SERVER",
        "server_url": server_url,
        "safe_score": safe_score,
        "verdict": verdict,
        "violation_count": len(violations),
        "violations": violations,
        "predicted_issues": predicted_issues,
        "telemetry": {
            "scheme": scheme,
            "host": host,
            "tls_version": tls_version,
            "latency_ms": latency_ms,
            "error_rate_percent": error_rate_percent,
            "pci_dss_compliant": bool(pci_dss_compliant),
            "probe": probe_summary,
        },
    }
