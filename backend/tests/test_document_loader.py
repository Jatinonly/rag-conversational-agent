from types import SimpleNamespace

from docling_core.types.doc import BoundingBox, DocItemLabel, DoclingDocument, ProvenanceItem, Size

import document_loader
from embedding import model as embedding_model


def test_chunks_ocr_text_with_the_embedding_token_budget_and_source_page(monkeypatch):
    document = DoclingDocument(name="report")
    size = Size(width=600, height=800)
    for number in (1, 2):
        document.add_page(page_no=number, size=size)

    box = BoundingBox(l=72, t=72, r=200, b=90)
    picture = document.add_picture(prov=ProvenanceItem(page_no=2, bbox=box, charspan=(0, 0)))
    text = "Words extracted from the scanned page. " * 160
    document.add_text(
        label=DocItemLabel.PARAGRAPH,
        text=text,
        parent=picture,
        prov=ProvenanceItem(page_no=2, bbox=box, charspan=(0, len(text))),
    )
    monkeypatch.setattr(
        document_loader, "CONVERTER",
        SimpleNamespace(convert=lambda **kwargs: SimpleNamespace(document=document)),
    )

    chunks = document_loader.load_document("report.pdf", b"fixture")
    assert len(chunks) > 1
    assert {chunk["page"] for chunk in chunks} == {2}
    assert " ".join(chunk["text"] for chunk in chunks).split() == text.split()
    assert all(
        len(embedding_model.tokenizer.encode(chunk["text"])) <= embedding_model.max_seq_length
        for chunk in chunks
    )
