from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_ghats(
    request: Request,
    db: Session,
):

    query = db.query(models.Ghats)

    ghats_all = query.all()
    ghats_all = (
        [new_data.to_dict() for new_data in ghats_all] if ghats_all else ghats_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"ghats_all": ghats_all},
    }
    return res


async def get_ghats_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Ghats)
    query = query.filter(and_(models.Ghats.id == id))

    ghats_one = query.first()

    ghats_one = (
        (ghats_one.to_dict() if hasattr(ghats_one, "to_dict") else vars(ghats_one))
        if ghats_one
        else ghats_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"ghats_one": ghats_one},
    }
    return res


async def post_ghats(
    request: Request,
    db: Session,
    raw_data: schemas.PostGhats,
):
    ghat_name: str = raw_data.ghat_name
    zone_code: str = raw_data.zone_code
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "ghat_name": ghat_name,
        "zone_code": zone_code,
        "created_at_dt": created_at_dt,
    }
    new_ghats = models.Ghats(**record_to_be_added)
    db.add(new_ghats)
    db.commit()
    db.refresh(new_ghats)
    ghats_inserted_record = new_ghats.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"ghats_inserted_record": ghats_inserted_record},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJkYXRhYWxsYXBwQGdtYWlsLmNvbSIsICJ1c2VyX2lkIjogImMwNzg3ODFjYjJhZDQ1ZGJiMzZhYTg1OWNhYmE2NzI4IiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMTQiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogIkRhdGFBbGwgQXBwIiwgInNpZ251cF9xdWVzdGlvbiI6IDMsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzg2NzkzMDk2LCAiZXhwaXJ5X3RpbWUiOiAxNzg2NzkzMDk2fYDO7MgL5C8Yhu9js2cydezeYSq1x10asAOKeyfGkOa_Y2aWG683xvbBbHTuErpTCOVZ7KPJqNyJ5LOOQLEI_Qw",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_0a539342a1de42b39d92d0c6f6dbff07",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_duty_entry_escorts(
    request: Request,
    db: Session,
):

    query = db.query(models.DutyEntryEscorts)

    duty_entry_escorts_all = query.all()
    duty_entry_escorts_all = (
        [new_data.to_dict() for new_data in duty_entry_escorts_all]
        if duty_entry_escorts_all
        else duty_entry_escorts_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entry_escorts_all": duty_entry_escorts_all},
    }
    return res


async def get_duty_entry_escorts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DutyEntryEscorts)
    query = query.filter(and_(models.DutyEntryEscorts.id == id))

    duty_entry_escorts_one = query.first()

    duty_entry_escorts_one = (
        (
            duty_entry_escorts_one.to_dict()
            if hasattr(duty_entry_escorts_one, "to_dict")
            else vars(duty_entry_escorts_one)
        )
        if duty_entry_escorts_one
        else duty_entry_escorts_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entry_escorts_one": duty_entry_escorts_one},
    }
    return res


async def post_duty_entry_escorts(
    request: Request,
    db: Session,
    raw_data: schemas.PostDutyEntryEscorts,
):
    duty_entry_id: Union[int, float] = raw_data.duty_entry_id
    escort_name: str = raw_data.escort_name
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "escort_name": escort_name,
        "created_at_dt": created_at_dt,
        "duty_entry_id": duty_entry_id,
    }
    new_duty_entry_escorts = models.DutyEntryEscorts(**record_to_be_added)
    db.add(new_duty_entry_escorts)
    db.commit()
    db.refresh(new_duty_entry_escorts)
    duty_entry_escorts_inserted_record = new_duty_entry_escorts.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "duty_entry_escorts_inserted_record": duty_entry_escorts_inserted_record
        },
    }
    return res


