"""One optional OpenAI-compatible configuration per site account."""

import ipaddress
import os
import socket
from urllib.parse import urlsplit

import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, SecretStr, StringConstraints
from sqlalchemy import ForeignKey, String, Text, delete
from sqlalchemy.orm import Mapped, Session, mapped_column
from typing import Annotated

from . import llm
from .config import settings
from .db import Base, get_db
from .accounts import workspace_account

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


def provider_config(name, db, user):
    if name == PERSONAL_MODEL and user is not None:
        row = db.get(ModelProfile, user.id)
        if row is None:
            raise HTTPException(422, "请先在首页保存个人模型，或选择站点模型。")
        try:
            secret = cipher().decrypt(row.encrypted_key.encode()).decode()
        except InvalidToken as exc:
            raise HTTPException(503, "个人模型密钥无法读取，请重新保存。") from exc
        return {"name": PERSONAL_MODEL, "base_url": row.base_url, "model": row.model, "api_key": secret,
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


@router.get("/model")
def current_model(user=Depends(workspace_account), db: Session = Depends(get_db)):
    return profile_info(db.get(ModelProfile, user.id))


@router.put("/model")
def save_model(body: ModelInput, user=Depends(workspace_account), db: Session = Depends(get_db)):
    public_endpoint(body.base_url)
    row = db.get(ModelProfile, user.id)
    key = body.api_key.get_secret_value().strip() if body.api_key else ""
    if len(key) > 2048 or any(char in key for char in ("\r", "\n")):
        raise HTTPException(422, "API Key 格式不正确。")
    if not key and (not row or row.base_url != body.base_url.rstrip("/")):
        raise HTTPException(422, "首次配置或修改模型地址时，请输入 API Key。")
    encrypted = cipher().encrypt(key.encode()).decode() if key else row.encrypted_key
    row = db.merge(ModelProfile(user_id=user.id, base_url=body.base_url.rstrip("/"), model=body.model,
                                encrypted_key=encrypted))
    db.commit()
    return profile_info(row)


@router.delete("/model", status_code=204)
def remove_model(user=Depends(workspace_account), db: Session = Depends(get_db)):
    db.execute(delete(ModelProfile).where(ModelProfile.user_id == user.id))
    db.commit()


@router.post("/model/test")
def test_connection(user=Depends(workspace_account), db: Session = Depends(get_db)):
    provider = provider_config(PERSONAL_MODEL, db, user)
    db.rollback()
    try:
        llm.chat(provider, "请只回答 OK。", "连接测试", timeout=10)
    except llm.LLMError:
        raise HTTPException(502, "连接测试失败，请核对模型地址、模型名称和 API Key。") from None
    return {"connected": True}


@router.get("/providers")
def list_models(user=Depends(workspace_account), db: Session = Depends(get_db)):
    row = db.get(ModelProfile, user.id)
    choices = [{"name": item["name"], "model": item["model"]} for item in settings.llm_providers]
    if row:
        choices.insert(0, {"name": PERSONAL_MODEL, "model": row.model, "label": "个人模型"})
    return choices
