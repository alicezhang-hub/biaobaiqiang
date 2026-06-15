from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime


class UserBase(BaseModel):
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    bio: Optional[str] = None
    college: Optional[str] = None
    grade: Optional[str] = None


class UserCreate(UserBase):
    openid: str


class UserResponse(UserBase):
    id: str
    gender: int = 0
    is_blocked: bool = False
    created_at: str

    class Config:
        from_attributes = True


class PostBase(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)
    type: str
    media_urls: Optional[List[dict]] = []
    tags: Optional[List[str]] = []
    is_anonymous: Optional[bool] = False


class PostCreate(PostBase):
    pass


class CommentSchema(BaseModel):
    id: str
    user_id: str
    nickname: str
    content: str
    parent_id: Optional[str] = None
    created_at: str


class PostResponse(BaseModel):
    id: str
    author: dict
    content: str
    media_urls: List[dict] = []
    type: str
    tags: List[str] = []
    like_count: int = 0
    comments: List[CommentSchema] = []
    is_liked: bool = False
    is_anonymous: bool = False
    status: int = 0
    created_at: str

    class Config:
        from_attributes = True


class PostListResponse(BaseModel):
    id: str
    author: dict
    content: str
    type: str
    like_count: int = 0
    tags: List[str] = []
    created_at: str

    class Config:
        from_attributes = True


class LikeResponse(BaseModel):
    is_liked: bool
    like_count: int


class MessageCreate(BaseModel):
    receiver_id: str
    content: str = Field(..., min_length=1, max_length=1000)
    msg_type: Optional[str] = "text"


class MessageResponse(BaseModel):
    id: str
    sender_id: str
    receiver_id: str
    content: str
    msg_type: str
    is_read: bool
    created_at: str

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    code: Optional[str] = None


class LoginResponse(BaseModel):
    user_id: str
    token: str
    user: UserResponse