async def put_duty_entry_escorts_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDutyEntryEscortsId,
):
    id: str = raw_data.id
    duty_entry_id: Union[int, float] = raw_data.duty_entry_id
    escort_name: str = raw_data.escort_name
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.DutyEntryEscorts)
    query = query.filter(and_(models.DutyEntryEscorts.id == id))
    duty_entry_escorts_edited_record = query.first()

    if duty_entry_escorts_edited_record:
        for key, value in {
            "id": id,
            "escort_name": escort_name,
            "created_at_dt": created_at_dt,
            "duty_entry_id": duty_entry_id,
        }.items():
            setattr(duty_entry_escorts_edited_record, key, value)

        db.commit()

        db.refresh(duty_entry_escorts_edited_record)

        duty_entry_escorts_edited_record = (
            duty_entry_escorts_edited_record.to_dict()
            if hasattr(duty_entry_escorts_edited_record, "to_dict")
            else vars(duty_entry_escorts_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entry_escorts_edited_record": duty_entry_escorts_edited_record},
    }
    return res


async def post_workers(
    request: Request,
    db: Session,
    raw_data: schemas.PostWorkers,
):
    worker_name: str = raw_data.worker_name
    worker_code: str = raw_data.worker_code
    worker_type: str = raw_data.worker_type
    phone: str = raw_data.phone
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "phone": phone,
        "worker_code": worker_code,
        "worker_name": worker_name,
        "worker_type": worker_type,
        "created_at_dt": created_at_dt,
    }
    new_workers = models.Workers(**record_to_be_added)
    db.add(new_workers)
    db.commit()
    db.refresh(new_workers)
    workers_inserted_record = new_workers.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workers_inserted_record": workers_inserted_record},
    }
    return res


async def put_ghats_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGhatsId,
):
    id: str = raw_data.id
    ghat_name: str = raw_data.ghat_name
    zone_code: str = raw_data.zone_code
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Ghats)
    query = query.filter(and_(models.Ghats.id == id))
    ghats_edited_record = query.first()

    if ghats_edited_record:
        for key, value in {
            "id": id,
            "ghat_name": ghat_name,
            "zone_code": zone_code,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(ghats_edited_record, key, value)

        db.commit()

        db.refresh(ghats_edited_record)

        ghats_edited_record = (
            ghats_edited_record.to_dict()
            if hasattr(ghats_edited_record, "to_dict")
            else vars(ghats_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"ghats_edited_record": ghats_edited_record},
    }
    return res


async def delete_ghats_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Ghats)
    query = query.filter(and_(models.Ghats.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        ghats_deleted = record_to_delete.to_dict()
    else:
        ghats_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"ghats_deleted": ghats_deleted},
    }
    return res


async def get_vessels(
    request: Request,
    db: Session,
):

    query = db.query(models.Vessels)

    vessels_all = query.all()
    vessels_all = (
        [new_data.to_dict() for new_data in vessels_all] if vessels_all else vessels_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"vessels_all": vessels_all},
    }
    return res


async def get_vessels_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Vessels)
    query = query.filter(and_(models.Vessels.id == id))

    vessels_one = query.first()

    vessels_one = (
        (
            vessels_one.to_dict()
            if hasattr(vessels_one, "to_dict")
            else vars(vessels_one)
        )
        if vessels_one
        else vessels_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"vessels_one": vessels_one},
    }
    return res


async def post_vessels(
    request: Request,
    db: Session,
    raw_data: schemas.PostVessels,
):
    vessel_name: str = raw_data.vessel_name
    vessel_type: str = raw_data.vessel_type
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "vessel_name": vessel_name,
        "vessel_type": vessel_type,
        "created_at_dt": created_at_dt,
    }
    new_vessels = models.Vessels(**record_to_be_added)
    db.add(new_vessels)
    db.commit()
    db.refresh(new_vessels)
    vessels_inserted_record = new_vessels.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"vessels_inserted_record": vessels_inserted_record},
    }
    return res


async def put_vessels_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutVesselsId,
):
    id: str = raw_data.id
    vessel_name: str = raw_data.vessel_name
    vessel_type: str = raw_data.vessel_type
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Vessels)
    query = query.filter(and_(models.Vessels.id == id))
    vessels_edited_record = query.first()

    if vessels_edited_record:
        for key, value in {
            "id": id,
            "vessel_name": vessel_name,
            "vessel_type": vessel_type,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(vessels_edited_record, key, value)

        db.commit()

        db.refresh(vessels_edited_record)

        vessels_edited_record = (
            vessels_edited_record.to_dict()
            if hasattr(vessels_edited_record, "to_dict")
            else vars(vessels_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"vessels_edited_record": vessels_edited_record},
    }
    return res


async def delete_vessels_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Vessels)
    query = query.filter(and_(models.Vessels.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        vessels_deleted = record_to_delete.to_dict()
    else:
        vessels_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"vessels_deleted": vessels_deleted},
    }
    return res


