from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class PostCreate(BaseModel):
    title: str
    content: str
    tags: list[str] = []


class PostResponse(BaseModel):
    id: int
    user_id: int
    title: str
    content: str
    tags: list[str]
    upvotes: int
    views: int
    is_solved: bool
    created_at: datetime

    class Config:
        from_attributes = True


class PostList(BaseModel):
    posts: list[PostResponse]
    total: int
    page: int
    pages: int


class AnswerCreate(BaseModel):
    content: str


class AnswerResponse(BaseModel):
    id: int
    post_id: int
    user_id: int
    content: str
    is_accepted: bool
    upvotes: int
    created_at: datetime

    class Config:
        from_attributes = True


class CommentCreate(BaseModel):
    parent_type: str  # "post" or "answer"
    parent_id: int
    content: str


class CommentResponse(BaseModel):
    id: int
    parent_type: str
    parent_id: int
    user_id: int
    content: str
    created_at: datetime

    class Config:
        from_attributes = True
