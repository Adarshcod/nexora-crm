"""Synchronous Meta Graph API client used directly by Django and Celery.

The original product used a second internal automation service. Nexora keeps the
same narrow service interface while talking to Meta directly, which removes an
extra deployable and keeps template configuration inside the CRM.
"""

import hashlib
import re
from pathlib import Path
from typing import Any

import httpx
from django.conf import settings


class WhatsAppServiceError(Exception):
    def __init__(self, message: str, *, status_code: int = 502, code: str = ""):
        super().__init__(message)
        self.status_code = status_code
        self.code = code


def _base_url() -> str:
    return f"https://graph.facebook.com/{settings.META_GRAPH_API_VERSION}"


def _auth_headers(*, json_content: bool = True) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {settings.META_ACCESS_TOKEN}"}
    if json_content:
        headers["Content-Type"] = "application/json"
    return headers


def _ensure_configured(*names: str) -> None:
    missing = [name for name in names if not getattr(settings, name, "")]
    if missing:
        raise WhatsAppServiceError(
            f"Meta integration is not configured: {', '.join(missing)}",
            status_code=503,
            code="META_NOT_CONFIGURED",
        )


def _graph_request(method: str, path: str, *, timeout: float = 30, **kwargs: Any) -> dict[str, Any]:
    _ensure_configured("META_ACCESS_TOKEN")
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.request(
                method,
                f"{_base_url()}/{path.lstrip('/')}",
                headers=_auth_headers(),
                **kwargs,
            )
    except (httpx.ConnectError, httpx.TimeoutException) as exc:
        raise WhatsAppServiceError("Meta API is temporarily unavailable") from exc
    return _parse_response(response)


def _parse_response(response: httpx.Response) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        data = {}
    if response.is_error:
        error = data.get("error", {}) if isinstance(data, dict) else {}
        raise WhatsAppServiceError(
            str(error.get("message") or "Meta API request failed"),
            status_code=response.status_code,
            code=str(error.get("code") or ""),
        )
    return data


def request(
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
    *,
    timeout: float = 30,
) -> dict[str, Any]:
    normalized = "/" + path.strip("/")
    if normalized == "/templates" and method.upper() == "GET":
        return {"results": _list_templates(timeout=timeout)}
    if normalized == "/templates" and method.upper() == "POST":
        return _create_template(payload or {}, timeout=timeout)
    if normalized == "/templates/subscribe" and method.upper() == "POST":
        _ensure_configured("META_WABA_ID")
        return _graph_request("POST", f"{settings.META_WABA_ID}/subscribed_apps", timeout=timeout)
    if normalized == "/templates/connection" and method.upper() == "GET":
        _ensure_configured("META_PHONE_NUMBER_ID")
        return _graph_request(
            "GET",
            settings.META_PHONE_NUMBER_ID,
            params={"fields": "id,display_phone_number,verified_name,quality_rating,status"},
            timeout=timeout,
        )
    if normalized == "/send" and method.upper() == "POST":
        return _send_template(payload or {}, timeout=timeout)
    raise WhatsAppServiceError("Unsupported Meta operation", status_code=400, code="UNSUPPORTED_OPERATION")


def readiness() -> dict[str, Any]:
    required = ("META_ACCESS_TOKEN", "META_APP_ID", "META_APP_SECRET", "META_WABA_ID", "META_PHONE_NUMBER_ID")
    missing = [name for name in required if not getattr(settings, name, "")]
    return {
        "status": "ready" if not missing else "not_configured",
        "provider": "meta_graph_api",
        "missing": missing,
    }


def _list_templates(*, timeout: float) -> list[dict[str, Any]]:
    _ensure_configured("META_WABA_ID")
    templates: list[dict[str, Any]] = []
    after = ""
    for _ in range(20):
        params = {
            "fields": "id,name,status,category,language,components,rejected_reason",
            "limit": 250,
        }
        if after:
            params["after"] = after
        data = _graph_request("GET", f"{settings.META_WABA_ID}/message_templates", params=params, timeout=timeout)
        templates.extend(data.get("data") or [])
        next_after = ((data.get("paging") or {}).get("cursors") or {}).get("after")
        if not next_after or next_after == after:
            break
        after = str(next_after)
    return templates


