import io
import uuid
import logging
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF
import pandas as pd

logger = logging.getLogger(__name__)


class DocumentChunk:
    def __init__(
        self,
        text: str,
        doc_id: str,
        filename: str,
        page: int | None = None,
        chunk_index: int = 0,
        metadata: dict[str, Any] | None = None,
    ):
        self.chunk_id = str(uuid.uuid4())
        self.text = text
        self.doc_id = doc_id
        self.filename = filename
        self.page = page
        self.chunk_index = chunk_index
        self.metadata = metadata or {}


class ProcessedDocument:
    def __init__(
        self,
        doc_id: str,
        filename: str,
        chunks: list[DocumentChunk],
        dataframes: list[pd.DataFrame],
        has_tables: bool,
        file_type: str,
        size_bytes: int,
    ):
        self.doc_id = doc_id
        self.filename = filename
        self.chunks = chunks
        self.dataframes = dataframes
        self.has_tables = has_tables
        self.file_type = file_type
        self.size_bytes = size_bytes


class DocumentProcessor:
    def __init__(self, chunk_size: int = 1024, chunk_overlap: int = 128):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def process(self, file_bytes: bytes, filename: str) -> ProcessedDocument:
        ext = Path(filename).suffix.lower().lstrip(".")
        doc_id = str(uuid.uuid4())

        if ext == "pdf":
            return self._process_pdf(file_bytes, filename, doc_id)
        elif ext in ("csv",):
            return self._process_csv(file_bytes, filename, doc_id)
        elif ext in ("xlsx", "xls"):
            return self._process_excel(file_bytes, filename, doc_id)
        elif ext == "docx":
            return self._process_docx(file_bytes, filename, doc_id)
        elif ext == "txt":
            return self._process_txt(file_bytes, filename, doc_id)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

    def _process_pdf(
        self, file_bytes: bytes, filename: str, doc_id: str
    ) -> ProcessedDocument:
        chunks: list[DocumentChunk] = []
        dataframes: list[pd.DataFrame] = []

        with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
            for page_num, page in enumerate(pdf, start=1):
                page_text = page.get_text()
                if page_text.strip():
                    page_chunks = self._split_text(
                        page_text, doc_id, filename, page=page_num
                    )
                    chunks.extend(page_chunks)

                # Extract tables using PyMuPDF's find_tables
                try:
                    table_finder = page.find_tables()
                    for table in table_finder.tables:
                        rows = table.extract()
                        if rows and len(rows) > 1:
                            headers = [str(h) if h else f"col_{i}" for i, h in enumerate(rows[0])]
                            df = pd.DataFrame(rows[1:], columns=headers)
                            df = df.dropna(how="all")
                            for col in df.columns:
                                df[col] = pd.to_numeric(df[col], errors="ignore")
                            df.attrs["source"] = filename
                            df.attrs["page"] = page_num
                            dataframes.append(df)
                except Exception as e:
                    logger.warning("Table extraction failed on page %d: %s", page_num, e)

        return ProcessedDocument(
            doc_id=doc_id,
            filename=filename,
            chunks=chunks,
            dataframes=dataframes,
            has_tables=len(dataframes) > 0,
            file_type="pdf",
            size_bytes=len(file_bytes),
        )

    def _process_csv(
        self, file_bytes: bytes, filename: str, doc_id: str
    ) -> ProcessedDocument:
        df = pd.read_csv(io.BytesIO(file_bytes))
        df.attrs["source"] = filename
        text_repr = f"CSV Data from {filename}:\n{df.to_string(max_rows=50)}"
        chunks = self._split_text(text_repr, doc_id, filename)
        return ProcessedDocument(
            doc_id=doc_id,
            filename=filename,
            chunks=chunks,
            dataframes=[df],
            has_tables=True,
            file_type="csv",
            size_bytes=len(file_bytes),
        )

    def _process_excel(
        self, file_bytes: bytes, filename: str, doc_id: str
    ) -> ProcessedDocument:
        dfs: list[pd.DataFrame] = []
        all_chunks: list[DocumentChunk] = []

        xls = pd.ExcelFile(io.BytesIO(file_bytes))
        for sheet in xls.sheet_names:
            df = pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet)
            df.attrs["source"] = filename
            df.attrs["sheet"] = sheet
            dfs.append(df)
            text_repr = f"Excel Sheet '{sheet}' from {filename}:\n{df.to_string(max_rows=50)}"
            all_chunks.extend(self._split_text(text_repr, doc_id, filename))

        return ProcessedDocument(
            doc_id=doc_id,
            filename=filename,
            chunks=all_chunks,
            dataframes=dfs,
            has_tables=True,
            file_type="xlsx",
            size_bytes=len(file_bytes),
        )

    def _process_docx(
        self, file_bytes: bytes, filename: str, doc_id: str
    ) -> ProcessedDocument:
        import docx

        doc = docx.Document(io.BytesIO(file_bytes))
        full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        chunks = self._split_text(full_text, doc_id, filename)

        dataframes: list[pd.DataFrame] = []
        for table in doc.tables:
            rows = [[cell.text for cell in row.cells] for row in table.rows]
            if rows and len(rows) > 1:
                df = pd.DataFrame(rows[1:], columns=rows[0])
                df.attrs["source"] = filename
                dataframes.append(df)

        return ProcessedDocument(
            doc_id=doc_id,
            filename=filename,
            chunks=chunks,
            dataframes=dataframes,
            has_tables=len(dataframes) > 0,
            file_type="docx",
            size_bytes=len(file_bytes),
        )

    def _process_txt(
        self, file_bytes: bytes, filename: str, doc_id: str
    ) -> ProcessedDocument:
        text = file_bytes.decode("utf-8", errors="replace")
        chunks = self._split_text(text, doc_id, filename)
        return ProcessedDocument(
            doc_id=doc_id,
            filename=filename,
            chunks=chunks,
            dataframes=[],
            has_tables=False,
            file_type="txt",
            size_bytes=len(file_bytes),
        )

    def _split_text(
        self,
        text: str,
        doc_id: str,
        filename: str,
        page: int | None = None,
    ) -> list[DocumentChunk]:
        chunks: list[DocumentChunk] = []
        start = 0
        idx = 0
        text_len = len(text)

        while start < text_len:
            end = min(start + self.chunk_size, text_len)
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    DocumentChunk(
                        text=chunk_text,
                        doc_id=doc_id,
                        filename=filename,
                        page=page,
                        chunk_index=idx,
                    )
                )
            start = end - self.chunk_overlap
            idx += 1
            if end == text_len:
                break

        return chunks