async def delete_duty_entry_escorts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DutyEntryEscorts)
    query = query.filter(and_(models.DutyEntryEscorts.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        duty_entry_escorts_deleted = record_to_delete.to_dict()
    else:
        duty_entry_escorts_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entry_escorts_deleted": duty_entry_escorts_deleted},
    }
    return res


async def get_workers(
    request: Request,
    db: Session,
):

    query = db.query(models.Workers)

    workers_all = query.all()
    workers_all = (
        [new_data.to_dict() for new_data in workers_all] if workers_all else workers_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workers_all": workers_all},
    }
    return res


async def get_workers_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Workers)
    query = query.filter(and_(models.Workers.id == id))

    workers_one = query.first()

    workers_one = (
        (
            workers_one.to_dict()
            if hasattr(workers_one, "to_dict")
            else vars(workers_one)
        )
        if workers_one
        else workers_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workers_one": workers_one},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_duty_entries(
    request: Request,
    db: Session,
):

    query = db.query(models.DutyEntries)

    duty_entries_all = query.all()
    duty_entries_all = (
        [new_data.to_dict() for new_data in duty_entries_all]
        if duty_entries_all
        else duty_entries_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entries_all": duty_entries_all},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """utsT7jk4dGpYsm6zU20sFEeA5ocz6o-NVcMmcbNuHDU="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_duty_entries_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DutyEntries)
    query = query.filter(and_(models.DutyEntries.id == id))

    duty_entries_one = query.first()

    duty_entries_one = (
        (
            duty_entries_one.to_dict()
            if hasattr(duty_entries_one, "to_dict")
            else vars(duty_entries_one)
        )
        if duty_entries_one
        else duty_entries_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entries_one": duty_entries_one},
    }
    return res


async def post_duty_entries(
    request: Request,
    db: Session,
    raw_data: schemas.PostDutyEntries,
):
    duty_date_dt: str = convert_to_datetime(raw_data.duty_date_dt)
    ghat_id: Union[int, float] = raw_data.ghat_id
    mother_vessel_id: Union[int, float] = raw_data.mother_vessel_id
    lighter_vessel_id: Union[int, float] = raw_data.lighter_vessel_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "ghat_id": ghat_id,
        "duty_date_dt": duty_date_dt,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "mother_vessel_id": mother_vessel_id,
        "lighter_vessel_id": lighter_vessel_id,
    }
    new_duty_entries = models.DutyEntries(**record_to_be_added)
    db.add(new_duty_entries)
    db.commit()
    db.refresh(new_duty_entries)
    duty_entries_inserted_record = new_duty_entries.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entries_inserted_record": duty_entries_inserted_record},
    }
    return res


