from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserCreate(BaseModel):
    """what the client sends to register"""
    username: str = Field(min_length=3, max_length=50, examples=["anthony"])
    email: str = Field(min_length=5, max_length=200, examples=["anthony@example.com"])
    password: str = Field(min_length=8, examples=["password123"])

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, v):
        # bcrypt only uses the first 72 bytes, so reject longer ones instead of cutting them off
        if len(v.encode("utf-8")) > 72:
            raise ValueError("password must be at most 72 bytes")
        return v


class UserResponse(BaseModel):
    """what we send back - never the password or the hash"""
    id: int
    username: str
    email: str

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={"example": {"id": 1, "username": "anthony", "email": "anthony@example.com"}},
    )


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

    model_config = ConfigDict(
        json_schema_extra={"example": {"access_token": "eyJhbGciOiJIUzI1NiIs...", "token_type": "bearer"}},
    )
