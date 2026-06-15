import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, Boolean, Integer, SmallInteger, ForeignKey, JSON
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    openid = Column(String(64), unique=True, nullable=True)
    unionid = Column(String(64), nullable=True)

    nickname = Column(String(32), nullable=True)
    avatar = Column(String(255), default="/default-avatar.png")
    gender = Column(SmallInteger, default=0)
    bio = Column(String(160), nullable=True)

    college = Column(String(64), nullable=True)
    grade = Column(String(16), nullable=True)

    is_blocked = Column(Boolean, default=False)
    created_at = Column(String(64), default=lambda: datetime.now().isoformat())

    posts = relationship("Post", back_populates="author", cascade="all, delete-orphan")
    likes = relationship("Like", back_populates="user", cascade="all, delete-orphan")


class Post(Base):
    __tablename__ = "posts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    author_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    content = Column(Text, nullable=False)
    media_urls = Column(JSON, default=list)

    type = Column(String(16), nullable=False)
    tags = Column(JSON, default=list)
    is_anonymous = Column(Boolean, default=False)

    like_count = Column(Integer, default=0)
    comments = Column(JSON, default=list)

    status = Column(SmallInteger, default=0)

    created_at = Column(String(64), default=lambda: datetime.now().isoformat())

    author = relationship("User", back_populates="posts")


class Like(Base):
    __tablename__ = "likes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    post_id = Column(String(36), ForeignKey("posts.id", ondelete="CASCADE"), nullable=False)

    created_at = Column(String(64), default=lambda: datetime.now().isoformat())

    user = relationship("User", back_populates="likes")


class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    sender_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    receiver_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    content = Column(Text, nullable=False)
    msg_type = Column(String(16), default="text")
    is_read = Column(Boolean, default=False)

    created_at = Column(String(64), default=lambda: datetime.now().isoformat())
