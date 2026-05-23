import os
import re
import base64

from dotenv import load_dotenv
from openai import OpenAI

from services.vector_service import search_similar_chunks
from models.page_visual import PageVisual

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def needs_vision(question: str) -> bool:
    keywords = [
        "그림", "이미지", "도식", "표", "차트", "그래프",
        "화면", "페이지", "슬라이드", "흐름도", "구조도",
        "설명해줘", "보여줘", "분석해줘"
    ]

    return any(keyword in question for keyword in keywords)


def extract_page_number_from_question(question: str):
    match = re.search(r"(\d+)\s*페이지", question)

    if match:
        return int(match.group(1))

    match = re.search(r"p\.?\s*(\d+)", question.lower())

    if match:
        return int(match.group(1))

    return None


def encode_image_to_base64(image_path: str):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def build_context_from_results(results):
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    context_blocks = []
    sources = []

    for doc, meta in zip(documents, metadatas):
        filename = meta.get("filename")
        page = meta.get("page")

        context_blocks.append(
            f"[출처: {filename} p.{page}]\n{doc}"
        )

        sources.append({
            "filename": filename,
            "page": page,
            "chunk_index": meta.get("chunk_index"),
            "file_url": f"/uploads/{filename}",
            "page_url": f"/uploads/{filename}#page={page}"
        })

    return "\n\n".join(context_blocks), sources


def get_target_pages_from_sources(question: str, sources):
    explicit_page = extract_page_number_from_question(question)

    if explicit_page:
        return [explicit_page]

    pages = []

    for source in sources:
        page = source.get("page")

        if page and page not in pages:
            pages.append(page)

    return pages[:2]


def analyze_page_visual_if_needed(db, document_id: int, page: int):
    page_visual = (
        db.query(PageVisual)
        .filter(PageVisual.document_id == document_id)
        .filter(PageVisual.page == page)
        .first()
    )

    if not page_visual:
        return None

    if page_visual.vision_summary:
        return {
            "page": page,
            "vision_summary": page_visual.vision_summary,
            "cached": True
        }

    base64_image = encode_image_to_base64(page_visual.image_path)

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "너는 PDF 페이지 이미지를 분석하는 교육용 AI다."
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": """
이 PDF 페이지 이미지를 학습자가 이해하기 쉽게 분석해줘.

다음 내용을 중심으로 정리해:
1. 페이지의 핵심 주제
2. 표, 그림, 도식, 흐름도가 있다면 그 의미
3. 텍스트만으로는 놓칠 수 있는 시각적 정보
4. 학습자가 이해해야 할 핵심 개념

답변은 한국어로 간결하게 작성해.
"""
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{base64_image}"
                        }
                    }
                ]
            }
        ],
        temperature=0.2
    )

    summary = response.choices[0].message.content

    page_visual.vision_summary = summary
    db.commit()
    db.refresh(page_visual)

    return {
        "page": page,
        "vision_summary": summary,
        "cached": False
    }


def build_vision_context(db, document_id: int, question: str, sources):
    target_pages = get_target_pages_from_sources(question, sources)

    vision_results = []

    for page in target_pages:
        result = analyze_page_visual_if_needed(
            db=db,
            document_id=document_id,
            page=page
        )

        if result:
            vision_results.append(result)

    if not vision_results:
        return "", []

    vision_blocks = []

    for result in vision_results:
        vision_blocks.append(
            f"[페이지 이미지 분석: p.{result['page']}]\n{result['vision_summary']}"
        )

    return "\n\n".join(vision_blocks), vision_results


def answer_question(question: str, db=None, document_id: int | None = None):
    search_results = search_similar_chunks(question, top_k=3)

    text_context, sources = build_context_from_results(search_results)

    use_vision = needs_vision(question)

    vision_context = ""
    vision_sources = []

    if use_vision and db is not None and document_id is not None:
        vision_context, vision_sources = build_vision_context(
            db=db,
            document_id=document_id,
            question=question,
            sources=sources
        )

    prompt = f"""
너는 PDF 기반 학습 보조 AI야.

아래 제공된 PDF 검색 결과만 근거로 답변해.
이미지 분석 결과가 제공된 경우에는 텍스트 근거와 이미지 분석 결과를 함께 참고해.
모르는 내용이면 추측하지 말고 "PDF에서 확인할 수 없습니다."라고 말해.

[PDF 텍스트 검색 결과]
{text_context}

[PDF 페이지 이미지 분석 결과]
{vision_context if vision_context else "이미지 분석 결과 없음"}

[사용자 질문]
{question}

답변 규칙:
1. 한국어로 답변해.
2. 문서 내용에 근거해서 설명해.
3. 이미지/표/도식 질문이면 시각 자료의 의미를 함께 설명해.
4. 마지막에 참고한 페이지를 정리해.
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "너는 신뢰도 높은 PDF 기반 학습 보조 AI다."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )

    answer = response.choices[0].message.content

    return {
        "question": question,
        "used_vision": use_vision,
        "answer": answer,
        "sources": sources,
        "vision_sources": vision_sources
    }