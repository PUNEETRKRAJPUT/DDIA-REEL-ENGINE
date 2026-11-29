"""Budgeted, text-only Responses requests with an injectable transport."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_CEILING
from http.client import HTTPSConnection
import json
import re
from time import monotonic
from urllib.parse import urlsplit

from budget import BudgetError, REQUEST_CAP, TOTAL_CAP
from episode import nonfinite, spec_digest, unique_object

MAX_ATTEMPTS = 3
MAX_REQUEST_BYTES = 128_000
MAX_RESPONSE_BYTES = 262_144
PROJECT_ID = re.compile(r"proj_[a-zA-Z0-9_-]{1,100}")


class AuthoringError(ValueError):
    pass


class NotSent(Exception):
    """The connection failed before the transport attempted HTTP dispatch."""


def strict_json(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=nonfinite)


@dataclass(frozen=True)
class Pricing:
    model: str
    context_tokens: int
    input_rate: Decimal
    output_rate: Decimal
    max_output_tokens: int
    funded_microdollars: int
    verified_on: date
    expires_on: date
    max_attempts: int = 2
    project_id: str | None = None

    def check(self, today=None):
        today = today or date.today()
        if not self.verified_on <= today <= self.expires_on <= self.verified_on + timedelta(days=7):
            raise AuthoringError("Pricing and pilot funding verification are missing, expired or too old")
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", self.model):
            raise AuthoringError("Enter the exact API model snapshot ID")
        if (type(self.context_tokens) is not int or not 1 <= self.context_tokens <= 10_000_000
                or type(self.max_output_tokens) is not int
                or not 1 <= self.max_output_tokens <= min(self.context_tokens, 32_768)
                or type(self.funded_microdollars) is not int
                or not 1 <= self.funded_microdollars <= TOTAL_CAP
                or type(self.max_attempts) is not int or not 1 <= self.max_attempts <= MAX_ATTEMPTS
                or not all(rate.is_finite() and 0 < rate <= 10_000 for rate in
                           (self.input_rate, self.output_rate))):
            raise AuthoringError("Missing or invalid model limits, prices, funding or retry count")
        if self.maximum > min(REQUEST_CAP, self.funded_microdollars):
            raise AuthoringError("Maximum request estimate exceeds the funded per-request cap")
        if self.project_id is not None and (
                not isinstance(self.project_id, str) or not PROJECT_ID.fullmatch(self.project_id)):
            raise AuthoringError("Invalid OpenAI project ID")

    def cost(self, input_tokens, output_tokens):
        # USD per million tokens is numerically equal to microdollars per token.
        amount = input_tokens * self.input_rate + output_tokens * self.output_rate
        return int(amount.to_integral_value(rounding=ROUND_CEILING))

    @property
    def maximum(self):
        # The verified model context limit bounds accepted text input, including framing.
        return self.cost(self.context_tokens, self.max_output_tokens)


def load_pricing(path):
    try:
        data = strict_json(path.read_text(encoding="utf-8"))
        if data["currency"] != "USD" or data["service_tier"] != "default":
            raise ValueError("Use USD standard-tier text pricing")
        if not isinstance(data["model"], str) or not re.fullmatch(
            r".+-[0-9]{4}-[0-9]{2}-[0-9]{2}", data["model"]
        ):
            raise ValueError("Use a dated model snapshot ID for live pricing")
        for key in ("input_usd_per_million", "output_usd_per_million"):
            if not isinstance(data[key], str) or not re.fullmatch(r"[0-9]{1,5}(?:\.[0-9]{1,8})?", data[key]):
                raise ValueError(f"{key} must be an exact decimal string")
        for key in ("pricing_url", "model_url"):
            url = urlsplit(data[key])
            if url.scheme != "https" or url.hostname not in {
                "openai.com", "platform.openai.com", "developers.openai.com"
            }:
                raise ValueError("Use official OpenAI pricing and model sources")
        pricing = Pricing(
            data["model"], data["context_tokens"], Decimal(data["input_usd_per_million"]),
            Decimal(data["output_usd_per_million"]), data["max_output_tokens"],
            data["funded_microdollars"], date.fromisoformat(data["verified_on"]),
            date.fromisoformat(data["expires_on"]), data.get("max_attempts", 2),
            data.get("project_id"),
        )
        pricing.check()
        return pricing
    except (ArithmeticError, AttributeError, KeyError, TypeError, ValueError) as exc:
        raise AuthoringError(f"Pricing configuration invalid: {exc}") from exc


class OpenAITransport:
    """One HTTPS POST per invocation. HTTP failures after dispatch are ambiguous."""

    def __init__(self, key, *, activated=False, project_id=None):
        if not activated or not key or not re.fullmatch(r"[!-~]+", key):
            raise AuthoringError("Live transport requires explicit activation and an API key")
        self.key = key
        self.project_id = project_id

    def send(self, stage, body, request_id):
        connection = HTTPSConnection("api.openai.com", timeout=150)
        try:
            try:
                connection.connect()
            except OSError as exc:
                raise NotSent("Connection failed before dispatch") from exc
            headers = {
                "Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
                "X-Client-Request-Id": request_id,
            }
            if self.project_id is not None:
                headers["OpenAI-Project"] = self.project_id
            connection.request("POST", "/v1/responses", body=body, headers=headers)
            response = connection.getresponse()
            if response.status != 200:
                raise AuthoringError(f"Responses API returned HTTP {response.status}")
            data = response.read(MAX_RESPONSE_BYTES + 1)
            if len(data) > MAX_RESPONSE_BYTES:
                raise AuthoringError("Responses result exceeds the local size limit")
            return strict_json(data.decode("utf-8"))
        finally:
            connection.close()


def trustworthy_cost(payload, pricing):
    if (not isinstance(payload, dict) or payload.get("model") != pricing.model
            or payload.get("service_tier") != "default"):
        raise AuthoringError("The returned model or service tier does not match verified pricing")
    usage = payload.get("usage")
    if not isinstance(usage, dict):
        raise AuthoringError("Response lacks trustworthy token usage")
    limits = {"input_tokens": pricing.context_tokens, "output_tokens": pricing.max_output_tokens}
    for field, limit in limits.items():
        if type(usage.get(field)) is not int or not 0 <= usage[field] <= limit:
            raise AuthoringError(f"Response has invalid {field}")
    if (type(usage.get("total_tokens")) is not int
            or usage["total_tokens"] != usage["input_tokens"] + usage["output_tokens"]
            or usage["input_tokens"] <= 0):
        raise AuthoringError("Response token totals are inconsistent")
    return pricing.cost(usage["input_tokens"], usage["output_tokens"])


def response_document(payload):
    if payload.get("status") != "completed":
        raise AuthoringError("The settled response is incomplete or failed")
    messages = payload.get("output")
    if not isinstance(messages, list) or any(not isinstance(item, dict) for item in messages):
        raise AuthoringError("Response has invalid message structure")
    output = []
    for item in messages:
        if item.get("type") == "reasoning":
            continue
        parts = item.get("content")
        if item.get("type") != "message" or item.get("role") != "assistant" or not isinstance(parts, list):
            raise AuthoringError("Expected only an assistant text response")
        for part in parts:
            if (not isinstance(part, dict) or part.get("type") != "output_text"
                    or not isinstance(part.get("text"), str)):
                raise AuthoringError("Response contains a refusal or unexpected output")
            output.append(part["text"])
    if len(output) != 1:
        raise AuthoringError("Expected one JSON document")
    data = strict_json(output[0])
    if not isinstance(data, dict):
        raise AuthoringError("Response JSON must be an object")
    return data


class BudgetedClient:
    def __init__(self, ledger, pricing, transport):
        self.ledger, self.pricing, self.transport = ledger, pricing, transport

    def request(self, reel_id, stage, messages, *, output_format=None, once=None):
        self.pricing.check()
        payload = {
            "model": self.pricing.model, "store": False, "service_tier": "default",
            "max_output_tokens": self.pricing.max_output_tokens, "input": messages,
            "truncation": "disabled", "text": {"format": output_format or {"type": "json_object"}},
        }
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        if len(body) > MAX_REQUEST_BYTES:
            raise AuthoringError("Authoring request exceeds the local size limit")
        request_identity = {"reel": reel_id, "stage": stage, "request": payload}
        if self.pricing.project_id is not None:
            request_identity["project"] = self.pricing.project_id
        digest = spec_digest(request_identity)
        logical_id = spec_digest({"project": self.pricing.project_id, "experiment": once,
                                  "reel": reel_id, "stage": stage}) if once else digest
        for attempt in range(self.pricing.max_attempts):
            request_id = f"{logical_id}-{attempt + 1}"
            previous = self.ledger.result(request_id)
            if previous is not None:
                kind, response, actual = previous
                if kind == "not_sent":
                    continue
                if once and response.get("_reelengine_digest") != digest:
                    raise BudgetError("This experiment stage already ran with different inputs")
                return response_document(response), {"request_id": request_id, "cache_hit": True,
                                                     "usage": response["usage"],
                                                     "usage_upper_microdollars": actual}
            self.ledger.reserve(request_id, reel_id, self.pricing.maximum, require_known=True)
            try:
                started = monotonic()
                response = self.transport.send(stage, body, request_id)
                latency = round(monotonic() - started, 3)
                actual = trustworthy_cost(response, self.pricing)
                if once:
                    response = {**response, "_reelengine_digest": digest}
                self.ledger.settle(request_id, actual, response=response)
            except NotSent:
                self.ledger.settle(request_id, 0, not_sent=True)
                continue
            except Exception as exc:
                raise BudgetError(f"Request outcome requires reconciliation; reserved ID {request_id}") from exc
            return response_document(response), {"request_id": request_id, "cache_hit": False,
                                                 "api_latency_seconds": latency, "usage": response["usage"],
                                                 "usage_upper_microdollars": actual,
                                                 "reserved_upper_microdollars": self.pricing.maximum}
        raise AuthoringError("All bounded pre-dispatch attempts were exhausted")
