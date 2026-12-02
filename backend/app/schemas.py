from pydantic import BaseModel, EmailStr, Field, field_validator


class BookingIn(BaseModel):
    service_id: int
    staff_id: int | None = None
    start: str = Field(max_length=40)
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(pattern=r"^\+?[0-9\s\-()]{7,20}$")
    notes: str = Field(default="", max_length=500)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        if any(c in v for c in "<>{}"):
            raise ValueError("Name contains invalid characters.")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ServiceUpdateIn(BaseModel):
    price: float | None = Field(default=None, ge=0, le=100000)
    duration_min: int | None = Field(default=None, ge=5, le=480)
    active: bool | None = None
