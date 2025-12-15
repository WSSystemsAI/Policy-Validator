from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional

from ..database import get_db
from ..schemas.forum import (
    PostCreate, PostResponse, PostList,
    AnswerCreate, AnswerResponse,
    CommentCreate, CommentResponse
)
from ..routers.auth import get_current_user
from ..models import User, ForumPost, ForumAnswer, ForumComment

router = APIRouter()


@router.post("/posts", response_model=PostResponse)
async def create_post(
    post: PostCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new forum post."""
    new_post = ForumPost(
        user_id=current_user.id,
        title=post.title,
        content=post.content,
        tags=post.tags
    )
    db.add(new_post)
    await db.commit()
    await db.refresh(new_post)
    return new_post


@router.get("/posts", response_model=PostList)
async def list_posts(
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    tag: Optional[str] = None,
    search: Optional[str] = None
):
    """List forum posts with pagination and filtering."""
    query = select(ForumPost).order_by(ForumPost.created_at.desc())

    if tag:
        query = query.where(ForumPost.tags.contains([tag]))

    if search:
        query = query.where(
            ForumPost.title.ilike(f"%{search}%") |
            ForumPost.content.ilike(f"%{search}%")
        )

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await db.execute(query)
    posts = result.scalars().all()

    return PostList(
        posts=posts,
        total=total,
        page=page,
        pages=(total + limit - 1) // limit
    )


@router.get("/posts/{post_id}", response_model=PostResponse)
async def get_post(post_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single post with its answers."""
    post = await db.get(ForumPost, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


@router.post("/posts/{post_id}/answers", response_model=AnswerResponse)
async def create_answer(
    post_id: int,
    answer: AnswerCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add an answer to a post."""
    post = await db.get(ForumPost, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    new_answer = ForumAnswer(
        post_id=post_id,
        user_id=current_user.id,
        content=answer.content
    )
    db.add(new_answer)
    await db.commit()
    await db.refresh(new_answer)
    return new_answer


@router.post("/posts/{post_id}/upvote")
async def upvote_post(
    post_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upvote a post."""
    post = await db.get(ForumPost, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    post.upvotes += 1
    await db.commit()
    return {"upvotes": post.upvotes}


@router.post("/answers/{answer_id}/accept")
async def accept_answer(
    answer_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mark an answer as accepted (only post author can do this)."""
    answer = await db.get(ForumAnswer, answer_id)
    if not answer:
        raise HTTPException(status_code=404, detail="Answer not found")

    post = await db.get(ForumPost, answer.post_id)
    if post.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the post author can accept answers")

    # Unaccept any previously accepted answers
    query = select(ForumAnswer).where(
        ForumAnswer.post_id == answer.post_id,
        ForumAnswer.is_accepted == True
    )
    result = await db.execute(query)
    for prev_answer in result.scalars():
        prev_answer.is_accepted = False

    answer.is_accepted = True
    await db.commit()
    return {"message": "Answer accepted"}


@router.post("/comments", response_model=CommentResponse)
async def create_comment(
    comment: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a comment to a post or answer."""
    new_comment = ForumComment(
        parent_type=comment.parent_type,
        parent_id=comment.parent_id,
        user_id=current_user.id,
        content=comment.content
    )
    db.add(new_comment)
    await db.commit()
    await db.refresh(new_comment)
    return new_comment


@router.get("/tags")
async def get_popular_tags(db: AsyncSession = Depends(get_db)):
    """Get popular tags from forum posts."""
    # This is a simplified version - for production you'd want to aggregate properly
    query = select(ForumPost.tags).limit(100)
    result = await db.execute(query)

    tag_counts = {}
    for row in result:
        if row.tags:
            for tag in row.tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1

    sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:20]
    return [{"tag": tag, "count": count} for tag, count in sorted_tags]
