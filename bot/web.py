"""HTTP server providing /health check and the full Web Admin Control Panel."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
from typing import Awaitable, Callable

from aiohttp import web

from .dashboard_ui import DASHBOARD_HTML
from .locales import t
from .manager import BotManager
from .providers import POPULAR_SERVICES, ProviderError

logger = logging.getLogger(__name__)
SESSION_COOKIE = "rana_admin_session"


def _make_cookie_signer(secret_key: str) -> tuple[
    Callable[[], str], Callable[[str], bool]
]:
    def sign() -> str:
        nonce = secrets.token_hex(16)
        sig = hmac.new(
            secret_key.encode("utf-8"), nonce.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        return f"{nonce}.{sig}"

    def verify(token: str) -> bool:
        if not token or "." not in token:
            return False
        nonce, sig = token.split(".", 1)
        expected = hmac.new(
            secret_key.encode("utf-8"), nonce.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(sig, expected)

    return sign, verify


async def start_web_server(
    manager: BotManager, port: int
) -> web.AppRunner:
    db = manager.db
    settings_svc = manager.settings_svc

    secret = await db.get_setting("session_secret")
    if not secret:
        secret = secrets.token_hex(32)
        await db.set_setting("session_secret", secret)

    sign_cookie, verify_cookie = _make_cookie_signer(secret)

    def _extract_token(request: web.Request) -> str:
        header_tok = request.headers.get("X-Admin-Token", "").strip()
        if header_tok:
            return header_tok
        return request.cookies.get(SESSION_COOKIE, "")

    def is_authenticated(request: web.Request) -> bool:
        return verify_cookie(_extract_token(request))

    def _set_session_cookie(request: web.Request, resp: web.Response, token: str) -> None:
        is_https = (
            request.secure
            or request.headers.get("X-Forwarded-Proto", "").lower() == "https"
        )
        if is_https:
            resp.set_cookie(
                SESSION_COOKIE,
                token,
                path="/",
                httponly=True,
                secure=True,
                samesite="None",
            )
        else:
            resp.set_cookie(
                SESSION_COOKIE,
                token,
                path="/",
                httponly=True,
                samesite="Lax",
            )

    def require_auth(
        handler: Callable[[web.Request], Awaitable[web.Response]],
    ) -> Callable[[web.Request], Awaitable[web.Response]]:
        async def wrapper(request: web.Request) -> web.Response:
            if not is_authenticated(request):
                return web.json_response({"error": "Unauthorized"}, status=401)
            return await handler(request)

        return wrapper

    # ---------- Public Routes ----------

    async def health(_request: web.Request) -> web.Response:
        return web.json_response(
            {
                "status": "ok",
                "bot_status": manager.status,
                "bot_username": manager.bot_username,
            }
        )

    async def index(_request: web.Request) -> web.Response:
        return web.Response(text=DASHBOARD_HTML, content_type="text/html")

    async def auth_status(request: web.Request) -> web.Response:
        has_pw = await settings_svc.has_dashboard_password()
        return web.json_response(
            {
                "has_password": has_pw,
                "authenticated": is_authenticated(request) if has_pw else False,
            }
        )

    async def setup_password(request: web.Request) -> web.Response:
        if await settings_svc.has_dashboard_password():
            return web.json_response(
                {"error": "Password already configured"}, status=400
            )
        body = await request.json()
        pw = str(body.get("password") or "")
        if len(pw) < 4:
            return web.json_response(
                {"error": "Password must be at least 4 characters"}, status=400
            )
        await settings_svc.set_dashboard_password(pw)
        token = sign_cookie()
        resp = web.json_response({"ok": True, "token": token})
        _set_session_cookie(request, resp, token)
        return resp

    async def login(request: web.Request) -> web.Response:
        body = await request.json()
        pw = str(body.get("password") or "")
        if not await settings_svc.verify_dashboard_password(pw):
            return web.json_response({"error": "Invalid password"}, status=403)
        token = sign_cookie()
        resp = web.json_response({"ok": True, "token": token})
        _set_session_cookie(request, resp, token)
        return resp

    async def logout(_request: web.Request) -> web.Response:
        resp = web.json_response({"ok": True})
        resp.del_cookie(SESSION_COOKIE, path="/")
        return resp

    # ---------- Protected Admin API ----------

    @require_auth
    async def overview(_request: web.Request) -> web.Response:
        live = await settings_svc.get_live()
        stats = await db.get_stats()
        provider_bal = None
        if manager.provider is not None:
            try:
                provider_bal = await manager.provider.get_balance()
            except ProviderError:
                provider_bal = None
        return web.json_response(
            {
                "store_name": live.store_name,
                "currency_symbol": live.currency_symbol,
                "bot_status": manager.status,
                "bot_enabled": live.bot_enabled,
                "bot_username": manager.bot_username,
                "bot_error": manager.last_error,
                "stats": stats,
                "provider_balance": provider_bal,
            }
        )

    @require_auth
    async def get_settings(_request: web.Request) -> web.Response:
        live = await settings_svc.get_live()
        return web.json_response(
            {
                "store_name": live.store_name,
                "bot_enabled": live.bot_enabled,
                "bot_token": live.bot_token,
                "admin_ids": ",".join(str(i) for i in live.admin_ids),
                "support_username": live.support_username,
                "sms_provider": live.sms_provider,
                "sms_api_key": live.sms_api_key,
                "sms_api_base_url": live.sms_api_base_url,
                "price_markup_percent": live.price_markup_percent,
                "currency_symbol": live.currency_symbol,
                "default_lang": live.default_lang,
                "payment_info": live.payment_info,
                "welcome_custom": live.welcome_custom,
                "confirm_instructions": live.confirm_instructions,
            }
        )

    @require_auth
    async def save_settings(request: web.Request) -> web.Response:
        body = await request.json()
        prev_live = await settings_svc.get_live()
        updates: dict[str, str] = {}

        str_fields = (
            "store_name",
            "bot_token",
            "admin_ids",
            "support_username",
            "sms_provider",
            "sms_api_key",
            "sms_api_base_url",
            "currency_symbol",
            "default_lang",
            "payment_info",
            "welcome_custom",
            "confirm_instructions",
        )
        for field in str_fields:
            if field in body:
                updates[field] = str(body[field])

        if "price_markup_percent" in body:
            try:
                updates["price_markup_percent"] = str(float(body["price_markup_percent"]))
            except (TypeError, ValueError):
                return web.json_response({"error": "Invalid markup"}, status=400)

        if "bot_enabled" in body:
            updates["bot_enabled"] = "1" if body["bot_enabled"] else "0"

        if updates:
            await db.set_many_settings(updates)

        new_live = await settings_svc.get_live()
        needs_restart = (
            new_live.bot_token != prev_live.bot_token
            or new_live.sms_provider != prev_live.sms_provider
            or new_live.sms_api_key != prev_live.sms_api_key
            or new_live.sms_api_base_url != prev_live.sms_api_base_url
        )
        if needs_restart or (manager.status != "running" and new_live.bot_token):
            await manager.restart()

        return web.json_response({"ok": True, "restarted": needs_restart})

    @require_auth
    async def bot_restart(_request: web.Request) -> web.Response:
        await manager.restart()
        return web.json_response(
            {
                "ok": manager.status == "running",
                "status": manager.status,
                "error": manager.last_error,
            }
        )

    @require_auth
    async def change_password(request: web.Request) -> web.Response:
        body = await request.json()
        pw = str(body.get("password") or "")
        if len(pw) < 4:
            return web.json_response({"error": "Password too short"}, status=400)
        await settings_svc.set_dashboard_password(pw)
        return web.json_response({"ok": True})

    # ---------- Services Management ----------

    @require_auth
    async def list_services(_request: web.Request) -> web.Response:
        live = await settings_svc.get_live()
        custom_codes = {s.code for s in live.custom_services}
        all_svcs = list(POPULAR_SERVICES) + list(live.custom_services)
        items = []
        for svc in all_svcs:
            rule = live.service_rules.get(svc.code, {})
            items.append(
                {
                    "code": svc.code,
                    "name": str(rule.get("name") or svc.name),
                    "emoji": str(rule.get("emoji") or svc.emoji),
                    "enabled": rule.get("enabled", True) is not False,
                    "fixed_price": float(rule.get("fixed_price") or 0),
                    "is_custom": svc.code in custom_codes,
                }
            )
        return web.json_response({"services": items})

    @require_auth
    async def update_service(request: web.Request) -> web.Response:
        body = await request.json()
        code = str(body.get("code") or "").strip().lower()
        if not code:
            return web.json_response({"error": "Missing service code"}, status=400)

        live = await settings_svc.get_live()
        rules = dict(live.service_rules)
        rules[code] = {
            "name": str(body.get("name") or "").strip(),
            "emoji": str(body.get("emoji") or "").strip(),
            "enabled": bool(body.get("enabled", True)),
            "fixed_price": float(body.get("fixed_price") or 0),
        }
        await db.set_setting("service_rules", json.dumps(rules, ensure_ascii=False))
        return web.json_response({"ok": True})

    @require_auth
    async def add_service(request: web.Request) -> web.Response:
        body = await request.json()
        code = str(body.get("code") or "").strip().lower().replace(" ", "_")
        name = str(body.get("name") or "").strip()
        if not code or not name:
            return web.json_response({"error": "Code and name are required"}, status=400)

        live = await settings_svc.get_live()
        existing_codes = {s.code for s in list(POPULAR_SERVICES) + list(live.custom_services)}
        if code in existing_codes:
            return web.json_response({"error": "Service code already exists"}, status=400)

        custom_list = [
            {
                "code": s.code,
                "name": s.name,
                "emoji": s.emoji,
                "fivesim_code": s.fivesim_code,
                "sms_activate_code": s.sms_activate_code,
            }
            for s in live.custom_services
        ]
        custom_list.append(
            {
                "code": code,
                "name": name,
                "emoji": str(body.get("emoji") or "📱").strip(),
                "fivesim_code": str(body.get("fivesim_code") or code).strip(),
                "sms_activate_code": str(body.get("sms_activate_code") or code).strip(),
            }
        )
        await db.set_setting("custom_services", json.dumps(custom_list, ensure_ascii=False))
        return web.json_response({"ok": True})

    @require_auth
    async def delete_service(request: web.Request) -> web.Response:
        body = await request.json()
        code = str(body.get("code") or "").strip().lower()
        live = await settings_svc.get_live()
        custom_list = [
            {
                "code": s.code,
                "name": s.name,
                "emoji": s.emoji,
                "fivesim_code": s.fivesim_code,
                "sms_activate_code": s.sms_activate_code,
            }
            for s in live.custom_services
            if s.code != code
        ]
        await db.set_setting("custom_services", json.dumps(custom_list, ensure_ascii=False))
        return web.json_response({"ok": True})

    # ---------- Users / Deposits / Orders / Broadcast ----------

    @require_auth
    async def list_users(request: web.Request) -> web.Response:
        q = request.query.get("q", "")
        users = await db.list_users(limit=100, query=q)
        return web.json_response(
            {
                "users": [
                    {
                        "user_id": u.user_id,
                        "username": u.username,
                        "full_name": u.full_name,
                        "lang": u.lang,
                        "balance": u.balance,
                        "total_spent": u.total_spent,
                        "is_banned": u.is_banned,
                    }
                    for u in users
                ]
            }
        )

    @require_auth
    async def adjust_user_balance(request: web.Request) -> web.Response:
        body = await request.json()
        uid = int(body["user_id"])
        delta = float(body["delta"])
        new_bal = await db.adjust_balance(uid, delta)
        if new_bal is None:
            return web.json_response({"error": "User not found"}, status=404)
        if delta > 0 and manager.bot is not None:
            live = await settings_svc.get_live()
            try:
                await manager.send_direct_message(
                    uid,
                    f"💰 <b>+{delta:.3f}{live.currency_symbol}</b> تمت إضافتها لرصيدك!\n"
                    f"الرصيد الجديد: <code>{new_bal:.3f}{live.currency_symbol}</code>",
                )
            except Exception:
                pass
        return web.json_response({"ok": True, "balance": new_bal})

    @require_auth
    async def ban_user(request: web.Request) -> web.Response:
        body = await request.json()
        await db.set_user_banned(int(body["user_id"]), bool(body["banned"]))
        return web.json_response({"ok": True})

    @require_auth
    async def list_deposits(_request: web.Request) -> web.Response:
        deps = await db.list_deposits(limit=100)
        return web.json_response(
            {
                "deposits": [
                    {
                        "id": d.id,
                        "user_id": d.user_id,
                        "amount": d.amount,
                        "proof_text": d.proof_text,
                        "proof_file_id": d.proof_file_id,
                        "status": d.status,
                        "created_at": d.created_at,
                    }
                    for d in deps
                ]
            }
        )

    @require_auth
    async def resolve_deposit(request: web.Request) -> web.Response:
        body = await request.json()
        dep_id = int(body["deposit_id"])
        approve = bool(body["approve"])
        dep = await db.resolve_deposit(dep_id, approve=approve)
        if not dep:
            return web.json_response({"error": "Deposit already processed"}, status=400)

        if manager.bot is not None:
            live = await settings_svc.get_live()
            target = await db.get_user(dep.user_id)
            lang = target.lang if target else live.default_lang
            bal = target.balance if target else 0.0
            try:
                if approve:
                    await manager.send_direct_message(
                        dep.user_id,
                        t(
                            lang,
                            "deposit_approved_user",
                            deposit_id=dep.id,
                            amount=dep.amount,
                            balance=bal,
                            currency=live.currency_symbol,
                        ),
                    )
                else:
                    await manager.send_direct_message(
                        dep.user_id,
                        t(lang, "deposit_rejected_user", deposit_id=dep.id),
                    )
            except Exception:
                pass
        return web.json_response({"ok": True})

    @require_auth
    async def list_orders(_request: web.Request) -> web.Response:
        orders = await db.list_orders(limit=100)
        return web.json_response(
            {
                "orders": [
                    {
                        "id": o.id,
                        "user_id": o.user_id,
                        "service_name": o.service_name,
                        "country_name": o.country_name,
                        "phone_number": o.phone_number,
                        "price": o.price,
                        "sms_code": o.sms_code,
                        "status": o.status,
                    }
                    for o in orders
                ]
            }
        )

    @require_auth
    async def api_broadcast(request: web.Request) -> web.Response:
        body = await request.json()
        text = str(body.get("text") or "").strip()
        if not text:
            return web.json_response({"error": "Empty message"}, status=400)
        try:
            sent, failed = await manager.broadcast(text)
        except RuntimeError as exc:
            return web.json_response({"error": str(exc)}, status=400)
        return web.json_response({"ok": True, "sent": sent, "failed": failed})

    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/health", health)
    app.router.add_get("/api/auth-status", auth_status)
    app.router.add_post("/api/setup-password", setup_password)
    app.router.add_post("/api/login", login)
    app.router.add_post("/api/logout", logout)

    app.router.add_get("/api/overview", overview)
    app.router.add_get("/api/settings", get_settings)
    app.router.add_post("/api/settings", save_settings)
    app.router.add_post("/api/bot/restart", bot_restart)
    app.router.add_post("/api/change-password", change_password)

    app.router.add_get("/api/services", list_services)
    app.router.add_post("/api/services/update", update_service)
    app.router.add_post("/api/services/add", add_service)
    app.router.add_post("/api/services/delete", delete_service)

    app.router.add_get("/api/users", list_users)
    app.router.add_post("/api/users/balance", adjust_user_balance)
    app.router.add_post("/api/users/ban", ban_user)

    app.router.add_get("/api/deposits", list_deposits)
    app.router.add_post("/api/deposits/resolve", resolve_deposit)
    app.router.add_get("/api/orders", list_orders)
    app.router.add_post("/api/broadcast", api_broadcast)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=port)
    await site.start()
    logger.info("Web Dashboard & Health Server listening on 0.0.0.0:%s", port)
    return runner
