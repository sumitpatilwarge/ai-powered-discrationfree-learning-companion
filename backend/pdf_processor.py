"""
Enhanced PDF Processor with:
- Page-level text extraction with metadata
- Scanned/image-based PDF detection
- Corrupted PDF handling
- Meaningful chunking with page boundaries
- Detailed logging
"""
from pypdf import PdfReader
from pypdf.errors import PdfReadError
import logging

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str) -> dict:
    """
    Extract text from PDF with page-level metadata.

    Returns:
        dict with keys:
        - 'text': full extracted text
        - 'pages': list of dicts with 'page_num', 'text', 'char_count'
        - 'total_pages': int
        - 'has_text': bool (False if scanned/image-based)
        - 'error': str or None
    """
    result = {
        "text": "",
        "pages": [],
        "total_pages": 0,
        "has_text": False,
        "error": None
    }

    try:
        reader = PdfReader(file_path)
    except PdfReadError as e:
        result["error"] = f"Corrupted or invalid PDF: {str(e)}"
        logger.error(f"PDF read error for {file_path}: {e}")
        return result
    except Exception as e:
        result["error"] = f"Failed to open PDF: {str(e)}"
        logger.error(f"PDF open error for {file_path}: {e}")
        return result

    total_pages = len(reader.pages)
    result["total_pages"] = total_pages
    all_text_parts = []
    pages_data = []

    for page_num, page in enumerate(reader.pages, 1):
        try:
            page_text = page.extract_text()
        except Exception as e:
            logger.warning(f"Failed to extract text from page {page_num}: {e}")
            page_text = ""

        if page_text:
            page_text = page_text.strip()
            if page_text:
                result["has_text"] = True
                all_text_parts.append(page_text)
                pages_data.append({
                    "page_num": page_num,
                    "text": page_text,
                    "char_count": len(page_text)
                })
            else:
                pages_data.append({
                    "page_num": page_num,
                    "text": "",
                    "char_count": 0
                })
        else:
            pages_data.append({
                "page_num": page_num,
                "text": "",
                "char_count": 0
            })

        logger.debug(f"Page {page_num}: {len(page_text)} chars extracted")

    result["text"] = "\n\n".join(all_text_parts)
    result["pages"] = pages_data

    logger.info(f"PDF extraction complete: {total_pages} pages, "
                f"{sum(p['char_count'] for p in pages_data)} total chars, "
                f"has_text: {result['has_text']}")

    return result


def split_text_into_chunks(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50,
    max_chunks: int = 200
) -> list[str]:
    """
    Split text into overlapping chunks.
    Preserves page boundaries where possible.
    Includes safety limits to prevent memory issues.
    """
    if not text or not text.strip():
        return []

    # Validate parameters
    chunk_size = max(100, chunk_size)
    overlap = max(0, min(overlap, chunk_size - 1))
    max_chunks = max(1, max_chunks)

    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len and len(chunks) < max_chunks:
        end = min(start + chunk_size, text_len)

        # Try to break at sentence boundary for the last chunk
        if end < text_len:
            search_start = max(start, end - 100)
            sentence_end = -1
            for sep in ['. ', '.\n', '? ', '!\n', '! ', '? ']:
                pos = text.rfind(sep, start, end)
                if pos > start and pos > sentence_end:
                    sentence_end = pos + len(sep)

            if sentence_end > start and sentence_end <= end:
                end = sentence_end

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        # Advance start - always make progress
        if end >= text_len:
            # Reached end of text, we're done
            break

        start = end - overlap
        if start <= 0:
            start = 1

        # Safety: prevent infinite loop
        if len(chunks) >= max_chunks:
            break

    logger.info(f"Split into {len(chunks)} chunks (size={chunk_size}, overlap={overlap}, text_len={len(text)})")
    return chunks


def split_pages_into_chunks(
    pages: list[dict],
    chunk_size: int = 500,
    overlap: int = 50,
    max_total_chunks: int = 200
) -> list[dict]:
    """
    Split page-level text into chunks while preserving page metadata.

    Returns list of dicts with:
    - 'text': chunk text
    - 'page_num': originating page number
    - 'chunk_id': sequential chunk ID
    """
    if not pages:
        return []

    chunks = []
    chunk_id = 0
    chunks_per_page = max(1, max_total_chunks // max(1, len(pages)))

    for page in pages:
        page_text = page.get("text", "").strip()
        page_num = page.get("page_num", 0)

        if not page_text:
            continue

        page_chunks = split_text_into_chunks(page_text, chunk_size, overlap, max_chunks=chunks_per_page)

        for chunk_text in page_chunks:
            chunks.append({
                "text": chunk_text,
                "page_num": page_num,
                "chunk_id": chunk_id
            })
            chunk_id += 1

    logger.info(f"Created {len(chunks)} page-aware chunks from {len(pages)} pages")
    return chunks