def _create_template(payload: dict[str, Any], *, timeout: float) -> dict[str, Any]:
    _ensure_configured("META_WABA_ID")
    body: dict[str, Any] = {"type": "BODY", "text": payload["body_text"]}
    if payload.get("variable_examples"):
        body["example"] = {"body_text": [payload["variable_examples"]]}
    components: list[dict[str, Any]] = []
    if payload.get("header_type", "NONE") != "NONE":
        components.append({
            "type": "HEADER",
            "format": payload["header_type"],
            "example": {"header_handle": [payload["header_handle"]]},
        })
    components.append(body)
    if payload.get("footer_text"):
        components.append({"type": "FOOTER", "text": payload["footer_text"]})
    return _graph_request(
        "POST",
        f"{settings.META_WABA_ID}/message_templates",
        json={
            "name": payload["name"],
            "category": payload["category"],
            "language": payload["language"],
            "components": components,
        },
        timeout=timeout,
    )


def _send_template(payload: dict[str, Any], *, timeout: float) -> dict[str, Any]:
    _ensure_configured("META_PHONE_NUMBER_ID")
    digits = re.sub(r"\D", "", str(payload.get("phone") or ""))
    if len(digits) == 10:
        digits = f"91{digits}"
    if not digits or len(digits) < 10 or len(digits) > 15:
        raise WhatsAppServiceError("Recipient phone number is invalid", status_code=400)

    components: list[dict[str, Any]] = []
    if payload.get("header_media_type") and payload.get("header_media_id"):
        media_key = str(payload["header_media_type"]).lower()
        media_value = {"id": payload["header_media_id"]}
        if media_key == "document" and payload.get("header_filename"):
            media_value["filename"] = payload["header_filename"]
        components.append({"type": "header", "parameters": [{"type": media_key, media_key: media_value}]})
    if payload.get("parameters"):
        components.append({"type": "body", "parameters": [{"type": "text", "text": str(value)} for value in payload["parameters"]]})

    data = _graph_request(
        "POST",
        f"{settings.META_PHONE_NUMBER_ID}/messages",
        json={
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": digits,
            "type": "template",
            "template": {
                "name": payload["template"],
                "language": {"code": payload["language"]},
                **({"components": components} if components else {}),
            },
        },
        timeout=timeout,
    )
    messages = data.get("messages") or []
    if not messages or not messages[0].get("id"):
        raise WhatsAppServiceError("Meta accepted the request without returning a message ID")
    return {"message_id": str(messages[0]["id"]), "log_id": payload.get("log_id")}


def upload_file(path: str, file_obj, *, filename: str, content_type: str, timeout: float = 180) -> dict[str, Any]:
    if path.rstrip("/").endswith("template-sample"):
        return {"handle": _upload_template_sample(file_obj, filename, content_type, timeout=timeout)}
    return {"media_id": _upload_runtime_media(file_obj, filename, content_type, timeout=timeout)}


def _upload_runtime_media(file_obj, filename: str, content_type: str, *, timeout: float) -> str:
    _ensure_configured("META_PHONE_NUMBER_ID")
    file_obj.seek(0)
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(
                f"{_base_url()}/{settings.META_PHONE_NUMBER_ID}/media",
                headers=_auth_headers(json_content=False),
                data={"messaging_product": "whatsapp"},
                files={"file": (Path(filename).name[:255], file_obj, content_type)},
            )
    except httpx.RequestError as exc:
        raise WhatsAppServiceError("Meta media upload is temporarily unavailable") from exc
    media_id = str(_parse_response(response).get("id") or "")
    if not media_id:
        raise WhatsAppServiceError("Meta did not return a media ID")
    return media_id


def _upload_template_sample(file_obj, filename: str, content_type: str, *, timeout: float) -> str:
    _ensure_configured("META_APP_ID")
    file_obj.seek(0)
    digest = hashlib.sha256()
    size = 0
    for chunk in iter(lambda: file_obj.read(1024 * 1024), b""):
        digest.update(chunk)
        size += len(chunk)
    file_obj.seek(0)
    headers = {"Authorization": f"OAuth {settings.META_ACCESS_TOKEN}"}
    try:
        with httpx.Client(timeout=timeout) as client:
            session = _parse_response(client.post(
                f"{_base_url()}/{settings.META_APP_ID}/uploads",
                headers=headers,
                params={"file_name": Path(filename).name[:255], "file_length": size, "file_type": content_type},
            ))
            upload_id = str(session.get("id") or "")
            if not upload_id:
                raise WhatsAppServiceError("Meta did not create an upload session")
            data = _parse_response(client.post(
                f"{_base_url()}/{upload_id}",
                headers={**headers, "file_offset": "0", "Content-Length": str(size)},
                content=file_obj,
            ))
    except httpx.RequestError as exc:
        raise WhatsAppServiceError("Meta template media upload is temporarily unavailable") from exc
    handle = str(data.get("h") or "")
    if not handle:
        raise WhatsAppServiceError("Meta did not return a template media handle")
    return handle