async def put_duty_entries_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDutyEntriesId,
):
    id: str = raw_data.id
    duty_date_dt: str = convert_to_datetime(raw_data.duty_date_dt)
    ghat_id: Union[int, float] = raw_data.ghat_id
    mother_vessel_id: Union[int, float] = raw_data.mother_vessel_id
    lighter_vessel_id: Union[int, float] = raw_data.lighter_vessel_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.DutyEntries)
    query = query.filter(and_(models.DutyEntries.id == id))
    duty_entries_edited_record = query.first()

    if duty_entries_edited_record:
        for key, value in {
            "id": id,
            "ghat_id": ghat_id,
            "duty_date_dt": duty_date_dt,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "mother_vessel_id": mother_vessel_id,
            "lighter_vessel_id": lighter_vessel_id,
        }.items():
            setattr(duty_entries_edited_record, key, value)

        db.commit()

        db.refresh(duty_entries_edited_record)

        duty_entries_edited_record = (
            duty_entries_edited_record.to_dict()
            if hasattr(duty_entries_edited_record, "to_dict")
            else vars(duty_entries_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entries_edited_record": duty_entries_edited_record},
    }
    return res


async def delete_duty_entries_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DutyEntries)
    query = query.filter(and_(models.DutyEntries.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        duty_entries_deleted = record_to_delete.to_dict()
    else:
        duty_entries_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entries_deleted": duty_entries_deleted},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def get_duty_entry_workers(
    request: Request,
    db: Session,
):

    query = db.query(models.DutyEntryWorkers)

    duty_entry_workers_all = query.all()
    duty_entry_workers_all = (
        [new_data.to_dict() for new_data in duty_entry_workers_all]
        if duty_entry_workers_all
        else duty_entry_workers_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entry_workers_all": duty_entry_workers_all},
    }
    return res


async def get_duty_entry_workers_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DutyEntryWorkers)
    query = query.filter(and_(models.DutyEntryWorkers.id == id))

    duty_entry_workers_one = query.first()

    duty_entry_workers_one = (
        (
            duty_entry_workers_one.to_dict()
            if hasattr(duty_entry_workers_one, "to_dict")
            else vars(duty_entry_workers_one)
        )
        if duty_entry_workers_one
        else duty_entry_workers_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entry_workers_one": duty_entry_workers_one},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """utsT7jk4dGpYsm6zU20sFEeA5ocz6o-NVcMmcbNuHDU="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def put_workers_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutWorkersId,
):
    id: str = raw_data.id
    worker_name: str = raw_data.worker_name
    worker_code: str = raw_data.worker_code
    worker_type: str = raw_data.worker_type
    phone: str = raw_data.phone
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Workers)
    query = query.filter(and_(models.Workers.id == id))
    workers_edited_record = query.first()

    if workers_edited_record:
        for key, value in {
            "id": id,
            "phone": phone,
            "worker_code": worker_code,
            "worker_name": worker_name,
            "worker_type": worker_type,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(workers_edited_record, key, value)

        db.commit()

        db.refresh(workers_edited_record)

        workers_edited_record = (
            workers_edited_record.to_dict()
            if hasattr(workers_edited_record, "to_dict")
            else vars(workers_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workers_edited_record": workers_edited_record},
    }
    return res


async def delete_workers_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Workers)
    query = query.filter(and_(models.Workers.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        workers_deleted = record_to_delete.to_dict()
    else:
        workers_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"workers_deleted": workers_deleted},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def post_duty_entry_workers(
    request: Request,
    db: Session,
    raw_data: schemas.PostDutyEntryWorkers,
):
    duty_entry_id: Union[int, float] = raw_data.duty_entry_id
    worker_id: Union[int, float] = raw_data.worker_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "worker_id": worker_id,
        "created_at_dt": created_at_dt,
        "duty_entry_id": duty_entry_id,
    }
    new_duty_entry_workers = models.DutyEntryWorkers(**record_to_be_added)
    db.add(new_duty_entry_workers)
    db.commit()
    db.refresh(new_duty_entry_workers)
    duty_entry_workers_inserted_record = new_duty_entry_workers.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "duty_entry_workers_inserted_record": duty_entry_workers_inserted_record
        },
    }
    return res


async def put_duty_entry_workers_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDutyEntryWorkersId,
):
    id: str = raw_data.id
    duty_entry_id: Union[int, float] = raw_data.duty_entry_id
    worker_id: Union[int, float] = raw_data.worker_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.DutyEntryWorkers)
    query = query.filter(and_(models.DutyEntryWorkers.id == id))
    duty_entry_workers_edited_record = query.first()

    if duty_entry_workers_edited_record:
        for key, value in {
            "id": id,
            "worker_id": worker_id,
            "created_at_dt": created_at_dt,
            "duty_entry_id": duty_entry_id,
        }.items():
            setattr(duty_entry_workers_edited_record, key, value)

        db.commit()

        db.refresh(duty_entry_workers_edited_record)

        duty_entry_workers_edited_record = (
            duty_entry_workers_edited_record.to_dict()
            if hasattr(duty_entry_workers_edited_record, "to_dict")
            else vars(duty_entry_workers_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entry_workers_edited_record": duty_entry_workers_edited_record},
    }
    return res


async def delete_duty_entry_workers_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DutyEntryWorkers)
    query = query.filter(and_(models.DutyEntryWorkers.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        duty_entry_workers_deleted = record_to_delete.to_dict()
    else:
        duty_entry_workers_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"duty_entry_workers_deleted": duty_entry_workers_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """utsT7jk4dGpYsm6zU20sFEeA5ocz6o-NVcMmcbNuHDU=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
