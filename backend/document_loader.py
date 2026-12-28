from pathlib import Path
from tempfile import TemporaryDirectory

from docling.chunking import HybridChunker
from docling.datamodel.base_models import InputFormat
from docling.document_converter import DocumentConverter
from docling_core.transforms.chunker.hierarchical_chunker import ChunkingDocSerializer, ChunkingSerializerProvider
from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
from docling_core.transforms.serializer.markdown import MarkdownParams, MarkdownTableSerializer
from langchain_docling import DoclingLoader
from langchain_docling.loader import ExportType

from embedding import model as embedding_model
from logging_config import logger


SUPPORTED_FORMATS = {
    ".pdf": InputFormat.PDF,
    ".docx": InputFormat.DOCX,
    ".pptx": InputFormat.PPTX,
    ".csv": InputFormat.CSV,
    ".xlsx": InputFormat.XLSX,
    ".html": InputFormat.HTML,
    ".png": InputFormat.IMAGE,
    ".jpg": InputFormat.IMAGE,
    ".jpeg": InputFormat.IMAGE,
    ".txt": InputFormat.MD,
}
CONVERTER = DocumentConverter(allowed_formats=list(dict.fromkeys(SUPPORTED_FORMATS.values())))


class UnsupportedDocumentTypeError(ValueError):
    pass


class DocumentExtractionError(ValueError):
    pass


class _DocumentSerializerProvider(ChunkingSerializerProvider):
    def get_serializer(self, doc):
        # Docling can place scanned text inside a picture item.
        # Turn document content into text for chunking, keeping table structure and OCR text.
        return ChunkingDocSerializer(
            doc=doc,
            table_serializer=MarkdownTableSerializer(),
            params=MarkdownParams(
                image_placeholder="",
                escape_underscores=False,
                escape_html=False,
                traverse_pictures=True,
                compact_tables=True,
            ),
        )


CHUNKER = HybridChunker(
    tokenizer=HuggingFaceTokenizer(
        tokenizer=embedding_model.tokenizer,
        max_tokens=embedding_model.max_seq_length
        - embedding_model.tokenizer.num_special_tokens_to_add(),  # viz. 256 - 2(because two special tokens that are [CLS] & [SEP]) = 254
    ),
    serializer_provider=_DocumentSerializerProvider(),
    # Say Docling creates one short chunk from page 2 and another from page 3, both under the heading Results. With merge_peers=True, Docling may join them if they fit within the token limit. With False, it skips that joining step, so each chunk can keep its own page citation.
    merge_peers=False,
    # Say a PowerPoint slide contains only the title Q4 Sales Results. With True, that title can become a chunk by itself and be searchable. With False, Docling may skip it because there’s no body text beneath it.
    always_emit_headings=True,
)


def load_document(filename: str, file_bytes: bytes) -> list[dict]:
    """Load Docling chunks with the single source page used by existing citations."""
    suffix = Path(filename).suffix.lower()   #extracts the file type from file name like .pdf or .docx
    if suffix not in SUPPORTED_FORMATS: 
        formats = ", ".join(SUPPORTED_FORMATS)
        raise UnsupportedDocumentTypeError(f"Supported file extensions are {formats}.")
    if not file_bytes:
        raise DocumentExtractionError("The uploaded file is empty.")

    try:
        with TemporaryDirectory() as directory:  # creates temp folder in disk at C:\Users\jatin\AppData\Local\Temp\ and assigns its path to directory
            path = Path(directory) / f"upload{suffix}"  #path of directory / upload.pdf
            path.write_bytes(file_bytes)   #writes the file bytes at the path
            loaded = DoclingLoader(
                file_path=str(path),
                converter=CONVERTER,  # Share the same Docling converter across multiple users instead of creating a new one for every user request.
                export_type=ExportType.DOC_CHUNKS,
                chunker=CHUNKER,
            ).load()

            # After .load() is executed. loaded looks something like:
            # loaded is a list of LangChain Document objects, one per chunk.
            # loaded = [
            #     Document(
            #         page_content="Revenue grew by 12%.",  #here this is one chunk, so basically one document object per one chunk is created by docling.
            #         metadata={
            #             "source": "upload.pdf",  # Actual value is the temporary file path.
            #             "dl_meta": {
            #                 "doc_items": [
            #                     {"prov": [{"page_no": 2}]}
            #                 ]
            #             },
            #         },
            #     ),
            #     Document(
            #         page_content="Operating costs fell by 4%.",  #here this is second chunk
            #         metadata={
            #             "source": "upload.pdf",
            #             "dl_meta": {"doc_items": [{"prov": [{"page_no": 3}]}]},
            #         },
            #     ),
            # ]

    except Exception as error:
        logger.exception("Document conversion failed | filename=%s", filename)
        raise DocumentExtractionError("Document conversion failed. Check that the file is valid and readable.") from error

    chunks = []
    for document in loaded:
        if not document.page_content.strip():
            continue
        pages = (
            provenance["page_no"]
            for item in document.metadata["dl_meta"]["doc_items"]
            for provenance in item.get("prov", [])
        )
        chunks.append({"page": min(pages, default=1), "text": document.page_content})

    if not chunks:
        raise DocumentExtractionError("The document contains no extractable text.")
    return chunks

    # Here we store the chunks from loader because we do only needed page number and chunk text from it.
    # This is how the chunks looks like:
    
    # chunks = [
    #     {"page": 2, "text": "Revenue grew by 12%."},
    #     {"page": 3, "text": "Operating costs fell by 4%."},
    # ]
