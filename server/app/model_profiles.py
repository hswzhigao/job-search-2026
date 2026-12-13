"""Account-scoped chat models. Existing personal-model references remain stable."""

import ipaddress
import os
import socket
from uuid import uuid4
from urllib.parse import urlsplit

import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, SecretStr, StringConstraints
from sqlalchemy import ForeignKey, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column
from typing import Annotated

from . import llm
from .config import settings
from .db import Base, get_db
from .accounts import UserAccount, workspace_account

class ModelRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def validate(request):
            try:
                return await handler(request)
            except RequestValidationError as exc:
                raise HTTPException(422, "请检查模型地址、模型名称和密钥格式。") from exc

        return validate


router = APIRouter(prefix="/api/workspace", tags=["model settings"], route_class=ModelRoute)
PERSONAL_MODEL = "personal-model"


class ModelProfile(Base):
    __tablename__ = "account_model_profile"

    user_id: Mapped[str] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), primary_key=True)
    base_url: Mapped[str] = mapped_column(String(500))
    model: Mapped[str] = mapped_column(String(160))
    encrypted_key: Mapped[str] = mapped_column(Text)


class AdditionalModel(Base):
    __tablename__ = "account_extra_model"
    user_id: Mapped[str] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), primary_key=True)
    name: Mapped[str] = mapped_column(String(48), primary_key=True)
    base_url: Mapped[str] = mapped_column(String(500))
    model: Mapped[str] = mapped_column(String(160))
    encrypted_key: Mapped[str] = mapped_column(Text)


class ModelPreference(Base):
    __tablename__ = "account_model_preference"
    user_id: Mapped[str] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), primary_key=True)
    name: Mapped[str] = mapped_column(String(48))


class ModelInput(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)
    base_url: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    model: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    api_key: SecretStr | None = None


def cipher():
    key = os.environ.get("MODEL_PROFILE_ENCRYPTION_KEY", "")
    try:
        return Fernet(key.encode())
    except ValueError as exc:
        raise HTTPException(503, "个人模型密钥存储尚未配置。") from exc


def public_endpoint(base_url):
    try:
        url = urlsplit(base_url)
        host = url.hostname
        if (url.scheme != "https" or not host or url.port not in (None, 443)
                or url.username or url.password or url.query or url.fragment
                or any(char in base_url for char in ("\\", "\r", "\n", "\t", " "))):
            raise ValueError
        parsed = httpx.URL(base_url)
        host = parsed.raw_host.decode("ascii")
        if "%" in host or not host:
            raise ValueError
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        ips = sorted({ipaddress.ip_address(entry[4][0]) for entry in addresses}, key=lambda ip: (ip.version, int(ip)))
        if not ips or any(not ip.is_global or ip.is_multicast or ip.is_reserved for ip in ips):
            raise ValueError
        if any(ip.version == 6 and (ip.ipv4_mapped or ip.sixtofour or ip.teredo
               or ip in ipaddress.ip_network("64:ff9b::/96")) for ip in ips):
            raise ValueError
        return parsed, ips
    except (OSError, ValueError, httpx.InvalidURL) as exc:
        raise HTTPException(422, "请输入可解析的公网 HTTPS 模型地址（443 端口）。") from exc


def post_to_personal_model(url, payload, headers, timeout):
    try:
        parsed, ips = public_endpoint(url)
    except HTTPException as exc:
        raise llm.LLMError("个人模型地址不可用。") from exc
    # Not every Chat Completions model accepts an explicit sampling temperature.
    if urlsplit(url).hostname in {"api.openai.com", "openrouter.ai"}:
        payload = {k: v for k, v in payload.items() if k != "temperature"}
    # Check and pin the resolved IP, while keeping the original TLS identity.
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=timeout) as client:
        for ip in ips[:4]:
            try:
                return client.post(parsed.copy_with(host=str(ip)), json=payload,
                                   headers={**headers, "Host": parsed.raw_host.decode("ascii")},
                                   extensions={"sni_hostname": parsed.raw_host.decode("ascii")})
            except httpx.ConnectError:
                continue
    raise llm.LLMError("无法连接个人模型。")


PREFIX = "personal-model-"
SERVICES = {
    "api.deepseek.com": "DeepSeek",
    "api.openai.com": "OpenAI",
    "openrouter.ai": "OpenRouter",
}


def owned(db, uid, name):
    # Do not reinterpret a saved interview's provider as the user's new default.
    if name == PERSONAL_MODEL:
        return db.get(ModelProfile, uid)
    if name.startswith(PREFIX):
        return db.get(AdditionalModel, (uid, name))
    return None


def require_owned(db, uid, name):
    row = owned(db, uid, name)
    if row is None:
        raise HTTPException(404, "未找到个人模型，请刷新列表。")
    return row


def provider_config(name, db, user):
    if user is not None and (name == PERSONAL_MODEL or name.startswith(PREFIX)):
        row = owned(db, user.id, name)
        if row is None:
            raise HTTPException(422, "所选个人模型已不可用，请重新选择模型。")
        try:
            secret = cipher().decrypt(row.encrypted_key.encode()).decode()
        except InvalidToken as exc:
            raise HTTPException(503, "个人模型密钥无法读取，请重新保存。") from exc
        return {"name": name, "base_url": row.base_url, "model": row.model, "api_key": secret,
                "transport": post_to_personal_model}
    try:
        provider = settings.provider(name)
    except ValueError as exc:
        raise HTTPException(422, "未找到所选模型，请重新选择。") from exc
    if not provider.get("api_key"):
        raise HTTPException(422, "该模型缺少 API Key。")
    return provider


def profile_info(row):
    return {"base_url": row.base_url, "model": row.model, "has_api_key": True} if row else None


