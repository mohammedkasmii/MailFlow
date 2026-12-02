"""Gmail ``format=full`` message -> MailFlow ingestion item. Text only: HTML is never stored or rendered (no remote
images, tracking pixels or scripts can execute); attachments contribute metadata only (their content is never
fetched)."""
from __future__ import annotations

import base64
import re
from datetime import UTC, datetime
from email.header import decode_header, make_header
from email.message import Message
from email.utils import getaddresses, parseaddr
from html.parser import HTMLParser
from typing import Any

MAX_BODY_CHARS = 100_000
_REPLY_MARKER = re.compile(
    r"^\s*(?:Le .{3,200} a écrit\s*:|On .{3,200} wrote\s*:|-{2,}\s*(?:Original Message|Message d'origine|"
    r"Message transféré|Forwarded message)\s*-{2,})\s*$", re.IGNORECASE)


def _header(headers: list[dict[str, str]], name: str) -> str:
    for h in headers or []:
        if h.get("name", "").lower() == name.lower():
            try:
                return str(make_header(decode_header(h.get("value", ""))))
            except Exception:  # noqa: BLE001 - malformed encoded words: keep the raw value
                return h.get("value", "")
    return ""


def _charset(headers: list[dict[str, str]]) -> str:
    msg = Message()
    msg["Content-Type"] = next((h.get("value", "") for h in headers or [] if h.get("name", "").lower() == "content-type"),
                               "text/plain")
    return msg.get_content_charset() or "utf-8"


def _decode(part: dict[str, Any]) -> str:
    data = (part.get("body") or {}).get("data")
    if not data:
        return ""
    raw = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
    try:
        return raw.decode(_charset(part.get("headers") or []), errors="replace")
    except LookupError:  # unknown charset name
        return raw.decode("utf-8", errors="replace")


class _TextExtractor(HTMLParser):
    """HTML -> plain text. Scripts, styles and images are dropped; nothing is fetched."""
    _BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "table", "blockquote", "hr"}
    _SKIP = {"script", "style", "head", "title"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in self._SKIP:
            self._skip += 1
        elif tag in self._BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self._SKIP and self._skip:
            self._skip -= 1
        elif tag in self._BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.out.append(data)


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    parser.close()
    text = "".join(parser.out)
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t\r\f\v]+", " ", text)).strip()


def _walk(part: dict[str, Any], texts: list[str], htmls: list[str], attachments: list[dict[str, Any]]) -> None:
    mime = (part.get("mimeType") or "").lower()
    headers = part.get("headers") or []
    disposition = _header(headers, "Content-Disposition").lower()
    filename = part.get("filename") or ""
    if filename or disposition.startswith("attachment"):
        attachments.append({"filename": filename or "(sans nom)", "mime_type": mime or None,
                            "size_bytes": (part.get("body") or {}).get("size")})
        return  # never descend into attachments
    if mime.startswith("multipart/"):
        for child in part.get("parts") or []:
            _walk(child, texts, htmls, attachments)
    elif mime == "text/plain":
        texts.append(_decode(part))
    elif mime == "text/html":
        htmls.append(_decode(part))


def split_quoted(text: str) -> tuple[str, str]:
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.startswith(">") or _REPLY_MARKER.match(line):
            if i == 0:
                break
            return "\n".join(lines[:i]).rstrip(), "\n".join(lines[i:]).strip()
    return text.strip(), ""


def parse_message(msg: dict[str, Any]) -> dict[str, Any]:
    payload = msg.get("payload") or {}
    headers = payload.get("headers") or []
    texts, htmls, attachments = [], [], []
    _walk(payload, texts, htmls, attachments)
    body = next((t for t in texts if t.strip()), "") or (html_to_text(htmls[0]) if htmls else "")
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    truncated = len(body) > MAX_BODY_CHARS
    body = body[:MAX_BODY_CHARS]
    current, quoted = split_quoted(body)
    sender_name, sender_email = parseaddr(_header(headers, "From"))
    recipients = [{"kind": kind, "name": name or None, "email": email}
                  for kind in ("to", "cc")
                  for name, email in getaddresses([_header(headers, kind)]) if email]
    received = datetime.fromtimestamp(int(msg.get("internalDate") or 0) / 1000, tz=UTC)
    return {
        "external_id": msg["id"], "thread_id": msg.get("threadId"), "received_at": received.isoformat(),
        "sender_name": sender_name or None, "sender_email": sender_email or "(expéditeur inconnu)",
        "subject": _header(headers, "Subject") or "(sans objet)",
        "body_text": current or ("(message sans texte)" if not quoted else ""), "quoted_history": quoted,
        "attachments": attachments, "recipients": recipients, "body_truncated": truncated,
    }
