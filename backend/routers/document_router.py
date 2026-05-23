import os
import shutil

from fastapi import APIRouter, UploadFile, File, Depends
from sqlalchemy.orm import Session

from database import get_db
from models.document import Document
from services.chunk_service import chunk_pages
from services.vector_service import save_chunks_to_chroma, search_similar_chunks
from models.page_visual import PageVisual
from services.pdf_service import extract_text_from_pdf, render_pdf_pages_to_images
from services.vector_service import delete_document_from_chroma
router = APIRouter(
    prefix="/documents",
    tags=["documents"]
)

UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    file_path = f"{UPLOAD_DIR}/{file.filename}"

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    pages = extract_text_from_pdf(file_path)
    chunks = chunk_pages(pages)

    saved_chunk_count = save_chunks_to_chroma(
        filename=file.filename,
        chunks=chunks
    )

    document = Document(
        filename=file.filename,
        filepath=file_path,
        total_pages=len(pages),
        total_chunks=len(chunks)
    )

    db.add(document)
    db.commit()
    db.refresh(document)
    page_visuals = render_pdf_pages_to_images(

        pdf_path=file_path,

        filename=file.filename,

        pages_text=pages

    )

    saved_page_visual_count = 0

    for visual in page_visuals:

        page_visual = PageVisual(

            document_id=document.id,

            filename=visual["filename"],

            page=visual["page"],

            image_path=visual["image_path"],

            nearby_text=visual["nearby_text"],

            vision_summary=None

        )

        db.add(page_visual)

        saved_page_visual_count += 1

    db.commit()
    return {
        "id": document.id,
        "filename": document.filename,
        "filepath": document.filepath,
        "file_url": f"/uploads/{file.filename}",
        "total_pages": document.total_pages,
        "total_chunks": document.total_chunks,
        "page_visuals": saved_page_visual_count,
        "saved_chunks": saved_chunk_count,
        
        "preview_pages": pages[:3]
    }


@router.get("")
def get_documents(db: Session = Depends(get_db)):
    documents = db.query(Document).order_by(Document.id.desc()).all()

    return documents


@router.get("/search")
def search_documents(query: str):
    results = search_similar_chunks(query)

    return results

@router.get("/{document_id}/page-visuals")
def get_document_page_visuals(
    document_id: int,
    db: Session = Depends(get_db)
):
    visuals = (
        db.query(PageVisual)
        .filter(PageVisual.document_id == document_id)
        .order_by(PageVisual.page.asc())
        .all()
    )
    return visuals

@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        return {
            "message": "문서를 찾을 수 없습니다."
        }

    visuals = (
        db.query(PageVisual)
        .filter(PageVisual.document_id == document_id)
        .all()
    )

    for visual in visuals:
        if visual.image_path and os.path.exists(visual.image_path):
            os.remove(visual.image_path)

    if document.filepath and os.path.exists(document.filepath):
        os.remove(document.filepath)

    deleted_chunks = delete_document_from_chroma(document.filename)

    db.query(PageVisual).filter(PageVisual.document_id == document_id).delete()
    db.delete(document)
    db.commit()

    return {
        "message": "문서가 삭제되었습니다.",
        "document_id": document_id,
        "deleted_chunks": deleted_chunks
    }