def profiles(db, uid):
    legacy = db.get(ModelProfile, uid)
    rows = [(PERSONAL_MODEL, legacy)] if legacy else []
    extra = db.scalars(select(AdditionalModel).where(AdditionalModel.user_id == uid)
                       .order_by(AdditionalModel.model, AdditionalModel.name))
    rows.extend((row.name, row) for row in extra)
    preference = db.get(ModelPreference, uid)
    if preference:
        rows.sort(key=lambda pair: pair[0] != preference.name)
    return rows


def personal_list(db, uid):
    result = []
    for name, row in profiles(db, uid):
        host = urlsplit(row.base_url).hostname
        result.append({**profile_info(row), "name": name, "default": not result,
                       "label": SERVICES.get(host, host)})
    return result


def lock_account(db, uid):
    db.scalar(select(UserAccount.id).where(UserAccount.id == uid).with_for_update())


def write_model(body, db, uid, name=None, legacy=False):
    url = body.base_url.rstrip("/")
    if url.lower().endswith("/chat/completions"):
        raise HTTPException(422, "只需填写基础地址，去掉末尾的 /chat/completions。")
    public_endpoint(url)
    lock_account(db, uid)
    row = owned(db, uid, name) if name else None
    if name and row is None and not legacy:
        raise HTTPException(404, "未找到个人模型，请刷新列表。")
    rows = profiles(db, uid)
    if any(other != name and item.base_url == url and item.model == body.model for other, item in rows):
        raise HTTPException(409, "此地址和模型已保存，可直接编辑已有配置。")
    key = body.api_key.get_secret_value().strip() if body.api_key else ""
    if len(key) > 2048 or not key.isascii() or any(not 33 <= ord(c) <= 126 for c in key):
        raise HTTPException(422, "API Key 格式不正确。")
    if not key and (not row or row.base_url != url):
        raise HTTPException(422, "首次配置或修改模型地址时，请输入 API Key。")
    if row is None:
        if legacy:
            row = ModelProfile(user_id=uid)
        else:
            name = PREFIX + uuid4().hex
            row = AdditionalModel(user_id=uid, name=name)
        db.add(row)
    row.base_url, row.model = url, body.model
    if key:
        row.encrypted_key = cipher().encrypt(key.encode()).decode()
    if not db.get(ModelPreference, uid):
        db.add(ModelPreference(user_id=uid, name=rows[0][0] if rows else name))
    db.commit()
    return row


def delete_model(db, uid, name, legacy=False):
    lock_account(db, uid)
    row = owned(db, uid, name) if legacy else require_owned(db, uid, name)
    if row:
        pref = db.get(ModelPreference, uid)
        if pref and pref.name == name:
            remaining = [key for key, _ in profiles(db, uid) if key != name]
            if remaining:
                pref.name = remaining[0]
            else:
                db.delete(pref)
        db.delete(row)
        db.commit()


def check_connection(name, db, user):
    require_owned(db, user.id, name)
    provider = provider_config(name, db, user)
    db.rollback()
    try:
        if not llm.chat(provider, "请只回答 OK。", "连接测试", timeout=15).strip():
            raise llm.LLMError("empty response")
    except llm.LLMError:
        raise HTTPException(502, "连接测试失败，请核对模型地址、模型名称、API Key 和账户额度。") from None
    return {"connected": True}


@router.get("/models")
def get_models(user=Depends(workspace_account), db: Session = Depends(get_db)):
    return personal_list(db, user.id)


@router.post("/models", status_code=201)
def add_model(body: ModelInput, user=Depends(workspace_account), db: Session = Depends(get_db)):
    write_model(body, db, user.id)
    return personal_list(db, user.id)


@router.put("/models/{name}")
def edit_model(name: str, body: ModelInput, user=Depends(workspace_account), db: Session = Depends(get_db)):
    write_model(body, db, user.id, name)
    return personal_list(db, user.id)


@router.post("/models/{name}/default")
def set_default(name: str, user=Depends(workspace_account), db: Session = Depends(get_db)):
    lock_account(db, user.id)
    require_owned(db, user.id, name)
    db.merge(ModelPreference(user_id=user.id, name=name))
    db.commit()
    return personal_list(db, user.id)


@router.delete("/models/{name}")
def drop_model(name: str, user=Depends(workspace_account), db: Session = Depends(get_db)):
    delete_model(db, user.id, name)
    return personal_list(db, user.id)


@router.post("/models/{name}/test")
def test_model(name: str, user=Depends(workspace_account), db: Session = Depends(get_db)):
    return check_connection(name, db, user)


# Older clients only read or change their original slot.
@router.get("/model")
def current_model(user=Depends(workspace_account), db: Session = Depends(get_db)):
    return profile_info(db.get(ModelProfile, user.id))


@router.put("/model")
def save_model(body: ModelInput, user=Depends(workspace_account), db: Session = Depends(get_db)):
    return profile_info(write_model(body, db, user.id, PERSONAL_MODEL, legacy=True))


@router.delete("/model", status_code=204)
def remove_model(user=Depends(workspace_account), db: Session = Depends(get_db)):
    delete_model(db, user.id, PERSONAL_MODEL, legacy=True)


@router.post("/model/test")
def test_connection(user=Depends(workspace_account), db: Session = Depends(get_db)):
    return check_connection(PERSONAL_MODEL, db, user)


@router.get("/providers")
def list_models(user=Depends(workspace_account), db: Session = Depends(get_db)):
    choices = [{"name": row["name"], "model": row["model"], "label": "个人 · " + row["label"]}
               for row in personal_list(db, user.id)]
    return choices + [{"name": item["name"], "model": item["model"]} for item in settings.llm_providers]
