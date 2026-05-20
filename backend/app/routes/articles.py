from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.article import Article
from app.schemas import ArticleOut
from app.services.pipeline import ingest_articles, process_articles

router = APIRouter(prefix="/api/articles", tags=["articles"])

@router.get("", response_model=list[ArticleOut])
def list_articles(db: Session = Depends(get_db)):
    return db.query(Article).order_by(Article.score.desc(), Article.id.desc()).limit(200).all()

@router.post("/ingest/run")
def run_ingest(db: Session = Depends(get_db)):
    return ingest_articles(db)

@router.post("/process/run")
def run_process(db: Session = Depends(get_db)):
    return process_articles(db)
