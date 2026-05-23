"use client";

import { useEffect, useState } from "react";

const API_BASE_URL = "http://127.0.0.1:8000";

export default function Home() {
  const [file, setFile] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [selectedDocumentId, setSelectedDocumentId] = useState("");
  const [uploadResult, setUploadResult] = useState(null);
  const [pageVisuals, setPageVisuals] = useState([]);
  const [question, setQuestion] = useState("");
  const [answerResult, setAnswerResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const fetchDocuments = async () => {
    const response = await fetch(`${API_BASE_URL}/documents`);
    const data = await response.json();

    setDocuments(data);

    if (data.length > 0 && !selectedDocumentId) {
      setSelectedDocumentId(String(data[0].id));
      fetchPageVisuals(data[0].id);
    }
  };

  const fetchPageVisuals = async (documentId) => {
    if (!documentId) return;

    const response = await fetch(
      `${API_BASE_URL}/documents/${documentId}/page-visuals`
    );
    const data = await response.json();

    setPageVisuals(data);
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const uploadPdf = async () => {
    if (!file) {
      alert("PDF 파일을 선택해주세요.");
      return;
    }

    setLoading(true);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${API_BASE_URL}/documents/upload`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      setUploadResult(data);
      setSelectedDocumentId(String(data.id));
      await fetchDocuments();
      await fetchPageVisuals(data.id);
    } catch (error) {
      console.error(error);
      alert("PDF 업로드 중 오류가 발생했습니다.");
    } finally {
      setLoading(false);
    }
  };

  const askQuestion = async () => {
    if (!question.trim()) {
      alert("질문을 입력해주세요.");
      return;
    }

    if (!selectedDocumentId) {
      alert("질문할 PDF 문서를 선택해주세요.");
      return;
    }

    setLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/chat/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question,
          document_id: Number(selectedDocumentId),
        }),
      });

      const data = await response.json();
      setAnswerResult(data);
    } catch (error) {
      console.error(error);
      alert("질문 처리 중 오류가 발생했습니다.");
    } finally {
      setLoading(false);
    }
  };

  const handleDocumentChange = async (e) => {
    const documentId = e.target.value;

    setSelectedDocumentId(documentId);
    setAnswerResult(null);
    await fetchPageVisuals(documentId);
  };

  const deleteDocument = async (documentId) => {
    if (!confirm("이 문서를 삭제할까요?")) return;

    setLoading(true);

    try {
      await fetch(`${API_BASE_URL}/documents/${documentId}`, {
        method: "DELETE",
      });

      setUploadResult(null);
      setAnswerResult(null);
      setPageVisuals([]);
      setSelectedDocumentId("");

      await fetchDocuments();
    } catch (error) {
      console.error(error);
      alert("문서 삭제 중 오류가 발생했습니다.");
    } finally {
      setLoading(false);
    }
  };






  return (
    <main className="min-h-screen bg-slate-100 p-8 text-slate-900">
      <div className="mx-auto max-w-5xl">
        <h1 className="text-3xl font-bold text-slate-950">
          Smart Study Assistant
        </h1>

        <p className="mt-2 text-slate-700">
          PDF를 업로드하고 문서 기반 RAG + Lazy Vision으로 질문해보세요.
        </p>

        <section className="mt-8 rounded-xl bg-white p-6 shadow">
          <h2 className="text-xl font-semibold text-slate-950">
            1. PDF 업로드
          </h2>

          <div className="mt-4 flex gap-3">
            <input
              type="file"
              accept="application/pdf"
              onChange={(e) => setFile(e.target.files[0])}
              className="block w-full rounded border border-slate-300 bg-white p-2 text-slate-900 file:mr-4 file:rounded file:border-0 file:bg-slate-200 file:px-3 file:py-2 file:text-slate-900"
            />

            <button
              onClick={uploadPdf}
              disabled={loading}
              className="rounded bg-blue-600 px-4 py-2 font-semibold text-white hover:bg-blue-700 disabled:bg-slate-400"
            >
              업로드
            </button>
          </div>

          {uploadResult && (
            <div className="mt-4 rounded bg-slate-50 p-4 text-sm text-slate-900">
              <p>
                <strong>파일명:</strong> {uploadResult.filename}
              </p>
              <p>
                <strong>페이지 수:</strong> {uploadResult.total_pages}
              </p>
              <p>
                <strong>청크 수:</strong> {uploadResult.total_chunks}
              </p>
              <p>
                <strong>페이지 이미지 수:</strong> {uploadResult.page_visuals}
              </p>

              {uploadResult.file_url && (
                <a
                  href={`${API_BASE_URL}${uploadResult.file_url}`}
                  target="_blank"
                  className="mt-2 inline-block font-medium text-blue-700 underline"
                >
                  PDF 원문 열기
                </a>
              )}
            </div>
          )}
        </section>

        <section className="mt-6 rounded-xl bg-white p-6 shadow">
          <h2 className="text-xl font-semibold text-slate-950">2. 문서 선택</h2>

          <select
            value={selectedDocumentId}
            onChange={handleDocumentChange}
            className="mt-4 w-full rounded border border-slate-300 bg-white p-2 text-slate-900"
          >
            <option value="">문서를 선택하세요</option>
            {documents.map((doc) => (
              <option key={doc.id} value={doc.id}>
                #{doc.id} {doc.filename} / {doc.total_pages}p
              </option>
            ))}
          </select>
          {selectedDocumentId && (
          <button
            onClick={() => deleteDocument(selectedDocumentId)}
            disabled={loading}
            className="mt-3 rounded bg-red-600 px-4 py-2 font-semibold text-white hover:bg-red-700 disabled:bg-slate-400"
          >
            선택 문서 삭제
          </button>
        )}
          {pageVisuals.length > 0 && (
            <div className="mt-4">
              <h3 className="font-semibold text-slate-950">페이지 이미지</h3>

              <div className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-4">
                {pageVisuals.map((visual) => (
                  <a
                    key={visual.id}
                    href={`${API_BASE_URL}/${visual.image_path}`}
                    target="_blank"
                    className="rounded border border-slate-200 bg-white p-2 text-sm font-medium text-slate-800 hover:bg-slate-100"
                  >
                    p.{visual.page} 이미지 보기
                  </a>
                ))}
              </div>
            </div>
          )}
        </section>

        <section className="mt-6 rounded-xl bg-white p-6 shadow">
          <h2 className="text-xl font-semibold text-slate-950">3. 질문하기</h2>

          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="예: 3페이지 도식을 설명해줘 / 카이사르 암호가 뭐야?"
            className="mt-4 h-28 w-full rounded border border-slate-300 bg-white p-3 text-slate-900 placeholder:text-slate-400"
          />

          <button
            onClick={askQuestion}
            disabled={loading}
            className="mt-3 rounded bg-green-600 px-4 py-2 font-semibold text-white hover:bg-green-700 disabled:bg-slate-400"
          >
            질문하기
          </button>
        </section>

        {answerResult && (
          <section className="mt-6 rounded-xl bg-white p-6 shadow">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-semibold text-slate-950">AI 답변</h2>

              <span
                className={`rounded-full px-3 py-1 text-sm font-semibold ${
                  answerResult.used_vision
                    ? "bg-purple-100 text-purple-800"
                    : "bg-slate-100 text-slate-700"
                }`}
              >
                {answerResult.used_vision ? "Vision 사용" : "Text RAG"}
              </span>
            </div>

            <p className="mt-4 whitespace-pre-wrap text-slate-900">
              {answerResult.answer}
            </p>

            {answerResult.vision_sources?.length > 0 && (
              <div className="mt-6 rounded bg-purple-50 p-4">
                <h3 className="font-semibold text-purple-950">
                  Vision 분석 페이지
                </h3>

                <ul className="mt-2 space-y-2 text-sm font-medium text-purple-900">
                  {answerResult.vision_sources.map((source, index) => (
                    <li key={index}>
                      p.{source.page} /{" "}
                      {source.cached ? "캐시 사용" : "새로 분석"}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="mt-6">
              <h3 className="font-semibold text-slate-950">출처</h3>

              <ul className="mt-2 space-y-2">
                {answerResult.sources?.map((source, index) => (
                  <li
                    key={index}
                    className="rounded border border-slate-200 bg-white p-3 text-sm text-slate-900"
                  >
                    <p>
                      {source.filename} - p.{source.page}
                    </p>

                    {source.page_url && (
                      <a
                        href={`${API_BASE_URL}${source.page_url}`}
                        target="_blank"
                        className="font-medium text-blue-700 underline"
                      >
                        원문 페이지 열기
                      </a>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          </section>
        )}

        {loading && (
          <p className="mt-4 text-sm font-medium text-slate-700">
            처리 중입니다...
          </p>
        )}
      </div>
    </main>
  );
}