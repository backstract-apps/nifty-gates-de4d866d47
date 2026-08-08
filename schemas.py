from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class DutyEntries(BaseModel):
    duty_date_dt: Any
    ghat_id: Optional[Union[int, float]]=None
    mother_vessel_id: Optional[Union[int, float]]=None
    lighter_vessel_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadDutyEntries(BaseModel):
    duty_date_dt: Any
    ghat_id: Optional[Union[int, float]]=None
    mother_vessel_id: Optional[Union[int, float]]=None
    lighter_vessel_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class DutyEntryEscorts(BaseModel):
    duty_entry_id: Optional[Union[int, float]]=None
    escort_name: str
    created_at_dt: Optional[Any]=None


class ReadDutyEntryEscorts(BaseModel):
    duty_entry_id: Optional[Union[int, float]]=None
    escort_name: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class DutyEntryWorkers(BaseModel):
    duty_entry_id: Optional[Union[int, float]]=None
    worker_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadDutyEntryWorkers(BaseModel):
    duty_entry_id: Optional[Union[int, float]]=None
    worker_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Ghats(BaseModel):
    ghat_name: str
    zone_code: str
    created_at_dt: Optional[Any]=None


class ReadGhats(BaseModel):
    ghat_name: str
    zone_code: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Vessels(BaseModel):
    vessel_name: str
    vessel_type: str
    created_at_dt: Optional[Any]=None


class ReadVessels(BaseModel):
    vessel_name: str
    vessel_type: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Workers(BaseModel):
    worker_name: str
    worker_code: Optional[str]=None
    worker_type: str
    phone: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadWorkers(BaseModel):
    worker_name: str
    worker_code: Optional[str]=None
    worker_type: str
    phone: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostGhats(BaseModel):
    ghat_name: str = Field(..., max_length=255)
    zone_code: str = Field(..., max_length=50)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDutyEntryEscorts(BaseModel):
    duty_entry_id: Optional[Union[int, float]]=None
    escort_name: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDutyEntryEscortsId(BaseModel):
    id: str = Field(..., max_length=100)
    duty_entry_id: Optional[Union[int, float]]=None
    escort_name: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostWorkers(BaseModel):
    worker_name: str = Field(..., max_length=255)
    worker_code: Optional[str]=None
    worker_type: str = Field(..., max_length=50)
    phone: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGhatsId(BaseModel):
    id: str = Field(..., max_length=100)
    ghat_name: str = Field(..., max_length=255)
    zone_code: str = Field(..., max_length=50)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostVessels(BaseModel):
    vessel_name: str = Field(..., max_length=255)
    vessel_type: str = Field(..., max_length=50)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutVesselsId(BaseModel):
    id: str = Field(..., max_length=100)
    vessel_name: str = Field(..., max_length=255)
    vessel_type: str = Field(..., max_length=50)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDutyEntries(BaseModel):
    duty_date_dt: str = Field(..., max_length=100)
    ghat_id: Optional[Union[int, float]]=None
    mother_vessel_id: Optional[Union[int, float]]=None
    lighter_vessel_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDutyEntriesId(BaseModel):
    id: str = Field(..., max_length=100)
    duty_date_dt: str = Field(..., max_length=100)
    ghat_id: Optional[Union[int, float]]=None
    mother_vessel_id: Optional[Union[int, float]]=None
    lighter_vessel_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutWorkersId(BaseModel):
    id: str = Field(..., max_length=100)
    worker_name: str = Field(..., max_length=255)
    worker_code: Optional[str]=None
    worker_type: str = Field(..., max_length=50)
    phone: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDutyEntryWorkers(BaseModel):
    duty_entry_id: Optional[int]=None
    worker_id: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDutyEntryWorkersId(BaseModel):
    id: str = Field(..., max_length=100)
    duty_entry_id: Optional[Union[int, float]]=None
    worker_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetGhatsIdQueryParams(BaseModel):
    """Query parameter validation for get_ghats_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetDutyEntryEscortsIdQueryParams(BaseModel):
    """Query parameter validation for get_duty_entry_escorts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGhatsIdQueryParams(BaseModel):
    """Query parameter validation for delete_ghats_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetVesselsIdQueryParams(BaseModel):
    """Query parameter validation for get_vessels_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteVesselsIdQueryParams(BaseModel):
    """Query parameter validation for delete_vessels_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDutyEntryEscortsIdQueryParams(BaseModel):
    """Query parameter validation for delete_duty_entry_escorts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetWorkersIdQueryParams(BaseModel):
    """Query parameter validation for get_workers_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetDutyEntriesIdQueryParams(BaseModel):
    """Query parameter validation for get_duty_entries_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDutyEntriesIdQueryParams(BaseModel):
    """Query parameter validation for delete_duty_entries_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetDutyEntryWorkersIdQueryParams(BaseModel):
    """Query parameter validation for get_duty_entry_workers_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteWorkersIdQueryParams(BaseModel):
    """Query parameter validation for delete_workers_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDutyEntryWorkersIdQueryParams(BaseModel):
    """Query parameter validation for delete_duty_entry_workers_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
