# #!/usr/bin/env python3
# """
# Hybrid CV/Resume Parser - single-file, local-only implementation.

# Required packages:
#     pip install pdfplumber PyMuPDF python-docx rapidfuzz
#     pip install transformers torch safetensors
# Recommended:
#     pip install spacy fastapi "uvicorn[standard]" python-multipart
#     python -m spacy download en_core_web_sm

# CHANGELOG
# ---------
# 1.3.1
#   - [Skills]      _filter_skill_garbage: removes BERT subword artifacts
#                   ("##mpt Engineering", "##zure"), short fragments ("A", "CI"),
#                   person names ("Raza"), and generic words ("Learning",
#                   "Programming"); normalizes spacing ("scikit - learn" ->
#                   "scikit-learn") and parens ("(GitHub Actions)" -> "GitHub
#                   Actions"); deduplicates variants.
#   - [Experience]  custom_experience_years overridden with HybridMerger total
#                   (handles overlaps, present correctly). Previously showed
#                   14 for a 7.42-year career due to double-counting.
#   - [Projects]    _split_projects skips description verbs (Built, Developed,
#                   Created, Trained, Designed, Implemented, Led, etc.) so
#                   description lines don't start new projects.
#   - [Projects]    Bracket tech extraction: "Project Name [Python, FastAPI]"
#                   now splits title and technologies cleanly.
#   - [Education]   Institution prefers regex over NER (more controlled).
#                   Improved regex captures "of X and Y" and parentheticals.
#   - [Education]   Location strips trailing years ("Islamabad 2015" ->
#                   "Islamabad").
#   - [Publications] Whole entries preserved; no split on commas.
#   - [Identity]    headline field added to personal_information.
#   - [General]     Experience location strips trailing years too.
# 1.3.0
#   - [Custom NER]  Integrated custom-trained DistilBERT resume NER model
#                   from ai_models/ner/. Uses StructuredPostProcessor for
#                   full structured extraction.
#   - [Cleanup]     Removed commented-out v1.2.1 duplicate code block.
# 1.2.2
#   - [TextCleaner]  PDF "(cid:NNN)" artifacts cleaned.
#   - [Phones]       PHONE_RE tightened; rejects year-like fragments.
#   - [Skills]       Category labels no longer reported as skills.
#   - [Sections]     Combined headings recognized.
#   - [Experience]   split_entries never splits on a bullet line.
#   - [Projects]     _split_projects rewritten.
#   - [Languages]    "Languages:" prefix stripped.
#   - [Location]     Preamble-based LOC regex plus country hint set.
#   - [Combined]     Education / certifications / languages post-extracted.
# 1.2.1
#   - [Education] DEGREE_RE now matches plain "BS" / "B.S" / "BA" / "B.A".
#   - [Projects]  _split_projects joins PDF-wrapped bullet continuations.
# 1.2.0
#   - [Provenance]  metadata.parser_file and metadata.parser_version added.
#   - [Skills]      _join_continuations fixes PDF-wrapped skill lines.
#   - [Headings]    "additional" section requires: seen_first_section, ALL-CAPS,
#                   2+ words, no dash separator, no job keywords, no digits/@.
#   - [Diagnostics] /parser-info endpoint.
# 1.1.0
#   - DATE_TOKEN month name restricted to real months.
#   - Preamble is first-class; candidate name / job titles never become sections.
#   - Multi-word skills preserved; OpenAI / Groq / LangChain / ChromaDB etc.
#     classified as tools.
#   - Project splitter using bullet-block boundaries.
#   - Certifications split one bullet per entry; issuers only from explicit
#     wording or known providers.
#   - Education: degree / field / institution cleanly separated.
#   - Experience: "Title — Company" parsed deterministically.
#   - Location: preamble only, technology blacklist applied.
# """

# from __future__ import annotations

# import argparse
# import calendar
# import hashlib
# import json
# import logging
# import math
# import os
# import re
# import sys
# import tempfile
# import unicodedata
# import zipfile
# from collections import Counter, defaultdict
# from dataclasses import dataclass, field
# from datetime import datetime
# from pathlib import Path
# from typing import Any, Iterable, Optional, Sequence
# from urllib.parse import urlparse


# VERSION = "1.3.1"
# LOGGER = logging.getLogger("cv_parser")
# LOGGER.info("Loading cv_parser %s from %s", VERSION, __file__)


# # ============================================================================
# # Data model
# # ============================================================================

# @dataclass
# class LineHint:
#     text: str
#     page: int = 1
#     order: int = 0
#     bold: bool = False
#     font_size: Optional[float] = None
#     x0: Optional[float] = None
#     y0: Optional[float] = None
#     source: str = "body"


# @dataclass
# class LoadedDocument:
#     lines: list[LineHint] = field(default_factory=list)
#     file_type: Optional[str] = None
#     page_count: Optional[int] = None
#     methods: list[str] = field(default_factory=list)
#     warnings: list[str] = field(default_factory=list)
#     errors: list[str] = field(default_factory=list)
#     ocr_used: bool = False

#     @property
#     def text(self) -> str:
#         return "\n".join(line.text for line in self.lines if line.text.strip())


# # ============================================================================
# # Document loader
# # ============================================================================

# class DocumentLoader:
#     PDF_MAGIC = b"%PDF-"
#     DOCX_REQUIRED = {"[Content_Types].xml", "word/document.xml"}

#     def validate(self, file_path: Path) -> tuple[Optional[str], Optional[str]]:
#         if not file_path.exists() or not file_path.is_file():
#             return None, "File does not exist or is not a regular file"
#         if file_path.stat().st_size == 0:
#             return None, "File is empty"
#         suffix = file_path.suffix.lower()
#         if suffix not in {".pdf", ".docx"}:
#             return None, "Unsupported file type; only PDF and DOCX are accepted"
#         try:
#             with file_path.open("rb") as handle:
#                 magic = handle.read(8)
#             if suffix == ".pdf":
#                 if not magic.startswith(self.PDF_MAGIC):
#                     return None, "Extension is .pdf but file content is not a PDF"
#                 return "pdf", None
#             if not zipfile.is_zipfile(file_path):
#                 return None, "Extension is .docx but file content is not a valid DOCX container"
#             with zipfile.ZipFile(file_path) as archive:
#                 if not self.DOCX_REQUIRED.issubset(set(archive.namelist())):
#                     return None, "DOCX is missing required document components"
#             return "docx", None
#         except (OSError, zipfile.BadZipFile) as exc:
#             return None, f"Could not validate file: {exc}"

#     def load(self, file_path: str | Path) -> LoadedDocument:
#         path = Path(file_path)
#         result = LoadedDocument()
#         file_type, error = self.validate(path)
#         result.file_type = file_type or path.suffix.lower().lstrip(".") or None
#         if error:
#             result.errors.append(error)
#             return result
#         try:
#             return self._load_pdf(path) if file_type == "pdf" else self._load_docx(path)
#         except PermissionError:
#             result.errors.append("Permission denied while reading file")
#         except Exception as exc:
#             LOGGER.exception("Document extraction failed")
#             if "password" in str(exc).lower() or "encrypt" in str(exc).lower():
#                 result.errors.append("Document is password-protected or encrypted")
#             else:
#                 result.errors.append(f"Document is corrupted or unreadable: {exc}")
#         return result

#     def _load_pdf(self, path: Path) -> LoadedDocument:
#         result = LoadedDocument(file_type="pdf")
#         extraction_errors: list[str] = []
#         try:
#             import pdfplumber  # type: ignore
#             with pdfplumber.open(str(path)) as pdf:
#                 result.page_count = len(pdf.pages)
#                 for page_no, page in enumerate(pdf.pages, 1):
#                     words = page.extract_words(
#                         use_text_flow=False, keep_blank_chars=False,
#                         extra_attrs=["fontname", "size"],
#                     )
#                     if words:
#                         result.lines.extend(self._pdf_words_to_lines(words, page_no, page.width))
#                     else:
#                         text = page.extract_text(x_tolerance=2, y_tolerance=3) or ""
#                         for index, line in enumerate(text.splitlines()):
#                             result.lines.append(LineHint(line, page_no, index))
#             result.methods.append("pdfplumber")
#         except ImportError:
#             extraction_errors.append("pdfplumber is not installed")
#         except Exception as exc:
#             extraction_errors.append(f"pdfplumber failed: {exc}")

#         if len(result.text.strip()) < 40:
#             try:
#                 import fitz  # type: ignore
#                 fitz_lines: list[LineHint] = []
#                 document = fitz.open(str(path))
#                 if document.needs_pass:
#                     result.errors.append("PDF is password-protected")
#                     return result
#                 result.page_count = document.page_count
#                 for page_no, page in enumerate(document, 1):
#                     blocks = sorted(page.get_text("blocks"), key=lambda b: (round(b[1], 1), b[0]))
#                     order = 0
#                     for block in blocks:
#                         for line in str(block[4]).splitlines():
#                             if line.strip():
#                                 fitz_lines.append(LineHint(line, page_no, order, x0=block[0], y0=block[1]))
#                                 order += 1
#                 if len("\n".join(x.text for x in fitz_lines)) > len(result.text):
#                     result.lines = fitz_lines
#                 result.methods.append("PyMuPDF")
#             except ImportError:
#                 extraction_errors.append("PyMuPDF is not installed")
#             except Exception as exc:
#                 extraction_errors.append(f"PyMuPDF failed: {exc}")

#         if len(result.text.strip()) < 40:
#             self._ocr_pdf(path, result)
#         if not result.lines and not result.errors:
#             result.errors.append("No extractable text found in PDF")
#         result.warnings.extend(extraction_errors)
#         return result

#     @staticmethod
#     def _pdf_words_to_lines(words: list[dict[str, Any]], page: int, width: float) -> list[LineHint]:
#         if not words:
#             return []
#         mid = width / 2
#         left = [w for w in words if float(w.get("x0", 0)) < mid and float(w.get("x1", 0)) < mid + 20]
#         right = [w for w in words if float(w.get("x0", 0)) >= mid - 20]
#         overlap = len({id(x) for x in left} & {id(x) for x in right})
#         column_mode = len(left) > 8 and len(right) > 8 and overlap == 0
#         groups = [left, right] if column_mode else [words]
#         output: list[LineHint] = []
#         order = 0
#         for group in groups:
#             rows: list[list[dict[str, Any]]] = []
#             for word in sorted(group, key=lambda w: (round(float(w.get("top", 0)) / 3) * 3, float(w.get("x0", 0)))):
#                 top = float(word.get("top", 0))
#                 target = next((row for row in rows if abs(float(row[0].get("top", 0)) - top) <= 3), None)
#                 if target is None:
#                     target = []
#                     rows.append(target)
#                 target.append(word)
#             for row in sorted(rows, key=lambda r: float(r[0].get("top", 0))):
#                 row.sort(key=lambda w: float(w.get("x0", 0)))
#                 text = " ".join(str(w.get("text", "")) for w in row).strip()
#                 if not text:
#                     continue
#                 fonts = [float(w.get("size", 0) or 0) for w in row]
#                 bold = any("bold" in str(w.get("fontname", "")).lower() for w in row)
#                 output.append(LineHint(
#                     text, page, order, bold,
#                     max(fonts) if fonts else None,
#                     float(row[0].get("x0", 0)),
#                     float(row[0].get("top", 0)),
#                 ))
#                 order += 1
#         return output

#     def _ocr_pdf(self, path: Path, result: LoadedDocument) -> None:
#         try:
#             import pytesseract  # type: ignore
#             from pdf2image import convert_from_path  # type: ignore
#             images = convert_from_path(str(path), dpi=250)
#             ocr_lines: list[LineHint] = []
#             for page_no, image in enumerate(images, 1):
#                 for order, line in enumerate(pytesseract.image_to_string(image).splitlines()):
#                     if line.strip():
#                         ocr_lines.append(LineHint(line, page_no, order, source="ocr"))
#             if ocr_lines:
#                 result.lines = ocr_lines
#                 result.page_count = len(images)
#                 result.ocr_used = True
#                 result.methods.append("OCR:pytesseract")
#                 result.warnings.append("Scanned PDF detected; OCR used")
#             else:
#                 result.errors.append("Scanned PDF detected but OCR produced no text")
#         except ImportError:
#             result.errors.append(
#                 "PDF has little or no extractable text; install pytesseract, pdf2image, "
#                 "Tesseract, and Poppler to enable OCR"
#             )
#         except Exception as exc:
#             result.errors.append(f"Scanned PDF detected but OCR failed: {exc}")

#     def _load_docx(self, path: Path) -> LoadedDocument:
#         result = LoadedDocument(file_type="docx")
#         try:
#             from docx import Document  # type: ignore
#             from docx.table import Table  # type: ignore
#             from docx.text.paragraph import Paragraph  # type: ignore
#         except ImportError:
#             result.errors.append("python-docx is required to parse DOCX files")
#             return result
#         try:
#             document = Document(str(path))
#         except Exception as exc:
#             result.errors.append(
#                 "DOCX is password-protected" if "password" in str(exc).lower()
#                 else f"DOCX is corrupted: {exc}"
#             )
#             return result

#         order = 0
#         for child in document.element.body.iterchildren():
#             if child.tag.endswith("}p"):
#                 paragraph = Paragraph(child, document)
#                 hint = self._paragraph_hint(paragraph, order)
#                 if hint.text.strip():
#                     result.lines.append(hint)
#                     order += 1
#             elif child.tag.endswith("}tbl"):
#                 table = Table(child, document)
#                 for row in table.rows:
#                     text = " | ".join(
#                         self._cell_text(c) for c in row.cells if self._cell_text(c)
#                     )
#                     if text.strip():
#                         result.lines.append(LineHint(text, order=order, source="table"))
#                         order += 1

#         for section in document.sections:
#             for source_name, part in (("header", section.header), ("footer", section.footer)):
#                 for paragraph in part.paragraphs:
#                     if paragraph.text.strip():
#                         hint = self._paragraph_hint(paragraph, order)
#                         hint.source = source_name
#                         result.lines.append(hint)
#                         order += 1

#         seen: set[str] = set()
#         ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
#         for node in document.element.xpath(".//w:txbxContent"):
#             text = " ".join(t.text or "" for t in node.findall(".//w:t", ns) if (t.text or "").strip()).strip()
#             if text and text not in seen:
#                 seen.add(text)
#                 result.lines.append(LineHint(text, order=order, source="textbox"))
#                 order += 1
#         result.methods.append("python-docx")
#         if not result.lines:
#             result.errors.append("No text found in DOCX")
#         return result

#     @staticmethod
#     def _cell_text(cell: Any) -> str:
#         return " ".join(p.text.strip() for p in cell.paragraphs if p.text.strip())

#     @staticmethod
#     def _paragraph_hint(paragraph: Any, order: int) -> LineHint:
#         runs = [r for r in paragraph.runs if r.text.strip()]
#         bold = bool(runs) and sum(1 for r in runs if r.bold) >= max(1, math.ceil(len(runs) / 2))
#         sizes = [r.font.size.pt for r in runs if r.font.size is not None]
#         return LineHint(paragraph.text, order=order, bold=bold,
#                         font_size=max(sizes) if sizes else None)


# # ============================================================================
# # Text cleaner
# # ============================================================================

# class TextCleaner:
#     LIGATURES = str.maketrans({"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl"})
#     BULLETS = re.compile(r"^[\s\u2022\u2023\u25E6\u2043\u2219\u25AA\u25CF\u00B7\uf0b7●▪◦]+")
#     PDF_CID = re.compile(r"\(cid:\d+\)")
#     PAGE_NUMBER = re.compile(r"^(?:page\s*)?\d+(?:\s*(?:/|of)\s*\d+)?$", re.I)

#     def clean(self, document: LoadedDocument) -> list[LineHint]:
#         lines: list[LineHint] = []
#         for hint in document.lines:
#             text = unicodedata.normalize("NFKC", hint.text.translate(self.LIGATURES))
#             text = text.replace("\u200b", "").replace("\xa0", " ")

#             def _cid(match):
#                 return "- " if match.start() == 0 else " "
#             text = self.PDF_CID.sub(_cid, text)

#             text = re.sub(r"[\t\r ]+", " ", text).strip()
#             text = self.BULLETS.sub("- ", text)
#             if not text or self.PAGE_NUMBER.fullmatch(text):
#                 continue
#             lines.append(LineHint(text, hint.page, hint.order, hint.bold,
#                                   hint.font_size, hint.x0, hint.y0, hint.source))

#         page_count = max((line.page for line in lines), default=1)
#         if page_count > 1:
#             counts = Counter(self._repeat_key(line.text) for line in lines)
#             threshold = max(2, math.ceil(page_count * 0.6))
#             repeated = {k for k, c in counts.items() if c >= threshold and len(k) < 100}
#             lines = [line for line in lines if self._repeat_key(line.text) not in repeated]

#         joined: list[LineHint] = []
#         for line in lines:
#             if (joined and joined[-1].page == line.page and joined[-1].text.endswith("-")
#                     and re.match(r"^[a-z]", line.text)):
#                 joined[-1].text = joined[-1].text[:-1] + line.text
#             else:
#                 joined.append(line)
#         for i, line in enumerate(joined):
#             line.order = i
#         return joined

#     @staticmethod
#     def _repeat_key(text: str) -> str:
#         return re.sub(r"\d+", "#", text.casefold()).strip()


# # ============================================================================
# # Date parser
# # ============================================================================

# class DateParser:
#     MONTHS = {name.casefold(): i for i, name in enumerate(calendar.month_name) if name}
#     MONTHS.update({name.casefold(): i for i, name in enumerate(calendar.month_abbr) if name})
#     MONTHS.update({"sept": 9})
#     CURRENT = {"present", "current", "now", "till date", "ongoing", "to date"}

#     _MONTH_WORD = (
#         r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
#         r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
#     )
#     DATE_TOKEN = (
#         rf"(?:{_MONTH_WORD}[,.]?\s+\d{{4}}"
#         rf"|(?:0?[1-9]|1[0-2])[/-]\d{{4}}"
#         rf"|\d{{4}}(?:[/-](?:0?[1-9]|1[0-2]))?"
#         rf"|(?:Spring|Summer|Fall|Autumn|Winter)\s+\d{{4}}"
#         rf"|Present|Current|Now|Till\s+date|Ongoing|To\s+date)"
#     )
#     RANGE_RE = re.compile(
#         rf"(?P<start>{DATE_TOKEN})\s*(?:-|–|—|to|until|through)\s*(?P<end>{DATE_TOKEN})", re.I
#     )
#     SINGLE_RE = re.compile(DATE_TOKEN, re.I)

#     @classmethod
#     def normalize(cls, value: Optional[str]) -> Optional[str]:
#         if not value:
#             return None
#         clean = re.sub(r"[,\s]+", " ", value.strip()).casefold()
#         if clean in cls.CURRENT:
#             return "present"
#         year_match = re.search(r"\b(19|20)\d{2}\b", clean)
#         if not year_match:
#             return None
#         year = int(year_match.group())
#         numeric = re.search(r"\b(0?[1-9]|1[0-2])[/-](?:19|20)\d{2}\b", clean)
#         if numeric:
#             return f"{year:04d}-{int(numeric.group(1)):02d}"
#         for month, number in cls.MONTHS.items():
#             if re.search(rf"\b{re.escape(month)}\b", clean):
#                 return f"{year:04d}-{number:02d}"
#         for season, number in (("spring", 3), ("summer", 6), ("fall", 9),
#                                ("autumn", 9), ("winter", 12)):
#             if season in clean:
#                 return f"{year:04d}-{number:02d}"
#         return str(year)

#     @classmethod
#     def extract_range(cls, text: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
#         match = cls.RANGE_RE.search(text)
#         if match:
#             raw = match.group(0)
#             return cls.normalize(match.group("start")), cls.normalize(match.group("end")), raw
#         matches = cls.SINGLE_RE.findall(text)
#         if matches:
#             raw = str(matches[0])
#             normalized = cls.normalize(raw)
#             return normalized, normalized, raw
#         return None, None, None


# # ============================================================================
# # Rule-based extractor
# # ============================================================================

# class RuleBasedExtractor:
#     EMAIL_RE = re.compile(r"(?<![\w.+-])([\w.+-]+@[\w-]+(?:\.[\w-]+)+)", re.I)
#     URL_RE = re.compile(
#         r"(?:(?:https?://|www\.)[^\s<>{}\[\]]+|(?:linkedin\.com|github\.com)/[^\s<>{}\[\]]+)", re.I
#     )
#     PHONE_RE = re.compile(
#         r"(?<![\w.])"
#         r"(?:"
#         r"\+\d{1,3}[\s.\-]?\(?\d{1,4}\)?(?:[\s.\-]?\d{2,4}){1,3}"
#         r"|"
#         r"\(?\d{2,4}\)?[\s.\-]\d{2,4}(?:[\s.\-]\d{2,4}){1,3}"
#         r")"
#         r"(?![\w.])"
#     )
#     GPA_RE = re.compile(
#         r"\b(?:GPA|CGPA)\s*[:=-]?\s*([0-9](?:\.[0-9]{1,2})?(?:\s*/\s*[0-9](?:\.0)?)?)|\b(\d{1,3}(?:\.\d+)?)\s*%",
#         re.I,
#     )
#     CREDENTIAL_RE = re.compile(
#         r"\b(?:credential|certificate|license)\s*(?:id|no\.?|number)?\s*[:#-]\s*([\w.-]+)", re.I
#     )
#     LABEL_RE = re.compile(
#         r"^(date of birth|dob|nationality|gender|marital status)\s*[:|-]\s*(.+)$", re.I
#     )

#     TECHNICAL = {
#         "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "PHP", "Ruby", "Swift",
#         "Kotlin", "Scala", "Rust", "Go", "R", "MATLAB", "SQL", "HTML", "CSS", "Bash",
#         "PowerShell", "Dart",
#         "React", "React.js", "Angular", "Vue.js", "Next.js", "Node.js", "Express.js",
#         "Django", "Flask", "FastAPI", "Spring Boot", ".NET", "Laravel", "Ruby on Rails",
#         "Flutter", "React Native", "Tailwind CSS",
#         "PostgreSQL", "MySQL", "SQL Server", "Oracle", "MongoDB", "Redis", "SQLite",
#         "Elasticsearch", "DynamoDB", "Firebase", "Snowflake", "BigQuery", "Databricks",
#         "AWS", "Azure", "Google Cloud",
#         "Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins", "GitHub Actions",
#         "GitLab CI", "Linux", "Git", "REST API", "REST APIs", "GraphQL", "Microservices",
#         "Machine Learning", "Deep Learning", "NLP", "Computer Vision",
#         "TensorFlow", "PyTorch", "scikit-learn", "Keras", "Pandas", "NumPy",
#         "Spark", "Hadoop", "Airflow", "Kafka", "MLOps", "Data Analysis",
#         "Data Engineering", "Data Science", "ETL", "Statistics",
#         "RNN", "CNN", "LSTM", "Transformer", "Neural Network Design",
#         "Model Training", "Model Evaluation", "Model Training & Evaluation",
#         "Text Preprocessing", "Tokenization", "Sequence Modeling",
#         "CNN-based Classification", "Facial & Body Landmark Tracking",
#         "Generative AI", "Agentic AI", "Autonomous AI Agents",
#         "LLM", "LLM API Integration", "Prompt Engineering", "Fine-tuning",
#         "Retrieval-Augmented Generation", "RAG",
#         "Vector Databases", "Embeddings",
#         "Cybersecurity", "Penetration Testing", "Network Security", "DevOps",
#         "CI/CD", "Agile", "Scrum", "SEO", "SEM", "Google Analytics",
#         "Content Marketing", "Performance Marketing", "A/B Testing",
#         "Financial Analysis", "Forecasting", "Risk Management", "Supply Chain",
#         "CRM", "ERP", "SAP", "Dynamics 365", "Salesforce",
#         "Figma", "UI/UX", "Graphic Design", "AutoCAD", "SolidWorks",
#     }
#     TOOLS = {
#         "Microsoft Excel", "Microsoft Word", "PowerPoint", "Power BI", "Tableau",
#         "Looker", "Jira", "Confluence", "Trello", "Asana", "Notion", "Slack",
#         "Google Workspace", "Microsoft Office",
#         "Adobe Photoshop", "Adobe Illustrator", "Adobe XD", "Canva", "Figma",
#         "Postman", "Visual Studio Code", "IntelliJ IDEA", "Eclipse", "Jupyter",
#         "HubSpot", "Mailchimp", "Google Ads", "Meta Ads",
#         "OpenAI", "Groq", "Anthropic", "LangChain", "LlamaIndex",
#         "ChromaDB", "Pinecone", "Weaviate", "FAISS",
#         "Hugging Face", "Transformers", "PyPDF", "Mistral",
#     }
#     SOFT = {
#         "Communication", "Leadership", "Teamwork", "Problem Solving",
#         "Critical Thinking", "Creativity", "Time Management", "Adaptability",
#         "Collaboration", "Negotiation", "Presentation", "Decision Making",
#         "Attention to Detail", "Conflict Resolution", "Project Management",
#         "Stakeholder Management", "Customer Service", "Analytical Thinking",
#         "Interpersonal Skills", "Mentoring", "Strategic Planning",
#     }
#     SKILL_LOOKUP = {s.casefold(): s for s in TECHNICAL | TOOLS | SOFT}
#     SHORT_SKILLS = {"c", "r", "go"}

#     DEGREE_RE = re.compile(
#         r"\b(?:Ph\.?D|Doctorate|M\.?Phil|MBA|MSc|M\.S\.?|Master(?:'s)?|"
#         r"B\.?S\.?c?|BA|B\.A\.?|"
#         r"B\.Tech|B\.E\.?|Bachelor(?:'s)?|Associate(?:'s)?|Diploma|FSc|FA|ICS|ICom|"
#         r"Intermediate|A[- ]Levels?|O[- ]Levels?|Matric(?:ulation)?)\b",
#         re.I,
#     )
#     JOB_RE = re.compile(
#         r"\b(?:intern|trainee|assistant|associate|specialist|analyst|consultant|"
#         r"coordinator|officer|engineer|developer|designer|administrator|executive|"
#         r"manager|director|head|lead|supervisor|architect|scientist|teacher|lecturer|"
#         r"professor|accountant|recruiter|writer|editor|founder|president|salesperson)\b",
#         re.I,
#     )
#     CERT_PROVIDER_RE = re.compile(
#         r"\b(?:Microsoft|Google|Amazon|AWS|Cisco|Oracle|IBM|Coursera|Udemy|edX|PMI|CompTIA|Meta)\b",
#         re.I,
#     )

#     def extract_contacts(self, text: str) -> dict[str, Any]:
#         emails = self._dedupe(self.EMAIL_RE.findall(text))
#         urls = self._dedupe(self._clean_url(x) for x in self.URL_RE.findall(text))
#         phones: list[str] = []
#         for match in self.PHONE_RE.finditer(text):
#             value = match.group().strip(" .,-")
#             digits = re.sub(r"\D", "", value)
#             if 7 <= len(digits) <= 15:
#                 phones.append(value)
#         phones = self._dedupe(phones)
#         links: dict[str, Any] = {"linkedin": None, "github": None, "portfolio": None, "other": []}
#         for url in urls:
#             host = urlparse(url).netloc.casefold()
#             if "linkedin.com" in host and links["linkedin"] is None:
#                 links["linkedin"] = url
#             elif "github.com" in host and links["github"] is None:
#                 links["github"] = url
#             elif links["portfolio"] is None and not any(
#                 x in host for x in ("facebook.com", "twitter.com", "x.com", "instagram.com")
#             ):
#                 links["portfolio"] = url
#             else:
#                 links["other"].append(url)
#         return {"emails": emails, "phones": phones, "links": links}

#     @staticmethod
#     def _clean_url(value: str) -> str:
#         value = value.rstrip(".,;:)")
#         return value if value.startswith(("http://", "https://")) else "https://" + value

#     def extract_sensitive_labels(self, lines: Sequence[LineHint]) -> dict[str, Optional[str]]:
#         values = {"date_of_birth": None, "nationality": None,
#                   "gender": None, "marital_status": None}
#         mapping = {"date of birth": "date_of_birth", "dob": "date_of_birth",
#                    "nationality": "nationality", "gender": "gender",
#                    "marital status": "marital_status"}
#         for line in lines:
#             m = self.LABEL_RE.match(line.text)
#             if m:
#                 values[mapping[m.group(1).casefold()]] = m.group(2).strip()
#         return values

#     @staticmethod
#     def _split_skill_chunks(line: str) -> list[str]:
#         out, buf, depth = [], "", 0
#         for ch in line:
#             if ch == "(":
#                 depth += 1
#                 buf += ch
#             elif ch == ")":
#                 depth = max(0, depth - 1)
#                 buf += ch
#             elif ch in ",;|·•" and depth == 0:
#                 out.append(buf)
#                 buf = ""
#             else:
#                 buf += ch
#         if buf:
#             out.append(buf)
#         return [c.strip() for c in out if c.strip()]

#     @staticmethod
#     def _join_continuations(lines: list[str]) -> list[str]:
#         joined: list[str] = []
#         for line in lines:
#             stripped = line.strip()
#             if not stripped:
#                 continue
#             if joined and not stripped.startswith("- "):
#                 prev = joined[-1].rstrip()
#                 prev_unbalanced_parens = prev.count("(") > prev.count(")")
#                 if prev.endswith(",") or stripped.startswith("&") or prev_unbalanced_parens:
#                     joined[-1] = prev + " " + stripped
#                     continue
#             joined.append(stripped)
#         return joined

#     def extract_skills(self, text: str, in_skill_section: bool = False) -> dict[str, list[str]]:
#         lower = text.casefold()
#         found: set[str] = set()

#         for key, display in self.SKILL_LOOKUP.items():
#             if key in self.SHORT_SKILLS and not in_skill_section:
#                 continue
#             if re.search(rf"(?<![\w+#.]){re.escape(key)}(?![\w+#.])", lower):
#                 found.add(display)

#         if in_skill_section:
#             raw_lines = [re.sub(r"^-\s*", "", x).strip() for x in text.splitlines()]
#             raw_lines = self._join_continuations(raw_lines)
#             for line in raw_lines:
#                 if not line:
#                     continue
#                 if ":" in line:
#                     _, line = line.split(":", 1)
#                 for chunk in self._split_skill_chunks(line):
#                     m = re.match(r"^(.+?)\s*\(([^)]+)\)\s*$", chunk)
#                     pieces: list[str] = []
#                     if m:
#                         pieces.append(m.group(1).strip())
#                         pieces.extend(p.strip() for p in m.group(2).split(","))
#                     else:
#                         pieces.append(chunk.strip(" .,:;"))
#                     for piece in pieces:
#                         if (
#                             2 < len(piece) < 70
#                             and len(piece.split()) <= 8
#                             and not DateParser.SINGLE_RE.search(piece)
#                             and not re.search(r"@|https?:", piece)
#                             and ":" not in piece
#                         ):
#                             found.add(piece)

#         technical, tools, soft = [], [], []
#         for item in found:
#             if item in self.SOFT:
#                 soft.append(item)
#             elif item in self.TOOLS:
#                 tools.append(item)
#             elif item in self.TECHNICAL:
#                 technical.append(item)
#             else:
#                 technical.append(item)
#         return {
#             "technical_skills": self._dedupe(technical),
#             "soft_skills": self._dedupe(soft),
#             "tools_and_technologies": self._dedupe(tools),
#             "all_skills": self._dedupe(technical + tools + soft),
#         }

#     @staticmethod
#     def _dedupe(values: Iterable[str]) -> list[str]:
#         seen, out = set(), []
#         for v in values:
#             clean = re.sub(r"\s+", " ", str(v)).strip()
#             key = clean.casefold()
#             if clean and key not in seen:
#                 seen.add(key)
#                 out.append(clean)
#         return out


# # ============================================================================
# # NER
# # ============================================================================

# class NERExtractor:
#     def __init__(self, warnings: list[str], methods: list[str]) -> None:
#         self.spacy_nlp = None
#         self.hf_pipeline = None
#         self.custom_ner: Optional["CustomNERExtractor"] = None
#         try:
#             import spacy  # type: ignore
#             model = "en_core_web_trf" if spacy.util.is_package("en_core_web_trf") else "en_core_web_sm"
#             try:
#                 self.spacy_nlp = spacy.load(model)
#                 methods.append(f"spaCy:{model}")
#             except OSError:
#                 warnings.append("spaCy is installed but no English model is available; rules-only NER used")
#         except ImportError:
#             warnings.append("spaCy is unavailable; rules-only NER used")

#         local_model = os.getenv("CV_PARSER_HF_MODEL")
#         if local_model:
#             try:
#                 from transformers import pipeline  # type: ignore
#                 self.hf_pipeline = pipeline("token-classification", model=local_model,
#                                             aggregation_strategy="simple", local_files_only=True)
#                 methods.append("HuggingFaceNER:local")
#             except Exception as exc:
#                 warnings.append(f"Local Hugging Face NER model could not be loaded: {exc}")

#         # Load custom resume NER (ai_models/ner/)
#         self.custom_ner = CustomNERExtractor(warnings, methods)

#     def entities(self, text: str) -> dict[str, list[str]]:
#         output: dict[str, list[str]] = {
#             "PERSON": [], "ORG": [], "GPE": [], "LOC": [], "DATE": [],
#             "SKILL": [], "EDUCATION": [], "DEGREE": [], "JOB_TITLE": [],
#             "EMAIL": [], "PHONE": [], "CERTIFICATION": [], "LANGUAGE": [],
#         }
#         if self.spacy_nlp and text.strip():
#             doc = self.spacy_nlp(text[:100_000])
#             for entity in doc.ents:
#                 if entity.label_ in output:
#                     output[entity.label_].append(entity.text.strip())
#         if self.hf_pipeline and text.strip():
#             try:
#                 for entity in self.hf_pipeline(text[:20_000]):
#                     label = str(entity.get("entity_group", "")).upper()
#                     mapped = {"PER": "PERSON", "PERSON": "PERSON", "ORG": "ORG",
#                               "LOC": "LOC", "GPE": "GPE", "DATE": "DATE"}.get(label)
#                     if mapped:
#                         output[mapped].append(str(entity.get("word", "")).strip())
#             except Exception as exc:
#                 LOGGER.warning("HF inference failed: %s", exc)

#         # Merge custom NER entities (highest priority — appended last, dedupe handles)
#         if self.custom_ner and self.custom_ner.is_available():
#             try:
#                 custom = self.custom_ner.entities(text)
#                 for key, values in custom.items():
#                     if key in output:
#                         output[key].extend(values)
#                     else:
#                         output[key] = values
#             except Exception as exc:
#                 LOGGER.warning("Custom NER entities() failed: %s", exc)

#         for k, v in output.items():
#             output[k] = RuleBasedExtractor._dedupe(v)
#         return output


# # ============================================================================
# # Custom NER Extractor (ai_models/ner/ — DistilBERT)
# # ============================================================================

# class CustomNERExtractor:
#     """
#     Loads the custom-trained DistilBERT resume NER model from ai_models/ner/.

#     Model specs (from label_config.json):
#       - Architecture: DistilBertForTokenClassification
#       - 26 labels: NAME, EMAIL, PHONE, LOCATION, COMPANY, TITLE, DATE,
#                    DEGREE, INSTITUTION, FIELD, SKILL, CERT, LANGUAGE
#       - Post-processing: StructuredPostProcessor (from training/)

#     Path resolution (first match wins):
#       1. CV_PARSER_CUSTOM_NER env var
#       2. Django settings.BASE_DIR / ai_models / ner
#       3. Relative from this file (4 levels up to backend/)
#       4. CWD / ai_models / ner
#     """

#     LABEL_TO_FIELD = {
#         "NAME": "PERSON",
#         "EMAIL": "EMAIL",
#         "PHONE": "PHONE",
#         "LOCATION": "GPE",
#         "COMPANY": "ORG",
#         "TITLE": "JOB_TITLE",
#         "DATE": "DATE",
#         "DEGREE": "DEGREE",
#         "INSTITUTION": "ORG",
#         "FIELD": "EDUCATION",
#         "SKILL": "SKILL",
#         "CERT": "CERTIFICATION",
#         "LANGUAGE": "LANGUAGE",
#     }

#     def __init__(self, warnings: list[str], methods: list[str]) -> None:
#         self.model_path: Optional[Path] = None
#         self.pipeline = None
#         self.post_processor = None
#         self._Span = None
#         self.id2label: dict[int, str] = {}

#         candidates: list[Path] = []

#         env_path = os.getenv("CV_PARSER_CUSTOM_NER")
#         if env_path:
#             candidates.append(Path(env_path))

#         try:
#             from django.conf import settings  # type: ignore
#             if hasattr(settings, "BASE_DIR"):
#                 candidates.append(Path(settings.BASE_DIR) / "ai_models" / "ner")
#         except Exception:
#             pass

#         candidates.append(
#             Path(__file__).resolve().parent.parent.parent.parent / "ai_models" / "ner"
#         )
#         candidates.append(Path.cwd() / "ai_models" / "ner")

#         for candidate in candidates:
#             if (
#                 (candidate / "config.json").exists()
#                 and (candidate / "label_config.json").exists()
#             ):
#                 self.model_path = candidate
#                 break

#         if not self.model_path:
#             warnings.append(
#                 f"Custom NER model not found. Tried: {[str(c) for c in candidates]}"
#             )
#             return

#         try:
#             with open(self.model_path / "label_config.json", encoding="utf-8") as fh:
#                 label_config = json.load(fh)
#             raw_id2label = label_config.get("id2label", {})
#             self.id2label = {int(k): v for k, v in raw_id2label.items()}
#         except Exception as exc:
#             warnings.append(f"Could not load label_config.json: {exc}")

#         try:
#             from transformers import pipeline  # type: ignore
#             self.pipeline = pipeline(
#                 "token-classification",
#                 model=str(self.model_path),
#                 aggregation_strategy="simple",
#                 device=-1,
#             )
#             methods.append("CustomNER:ai_models/ner")
#             LOGGER.info("Custom NER pipeline loaded from %s", self.model_path)
#         except ImportError:
#             warnings.append("transformers not installed; custom NER unavailable")
#             return
#         except Exception as exc:
#             warnings.append(f"Custom NER pipeline failed: {exc}")
#             return

#         try:
#             training_dir = self.model_path / "training"
#             if training_dir.exists() and str(training_dir) not in sys.path:
#                 sys.path.insert(0, str(training_dir))
#             from structured_postprocess import (  # type: ignore
#                 StructuredPostProcessor,
#                 Span,
#             )
#             self.post_processor = StructuredPostProcessor(self.model_path)
#             self._Span = Span
#             methods.append("CustomNER:StructuredPostProcessor")
#         except Exception as exc:
#             warnings.append(f"StructuredPostProcessor unavailable: {exc}")

#     def is_available(self) -> bool:
#         return self.pipeline is not None

#     def is_fully_available(self) -> bool:
#         return self.pipeline is not None and self.post_processor is not None

#     def entities(self, text: str) -> dict[str, list[str]]:
#         output: dict[str, list[str]] = {
#             "PERSON": [], "ORG": [], "GPE": [], "LOC": [], "DATE": [],
#             "SKILL": [], "EDUCATION": [], "DEGREE": [], "JOB_TITLE": [],
#             "EMAIL": [], "PHONE": [], "CERTIFICATION": [], "LANGUAGE": [],
#         }

#         if not self.pipeline or not text.strip():
#             return output

#         try:
#             for chunk in self._chunk_text(text, max_chars=1500):
#                 results = self.pipeline(chunk, aggregation_strategy="simple")
#                 for entity in results:
#                     raw_label = str(entity.get("entity_group", "")).upper()
#                     clean_label = raw_label
#                     if clean_label.startswith(("B-", "I-")):
#                         clean_label = clean_label[2:]
#                     mapped = self.LABEL_TO_FIELD.get(clean_label)
#                     if mapped and mapped in output:
#                         word = str(entity.get("word", "")).strip()
#                         if word:
#                             output[mapped].append(word)
#         except Exception as exc:
#             LOGGER.warning("Custom NER entities() inference failed: %s", exc)

#         for k, v in output.items():
#             output[k] = RuleBasedExtractor._dedupe(v)
#         return output

#     def parse_structured(self, text: str) -> Optional[dict[str, Any]]:
#         if not self.is_fully_available():
#             return None

#         try:
#             all_spans: list = []
#             offset = 0
#             Span = self._Span

#             for chunk in self._chunk_text(text, max_chars=1500):
#                 results = self.pipeline(chunk, aggregation_strategy="simple")
#                 for entity in results:
#                     raw_label = str(
#                         entity.get("entity_group")
#                         or entity.get("entity", "")
#                     ).upper()
#                     clean_label = raw_label
#                     if clean_label.startswith(("B-", "I-")):
#                         clean_label = clean_label[2:]
#                     word = str(entity.get("word", "")).strip()
#                     if not word or not clean_label or clean_label == "O":
#                         continue

#                     span = Span(
#                         label=clean_label,
#                         text=word,
#                         start=int(entity.get("start", 0)) + offset,
#                         end=int(entity.get("end", 0)) + offset,
#                         bio="B",
#                         score=float(entity.get("score", 1.0)),
#                     )
#                     all_spans.append(span)

#                 offset += len(chunk)

#             if not all_spans:
#                 return None

#             all_spans.sort(key=lambda s: s.start)

#             structured = self.post_processor.build_structured_resume_from_spans(
#                 all_spans, raw_text=text
#             )
#             return structured

#         except Exception as exc:
#             LOGGER.warning("Custom NER parse_structured failed: %s", exc)
#             return None

#     @staticmethod
#     def _chunk_text(text: str, max_chars: int = 1500) -> list[str]:
#         if len(text) <= max_chars:
#             return [text]
#         chunks: list[str] = []
#         current = ""
#         for line in text.splitlines(keepends=True):
#             if len(current) + len(line) > max_chars and current:
#                 chunks.append(current)
#                 current = line
#             else:
#                 current += line
#         if current:
#             chunks.append(current)
#         return chunks


# # ============================================================================
# # Section detector
# # ============================================================================

# class SectionDetector:
#     ALIASES: dict[str, set[str]] = {
#         "summary": {"summary", "professional summary", "profile", "professional profile",
#                     "objective", "career objective", "about me", "executive summary",
#                     "personal statement"},
#         "skills": {"skills", "key skills", "core skills", "competencies",
#                    "core competencies", "technical skills", "technical expertise",
#                    "expertise", "areas of expertise", "tools", "technologies"},
#         "education": {"education", "academic background", "academic qualifications",
#                       "education history", "educational background", "academics",
#                       "educational qualifications",
#                       "education certifications languages",
#                       "education certifications",
#                       "education languages",
#                       "academic background and certifications"},
#         "qualifications": {"qualifications", "professional qualifications", "licenses",
#                            "memberships", "licenses and memberships",
#                            "professional memberships"},
#         "experience": {"experience", "work experience", "professional experience",
#                        "employment history", "career history", "work history",
#                        "employment", "career experience"},
#         "projects": {"projects", "key projects", "personal projects",
#                      "academic projects", "selected projects"},
#         "certifications": {"certifications", "certificates", "certification",
#                            "courses and certifications", "courses & certifications",
#                            "licenses & certifications", "training",
#                            "professional development",
#                            "certifications languages"},
#         "languages": {"languages", "language skills", "linguistic skills"},
#         "awards_and_achievements": {"awards", "achievements", "honors", "honours",
#                                     "awards and achievements", "accomplishments"},
#         "publications": {"publications", "research", "papers", "articles"},
#         "volunteer_experience": {"volunteer experience", "volunteering",
#                                  "community service", "voluntary work"},
#         "interests": {"interests", "hobbies", "hobbies and interests",
#                       "personal interests"},
#         "references": {"references", "referees"},
#     }
#     REVERSE = {alias: key for key, aliases in ALIASES.items() for alias in aliases}

#     def __init__(self) -> None:
#         try:
#             from rapidfuzz import fuzz  # type: ignore
#             self._fuzz = fuzz
#         except ImportError:
#             self._fuzz = None

#     @staticmethod
#     def _heading_text(text: str) -> str:
#         text = re.sub(r"[:|\-–—]+$", "", text.strip())
#         return re.sub(r"[^a-z0-9& ]", "", text.casefold()).strip()

#     def classify_heading(
#         self,
#         line: LineHint,
#         median_font: float,
#         current_section: str = "preamble",
#         seen_first_section: bool = False,
#     ) -> tuple[Optional[str], float, Optional[str]]:
#         raw = line.text.strip()
#         clean = self._heading_text(raw)
#         word_count = len(clean.split())
#         if not clean or word_count > 7 or len(clean) > 65:
#             return None, 0.0, None

#         if clean in self.REVERSE:
#             return self.REVERSE[clean], 0.99, raw

#         is_all_caps = raw.isupper() and len(raw) > 2 and any(c.isalpha() for c in raw)
#         has_dash_sep = bool(re.search(r"\s[—–-]\s|\s\|\s", raw))
#         candidate_heading = (
#             line.bold or raw.endswith(":") or is_all_caps
#             or (line.font_size is not None and line.font_size >= median_font * 1.12)
#         )

#         best_key, best_score = None, 0.0
#         if self._fuzz:
#             for alias, key in self.REVERSE.items():
#                 score = float(self._fuzz.ratio(clean, alias)) / 100
#                 if score > best_score:
#                     best_key, best_score = key, score
#         if best_score >= 0.88 and (candidate_heading or best_score >= 0.94):
#             return best_key, best_score, raw

#         if (
#             seen_first_section
#             and is_all_caps
#             and 2 <= word_count <= 5
#             and not has_dash_sep
#             and not self._looks_like_content(raw)
#             and not RuleBasedExtractor.JOB_RE.search(raw)
#             and not re.search(r"\d", raw)
#         ):
#             return "additional", 0.60, raw.rstrip(":")

#         return None, 0.0, None

#     @staticmethod
#     def _looks_like_content(text: str) -> bool:
#         return bool(re.search(r"@|https?://|\b\d{4}\b|\+?\d[\d ()-]{6,}", text))

#     def split(self, lines: list[LineHint]) -> tuple[dict[str, list[LineHint]],
#                                                      dict[str, list[LineHint]],
#                                                      dict[str, float],
#                                                      dict[str, str]]:
#         sizes = sorted(x.font_size for x in lines if x.font_size)
#         median = sizes[len(sizes) // 2] if sizes else 10.0
#         sections: dict[str, list[LineHint]] = defaultdict(list)
#         additional: dict[str, list[LineHint]] = defaultdict(list)
#         scores: dict[str, float] = {}
#         headings: dict[str, str] = {}
#         current, current_extra = "preamble", None
#         seen_first_section = False
#         for line in lines:
#             category, score, heading = self.classify_heading(
#                 line, median, current, seen_first_section
#             )
#             if category:
#                 if category == "additional":
#                     current, current_extra = "additional", heading
#                     scores[f"additional:{heading}"] = score
#                 else:
#                     current, current_extra = category, None
#                     scores[category] = max(scores.get(category, 0), score)
#                     headings[category] = heading or ""
#                 seen_first_section = True
#                 continue
#             if current == "additional" and current_extra:
#                 additional[current_extra].append(line)
#             else:
#                 sections[current].append(line)
#         return dict(sections), dict(additional), scores, headings


# # ============================================================================
# # Entry parser
# # ============================================================================

# class EntryParser:
#     _FIELD_KEYWORDS = re.compile(
#         r"\b(computer|science|engineering|arts|commerce|business|economics|"
#         r"physics|chemistry|biology|mathematics|math|management|technology|"
#         r"information|data|software|electrical|mechanical|civil|chemical|"
#         r"philosophy|history|literature|education|law|medicine|nursing|"
#         r"psychology|accounting|finance)\b",
#         re.I,
#     )

#     # NEW (1.3.1): Description verbs that indicate a sentence describing
#     # a project, not a project title.
#     _DESCRIPTION_VERBS = re.compile(
#         r"^(?:Built|Developed|Created|Trained|Designed|Implemented|"
#         r"Led|Managed|Optimized|Constructed|Engineered|Authored|"
#         r"Delivered|Pioneered|Spearheaded|Architected|Automated|"
#         r"Integrated|Migrated|Refactored|Deployed|Configured|"
#         r"Wrote|Published|Presented|Proposed|Analyzed|Evaluated|"
#         r"Improved|Reduced|Increased|Enhanced|Established)\s+",
#         re.I,
#     )

#     def __init__(self, rules: RuleBasedExtractor, ner: NERExtractor) -> None:
#         self.rules, self.ner = rules, ner

#     @staticmethod
#     def split_entries(lines: Sequence[LineHint], kind: str) -> list[list[str]]:
#         clean = [x.text.strip() for x in lines if x.text.strip()]
#         if not clean:
#             return []

#         if kind == "certifications":
#             bullets = [x for x in clean if x.startswith("- ")]
#             if len(bullets) >= 2:
#                 return [[b] for b in bullets]
#             if len(clean) > 1 and not any(DateParser.RANGE_RE.search(x) for x in clean):
#                 return [[x] for x in clean]

#         if kind == "projects":
#             return EntryParser._split_projects(clean)

#         entries, current = [], []
#         for line in clean:
#             date_range = bool(DateParser.RANGE_RE.search(line))
#             cue = bool(
#                 RuleBasedExtractor.DEGREE_RE.search(line) if kind == "education"
#                 else RuleBasedExtractor.JOB_RE.search(line) if kind == "experience"
#                 else False
#             )
#             if re.fullmatch(r"[-–—_ ]{3,}", line):
#                 if current:
#                     entries.append(current)
#                     current = []
#                 continue
#             if current:
#                 is_bullet = line.startswith("- ")
#                 if cue and not date_range and not is_bullet:
#                     if any(DateParser.RANGE_RE.search(x) for x in current) or any(
#                         x.startswith("- ") for x in current
#                     ):
#                         entries.append(current)
#                         current = []
#                 elif date_range and any(DateParser.RANGE_RE.search(x) for x in current):
#                     entries.append(current)
#                     current = []
#             current.append(line)
#         if current:
#             entries.append(current)
#         return entries

#     @staticmethod
#     def _is_tech_line(line: str) -> bool:
#         return bool(re.search(r"[·|]", line))

#     @staticmethod
#     def _split_projects(clean: list[str]) -> list[list[str]]:
#         """Split project entries.

#         FIX (1.3.1): description verbs (Built, Developed, ...) don't start a new
#         project; they're treated as description continuations.
#         """
#         entries, current = [], []
#         for raw in clean:
#             stripped = raw.strip()
#             if not stripped:
#                 continue

#             is_title = (
#                 not stripped.startswith("- ")
#                 and not EntryParser._is_tech_line(stripped)
#                 and not EntryParser._DESCRIPTION_VERBS.match(stripped)   # ← FIX
#                 and (
#                     bool(re.search(r"[\]\)]$", stripped))
#                     or (
#                         stripped[0].isupper()
#                         and not re.search(r"[.!?,;:]$", stripped)
#                         and 1 <= len(stripped.split()) <= 12
#                     )
#                 )
#             )

#             is_continuation = bool(
#                 current
#                 and not stripped.startswith("- ")
#                 and current[-1].rstrip()
#                 and not current[-1].rstrip().endswith((".", "!", "?", ":", "]", ")"))
#                 and stripped[0].islower()
#             )

#             if is_continuation:
#                 current[-1] = current[-1].rstrip() + " " + stripped
#                 continue

#             if is_title and current:
#                 entries.append(current)
#                 current = [stripped]
#             else:
#                 current.append(stripped)

#         if current:
#             entries.append(current)
#         return entries

#     @staticmethod
#     def _parse_degree_line(line: Optional[str]) -> tuple[Optional[str], Optional[str], Optional[str]]:
#         if not line:
#             return None, None, None
#         m = RuleBasedExtractor.DEGREE_RE.search(line)
#         if not m:
#             return None, None, None
#         degree = m.group(0)
#         remainder = line[m.end():].strip(" ,:-—–|•·")
#         remainder = re.sub(r"^(?:in|of|in\s+the\s+field\s+of)\s+", "", remainder, flags=re.I)
#         if not remainder:
#             return degree, None, None
#         parts = re.split(r"\s*[—–|•·]\s*|,\s*|\s+at\s+|\s+from\s+", remainder)
#         field_, institution = None, None
#         for part in (p.strip() for p in parts if p.strip()):
#             if re.search(r"\b(university|college|institute|school|academy|polytechnic)\b", part, re.I):
#                 institution = part
#             elif field_ is None and EntryParser._FIELD_KEYWORDS.search(part):
#                 field_ = part
#             elif institution is None and not EntryParser._FIELD_KEYWORDS.search(part):
#                 institution = part
#             elif field_ is None:
#                 field_ = part
#         return degree, field_, institution

#     @staticmethod
#     def _strip_years_from_location(location: Optional[str]) -> Optional[str]:
#         """Remove trailing years/date fragments from a location string.

#         FIX (1.3.1): "Islamabad 2015" -> "Islamabad"; "Islamabad 2015 – 2019" -> "Islamabad".
#         """
#         if not location:
#             return None
#         cleaned = re.sub(r"\s*\b\d{4}\b.*$", "", location).strip(" ,–-|•")
#         return cleaned or None

#     def education(self, lines: Sequence[LineHint]) -> list[dict[str, Any]]:
#         out = []
#         for chunk in self.split_entries(lines, "education"):
#             raw = "\n".join(chunk)
#             start, end, date_raw = DateParser.extract_range(raw)
#             degree_line = next((x for x in chunk if self.rules.DEGREE_RE.search(x)), None)
#             degree, field_, institution = self._parse_degree_line(degree_line)

#             # FIX (1.3.1): Prefer regex over NER — more controlled output.
#             # Previously: NER returned "Computer Science National University..."
#             # Now: regex matches "National University of Sciences and Technology (NUST)"
#             if not institution:
#                 for x in chunk:
#                     m = re.search(
#                         r"\b(?:[A-Z][\w&.'-]*\s+){1,4}"
#                         r"(?:University|College|Institute|School|Academy|Polytechnic)"
#                         r"(?:\s+of\s+[A-Z][\w&.'-]*(?:\s+(?:and\s+)?[A-Z][\w&.'-]*)*)?"
#                         r"(?:\s*\([A-Z]+\))?",
#                         x, re.I,
#                     )
#                     if m:
#                         institution = m.group(0).strip()
#                         break

#             # NER fallback
#             if not institution:
#                 institution = next(iter(self.ner.entities(raw)["ORG"]), None)

#             grade_match = self.rules.GPA_RE.search(raw)
#             grade = grade_match.group(0) if grade_match else None

#             # FIX (1.3.1): Strip trailing years from location
#             location = next(iter(self.ner.entities(raw)["GPE"]), None)
#             location = self._strip_years_from_location(location)

#             description = "\n".join(
#                 x for x in chunk if x != degree_line and not DateParser.RANGE_RE.search(x)
#             ) or None
#             out.append({
#                 "degree": degree,
#                 "field_of_study": field_,
#                 "institution": institution,
#                 "location": location,
#                 "start_date": start,
#                 "end_date": end,
#                 "date_raw": date_raw,
#                 "grade": grade,
#                 "description": description,
#                 "raw_text": raw,
#             })
#         return self._nonempty(out, ("degree", "institution", "raw_text"))

#     def experience(self, lines: Sequence[LineHint]) -> list[dict[str, Any]]:
#         out = []
#         for chunk in self.split_entries(lines, "experience"):
#             raw = "\n".join(chunk)
#             start, end, date_raw = DateParser.extract_range(raw)

#             title_line = next(
#                 (x for x in chunk if self.rules.JOB_RE.search(self._without_dates(x))),
#                 None,
#             )
#             title: Optional[str] = None
#             company: Optional[str] = None
#             if title_line:
#                 title_clean = self._without_dates(title_line).strip(" |-—–,")
#                 m = re.match(r"^(.+?)\s*(?:—|–|\||\s-\s)\s*(.+)$", title_clean)
#                 if m:
#                     left, right = m.group(1).strip(), m.group(2).strip()
#                     if self.rules.JOB_RE.search(left) and not self.rules.JOB_RE.search(right):
#                         title, company = left, right
#                     elif self.rules.JOB_RE.search(right) and not self.rules.JOB_RE.search(left):
#                         title, company = right, left
#                     else:
#                         title = title_clean
#                 else:
#                     title = title_clean

#             if not company:
#                 orgs = [x for x in self.ner.entities(raw)["ORG"]
#                         if x.casefold() != (title or "").casefold()]
#                 if orgs:
#                     company = orgs[0]
#             if not company:
#                 company = self._company_heuristic(
#                     [c for c in chunk if c != title_line], title
#                 )

#             # FIX (1.3.1): Strip years from location
#             location = next(iter(self.ner.entities(raw)["GPE"]), None)
#             location = self._strip_years_from_location(location)

#             responsibilities = [re.sub(r"^-\s*", "", x).strip()
#                                 for x in chunk if x.startswith("- ")]
#             if not responsibilities:
#                 excluded = {x for x in (title_line, title, company) if x}
#                 responsibilities = [x for x in chunk[1:]
#                                     if x not in excluded and not DateParser.RANGE_RE.search(x)]

#             skills = self.rules.extract_skills(raw)
#             out.append({
#                 "job_title": title,
#                 "position": title,
#                 "company": company,
#                 "location": location,
#                 "employment_type": self._employment_type(raw),
#                 "start_date": start,
#                 "end_date": end,
#                 "date_raw": date_raw,
#                 "is_current": end == "present",
#                 "duration_months": self._duration_months(start, end),
#                 "responsibilities": RuleBasedExtractor._dedupe(responsibilities),
#                 "technologies": skills["technical_skills"] + skills["tools_and_technologies"],
#                 "raw_text": raw,
#             })
#         return self._nonempty(out, ("job_title", "company", "date_raw"))

#     def projects(self, lines: Sequence[LineHint]) -> list[dict[str, Any]]:
#         out = []
#         for chunk in self.split_entries(lines, "projects"):
#             raw = "\n".join(chunk)
#             start, end, _ = DateParser.extract_range(raw)
#             urls = self.rules.extract_contacts(raw)["links"]
#             all_urls = [x for x in [urls["github"], urls["portfolio"], *urls["other"]] if x]

#             non_bullets = [x for x in chunk if not x.startswith("- ")]
#             title = non_bullets[0].strip() if non_bullets else None
#             tech_line = None
#             for line in non_bullets[1:]:
#                 if self._is_tech_line(line):
#                     tech_line = line.strip()
#                     break

#             # FIX (1.3.1): Extract brackets content as technologies
#             tech_items: list[str] = []
#             if title and "[" in title and "]" in title:
#                 bracket_match = re.search(r"\[([^\]]+)\]", title)
#                 if bracket_match:
#                     for t in bracket_match.group(1).split(","):
#                         t = t.strip(" .,;")
#                         if t and len(t) < 60:
#                             tech_items.append(t)
#                 # Strip bracket from title for cleanliness
#                 title = re.sub(r"\s*\[[^\]]+\]\s*$", "", title).strip()

#             if tech_line:
#                 for item in re.split(r"\s*[·|]\s*", tech_line):
#                     item = item.strip()
#                     if item and len(item) < 60:
#                         tech_items.append(item)

#             skills = self.rules.extract_skills(raw)
#             technologies = RuleBasedExtractor._dedupe(
#                 tech_items + skills["technical_skills"] + skills["tools_and_technologies"]
#             )
#             # Description excludes the title line
#             desc_lines = chunk[1:] if chunk and chunk[0] == non_bullets[0] else chunk
#             out.append({
#                 "name": title,
#                 "description": "\n".join(desc_lines) or None,
#                 "role": None,
#                 "technologies": technologies,
#                 "start_date": start,
#                 "end_date": end,
#                 "url": all_urls[0] if all_urls else None,
#                 "raw_text": raw,
#             })
#         return self._nonempty(out, ("name", "description"))

#     def certifications(self, lines: Sequence[LineHint]) -> list[dict[str, Any]]:
#         out = []
#         for chunk in self.split_entries(lines, "certifications"):
#             raw = "\n".join(chunk)
#             start, end, _ = DateParser.extract_range(raw)
#             cred = self.rules.CREDENTIAL_RE.search(raw)

#             issuer: Optional[str] = None
#             explicit = re.search(r"(?:issued\s+by|issuer|by)\s*[:|-]\s*(.+)", raw, re.I)
#             if explicit:
#                 issuer = explicit.group(1).strip(" .,:;")
#             else:
#                 provider = self.rules.CERT_PROVIDER_RE.search(raw)
#                 if provider:
#                     issuer = provider.group(0)

#             first = re.sub(r"^-\s*", "", chunk[0]).strip() if chunk else ""
#             name = re.sub(DateParser.RANGE_RE, "", first).strip(" |-—–,") or None
#             if name:
#                 name = re.sub(r"[,\s]+\d{4}$", "", name).strip(" ,") or None

#             contacts = self.rules.extract_contacts(raw)["links"]
#             urls = [x for x in [contacts["portfolio"], contacts["linkedin"],
#                                 *contacts["other"]] if x]
#             out.append({
#                 "name": name,
#                 "issuer": issuer,
#                 "issue_date": start,
#                 "expiry_date": end if end != start else None,
#                 "credential_id": cred.group(1) if cred else None,
#                 "url": urls[0] if urls else None,
#                 "raw_text": raw,
#             })
#         return self._nonempty(out, ("name", "issuer", "credential_id"))

#     @staticmethod
#     def list_section(lines: Sequence[LineHint]) -> list[str]:
#         values: list[str] = []
#         for line in lines:
#             parts = re.split(r"\s*[;|•·]\s*|,\s+(?=[A-Z])",
#                              re.sub(r"^-\s*", "", line.text))
#             values.extend(x.strip() for x in parts if x.strip())
#         return RuleBasedExtractor._dedupe(values)

#     @staticmethod
#     def whole_line_section(lines: Sequence[LineHint]) -> list[str]:
#         """FIX (1.3.1): Keep each line as a whole entry, joining wrapped
#         continuations. Used for publications (no split on commas)."""
#         raw_lines = [re.sub(r"^-\s*", "", line.text).strip() for line in lines]
#         raw_lines = [x for x in raw_lines if x]
#         if not raw_lines:
#             return []
#         joined: list[str] = []
#         terminal = (".", "!", "?", "\"", ")")
#         for text in raw_lines:
#             if joined and not joined[-1].rstrip().endswith(terminal):
#                 joined[-1] = joined[-1].rstrip() + " " + text
#             else:
#                 joined.append(text)
#         return RuleBasedExtractor._dedupe(joined)

#     @staticmethod
#     def languages(lines: Sequence[LineHint]) -> list[dict[str, Optional[str]]]:
#         levels = (r"native|fluent|professional|advanced|intermediate|basic|"
#                   r"elementary|beginner|conversational|proficient")
#         values: list[str] = []
#         for line in lines:
#             text = re.sub(r"^-\s*", "", line.text).strip()
#             text = re.sub(r"^languages?\s*[:\-]\s*", "", text, flags=re.I)
#             parts = re.split(r"\s*[;|•·]\s*|,\s+(?=[A-Z])", text)
#             values.extend(x.strip() for x in parts if x.strip())

#         out: list[dict[str, Optional[str]]] = []
#         for value in RuleBasedExtractor._dedupe(values):
#             m = re.match(rf"(.+?)(?:\s*[-:|(]\s*({levels})\)?)?$", value, re.I)
#             if not m:
#                 continue
#             lang_name = m.group(1).strip()
#             proficiency = m.group(2).title() if m.group(2) else None
#             for single in re.split(r"\s*(?:&|\band\b)\s*", lang_name):
#                 single = single.strip()
#                 if single:
#                     out.append({"language": single, "proficiency": proficiency})
#         return out

#     @staticmethod
#     def _company_heuristic(lines: Sequence[str], title: Optional[str]) -> Optional[str]:
#         for line in lines[:4]:
#             if line.startswith("- "):
#                 continue
#             clean = re.sub(DateParser.RANGE_RE, "", line).strip(" |-—–,")
#             if clean and clean != title and not RuleBasedExtractor.JOB_RE.search(clean) \
#                     and len(clean.split()) <= 10:
#                 return clean
#         return None

#     @staticmethod
#     def _employment_type(text: str) -> Optional[str]:
#         types = {"full time": "Full-time", "full-time": "Full-time",
#                  "part time": "Part-time", "part-time": "Part-time",
#                  "internship": "Internship", "intern": "Internship",
#                  "freelance": "Freelance", "contract": "Contract",
#                  "temporary": "Temporary", "volunteer": "Volunteer",
#                  "self-employed": "Self-employed"}
#         lower = text.casefold()
#         return next((v for k, v in types.items()
#                      if re.search(rf"\b{re.escape(k)}\b", lower)), None)

#     @staticmethod
#     def _without_dates(text: str) -> str:
#         return DateParser.RANGE_RE.sub("", text)

#     @staticmethod
#     def _duration_months(start: Optional[str], end: Optional[str]) -> Optional[int]:
#         interval = HybridMerger.to_month_interval(start, end)
#         return interval[1] - interval[0] + 1 if interval else None

#     @staticmethod
#     def _nonempty(items: list[dict[str, Any]],
#                   fields: Sequence[str]) -> list[dict[str, Any]]:
#         return [x for x in items if any(x.get(f) for f in fields)]


# # ============================================================================
# # Hybrid merger
# # ============================================================================

# class HybridMerger:
#     @staticmethod
#     def to_month_interval(start: Optional[str], end: Optional[str]) -> Optional[tuple[int, int]]:
#         def month_index(value: Optional[str], is_end: bool = False) -> Optional[int]:
#             if not value:
#                 return None
#             if value == "present":
#                 now = datetime.now()
#                 return now.year * 12 + now.month - 1
#             m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?", value)
#             if not m:
#                 return None
#             year = int(m.group(1))
#             month = int(m.group(2) or (12 if is_end else 1))
#             return year * 12 + month - 1
#         s, e = month_index(start), month_index(end, True)
#         return (s, e) if s is not None and e is not None and e >= s else None

#     @classmethod
#     def total_experience(cls, experience: Sequence[dict[str, Any]]) -> Optional[float]:
#         intervals = [cls.to_month_interval(x.get("start_date"), x.get("end_date"))
#                      for x in experience]
#         valid = sorted(x for x in intervals if x)
#         if not valid:
#             return None
#         merged: list[list[int]] = []
#         for start, end in valid:
#             if not merged or start > merged[-1][1] + 1:
#                 merged.append([start, end])
#             else:
#                 merged[-1][1] = max(merged[-1][1], end)
#         months = sum(end - start + 1 for start, end in merged)
#         return round(months / 12, 2)


# # ============================================================================
# # Result shape & orchestrator
# # ============================================================================

# def empty_result(file_path: str | Path) -> dict[str, Any]:
#     path = Path(file_path)
#     return {
#         "personal_information": {
#             "full_name": None, "first_name": None, "last_name": None,
#             "headline": None,   # FIX (1.3.1): headline field restored
#             "emails": [], "phones": [],
#             "location": {"city": None, "state": None, "country": None, "raw": None},
#             "links": {"linkedin": None, "github": None, "portfolio": None, "other": []},
#             "date_of_birth": None, "nationality": None, "gender": None,
#             "marital_status": None,
#         },
#         "summary": None,
#         "skills": {"technical_skills": [], "soft_skills": [],
#                    "tools_and_technologies": [], "all_skills": []},
#         "education": [], "qualifications": [], "experience": [],
#         "total_experience_years": None, "projects": [], "certifications": [],
#         "languages": [], "awards_and_achievements": [], "publications": [],
#         "volunteer_experience": [], "interests": [], "references": [],
#         "additional_sections": {},
#         "metadata": {
#             "file_name": path.name or None,
#             "file_type": path.suffix.lower().lstrip(".") or None,
#             "page_count": None,
#             "parsed_at": datetime.now().astimezone().isoformat(),
#             "parser_version": VERSION,
#             "parser_file": __file__,
#             "methods_used": [], "ocr_used": False,
#             "confidence_scores": {}, "warnings": [], "errors": [],
#         },
#     }


# class CVParser:
#     _TECH_LOCATION_BLACKLIST = {
#         "openai", "google", "microsoft", "amazon", "aws", "meta", "apple", "ibm",
#         "oracle", "sap", "salesforce", "adobe", "groq", "anthropic", "hugging face",
#         "langchain", "chromadb", "pinecone", "weaviate", "faiss", "tensorflow",
#         "pytorch", "keras", "python", "java", "javascript", "react", "node",
#         "django", "flask", "next.js",
#     }

#     _COUNTRY_HINTS = {
#         "pakistan", "india", "bangladesh", "usa", "united states", "uk",
#         "united kingdom", "canada", "australia", "germany", "france", "italy",
#         "spain", "netherlands", "uae", "united arab emirates", "saudi arabia",
#         "china", "japan", "singapore", "malaysia", "turkey", "egypt",
#         "brazil", "mexico", "south korea", "ireland", "new zealand",
#     }

#     _LOC_RE = re.compile(
#         r"\b([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){0,2}),\s*"
#         r"([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){0,2})"
#         r"(?:,\s*([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){0,2}))?\b"
#     )

#     # FIX (1.3.1): Skill garbage filter tokens
#     _SKILL_BLOCKLIST = {
#         "a", "i", "ci", "cd", "qa", "ui", "ux",
#         "image", "learning", "programming", "coding", "scripting",
#         "engineering", "science",
#         "microsoft", "google",  # companies, not skills
#     }

#     def __init__(self) -> None:
#         self.loader = DocumentLoader()
#         self.cleaner = TextCleaner()
#         self.detector = SectionDetector()
#         self.rules = RuleBasedExtractor()

#     def parse(self, file_path: str | Path) -> dict[str, Any]:
#         result = empty_result(file_path)
#         loaded = self.loader.load(file_path)
#         md = result["metadata"]
#         md.update({
#             "file_type": loaded.file_type,
#             "page_count": loaded.page_count,
#             "methods_used": loaded.methods,
#             "ocr_used": loaded.ocr_used,
#             "warnings": loaded.warnings,
#             "errors": loaded.errors,
#         })
#         if loaded.errors and not loaded.lines:
#             return result

#         lines = self.cleaner.clean(loaded)
#         if not lines:
#             md["errors"].append("No usable text remained after normalization")
#             return result

#         md["methods_used"].append("rules")
#         ner = NERExtractor(md["warnings"], md["methods_used"])
#         entry_parser = EntryParser(self.rules, ner)

#         sections, additional, section_scores, section_headings = self.detector.split(lines)
#         full_text = "\n".join(x.text for x in lines)
#         contacts = self.rules.extract_contacts(full_text)

#         # --- Custom NER structured parse (highest accuracy) ---
#         custom_structured = None
#         if ner.custom_ner and ner.custom_ner.is_fully_available():
#             try:
#                 custom_structured = ner.custom_ner.parse_structured(full_text)
#                 if custom_structured:
#                     md["methods_used"].append("CustomNER:structured")
#             except Exception as exc:
#                 md["warnings"].append(f"Custom NER structured parse failed: {exc}")

#         pi = result["personal_information"]
#         pi["emails"] = contacts["emails"]
#         pi["phones"] = contacts["phones"]
#         pi["links"] = contacts["links"]
#         pi.update(self.rules.extract_sensitive_labels(lines))

#         self._extract_identity(result, lines, sections.get("preamble", []), ner)
#         result["summary"] = self._section_text(sections.get("summary", []))

#         skill_text = self._section_text(sections.get("skills", [])) or ""
#         result["skills"] = self.rules.extract_skills(skill_text, in_skill_section=True)
#         ctx = self.rules.extract_skills(full_text, in_skill_section=False)
#         for key in result["skills"]:
#             result["skills"][key] = self.rules._dedupe(result["skills"][key] + ctx[key])

#         result["education"] = entry_parser.education(sections.get("education", []))
#         result["qualifications"] = entry_parser.list_section(sections.get("qualifications", []))
#         result["experience"] = entry_parser.experience(sections.get("experience", []))
#         result["projects"] = entry_parser.projects(sections.get("projects", []))
#         result["certifications"] = entry_parser.certifications(sections.get("certifications", []))
#         result["languages"] = entry_parser.languages(sections.get("languages", []))

#         # FIX (1.3.1): Publications — keep whole entries, don't split on commas
#         result["publications"] = entry_parser.whole_line_section(
#             sections.get("publications", [])
#         )

#         for key in ("awards_and_achievements", "volunteer_experience",
#                     "interests", "references"):
#             result[key] = entry_parser.list_section(sections.get(key, []))

#         edu_heading = (section_headings.get("education") or "").casefold()
#         if "education" in edu_heading:
#             edu_lines = sections.get("education", [])
#             if not result["certifications"] and "certification" in edu_heading:
#                 cert_segments: list[LineHint] = []
#                 for line in edu_lines:
#                     for seg in re.split(r"\s*[•·]\s*", line.text):
#                         if re.search(
#                             r"\b(certif\w*|CKA|CKS|AWS Certified|Certified|"
#                             r"Specialization|Professional|Solutions Architect)\b",
#                             seg, re.I,
#                         ) and not re.search(
#                             r"\b(BS|BA|B\.S|Bachelor|Master|Degree|University|"
#                             r"College|CGPA|GPA)\b",
#                             seg, re.I,
#                         ):
#                             cert_segments.append(LineHint(
#                                 seg, line.page, line.order, line.bold, line.font_size
#                             ))
#                 if cert_segments:
#                     result["certifications"] = entry_parser.certifications(cert_segments)

#             if not result["languages"] and "languages" in edu_heading:
#                 lang_segments: list[LineHint] = []
#                 for line in edu_lines:
#                     for seg in re.split(r"\s*[•·]\s*", line.text):
#                         if re.search(r"\blanguages?\s*[:\-]", seg, re.I):
#                             lang_segments.append(LineHint(
#                                 seg, line.page, line.order, line.bold, line.font_size
#                             ))
#                 if lang_segments:
#                     result["languages"] = entry_parser.languages(lang_segments)

#         result["additional_sections"] = {
#             heading: {
#                 "content": self._section_text(body),
#                 "raw_text": "\n".join(x.text for x in body),
#             }
#             for heading, body in additional.items()
#         }
#         for heading in additional:
#             md["warnings"].append(
#                 f"Section '{heading}' not recognized; stored in additional_sections"
#             )

#         # --- Merge custom NER results ---
#         if custom_structured:
#             self._merge_custom_ner(result, custom_structured)

#         result["total_experience_years"] = HybridMerger.total_experience(result["experience"])
#         md["confidence_scores"] = self._confidence(result, section_scores)
#         self._warnings(result)
#         md["warnings"] = self.rules._dedupe(md["warnings"])
#         md["methods_used"] = self.rules._dedupe(md["methods_used"])
#         return result

#     def _filter_skill_garbage(self, skills: list[str], full_name: Optional[str]) -> list[str]:
#         """FIX (1.3.1): Filter BERT subword artifacts and garbage from custom NER."""
#         name_words: set[str] = set()
#         if full_name:
#             for word in full_name.lower().split():
#                 if len(word) > 2:
#                     name_words.add(word)

#         seen: set[str] = set()
#         cleaned: list[str] = []
#         for skill in skills:
#             if not skill:
#                 continue
#             # BERT subword artifacts
#             if skill.startswith("##"):
#                 continue
#             # Too short
#             if len(skill) < 3:
#                 continue
#             # Blocklist
#             if skill.lower() in self._SKILL_BLOCKLIST:
#                 continue
#             # Person name fragment
#             if skill.lower() in name_words:
#                 continue
#             # Normalize spacing and parens
#             normalized = re.sub(r"\s*-\s*", "-", skill)
#             normalized = normalized.strip("()")
#             key = normalized.lower()
#             if key in seen:
#                 continue
#             seen.add(key)
#             cleaned.append(normalized)
#         return cleaned

#     def _merge_custom_ner(self, result: dict[str, Any], custom: dict[str, Any]) -> None:
#         """Merge custom NER structured output into result."""
#         pi = result["personal_information"]
#         personal = custom.get("personal") or {}

#         if personal.get("name") and not pi.get("full_name"):
#             pi["full_name"] = personal["name"]
#             parts = personal["name"].split()
#             pi["first_name"] = parts[0]
#             pi["last_name"] = parts[-1] if len(parts) > 1 else None

#         if personal.get("email") and not pi.get("emails"):
#             pi["emails"] = [personal["email"]]

#         if personal.get("phone") and not pi.get("phones"):
#             pi["phones"] = [personal["phone"]]

#         if personal.get("location") and not (pi.get("location") or {}).get("raw"):
#             loc = personal["location"]
#             parts = [p.strip() for p in loc.split(",")]
#             if len(parts) >= 3:
#                 pi["location"] = {
#                     "city": parts[0], "state": parts[1],
#                     "country": parts[-1], "raw": loc,
#                 }
#             elif len(parts) == 2:
#                 pi["location"] = {
#                     "city": parts[0], "state": None,
#                     "country": parts[1], "raw": loc,
#                 }
#             else:
#                 pi["location"] = {"city": loc, "state": None, "country": None, "raw": loc}

#         # --- Experience ---
#         custom_exps = custom.get("experience") or []
#         if custom_exps and not result.get("experience"):
#             result["experience"] = [
#                 self._convert_custom_experience(e) for e in custom_exps
#             ]
#         elif custom_exps and result.get("experience"):
#             for i, cx in enumerate(custom_exps):
#                 if i < len(result["experience"]):
#                     ex = result["experience"][i]
#                     if cx.get("title") and not ex.get("job_title"):
#                         ex["job_title"] = cx["title"]
#                         ex["position"] = cx["title"]
#                     if cx.get("company") and not ex.get("company"):
#                         ex["company"] = cx["company"]
#                     if cx.get("location") and not ex.get("location"):
#                         ex["location"] = cx["location"]
#                     if cx.get("start_date") and not ex.get("start_date"):
#                         ex["start_date"] = cx["start_date"]
#                     if cx.get("end_date") and not ex.get("end_date"):
#                         ex["end_date"] = cx["end_date"]

#         # --- Education ---
#         custom_edu = custom.get("education") or []
#         if custom_edu and not result.get("education"):
#             result["education"] = [
#                 {
#                     "degree": e.get("degree"),
#                     "field_of_study": e.get("field"),
#                     "institution": e.get("institution"),
#                     "location": None,
#                     "start_date": None,
#                     "end_date": None,
#                     "date_raw": None,
#                     "grade": None,
#                     "description": None,
#                     "raw_text": " ".join(filter(None, [
#                         e.get("degree"), e.get("field"), e.get("institution")
#                     ])),
#                 }
#                 for e in custom_edu
#             ]

#         # --- Skills (FIX 1.3.1: filter garbage before merging) ---
#         custom_skills = custom.get("skills") or []
#         if custom_skills:
#             full_name = pi.get("full_name") or ""
#             custom_skills = self._filter_skill_garbage(custom_skills, full_name)

#         if custom_skills:
#             skills = result.get("skills") or {}
#             existing_all = list(skills.get("all_skills") or [])
#             existing_keys = {s.casefold() for s in existing_all}
#             for s in custom_skills:
#                 if s.casefold() not in existing_keys:
#                     existing_all.append(s)
#                     existing_keys.add(s.casefold())
#             skills["all_skills"] = self.rules._dedupe(existing_all)

#             existing_tech = list(skills.get("technical_skills") or [])
#             tech_keys = {s.casefold() for s in existing_tech}
#             soft = {s.casefold() for s in (skills.get("soft_skills") or [])}
#             for s in custom_skills:
#                 key = s.casefold()
#                 if key not in soft and key not in tech_keys:
#                     existing_tech.append(s)
#                     tech_keys.add(key)
#             skills["technical_skills"] = self.rules._dedupe(existing_tech)
#             result["skills"] = skills

#         # --- Certifications ---
#         custom_certs = custom.get("certifications") or []
#         if custom_certs and not result.get("certifications"):
#             result["certifications"] = [
#                 {
#                     "name": c, "issuer": None, "issue_date": None,
#                     "expiry_date": None, "credential_id": None,
#                     "url": None, "raw_text": c,
#                 }
#                 for c in custom_certs
#             ]

#         # --- Extra fields ---
#         extra = result.setdefault("additional_sections", {})
#         if custom.get("seniority"):
#             extra["seniority"] = {
#                 "content": custom["seniority"],
#                 "raw_text": custom["seniority"],
#             }
#         if custom.get("country"):
#             extra["country"] = {
#                 "content": custom["country"],
#                 "raw_text": custom["country"],
#             }

#         # FIX (1.3.1): Override custom_experience_years with HybridMerger
#         # (custom NER's compute_years double-counts overlapping entries)
#         if custom.get("experience_years") is not None:
#             correct = HybridMerger.total_experience(result.get("experience") or [])
#             if correct is not None:
#                 extra["custom_experience_years"] = {
#                     "content": str(correct),
#                     "raw_text": str(correct),
#                 }
#             else:
#                 # Fallback with warning
#                 extra["custom_experience_years"] = {
#                     "content": str(custom["experience_years"]),
#                     "raw_text": str(custom["experience_years"]),
#                 }
#                 result["metadata"]["warnings"].append(
#                     f"custom_experience_years={custom['experience_years']} may be inaccurate"
#                 )

#     @staticmethod
#     def _convert_custom_experience(exp: dict) -> dict:
#         start = exp.get("start_date")
#         end = exp.get("end_date")
#         return {
#             "job_title": exp.get("title"),
#             "position": exp.get("title"),
#             "company": exp.get("company"),
#             "location": exp.get("location"),
#             "employment_type": None,
#             "start_date": start,
#             "end_date": end,
#             "date_raw": " ".join(filter(None, [start, end])),
#             "is_current": (end or "").lower() in {"present", "current", "now"},
#             "duration_months": None,
#             "responsibilities": [],
#             "technologies": [],
#             "raw_text": " ".join(filter(None, [exp.get("title"), exp.get("company")])),
#         }

#     def _extract_headline(self, top: list[LineHint], name: Optional[str]) -> Optional[str]:
#         """FIX (1.3.1): Extract professional headline (job title) from preamble."""
#         skip_re = re.compile(
#             r"@|https?://|www\.|linkedin|github|\+\d{6,}|"
#             r"^\s*\d[\d\s\-()]{6,}",
#             re.I,
#         )
#         name_lower = (name or "").casefold()

#         for line in top[:8]:
#             text = line.text.strip()
#             if not text or len(text) > 100:
#                 continue
#             if skip_re.search(text):
#                 continue
#             if name and text.casefold() == name_lower:
#                 continue
#             if not self.rules.JOB_RE.search(text):
#                 continue
#             # Strip trailing separator + location/company
#             candidate = re.sub(
#                 r"\s*[-—|·]\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}"
#                 r"(?:\s*,\s*[A-Z][a-z]+)*\s*$",
#                 "", text,
#             ).strip()
#             return candidate or text
#         return None

#     def _extract_identity(self, result, lines, preamble, ner):
#         top = list(preamble[:12])
#         if not top:
#             sizes = sorted(x.font_size for x in lines if x.font_size)
#             mf = sizes[len(sizes) // 2] if sizes else 10.0
#             top = [
#                 x for x in lines[:6]
#                 if not self.detector.classify_heading(x, mf, "preamble", False)[0]
#             ]
#         top_text = "\n".join(x.text for x in top)
#         entities = ner.entities(top_text)
#         rejected = re.compile(
#             r"\b(?:curriculum vitae|resume|cv|profile|summary|engineer|manager|"
#             r"developer|specialist|consultant|director|designer|analyst|address|"
#             r"phone|email)\b", re.I,
#         )
#         candidates = [x for x in entities["PERSON"]
#                       if 1 < len(x.split()) <= 5 and not rejected.search(x)]
#         for line in top[:6]:
#             text = line.text.strip()
#             if (
#                 2 <= len(text.split()) <= 5
#                 and re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿ' .-]+", text)
#                 and not rejected.search(text)
#                 and not self.rules.DEGREE_RE.search(text)
#             ):
#                 candidates.append(text)

#         email_user = (result["personal_information"]["emails"][0].split("@")[0]
#                       if result["personal_information"]["emails"] else "")

#         def score(name: str) -> float:
#             words = [x.casefold() for x in re.findall(r"[A-Za-z]+", name)]
#             email_score = sum(1 for x in words if len(x) > 2
#                               and x in email_user.casefold()) * 0.2
#             line_score = 0.2 if any(
#                 x.text.strip().casefold() == name.casefold() and (x.bold or x.font_size)
#                 for x in top) else 0.0
#             return 0.55 + email_score + line_score

#         name = max(self.rules._dedupe(candidates), key=score, default=None)
#         pi = result["personal_information"]
#         pi["full_name"] = name
#         if name:
#             parts = name.split()
#             pi["first_name"] = parts[0]
#             pi["last_name"] = parts[-1] if len(parts) > 1 else None

#         # FIX (1.3.1): Extract headline
#         pi["headline"] = self._extract_headline(top, name)

#         location_raw: Optional[str] = None
#         for line in top:
#             for m in self._LOC_RE.finditer(line.text):
#                 city, second, third = m.group(1), m.group(2), m.group(3)
#                 if third and third.casefold() in self._COUNTRY_HINTS:
#                     location_raw = f"{city}, {second}, {third}"
#                     break
#                 if second.casefold() in self._COUNTRY_HINTS:
#                     location_raw = f"{city}, {second}"
#                     break
#                 if re.fullmatch(r"[A-Z]{2}", second):
#                     location_raw = f"{city}, {second}"
#                     break
#             if location_raw:
#                 break

#         if not location_raw:
#             for line in top:
#                 for loc in entities["GPE"] + entities["LOC"]:
#                     if loc.casefold() in self._TECH_LOCATION_BLACKLIST:
#                         continue
#                     if name and loc.casefold() == name.casefold():
#                         continue
#                     if loc in line.text:
#                         location_raw = loc
#                         break
#                 if location_raw:
#                     break

#         if location_raw:
#             parts = [p.strip() for p in location_raw.split(",")]
#             if len(parts) >= 3:
#                 pi["location"] = {
#                     "city": parts[0], "state": parts[1],
#                     "country": parts[-1], "raw": location_raw,
#                 }
#             elif len(parts) == 2:
#                 if parts[1].casefold() in self._COUNTRY_HINTS:
#                     pi["location"] = {
#                         "city": parts[0], "state": None,
#                         "country": parts[1], "raw": location_raw,
#                     }
#                 else:
#                     pi["location"] = {
#                         "city": parts[0], "state": parts[1],
#                         "country": None, "raw": location_raw,
#                     }

#     @staticmethod
#     def _section_text(lines: Sequence[LineHint]) -> Optional[str]:
#         text = "\n".join(re.sub(r"^-\s*", "", x.text) for x in lines).strip()
#         return text or None

#     @staticmethod
#     def _confidence(result, heading_scores):
#         pi = result["personal_information"]
#         personal = (0.2 + (0.3 if pi["full_name"] else 0)
#                     + (0.25 if pi["emails"] else 0) + (0.15 if pi["phones"] else 0))
#         return {
#             "personal_information": round(min(personal, 1), 2),
#             "summary": round(heading_scores.get("summary", 0.35 if result["summary"] else 0), 2),
#             "skills": round(max(heading_scores.get("skills", 0),
#                                 0.65 if result["skills"]["all_skills"] else 0), 2),
#             "education": round(max(heading_scores.get("education", 0),
#                                    0.55 if result["education"] else 0), 2),
#             "experience": round(max(heading_scores.get("experience", 0),
#                                     0.55 if result["experience"] else 0), 2),
#             "projects": round(max(heading_scores.get("projects", 0),
#                                   0.55 if result["projects"] else 0), 2),
#             "certifications": round(max(heading_scores.get("certifications", 0),
#                                         0.55 if result["certifications"] else 0), 2),
#         }

#     @staticmethod
#     def _warnings(result):
#         w = result["metadata"]["warnings"]
#         pi = result["personal_information"]
#         if not pi["emails"]:
#             w.append("No email found")
#         if not pi["full_name"]:
#             w.append("Candidate name could not be identified confidently")
#         if not result["education"]:
#             w.append("No structured education entries found")
#         if not result["experience"]:
#             w.append("No structured work experience entries found")


# # ============================================================================
# # Public API
# # ============================================================================

# def parse_cv(file_path: str | Path) -> dict[str, Any]:
#     try:
#         return CVParser().parse(file_path)
#     except Exception as exc:
#         LOGGER.exception("Unexpected parser failure")
#         result = empty_result(file_path)
#         result["metadata"]["errors"].append(f"Unexpected parser error: {exc}")
#         return result


# # ============================================================================
# # FastAPI app + CLI
# # ============================================================================

# UPLOAD_HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8">
# <meta name="viewport" content="width=device-width,initial-scale=1">
# <title>Hybrid CV Parser</title><style>
# body{font-family:system-ui,sans-serif;max-width:760px;margin:4rem auto;padding:0 1rem;color:#172033}
# .card{border:1px solid #d7dce5;border-radius:14px;padding:2rem;box-shadow:0 8px 28px #15213b12}
# h1{margin-top:0}input,button{font:inherit}input{display:block;margin:1rem 0;width:100%}
# button{background:#2457d6;color:white;border:0;border-radius:8px;padding:.75rem 1rem;cursor:pointer}
# small{color:#5d687c}</style></head><body><div class="card"><h1>Hybrid CV Parser</h1>
# <p>Upload a PDF or DOCX resume.</p>
# <form action="/parse" method="post" enctype="multipart/form-data">
# <input type="file" name="file" accept=".pdf,.docx" required>
# <button type="submit">Parse CV</button></form></div></body></html>"""


# def create_app() -> Any:
#     try:
#         from fastapi import FastAPI, File, HTTPException, UploadFile  # type: ignore
#         from fastapi.responses import HTMLResponse, JSONResponse  # type: ignore
#     except ImportError as exc:
#         raise RuntimeError("FastAPI mode requires: pip install fastapi uvicorn python-multipart") from exc

#     app = FastAPI(title="Hybrid CV Parser", version=VERSION)

#     @app.get("/", response_class=HTMLResponse)
#     async def upload_page() -> str:
#         return UPLOAD_HTML

#     @app.get("/parser-info")
#     async def parser_info() -> dict[str, Any]:
#         return {
#             "file": __file__,
#             "version": VERSION,
#             "has_blacklist": hasattr(CVParser, "_TECH_LOCATION_BLACKLIST"),
#             "has_project_splitter": hasattr(EntryParser, "_split_projects"),
#             "has_continuation_joiner": hasattr(RuleBasedExtractor, "_join_continuations"),
#             "has_custom_ner": "CustomNERExtractor" in globals(),
#             "has_skill_filter": hasattr(CVParser, "_filter_skill_garbage"),
#             "has_headline_extractor": hasattr(CVParser, "_extract_headline"),
#         }

#     @app.post("/parse")
#     async def parse_endpoint(file: UploadFile = File(...)) -> Any:
#         suffix = Path(file.filename or "").suffix.lower()
#         if suffix not in {".pdf", ".docx"}:
#             raise HTTPException(status_code=415, detail="Only PDF and DOCX files are supported")
#         max_size = 20 * 1024 * 1024
#         content = await file.read(max_size + 1)
#         if len(content) > max_size:
#             raise HTTPException(status_code=413, detail="File exceeds the 20 MB limit")
#         with tempfile.TemporaryDirectory(prefix="cv-parser-") as tmp:
#             safe = re.sub(r"[^A-Za-z0-9_.-]", "_", Path(file.filename or f"u{suffix}").name)
#             path = Path(tmp) / safe
#             path.write_bytes(content)
#             parsed = parse_cv(path)
#         return JSONResponse(content=parsed,
#                             status_code=422 if parsed["metadata"]["errors"] else 200)

#     return app


# def _write_json(data: dict[str, Any], destination: Path) -> None:
#     destination.parent.mkdir(parents=True, exist_ok=True)
#     destination.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# def _parse_folder(folder: Path, output: Optional[Path]) -> int:
#     files = sorted(x for x in folder.rglob("*")
#                    if x.is_file() and x.suffix.lower() in {".pdf", ".docx"})
#     if not files:
#         LOGGER.error("No PDF or DOCX files found in %s", folder)
#         return 1
#     target = output or folder / "parsed"
#     target.mkdir(parents=True, exist_ok=True)
#     failures = 0
#     for source in files:
#         result = parse_cv(source)
#         rel = source.relative_to(folder)
#         digest = hashlib.sha1(str(rel).encode()).hexdigest()[:8]
#         dest = target / rel.parent / f"{source.stem}_{digest}.json"
#         _write_json(result, dest)
#         print(f"{source} -> {dest}")
#         failures += bool(result["metadata"]["errors"])
#     return 2 if failures else 0


# def build_cli() -> argparse.ArgumentParser:
#     p = argparse.ArgumentParser(description="Parse PDF/DOCX resumes into structured JSON")
#     p.add_argument("path", nargs="?", help="Resume file or folder")
#     p.add_argument("--output", "-o", help="Output JSON file or folder")
#     p.add_argument("--serve", action="store_true", help="Start the local FastAPI upload interface")
#     p.add_argument("--host", default="127.0.0.1")
#     p.add_argument("--port", type=int, default=8000)
#     p.add_argument("--verbose", "-v", action="store_true")
#     p.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
#     return p


# def main(argv: Optional[Sequence[str]] = None) -> int:
#     args = build_cli().parse_args(argv)
#     logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
#                         format="%(levelname)s %(name)s: %(message)s")
#     if args.serve:
#         try:
#             import uvicorn  # type: ignore
#             uvicorn.run(create_app(), host=args.host, port=args.port)
#             return 0
#         except Exception as exc:
#             LOGGER.error("Could not start web interface: %s", exc)
#             return 2
#     if not args.path:
#         build_cli().print_help()
#         return 1
#     source = Path(args.path).expanduser()
#     output = Path(args.output).expanduser() if args.output else None
#     if source.is_dir():
#         return _parse_folder(source, output)
#     result = parse_cv(source)
#     if output:
#         _write_json(result, output)
#         print(output)
#     else:
#         print(json.dumps(result, ensure_ascii=False, indent=2))
#     return 2 if result["metadata"]["errors"] else 0


# if __name__ == "__main__":
#     raise SystemExit(main())








#2

















#!/usr/bin/env python3
"""
Hybrid CV/Resume Parser - single-file, production-grade implementation.

Required packages:
    pip install pdfplumber PyMuPDF python-docx rapidfuzz
    pip install transformers torch safetensors
Recommended:
    pip install spacy fastapi "uvicorn[standard]" python-multipart
    python -m spacy download en_core_web_sm

CHANGELOG
---------
1.3.2
  - [Skills]      Comprehensive garbage filter:
                  * BERT subword artifacts (## tokens) removed
                  * Language names (Urdu, English, Pashto...) excluded from skills
                  * Generic words (Backend, Frontend, database, Systems, Web) removed
                  * 2-char tokens allowed only if in known skill set (S3, R, Go, AI, ML)
                  * Dot+space normalization: "Next. js" -> "Next.js"
                  * Paren normalization: "(GitHub Actions)" -> "GitHub Actions"
                  * Case-insensitive deduplication: "css" + "CSS" -> "CSS"
                  * Person name fragments removed
                  * Cross-category dedup: technical_skills doesn't duplicate
                    tools_and_technologies (Postman, Groq fixed)
  - [Experience]  Company location stripping:
                  "Independent & Contract Projects Faisalabad, Pakistan" ->
                  "Independent & Contract Projects"
  - [Experience]  Wrapped bullet joining:
                  "Designed...featuring secure custom" +
                  "authentication systems..." -> one full sentence
  - [Education]   Location fix for 1-char NER artifacts:
                  "F" -> "Faisalabad" via regex fallback
  - [Education]   Institution regex priority over NER (more controlled)
  - [Education]   Location strips trailing years
  - [URLs]        Portfolio URL detection: any domain (portfolio.dev, .io, .ai,
                  .com, .net, .co, .me, .app, .org, .tech, .xyz)
  - [Projects]    Bracket tech extraction: "Project [Python, FastAPI]"
  - [Projects]    Description verbs (Built, Developed, Trained...) don't start
                  new projects
  - [Publications] Whole-line entries (no split on commas)
  - [Headline]    Professional headline extracted from preamble
  - [Identity]    headline field added to personal_information
  - [Custom NER]  custom_experience_years overridden with HybridMerger total
                  (fixes "14" bug for 7.42-year career)
1.3.1
  - [Custom NER]  Integrated custom DistilBERT NER model from ai_models/ner/
  - [Cleanup]     Removed commented-out v1.2.1 duplicate code
1.2.2
  - [TextCleaner] PDF "(cid:NNN)" artifacts cleaned
  - [Phones]      PHONE_RE tightened; rejects year-like fragments
  - [Skills]      Category labels no longer reported as skills
  - [Sections]    Combined headings recognized
  - [Experience]  split_entries never splits on a bullet line
  - [Projects]    _split_projects rewritten
  - [Languages]   "Languages:" prefix stripped
  - [Location]    Preamble-based LOC regex plus country hint set
  - [Combined]    Education / certifications / languages post-extracted
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import logging
import math
import os
import re
import sys
import tempfile
import unicodedata
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence
from urllib.parse import urlparse


VERSION = "1.3.2"
LOGGER = logging.getLogger("cv_parser")
LOGGER.info("Loading cv_parser %s from %s", VERSION, __file__)


# ============================================================================
# Data model
# ============================================================================

@dataclass
class LineHint:
    text: str
    page: int = 1
    order: int = 0
    bold: bool = False
    font_size: Optional[float] = None
    x0: Optional[float] = None
    y0: Optional[float] = None
    source: str = "body"


@dataclass
class LoadedDocument:
    lines: list[LineHint] = field(default_factory=list)
    file_type: Optional[str] = None
    page_count: Optional[int] = None
    methods: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    ocr_used: bool = False

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines if line.text.strip())


# ============================================================================
# Document loader
# ============================================================================

class DocumentLoader:
    PDF_MAGIC = b"%PDF-"
    DOCX_REQUIRED = {"[Content_Types].xml", "word/document.xml"}

    def validate(self, file_path: Path) -> tuple[Optional[str], Optional[str]]:
        if not file_path.exists() or not file_path.is_file():
            return None, "File does not exist or is not a regular file"
        if file_path.stat().st_size == 0:
            return None, "File is empty"
        suffix = file_path.suffix.lower()
        if suffix not in {".pdf", ".docx"}:
            return None, "Unsupported file type; only PDF and DOCX are accepted"
        try:
            with file_path.open("rb") as handle:
                magic = handle.read(8)
            if suffix == ".pdf":
                if not magic.startswith(self.PDF_MAGIC):
                    return None, "Extension is .pdf but file content is not a PDF"
                return "pdf", None
            if not zipfile.is_zipfile(file_path):
                return None, "Extension is .docx but file content is not a valid DOCX container"
            with zipfile.ZipFile(file_path) as archive:
                if not self.DOCX_REQUIRED.issubset(set(archive.namelist())):
                    return None, "DOCX is missing required document components"
            return "docx", None
        except (OSError, zipfile.BadZipFile) as exc:
            return None, f"Could not validate file: {exc}"

    def load(self, file_path: str | Path) -> LoadedDocument:
        path = Path(file_path)
        result = LoadedDocument()
        file_type, error = self.validate(path)
        result.file_type = file_type or path.suffix.lower().lstrip(".") or None
        if error:
            result.errors.append(error)
            return result
        try:
            return self._load_pdf(path) if file_type == "pdf" else self._load_docx(path)
        except PermissionError:
            result.errors.append("Permission denied while reading file")
        except Exception as exc:
            LOGGER.exception("Document extraction failed")
            if "password" in str(exc).lower() or "encrypt" in str(exc).lower():
                result.errors.append("Document is password-protected or encrypted")
            else:
                result.errors.append(f"Document is corrupted or unreadable: {exc}")
        return result

    def _load_pdf(self, path: Path) -> LoadedDocument:
        result = LoadedDocument(file_type="pdf")
        extraction_errors: list[str] = []
        try:
            import pdfplumber  # type: ignore
            with pdfplumber.open(str(path)) as pdf:
                result.page_count = len(pdf.pages)
                for page_no, page in enumerate(pdf.pages, 1):
                    words = page.extract_words(
                        use_text_flow=False, keep_blank_chars=False,
                        extra_attrs=["fontname", "size"],
                    )
                    if words:
                        result.lines.extend(self._pdf_words_to_lines(words, page_no, page.width))
                    else:
                        text = page.extract_text(x_tolerance=2, y_tolerance=3) or ""
                        for index, line in enumerate(text.splitlines()):
                            result.lines.append(LineHint(line, page_no, index))
            result.methods.append("pdfplumber")
        except ImportError:
            extraction_errors.append("pdfplumber is not installed")
        except Exception as exc:
            extraction_errors.append(f"pdfplumber failed: {exc}")

        if len(result.text.strip()) < 40:
            try:
                import fitz  # type: ignore
                fitz_lines: list[LineHint] = []
                document = fitz.open(str(path))
                if document.needs_pass:
                    result.errors.append("PDF is password-protected")
                    return result
                result.page_count = document.page_count
                for page_no, page in enumerate(document, 1):
                    blocks = sorted(page.get_text("blocks"), key=lambda b: (round(b[1], 1), b[0]))
                    order = 0
                    for block in blocks:
                        for line in str(block[4]).splitlines():
                            if line.strip():
                                fitz_lines.append(LineHint(line, page_no, order, x0=block[0], y0=block[1]))
                                order += 1
                if len("\n".join(x.text for x in fitz_lines)) > len(result.text):
                    result.lines = fitz_lines
                result.methods.append("PyMuPDF")
            except ImportError:
                extraction_errors.append("PyMuPDF is not installed")
            except Exception as exc:
                extraction_errors.append(f"PyMuPDF failed: {exc}")

        if len(result.text.strip()) < 40:
            self._ocr_pdf(path, result)
        if not result.lines and not result.errors:
            result.errors.append("No extractable text found in PDF")
        result.warnings.extend(extraction_errors)
        return result

    @staticmethod
    def _pdf_words_to_lines(words: list[dict[str, Any]], page: int, width: float) -> list[LineHint]:
        if not words:
            return []
        mid = width / 2
        left = [w for w in words if float(w.get("x0", 0)) < mid and float(w.get("x1", 0)) < mid + 20]
        right = [w for w in words if float(w.get("x0", 0)) >= mid - 20]
        overlap = len({id(x) for x in left} & {id(x) for x in right})
        column_mode = len(left) > 8 and len(right) > 8 and overlap == 0
        groups = [left, right] if column_mode else [words]
        output: list[LineHint] = []
        order = 0
        for group in groups:
            rows: list[list[dict[str, Any]]] = []
            for word in sorted(group, key=lambda w: (round(float(w.get("top", 0)) / 3) * 3, float(w.get("x0", 0)))):
                top = float(word.get("top", 0))
                target = next((row for row in rows if abs(float(row[0].get("top", 0)) - top) <= 3), None)
                if target is None:
                    target = []
                    rows.append(target)
                target.append(word)
            for row in sorted(rows, key=lambda r: float(r[0].get("top", 0))):
                row.sort(key=lambda w: float(w.get("x0", 0)))
                text = " ".join(str(w.get("text", "")) for w in row).strip()
                if not text:
                    continue
                fonts = [float(w.get("size", 0) or 0) for w in row]
                bold = any("bold" in str(w.get("fontname", "")).lower() for w in row)
                output.append(LineHint(
                    text, page, order, bold,
                    max(fonts) if fonts else None,
                    float(row[0].get("x0", 0)),
                    float(row[0].get("top", 0)),
                ))
                order += 1
        return output

    def _ocr_pdf(self, path: Path, result: LoadedDocument) -> None:
        try:
            import pytesseract  # type: ignore
            from pdf2image import convert_from_path  # type: ignore
            images = convert_from_path(str(path), dpi=250)
            ocr_lines: list[LineHint] = []
            for page_no, image in enumerate(images, 1):
                for order, line in enumerate(pytesseract.image_to_string(image).splitlines()):
                    if line.strip():
                        ocr_lines.append(LineHint(line, page_no, order, source="ocr"))
            if ocr_lines:
                result.lines = ocr_lines
                result.page_count = len(images)
                result.ocr_used = True
                result.methods.append("OCR:pytesseract")
                result.warnings.append("Scanned PDF detected; OCR used")
            else:
                result.errors.append("Scanned PDF detected but OCR produced no text")
        except ImportError:
            result.errors.append(
                "PDF has little or no extractable text; install pytesseract, pdf2image, "
                "Tesseract, and Poppler to enable OCR"
            )
        except Exception as exc:
            result.errors.append(f"Scanned PDF detected but OCR failed: {exc}")

    def _load_docx(self, path: Path) -> LoadedDocument:
        result = LoadedDocument(file_type="docx")
        try:
            from docx import Document  # type: ignore
            from docx.table import Table  # type: ignore
            from docx.text.paragraph import Paragraph  # type: ignore
        except ImportError:
            result.errors.append("python-docx is required to parse DOCX files")
            return result
        try:
            document = Document(str(path))
        except Exception as exc:
            result.errors.append(
                "DOCX is password-protected" if "password" in str(exc).lower()
                else f"DOCX is corrupted: {exc}"
            )
            return result

        order = 0
        for child in document.element.body.iterchildren():
            if child.tag.endswith("}p"):
                paragraph = Paragraph(child, document)
                hint = self._paragraph_hint(paragraph, order)
                if hint.text.strip():
                    result.lines.append(hint)
                    order += 1
            elif child.tag.endswith("}tbl"):
                table = Table(child, document)
                for row in table.rows:
                    text = " | ".join(
                        self._cell_text(c) for c in row.cells if self._cell_text(c)
                    )
                    if text.strip():
                        result.lines.append(LineHint(text, order=order, source="table"))
                        order += 1

        for section in document.sections:
            for source_name, part in (("header", section.header), ("footer", section.footer)):
                for paragraph in part.paragraphs:
                    if paragraph.text.strip():
                        hint = self._paragraph_hint(paragraph, order)
                        hint.source = source_name
                        result.lines.append(hint)
                        order += 1

        seen: set[str] = set()
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        for node in document.element.xpath(".//w:txbxContent"):
            text = " ".join(t.text or "" for t in node.findall(".//w:t", ns) if (t.text or "").strip()).strip()
            if text and text not in seen:
                seen.add(text)
                result.lines.append(LineHint(text, order=order, source="textbox"))
                order += 1
        result.methods.append("python-docx")
        if not result.lines:
            result.errors.append("No text found in DOCX")
        return result

    @staticmethod
    def _cell_text(cell: Any) -> str:
        return " ".join(p.text.strip() for p in cell.paragraphs if p.text.strip())

    @staticmethod
    def _paragraph_hint(paragraph: Any, order: int) -> LineHint:
        runs = [r for r in paragraph.runs if r.text.strip()]
        bold = bool(runs) and sum(1 for r in runs if r.bold) >= max(1, math.ceil(len(runs) / 2))
        sizes = [r.font.size.pt for r in runs if r.font.size is not None]
        return LineHint(paragraph.text, order=order, bold=bold,
                        font_size=max(sizes) if sizes else None)


# ============================================================================
# Text cleaner
# ============================================================================

class TextCleaner:
    LIGATURES = str.maketrans({"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl"})
    BULLETS = re.compile(r"^[\s\u2022\u2023\u25E6\u2043\u2219\u25AA\u25CF\u00B7\uf0b7●▪◦]+")
    PDF_CID = re.compile(r"\(cid:\d+\)")
    PAGE_NUMBER = re.compile(r"^(?:page\s*)?\d+(?:\s*(?:/|of)\s*\d+)?$", re.I)

    def clean(self, document: LoadedDocument) -> list[LineHint]:
        lines: list[LineHint] = []
        for hint in document.lines:
            text = unicodedata.normalize("NFKC", hint.text.translate(self.LIGATURES))
            text = text.replace("\u200b", "").replace("\xa0", " ")

            def _cid(match):
                return "- " if match.start() == 0 else " "
            text = self.PDF_CID.sub(_cid, text)

            text = re.sub(r"[\t\r ]+", " ", text).strip()
            text = self.BULLETS.sub("- ", text)
            if not text or self.PAGE_NUMBER.fullmatch(text):
                continue
            lines.append(LineHint(text, hint.page, hint.order, hint.bold,
                                  hint.font_size, hint.x0, hint.y0, hint.source))

        page_count = max((line.page for line in lines), default=1)
        if page_count > 1:
            counts = Counter(self._repeat_key(line.text) for line in lines)
            threshold = max(2, math.ceil(page_count * 0.6))
            repeated = {k for k, c in counts.items() if c >= threshold and len(k) < 100}
            lines = [line for line in lines if self._repeat_key(line.text) not in repeated]

        joined: list[LineHint] = []
        for line in lines:
            if (joined and joined[-1].page == line.page and joined[-1].text.endswith("-")
                    and re.match(r"^[a-z]", line.text)):
                joined[-1].text = joined[-1].text[:-1] + line.text
            else:
                joined.append(line)
        for i, line in enumerate(joined):
            line.order = i
        return joined

    @staticmethod
    def _repeat_key(text: str) -> str:
        return re.sub(r"\d+", "#", text.casefold()).strip()


# ============================================================================
# Date parser
# ============================================================================

class DateParser:
    MONTHS = {name.casefold(): i for i, name in enumerate(calendar.month_name) if name}
    MONTHS.update({name.casefold(): i for i, name in enumerate(calendar.month_abbr) if name})
    MONTHS.update({"sept": 9})
    MONTHS.update({
        "janvier": 1, "février": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
        "juillet": 7, "août": 8, "septembre": 9, "octobre": 10, "novembre": 11,
        "décembre": 12, "enero": 1, "febrero": 2, "marzo": 3, "abril": 4,
        "mayo": 5, "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
        "octubre": 10, "noviembre": 11, "diciembre": 12, "januar": 1,
        "februar": 2, "märz": 3, "juni": 6, "juli": 7, "oktober": 10, "dezember": 12,
    })
    CURRENT = {"present", "current", "now", "till date", "ongoing", "to date"}

    _MONTH_WORD = (
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
        r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?|"
        r"janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|"
        r"enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre|"
        r"januar|februar|märz|juni|juli|oktober|dezember)"
    )
    DATE_TOKEN = (
        rf"(?:{_MONTH_WORD}[,.]?\s+\d{{4}}"
        rf"|(?:0?[1-9]|1[0-2])[/-]\d{{4}}"
        rf"|\d{{4}}(?:[/-](?:0?[1-9]|1[0-2]))?"
        rf"|(?:Spring|Summer|Fall|Autumn|Winter)\s+\d{{4}}"
        rf"|Present|Current|Now|Till\s+date|Ongoing|To\s+date)"
    )
    RANGE_RE = re.compile(
        rf"(?P<start>{DATE_TOKEN})\s*(?:-|–|—|to|until|through)\s*(?P<end>{DATE_TOKEN})", re.I
    )
    SINGLE_RE = re.compile(DATE_TOKEN, re.I)

    @classmethod
    def normalize(cls, value: Optional[str]) -> Optional[str]:
        if not value:
            return None
        clean = re.sub(r"[,\s]+", " ", value.strip()).casefold()
        if clean in cls.CURRENT:
            return "present"
        year_match = re.search(r"\b(19|20)\d{2}\b", clean)
        if not year_match:
            return None
        year = int(year_match.group())
        numeric = re.search(r"\b(0?[1-9]|1[0-2])[/-](?:19|20)\d{2}\b", clean)
        if numeric:
            return f"{year:04d}-{int(numeric.group(1)):02d}"
        for month, number in cls.MONTHS.items():
            if re.search(rf"\b{re.escape(month)}\b", clean):
                return f"{year:04d}-{number:02d}"
        for season, number in (("spring", 3), ("summer", 6), ("fall", 9),
                               ("autumn", 9), ("winter", 12)):
            if season in clean:
                return f"{year:04d}-{number:02d}"
        return str(year)

    @classmethod
    def extract_range(cls, text: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
        match = cls.RANGE_RE.search(text)
        if match:
            raw = match.group(0)
            return cls.normalize(match.group("start")), cls.normalize(match.group("end")), raw
        matches = cls.SINGLE_RE.findall(text)
        if matches:
            raw = str(matches[0])
            normalized = cls.normalize(raw)
            return normalized, normalized, raw
        return None, None, None


# ============================================================================
# Rule-based extractor
# ============================================================================

class RuleBasedExtractor:
    EMAIL_RE = re.compile(r"(?<![\w.+-])([\w.+-]+@[\w-]+(?:\.[\w-]+)+)", re.I)
    # FIX (1.3.2): Portfolio URL detection — any valid domain
    URL_RE = re.compile(
        r"(?:(?:https?://|www\.)[^\s<>{}\[\]]+"
        r"|(?:linkedin\.com|github\.com)/[^\s<>{}\[\]]+"
        r"|(?:[a-z0-9-]+\.(?:dev|io|com|net|co|ai|me|app|org|tech|xyz|site|page|blog|info)"
        r"(?:/[^\s<>{}\[\]]*)?))",
        re.I,
    )
    PHONE_RE = re.compile(
        r"(?<![\w.])"
        r"(?:"
        r"\+\d{1,3}[\s.\-]?\(?\d{1,4}\)?(?:[\s.\-]?\d{2,4}){1,3}"
        r"|"
        r"\(?\d{2,4}\)?[\s.\-]\d{2,4}(?:[\s.\-]\d{2,4}){1,3}"
        r")"
        r"(?![\w.])"
    )
    GPA_RE = re.compile(
        r"\b(?:GPA|CGPA)\s*[:=-]?\s*([0-9](?:\.[0-9]{1,2})?(?:\s*/\s*[0-9](?:\.0)?)?)|\b(\d{1,3}(?:\.\d+)?)\s*%",
        re.I,
    )
    CREDENTIAL_RE = re.compile(
        r"\b(?:credential|certificate|license)\s*(?:id|no\.?|number)?\s*[:#-]\s*([\w.-]+)", re.I
    )
    LABEL_RE = re.compile(
        r"^(date of birth|dob|nationality|gender|marital status)\s*[:|-]\s*(.+)$", re.I
    )

    TECHNICAL = {
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "PHP", "Ruby", "Swift",
        "Kotlin", "Scala", "Rust", "Go", "R", "MATLAB", "SQL", "HTML", "CSS", "Bash",
        "PowerShell", "Dart", "Go",
        "React", "React.js", "Angular", "Vue.js", "Next.js", "Node.js", "Express.js",
        "Django", "Flask", "FastAPI", "Spring Boot", ".NET", "Laravel", "Ruby on Rails",
        "Flutter", "React Native", "Tailwind CSS",
        "PostgreSQL", "MySQL", "SQL Server", "Oracle", "MongoDB", "Redis", "SQLite",
        "Elasticsearch", "DynamoDB", "Firebase", "Snowflake", "BigQuery", "Databricks",
        "AWS", "Azure", "Google Cloud", "Google Cloud Platform",
        "Docker", "Kubernetes", "Terraform", "Ansible", "Jenkins", "GitHub Actions",
        "GitLab CI", "Linux", "Git", "REST API", "REST APIs", "GraphQL", "Microservices",
        "Machine Learning", "Deep Learning", "NLP", "Computer Vision",
        "TensorFlow", "PyTorch", "scikit-learn", "Keras", "Pandas", "NumPy",
        "Spark", "Hadoop", "Airflow", "Kafka", "MLOps", "Data Analysis",
        "Data Engineering", "Data Science", "ETL", "Statistics",
        "RNN", "CNN", "LSTM", "Transformer", "Neural Network Design",
        "Model Training", "Model Evaluation", "Model Training & Evaluation",
        "Text Preprocessing", "Tokenization", "Sequence Modeling",
        "CNN-based Classification", "Facial & Body Landmark Tracking",
        "Generative AI", "Agentic AI", "Autonomous AI Agents",
        "LLM", "LLM API Integration", "Prompt Engineering", "Fine-tuning",
        "Retrieval-Augmented Generation", "RAG",
        "Vector Databases", "Embeddings",
        "Cybersecurity", "Penetration Testing", "Network Security", "DevOps",
        "CI/CD", "Agile", "Scrum", "SEO", "SEM", "Google Analytics",
        "Content Marketing", "Performance Marketing", "A/B Testing",
        "Financial Analysis", "Forecasting", "Risk Management", "Supply Chain",
        "CRM", "ERP", "SAP", "Dynamics 365", "Salesforce",
        "Figma", "UI/UX", "Graphic Design", "AutoCAD", "SolidWorks",
        # FIX (1.3.2): Add common 2-3 char technical skills
        "S3", "EC2", "IAM", "VPC", "RDS", "EKS", "ECS", "SNS", "SQS",
        "GCP", "SageMaker", "Lambda", "CloudFormation", "Vertex AI",
        "Detectron2", "YOLOv8", "YOLO", "OpenCV", "TensorRT", "ONNX",
        "PaddleOCR", "Tesseract", "OCR", "Image Segmentation",
        "Hugging Face Transformers", "Hugging Face", "Transformers",
        "BERT", "BERT/RoBERTa", "RoBERTa", "GPT", "GPT-4", "LLaMA",
        "LangChain", "LlamaIndex", "LangGraph", "ChromaDB", "FAISS",
        "Pinecone", "Weaviate", "Qdrant", "Milvus",
        "MLflow", "Weights & Biases", "DVC", "Kubeflow",
        "Named Entity Recognition", "Text Classification", "Sentiment Analysis",
        "LoRA", "QLoRA", "LoRA/QLoRA", "GPT/LLM fine-tuning",
        "Microsoft Azure ML", "Azure ML", "Weights & Biases",
        "Helm", "ArgoCD", "Argo CD", "Prometheus", "Grafana", "ELK Stack",
        "Serverless", "Microservices", "Service Mesh", "Istio",
        "Apache Kafka", "Apache Spark", "Apache Airflow",
        "RESTful APIs", "API Development", "API Integration",
        "Responsive Design", "Responsive UI Design",
        "Jest", "Pytest", "Mocha", "Cypress", "Selenium",
        "Redux", "Redux Toolkit", "MobX", "Provider", "Riverpod",
        "Expo", "Native Android", "Native iOS",
        "Firebase", "Supabase", "App Store Connect", "Google Play Console",
        "Fastlane", "Playwright", "Puppeteer", "Cypress",
        "HTML5", "CSS3", "Tailwind CSS",
        "Stripe", "PayPal", "JazzCash",
        "Vercel", "Netlify", "Heroku",
        "MongoDB", "PostgreSQL", "MySQL", "Redis", "SQLite", "MariaDB",
        "Data Structures", "Algorithms", "System Design",
    }
    TOOLS = {
        "Microsoft Excel", "Microsoft Word", "PowerPoint", "Power BI", "Tableau",
        "Looker", "Jira", "Confluence", "Trello", "Asana", "Notion", "Slack",
        "Google Workspace", "Microsoft Office",
        "Adobe Photoshop", "Adobe Illustrator", "Adobe XD", "Canva", "Figma",
        "Postman", "Visual Studio Code", "IntelliJ IDEA", "Eclipse", "Jupyter",
        "HubSpot", "Mailchimp", "Google Ads", "Meta Ads",
        "OpenAI", "Groq", "Anthropic", "LangChain", "LlamaIndex",
        "ChromaDB", "Pinecone", "Weaviate", "FAISS",
        "Hugging Face", "Transformers", "PyPDF", "Mistral",
        "Docker Hub", "Docker Compose",
        "Visual Studio", "PyCharm", "Sublime Text", "Atom",
        "Selenium", "Playwright",
    }
    SOFT = {
        "Communication", "Leadership", "Teamwork", "Problem Solving",
        "Critical Thinking", "Creativity", "Time Management", "Adaptability",
        "Collaboration", "Negotiation", "Presentation", "Decision Making",
        "Attention to Detail", "Conflict Resolution", "Project Management",
        "Stakeholder Management", "Customer Service", "Analytical Thinking",
        "Interpersonal Skills", "Mentoring", "Strategic Planning",
        "Empathy", "Patience", "Time Management",
    }
    SKILL_LOOKUP = {s.casefold(): s for s in TECHNICAL | TOOLS | SOFT}
    SHORT_SKILLS = {"c", "r", "go"}

    DEGREE_RE = re.compile(
        r"\b(?:Ph\.?D|Doctorate|M\.?Phil|MBA|MSc|M\.S\.?|Master(?:'s)?|"
        r"B\.?S\.?c?|BA|B\.A\.?|"
        r"B\.Tech|B\.E\.?|Bachelor(?:'s)?|Associate(?:'s)?|Diploma|FSc|FA|ICS|ICom|"
        r"Intermediate|A[- ]Levels?|O[- ]Levels?|Matric(?:ulation)?)\b",
        re.I,
    )
    JOB_RE = re.compile(
        r"\b(?:intern|trainee|assistant|associate|specialist|analyst|consultant|"
        r"coordinator|officer|engineer|developer|designer|administrator|executive|"
        r"manager|director|head|lead|supervisor|architect|scientist|teacher|lecturer|"
        r"professor|accountant|recruiter|writer|editor|founder|president|salesperson)\b",
        re.I,
    )
    CERT_PROVIDER_RE = re.compile(
        r"\b(?:Microsoft|Google|Amazon|AWS|Cisco|Oracle|IBM|Coursera|Udemy|edX|PMI|CompTIA|Meta)\b",
        re.I,
    )

    def extract_contacts(self, text: str) -> dict[str, Any]:
        emails = self._dedupe(self.EMAIL_RE.findall(text))
        urls = self._dedupe(self._clean_url(x) for x in self.URL_RE.findall(text))
        phones: list[str] = []
        for match in self.PHONE_RE.finditer(text):
            value = match.group().strip(" .,-")
            digits = re.sub(r"\D", "", value)
            if 7 <= len(digits) <= 15:
                phones.append(value)
        phones = self._dedupe(phones)
        links: dict[str, Any] = {"linkedin": None, "github": None, "portfolio": None, "other": []}
        for url in urls:
            host = urlparse(url).netloc.casefold()
            if "linkedin.com" in host and links["linkedin"] is None:
                links["linkedin"] = url
            elif "github.com" in host and links["github"] is None:
                links["github"] = url
            elif links["portfolio"] is None and not any(
                x in host for x in ("facebook.com", "twitter.com", "x.com", "instagram.com")
            ):
                links["portfolio"] = url
            else:
                links["other"].append(url)
        return {"emails": emails, "phones": phones, "links": links}

    @staticmethod
    def _clean_url(value: str) -> str:
        value = value.rstrip(".,;:)")
        return value if value.startswith(("http://", "https://")) else "https://" + value

    def extract_sensitive_labels(self, lines: Sequence[LineHint]) -> dict[str, Optional[str]]:
        values = {"date_of_birth": None, "nationality": None,
                  "gender": None, "marital_status": None}
        mapping = {"date of birth": "date_of_birth", "dob": "date_of_birth",
                   "nationality": "nationality", "gender": "gender",
                   "marital status": "marital_status"}
        for line in lines:
            m = self.LABEL_RE.match(line.text)
            if m:
                values[mapping[m.group(1).casefold()]] = m.group(2).strip()
        return values

    @staticmethod
    def _split_skill_chunks(line: str) -> list[str]:
        out, buf, depth = [], "", 0
        for ch in line:
            if ch == "(":
                depth += 1
                buf += ch
            elif ch == ")":
                depth = max(0, depth - 1)
                buf += ch
            elif ch in ",;|·•" and depth == 0:
                out.append(buf)
                buf = ""
            else:
                buf += ch
        if buf:
            out.append(buf)
        return [c.strip() for c in out if c.strip()]

    @staticmethod
    def _join_continuations(lines: list[str]) -> list[str]:
        joined: list[str] = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if joined and not stripped.startswith("- "):
                prev = joined[-1].rstrip()
                prev_unbalanced_parens = prev.count("(") > prev.count(")")
                if prev.endswith(",") or stripped.startswith("&") or prev_unbalanced_parens:
                    joined[-1] = prev + " " + stripped
                    continue
            joined.append(stripped)
        return joined

    def extract_skills(self, text: str, in_skill_section: bool = False) -> dict[str, list[str]]:
        lower = text.casefold()
        found: set[str] = set()

        for key, display in self.SKILL_LOOKUP.items():
            if key in self.SHORT_SKILLS and not in_skill_section:
                continue
            if re.search(rf"(?<![\w+#.]){re.escape(key)}(?![\w+#.])", lower):
                found.add(display)

        if in_skill_section:
            raw_lines = [re.sub(r"^-\s*", "", x).strip() for x in text.splitlines()]
            raw_lines = self._join_continuations(raw_lines)
            for line in raw_lines:
                if not line:
                    continue
                if ":" in line:
                    _, line = line.split(":", 1)
                for chunk in self._split_skill_chunks(line):
                    m = re.match(r"^(.+?)\s*\(([^)]+)\)\s*$", chunk)
                    pieces: list[str] = []
                    if m:
                        pieces.append(m.group(1).strip())
                        pieces.extend(p.strip() for p in m.group(2).split(","))
                    else:
                        pieces.append(chunk.strip(" .,:;"))
                    for piece in pieces:
                        if (
                            2 < len(piece) < 70
                            and len(piece.split()) <= 8
                            and not DateParser.SINGLE_RE.search(piece)
                            and not re.search(r"@|https?:", piece)
                            and ":" not in piece
                        ):
                            found.add(piece)

        technical, tools, soft = [], [], []
        for item in found:
            if item in self.SOFT:
                soft.append(item)
            elif item in self.TOOLS:
                tools.append(item)
            elif item in self.TECHNICAL:
                technical.append(item)
            else:
                technical.append(item)
        return {
            "technical_skills": self._dedupe(technical),
            "soft_skills": self._dedupe(soft),
            "tools_and_technologies": self._dedupe(tools),
            "all_skills": self._dedupe(technical + tools + soft),
        }

    @staticmethod
    def _dedupe(values: Iterable[str]) -> list[str]:
        seen, out = set(), []
        for v in values:
            clean = re.sub(r"\s+", " ", str(v)).strip()
            key = clean.casefold()
            if clean and key not in seen:
                seen.add(key)
                out.append(clean)
        return out


# ============================================================================
# NER
# ============================================================================

class NERExtractor:
    def __init__(self, warnings: list[str], methods: list[str]) -> None:
        self.spacy_nlp = None
        self.hf_pipeline = None
        self.custom_ner: Optional["CustomNERExtractor"] = None
        try:
            import spacy  # type: ignore
            model = "en_core_web_trf" if spacy.util.is_package("en_core_web_trf") else "en_core_web_sm"
            try:
                self.spacy_nlp = spacy.load(model)
                methods.append(f"spaCy:{model}")
            except OSError:
                warnings.append("spaCy is installed but no English model is available; rules-only NER used")
        except ImportError:
            warnings.append("spaCy is unavailable; rules-only NER used")

        local_model = os.getenv("CV_PARSER_HF_MODEL")
        if local_model:
            try:
                from transformers import pipeline  # type: ignore
                self.hf_pipeline = pipeline("token-classification", model=local_model,
                                            aggregation_strategy="simple", local_files_only=True)
                methods.append("HuggingFaceNER:local")
            except Exception as exc:
                warnings.append(f"Local Hugging Face NER model could not be loaded: {exc}")

        self.custom_ner = CustomNERExtractor(warnings, methods)

    def entities(self, text: str) -> dict[str, list[str]]:
        output: dict[str, list[str]] = {
            "PERSON": [], "ORG": [], "GPE": [], "LOC": [], "DATE": [],
            "SKILL": [], "EDUCATION": [], "DEGREE": [], "JOB_TITLE": [],
            "EMAIL": [], "PHONE": [], "CERTIFICATION": [], "LANGUAGE": [],
        }
        if self.spacy_nlp and text.strip():
            doc = self.spacy_nlp(text[:100_000])
            for entity in doc.ents:
                if entity.label_ in output:
                    output[entity.label_].append(entity.text.strip())
        if self.hf_pipeline and text.strip():
            try:
                for entity in self.hf_pipeline(text[:20_000]):
                    label = str(entity.get("entity_group", "")).upper()
                    mapped = {"PER": "PERSON", "PERSON": "PERSON", "ORG": "ORG",
                              "LOC": "LOC", "GPE": "GPE", "DATE": "DATE"}.get(label)
                    if mapped:
                        output[mapped].append(str(entity.get("word", "")).strip())
            except Exception as exc:
                LOGGER.warning("HF inference failed: %s", exc)

        if self.custom_ner and self.custom_ner.is_available():
            try:
                custom = self.custom_ner.entities(text)
                for key, values in custom.items():
                    if key in output:
                        output[key].extend(values)
                    else:
                        output[key] = values
            except Exception as exc:
                LOGGER.warning("Custom NER entities() failed: %s", exc)

        for k, v in output.items():
            output[k] = RuleBasedExtractor._dedupe(v)
        return output


# ============================================================================
# Custom NER Extractor (ai_models/ner/ — DistilBERT)
# ============================================================================

class CustomNERExtractor:
    """
    Loads the custom-trained DistilBERT resume NER model from ai_models/ner/.

    Model specs (from label_config.json):
      - Architecture: DistilBertForTokenClassification
      - 26 labels: NAME, EMAIL, PHONE, LOCATION, COMPANY, TITLE, DATE,
                   DEGREE, INSTITUTION, FIELD, SKILL, CERT, LANGUAGE
      - Post-processing: StructuredPostProcessor (from training/)

    Path resolution (first match wins):
      1. CV_PARSER_CUSTOM_NER env var
      2. Django settings.BASE_DIR / ai_models / ner
      3. Relative from this file (4 levels up to backend/)
      4. CWD / ai_models / ner
    """

    LABEL_TO_FIELD = {
        "NAME": "PERSON",
        "EMAIL": "EMAIL",
        "PHONE": "PHONE",
        "LOCATION": "GPE",
        "COMPANY": "ORG",
        "TITLE": "JOB_TITLE",
        "DATE": "DATE",
        "DEGREE": "DEGREE",
        "INSTITUTION": "ORG",
        "FIELD": "EDUCATION",
        "SKILL": "SKILL",
        "CERT": "CERTIFICATION",
        "LANGUAGE": "LANGUAGE",
    }

    def __init__(self, warnings: list[str], methods: list[str]) -> None:
        self.model_path: Optional[Path] = None
        self.pipeline = None
        self.post_processor = None
        self._Span = None
        self.id2label: dict[int, str] = {}

        candidates: list[Path] = []

        env_path = os.getenv("CV_PARSER_CUSTOM_NER")
        if env_path:
            candidates.append(Path(env_path))

        try:
            from django.conf import settings  # type: ignore
            if hasattr(settings, "BASE_DIR"):
                candidates.append(Path(settings.BASE_DIR) / "ai_models" / "ner")
        except Exception:
            pass

        candidates.append(
            Path(__file__).resolve().parent.parent.parent.parent / "ai_models" / "ner"
        )
        candidates.append(Path.cwd() / "ai_models" / "ner")

        for candidate in candidates:
            if (
                (candidate / "config.json").exists()
                and (candidate / "label_config.json").exists()
            ):
                self.model_path = candidate
                break

        if not self.model_path:
            warnings.append(
                f"Custom NER model not found. Tried: {[str(c) for c in candidates]}"
            )
            return

        try:
            with open(self.model_path / "label_config.json", encoding="utf-8") as fh:
                label_config = json.load(fh)
            raw_id2label = label_config.get("id2label", {})
            self.id2label = {int(k): v for k, v in raw_id2label.items()}
        except Exception as exc:
            warnings.append(f"Could not load label_config.json: {exc}")

        try:
            from transformers import pipeline  # type: ignore
            self.pipeline = pipeline(
                "token-classification",
                model=str(self.model_path),
                aggregation_strategy="simple",
                device=-1,
            )
            methods.append("CustomNER:ai_models/ner")
            LOGGER.info("Custom NER pipeline loaded from %s", self.model_path)
        except ImportError:
            warnings.append("transformers not installed; custom NER unavailable")
            return
        except Exception as exc:
            warnings.append(f"Custom NER pipeline failed: {exc}")
            return

        try:
            training_dir = self.model_path / "training"
            if training_dir.exists() and str(training_dir) not in sys.path:
                sys.path.insert(0, str(training_dir))
            from structured_postprocess import (  # type: ignore
                StructuredPostProcessor,
                Span,
            )
            self.post_processor = StructuredPostProcessor(self.model_path)
            self._Span = Span
            methods.append("CustomNER:StructuredPostProcessor")
        except Exception as exc:
            warnings.append(f"StructuredPostProcessor unavailable: {exc}")

    def is_available(self) -> bool:
        return self.pipeline is not None

    def is_fully_available(self) -> bool:
        return self.pipeline is not None and self.post_processor is not None

    def entities(self, text: str) -> dict[str, list[str]]:
        output: dict[str, list[str]] = {
            "PERSON": [], "ORG": [], "GPE": [], "LOC": [], "DATE": [],
            "SKILL": [], "EDUCATION": [], "DEGREE": [], "JOB_TITLE": [],
            "EMAIL": [], "PHONE": [], "CERTIFICATION": [], "LANGUAGE": [],
        }

        if not self.pipeline or not text.strip():
            return output

        try:
            for chunk in self._chunk_text(text, max_chars=1500):
                results = self.pipeline(chunk, aggregation_strategy="simple")
                for entity in results:
                    raw_label = str(entity.get("entity_group", "")).upper()
                    clean_label = raw_label
                    if clean_label.startswith(("B-", "I-")):
                        clean_label = clean_label[2:]
                    mapped = self.LABEL_TO_FIELD.get(clean_label)
                    if mapped and mapped in output:
                        word = str(entity.get("word", "")).strip()
                        if word:
                            output[mapped].append(word)
        except Exception as exc:
            LOGGER.warning("Custom NER entities() inference failed: %s", exc)

        for k, v in output.items():
            output[k] = RuleBasedExtractor._dedupe(v)
        return output

    def parse_structured(self, text: str) -> Optional[dict[str, Any]]:
        if not self.is_fully_available():
            return None

        try:
            all_spans: list = []
            offset = 0
            Span = self._Span

            for chunk in self._chunk_text(text, max_chars=1500):
                results = self.pipeline(chunk, aggregation_strategy="simple")
                for entity in results:
                    raw_label = str(
                        entity.get("entity_group")
                        or entity.get("entity", "")
                    ).upper()
                    clean_label = raw_label
                    if clean_label.startswith(("B-", "I-")):
                        clean_label = clean_label[2:]
                    word = str(entity.get("word", "")).strip()
                    if not word or not clean_label or clean_label == "O":
                        continue

                    span = Span(
                        label=clean_label,
                        text=word,
                        start=int(entity.get("start", 0)) + offset,
                        end=int(entity.get("end", 0)) + offset,
                        bio="B",
                        score=float(entity.get("score", 1.0)),
                    )
                    all_spans.append(span)

                offset += len(chunk)

            if not all_spans:
                return None

            all_spans.sort(key=lambda s: s.start)

            structured = self.post_processor.build_structured_resume_from_spans(
                all_spans, raw_text=text
            )
            return structured

        except Exception as exc:
            LOGGER.warning("Custom NER parse_structured failed: %s", exc)
            return None

    @staticmethod
    def _chunk_text(text: str, max_chars: int = 1500) -> list[str]:
        if len(text) <= max_chars:
            return [text]
        chunks: list[str] = []
        current = ""
        for line in text.splitlines(keepends=True):
            if len(current) + len(line) > max_chars and current:
                chunks.append(current)
                current = line
            else:
                current += line
        if current:
            chunks.append(current)
        return chunks


# ============================================================================
# Section detector
# ============================================================================

class SectionDetector:
    ALIASES: dict[str, set[str]] = {
        "summary": {"summary", "professional summary", "profile", "professional profile",
                    "objective", "career objective", "about me", "executive summary",
                    "personal statement"},
        "skills": {"skills", "key skills", "core skills", "competencies",
                   "core competencies", "technical skills", "technical expertise",
                   "expertise", "areas of expertise", "tools", "technologies"},
        "education": {"education", "academic background", "academic qualifications",
                      "education history", "educational background", "academics",
                      "educational qualifications",
                      "education certifications languages",
                      "education certifications",
                      "education languages",
                      "academic background and certifications"},
        "qualifications": {"qualifications", "professional qualifications", "licenses",
                           "memberships", "licenses and memberships",
                           "professional memberships"},
        "experience": {"experience", "work experience", "professional experience",
                       "employment history", "career history", "work history",
                       "employment", "career experience"},
        "projects": {"projects", "key projects", "personal projects",
                     "academic projects", "selected projects"},
        "certifications": {"certifications", "certificates", "certification",
                           "courses and certifications", "courses & certifications",
                           "licenses & certifications", "training",
                           "professional development",
                           "certifications languages",
                           "certifications & languages"},
        "languages": {"languages", "language skills", "linguistic skills"},
        "awards_and_achievements": {"awards", "achievements", "honors", "honours",
                                    "awards and achievements", "accomplishments"},
        "publications": {"publications", "research", "papers", "articles"},
        "volunteer_experience": {"volunteer experience", "volunteering",
                                 "community service", "voluntary work"},
        "interests": {"interests", "hobbies", "hobbies and interests",
                      "personal interests"},
        "references": {"references", "referees"},
    }
    REVERSE = {alias: key for key, aliases in ALIASES.items() for alias in aliases}

    def __init__(self) -> None:
        try:
            from rapidfuzz import fuzz  # type: ignore
            self._fuzz = fuzz
        except ImportError:
            self._fuzz = None

    @staticmethod
    def _heading_text(text: str) -> str:
        text = re.sub(r"[:|\-–—]+$", "", text.strip())
        return re.sub(r"[^a-z0-9& ]", "", text.casefold()).strip()

    def classify_heading(
        self,
        line: LineHint,
        median_font: float,
        current_section: str = "preamble",
        seen_first_section: bool = False,
    ) -> tuple[Optional[str], float, Optional[str]]:
        raw = line.text.strip()
        clean = self._heading_text(raw)
        word_count = len(clean.split())
        if not clean or word_count > 7 or len(clean) > 65:
            return None, 0.0, None

        if clean in self.REVERSE:
            return self.REVERSE[clean], 0.99, raw

        is_all_caps = raw.isupper() and len(raw) > 2 and any(c.isalpha() for c in raw)
        has_dash_sep = bool(re.search(r"\s[—–-]\s|\s\|\s", raw))
        candidate_heading = (
            line.bold or raw.endswith(":") or is_all_caps
            or (line.font_size is not None and line.font_size >= median_font * 1.12)
        )

        best_key, best_score = None, 0.0
        if self._fuzz:
            for alias, key in self.REVERSE.items():
                score = float(self._fuzz.ratio(clean, alias)) / 100
                if score > best_score:
                    best_key, best_score = key, score
        if best_score >= 0.88 and (candidate_heading or best_score >= 0.94):
            return best_key, best_score, raw

        if (
            seen_first_section
            and is_all_caps
            and 2 <= word_count <= 5
            and not has_dash_sep
            and not self._looks_like_content(raw)
            and not RuleBasedExtractor.JOB_RE.search(raw)
            and not re.search(r"\d", raw)
        ):
            return "additional", 0.60, raw.rstrip(":")

        return None, 0.0, None

    @staticmethod
    def _looks_like_content(text: str) -> bool:
        return bool(re.search(r"@|https?://|\b\d{4}\b|\+?\d[\d ()-]{6,}", text))

    def split(self, lines: list[LineHint]) -> tuple[dict[str, list[LineHint]],
                                                     dict[str, list[LineHint]],
                                                     dict[str, float],
                                                     dict[str, str]]:
        sizes = sorted(x.font_size for x in lines if x.font_size)
        median = sizes[len(sizes) // 2] if sizes else 10.0
        sections: dict[str, list[LineHint]] = defaultdict(list)
        additional: dict[str, list[LineHint]] = defaultdict(list)
        scores: dict[str, float] = {}
        headings: dict[str, str] = {}
        current, current_extra = "preamble", None
        seen_first_section = False
        for line in lines:
            category, score, heading = self.classify_heading(
                line, median, current, seen_first_section
            )
            if category:
                if category == "additional":
                    current, current_extra = "additional", heading
                    scores[f"additional:{heading}"] = score
                else:
                    current, current_extra = category, None
                    scores[category] = max(scores.get(category, 0), score)
                    headings[category] = heading or ""
                seen_first_section = True
                continue
            if current == "additional" and current_extra:
                additional[current_extra].append(line)
            else:
                sections[current].append(line)
        return dict(sections), dict(additional), scores, headings


# ============================================================================
# Entry parser
# ============================================================================

class EntryParser:
    _FIELD_KEYWORDS = re.compile(
        r"\b(computer|science|engineering|arts|commerce|business|economics|"
        r"physics|chemistry|biology|mathematics|math|management|technology|"
        r"information|data|software|electrical|mechanical|civil|chemical|"
        r"philosophy|history|literature|education|law|medicine|nursing|"
        r"psychology|accounting|finance)\b",
        re.I,
    )

    # FIX (1.3.2): Description verbs — these lines describe a project, don't
    # start a new project.
    _DESCRIPTION_VERBS = re.compile(
        r"^(?:Built|Developed|Created|Trained|Designed|Implemented|"
        r"Led|Managed|Optimized|Constructed|Engineered|Authored|"
        r"Delivered|Pioneered|Spearheaded|Architected|Automated|"
        r"Integrated|Migrated|Refactored|Deployed|Configured|"
        r"Wrote|Published|Presented|Proposed|Analyzed|Evaluated|"
        r"Improved|Reduced|Increased|Enhanced|Established|"
        r"Architected|Configured|Integrated|Collaborated)\s+",
        re.I,
    )

    # FIX (1.3.2): Known city names for location stripping
    _CITY_NAMES = {
        "faisalabad", "lahore", "karachi", "islamabad", "peshawar", "rawalpindi",
        "multan", "quetta", "sialkot", "gujranwala", "hyderabad", "sargodha",
        "san francisco", "new york", "los angeles", "chicago", "boston", "seattle",
        "london", "manchester", "paris", "berlin", "munich", "dubai", "abu dhabi",
        "riyadh", "doha", "toronto", "vancouver", "sydney", "melbourne",
        "bangalore", "bengaluru", "mumbai", "delhi", "new delhi", "chennai",
        "pune", "kolkata", "singapore", "tokyo", "seoul", "beijing",
        "shanghai", "hong kong", "amsterdam", "brussels", "vienna", "zurich",
        "stockholm", "oslo", "copenhagen", "helsinki", "dublin", "lisbon",
        "madrid", "barcelona", "rome", "milan", "athens", "istanbul",
    }

    def __init__(self, rules: RuleBasedExtractor, ner: NERExtractor) -> None:
        self.rules, self.ner = rules, ner

    @staticmethod
    def split_entries(lines: Sequence[LineHint], kind: str) -> list[list[str]]:
        clean = [x.text.strip() for x in lines if x.text.strip()]
        if not clean:
            return []

        if kind == "certifications":
            bullets = [x for x in clean if x.startswith("- ")]
            if len(bullets) >= 2:
                return [[b] for b in bullets]
            if len(clean) > 1 and not any(DateParser.RANGE_RE.search(x) for x in clean):
                return [[x] for x in clean]

        if kind == "projects":
            return EntryParser._split_projects(clean)

        entries, current = [], []
        for line in clean:
            date_range = bool(DateParser.RANGE_RE.search(line))
            cue = bool(
                RuleBasedExtractor.DEGREE_RE.search(line) if kind == "education"
                else RuleBasedExtractor.JOB_RE.search(line) if kind == "experience"
                else False
            )
            if re.fullmatch(r"[-–—_ ]{3,}", line):
                if current:
                    entries.append(current)
                    current = []
                continue
            if current:
                is_bullet = line.startswith("- ")
                if cue and not date_range and not is_bullet:
                    if any(DateParser.RANGE_RE.search(x) for x in current) or any(
                        x.startswith("- ") for x in current
                    ):
                        entries.append(current)
                        current = []
                elif date_range and any(DateParser.RANGE_RE.search(x) for x in current):
                    entries.append(current)
                    current = []
            current.append(line)
        if current:
            entries.append(current)
        return entries

    @staticmethod
    def _is_tech_line(line: str) -> bool:
        return bool(
            re.search(r"[·|]", line)
            or re.match(
                r"^(?:tech(?:nology)?\s*stack|stack|technologies(?:\s+used)?|"
                r"tools(?:\s+and\s+technologies)?|tech|technology|built\s+with|"
                r"stack\s+used)\s*[:\-]", line, re.I,
            )
        )

    @staticmethod
    def _split_projects(clean: list[str]) -> list[list[str]]:
        entries, current = [], []
        for raw in clean:
            stripped = raw.strip()
            if not stripped:
                continue

            is_title = (
                not stripped.startswith("- ")
                and not EntryParser._is_tech_line(stripped)
                and not EntryParser._DESCRIPTION_VERBS.match(stripped)
                and (
                    bool(re.search(r"[\]\)]$", stripped))
                    or (
                        stripped[0].isupper()
                        and not re.search(r"[.!?,;:]$", stripped)
                        and 1 <= len(stripped.split()) <= 12
                    )
                )
            )

            is_continuation = bool(
                current
                and not stripped.startswith("- ")
                and current[-1].rstrip()
                and not current[-1].rstrip().endswith((".", "!", "?", ":", "]", ")"))
                and stripped[0].islower()
            )

            if is_continuation:
                current[-1] = current[-1].rstrip() + " " + stripped
                continue

            if is_title and current:
                entries.append(current)
                current = [stripped]
            else:
                current.append(stripped)

        if current:
            entries.append(current)
        return entries

    @staticmethod
    def _parse_degree_line(line: Optional[str]) -> tuple[Optional[str], Optional[str], Optional[str]]:
        if not line:
            return None, None, None
        m = RuleBasedExtractor.DEGREE_RE.search(line)
        if not m:
            return None, None, None
        degree = m.group(0)
        remainder = line[m.end():].strip(" ,:-—–|•·")
        remainder = re.sub(r"^(?:in|of|in\s+the\s+field\s+of)\s+", "", remainder, flags=re.I)
        if not remainder:
            return degree, None, None
        parts = re.split(r"\s*[—–|•·]\s*|,\s*|\s+at\s+|\s+from\s+", remainder)
        field_, institution = None, None
        for part in (p.strip() for p in parts if p.strip()):
            if re.search(r"\b(university|college|institute|school|academy|polytechnic)\b", part, re.I):
                institution = part
            elif field_ is None and EntryParser._FIELD_KEYWORDS.search(part):
                field_ = part
            elif institution is None and not EntryParser._FIELD_KEYWORDS.search(part):
                institution = part
            elif field_ is None:
                field_ = part
        return degree, field_, institution

    @staticmethod
    def _strip_years_from_location(location: Optional[str]) -> Optional[str]:
        if not location:
            return None
        cleaned = re.sub(r"\s*\b\d{4}\b.*$", "", location).strip(" ,–-|•")
        return cleaned or None

    @staticmethod
    def _join_wrapped_bullets(bullets: list[str]) -> list[str]:
        """FIX (1.3.2): Join PDF-wrapped bullet continuation lines."""
        if not bullets:
            return []
        result = [bullets[0]]
        for line in bullets[1:]:
            if not line or not line.strip():
                continue
            prev = result[-1].rstrip()
            curr = line.strip()
            if prev and not prev.endswith((".", "!", "?", ":")):
                if curr and (curr[0].islower() or curr[0] in ",;)]}"):
                    result[-1] = prev + " " + curr
                    continue
            result.append(curr)
        return result

    def education(self, lines: Sequence[LineHint]) -> list[dict[str, Any]]:
        out = []
        for chunk in self.split_entries(lines, "education"):
            raw = "\n".join(chunk)
            start, end, date_raw = DateParser.extract_range(raw)
            degree_line = next((x for x in chunk if self.rules.DEGREE_RE.search(x)), None)
            degree, field_, institution = self._parse_degree_line(degree_line)

            # FIX (1.3.2): Regex priority over NER for institution
            if not institution:
                for x in chunk:
                    m = re.search(
                        r"\b(?:[A-Z][\w&.'-]*\s+){1,4}"
                        r"(?:University|College|Institute|School|Academy|Polytechnic)"
                        r"(?:\s+of\s+[A-Z][\w&.'-]*(?:\s+(?:and\s+)?[A-Z][\w&.'-]*)*)?"
                        r"(?:\s*\([A-Z]+\))?",
                        x, re.I,
                    )
                    if m:
                        institution = m.group(0).strip()
                        break

            if not institution:
                institution = next(iter(self.ner.entities(raw)["ORG"]), None)

            grade_match = self.rules.GPA_RE.search(raw)
            grade = grade_match.group(0) if grade_match else None

            # FIX (1.3.2): Location — fix 1-char "F" bug
            location = next(iter(self.ner.entities(raw)["GPE"]), None)

            # If location is suspiciously short (1-2 chars), try regex
            if not location or len(location) < 3:
                # Look for "City, Country" or "City" pattern in raw
                m = re.search(
                    r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}),\s*"
                    r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\b",
                    raw,
                )
                if m:
                    location = f"{m.group(1)}, {m.group(2)}"
                else:
                    # Try city before year
                    m2 = re.search(
                        r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\s*[-–—]?\s*\d{4}",
                        raw,
                    )
                    if m2:
                        location = m2.group(1)

            location = self._strip_years_from_location(location)

            description = "\n".join(
                x for x in chunk if x != degree_line and not DateParser.RANGE_RE.search(x)
            ) or None
            out.append({
                "degree": degree,
                "field_of_study": field_,
                "institution": institution,
                "location": location,
                "start_date": start,
                "end_date": end,
                "date_raw": date_raw,
                "grade": grade,
                "description": description,
                "raw_text": raw,
            })
        return self._nonempty(out, ("degree", "institution", "raw_text"))

    def experience(self, lines: Sequence[LineHint]) -> list[dict[str, Any]]:
        out = []
        for chunk in self.split_entries(lines, "experience"):
            raw = "\n".join(chunk)
            start, end, date_raw = DateParser.extract_range(raw)

            title_line = next(
                (x for x in chunk if self.rules.JOB_RE.search(self._without_dates(x))),
                None,
            )
            title: Optional[str] = None
            company: Optional[str] = None
            if title_line:
                title_clean = self._without_dates(title_line).strip(" |-—–,")
                m = re.match(r"^(.+?)\s*(?:—|–|\||\s-\s)\s*(.+)$", title_clean)
                if m:
                    left, right = m.group(1).strip(), m.group(2).strip()
                    if self.rules.JOB_RE.search(left) and not self.rules.JOB_RE.search(right):
                        title, company = left, right
                    elif self.rules.JOB_RE.search(right) and not self.rules.JOB_RE.search(left):
                        title, company = right, left
                    else:
                        title = title_clean
                else:
                    title = title_clean

            if not company:
                orgs = [x for x in self.ner.entities(raw)["ORG"]
                        if x.casefold() != (title or "").casefold()]
                if orgs:
                    company = orgs[0]
            if not company:
                company = self._company_heuristic(
                    [c for c in chunk if c != title_line], title
                )

            # FIX (1.3.2): Strip location from company name
            if company:
                company = self._strip_location_from_company(company)

            location = next(iter(self.ner.entities(raw)["GPE"]), None)
            location = self._strip_years_from_location(location)

            responsibilities = [re.sub(r"^-\s*", "", x).strip()
                                for x in chunk if x.startswith("- ")]
            if not responsibilities:
                excluded = {x for x in (title_line, title, company) if x}
                responsibilities = [x for x in chunk[1:]
                                    if x not in excluded and not DateParser.RANGE_RE.search(x)]

            # FIX (1.3.2): Join wrapped bullet lines
            responsibilities = self._join_wrapped_bullets(responsibilities)

            skills = self.rules.extract_skills(raw)
            out.append({
                "job_title": title,
                "position": title,
                "company": company,
                "location": location,
                "employment_type": self._employment_type(raw),
                "start_date": start,
                "end_date": end,
                "date_raw": date_raw,
                "is_current": end == "present",
                "duration_months": self._duration_months(start, end),
                "responsibilities": RuleBasedExtractor._dedupe(responsibilities),
                "technologies": skills["technical_skills"] + skills["tools_and_technologies"],
                "raw_text": raw,
            })
        return self._nonempty(out, ("job_title", "company", "date_raw"))

    @classmethod
    def _strip_location_from_company(cls, company: str) -> str:
        """FIX (1.3.2): Strip trailing location from company name."""
        if not company:
            return company
        # Try known cities
        for city in sorted(cls._CITY_NAMES, key=len, reverse=True):
            pattern = (
                rf"[\s,]+{re.escape(city)}"
                rf"(?:\s*,\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)?"
                rf"\s*$"
            )
            new = re.sub(pattern, "", company, flags=re.I).strip(" ,-|•")
            if new and new != company and len(new) >= 3:
                return new
        # Fallback: ", Country" at end (after a TitleCase word)
        m = re.search(
            r",\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s*$",
            company,
        )
        if m:
            country = m.group(1).strip().lower()
            if country in {
                "pakistan", "india", "usa", "united states", "uk", "united kingdom",
                "canada", "australia", "uae", "saudi arabia", "singapore",
                "germany", "france", "italy", "spain", "netherlands", "china",
                "japan", "malaysia", "turkey", "egypt",
            }:
                new = company[:m.start()].strip(" ,-|•")
                if len(new) >= 3:
                    return new
        return company

    def projects(self, lines: Sequence[LineHint]) -> list[dict[str, Any]]:
        out = []
        for chunk in self.split_entries(lines, "projects"):
            raw = "\n".join(chunk)
            start, end, _ = DateParser.extract_range(raw)
            urls = self.rules.extract_contacts(raw)["links"]
            all_urls = [x for x in [urls["github"], urls["portfolio"], *urls["other"]] if x]

            non_bullets = [x for x in chunk if not x.startswith("- ")]
            title = non_bullets[0].strip() if non_bullets else None
            tech_line = None
            for line in non_bullets[1:]:
                if self._is_tech_line(line):
                    tech_line = line.strip()
                    break

            # FIX (1.3.2): Bracket tech extraction
            tech_items: list[str] = []
            if title and "[" in title and "]" in title:
                bracket_match = re.search(r"\[([^\]]+)\]", title)
                if bracket_match:
                    for t in bracket_match.group(1).split(","):
                        t = t.strip(" .,;")
                        if t and len(t) < 60:
                            tech_items.append(t)
                title = re.sub(r"\s*\[[^\]]+\]\s*$", "", title).strip()

            if tech_line:
                for item in re.split(r"\s*[·|]\s*", tech_line):
                    item = item.strip()
                    if item and len(item) < 60:
                        tech_items.append(item)

            skills = self.rules.extract_skills(raw)
            technologies = RuleBasedExtractor._dedupe(
                tech_items + skills["technical_skills"] + skills["tools_and_technologies"]
            )
            desc_lines = chunk[1:] if chunk and title != chunk[0] else chunk[1:]
            out.append({
                "name": title,
                "description": "\n".join(chunk[1:]) or None,
                "role": None,
                "technologies": technologies,
                "start_date": start,
                "end_date": end,
                "url": all_urls[0] if all_urls else None,
                "raw_text": raw,
            })
        return self._nonempty(out, ("name", "description"))

    def certifications(self, lines: Sequence[LineHint]) -> list[dict[str, Any]]:
        out = []
        for chunk in self.split_entries(lines, "certifications"):
            raw = "\n".join(chunk)
            start, end, _ = DateParser.extract_range(raw)
            cred = self.rules.CREDENTIAL_RE.search(raw)

            issuer: Optional[str] = None
            explicit = re.search(r"(?:issued\s+by|issuer|by)\s*[:|-]\s*(.+)", raw, re.I)
            if explicit:
                issuer = explicit.group(1).strip(" .,:;")
            else:
                provider = self.rules.CERT_PROVIDER_RE.search(raw)
                if provider:
                    issuer = provider.group(0)

            first = re.sub(r"^-\s*", "", chunk[0]).strip() if chunk else ""
            name = re.sub(DateParser.RANGE_RE, "", first).strip(" |-—–,") or None
            if name:
                name = re.sub(r"[,\s]+\d{4}$", "", name).strip(" ,") or None

            contacts = self.rules.extract_contacts(raw)["links"]
            urls = [x for x in [contacts["portfolio"], contacts["linkedin"],
                                *contacts["other"]] if x]
            out.append({
                "name": name,
                "issuer": issuer,
                "issue_date": start,
                "expiry_date": end if end != start else None,
                "credential_id": cred.group(1) if cred else None,
                "url": urls[0] if urls else None,
                "raw_text": raw,
            })
        return self._nonempty(out, ("name", "issuer", "credential_id"))

    @staticmethod
    def list_section(lines: Sequence[LineHint]) -> list[str]:
        values: list[str] = []
        for line in lines:
            parts = re.split(r"\s*[;|•·]\s*|,\s+(?=[A-Z])",
                             re.sub(r"^-\s*", "", line.text))
            values.extend(x.strip() for x in parts if x.strip())
        return RuleBasedExtractor._dedupe(values)

    @staticmethod
    def whole_line_section(lines: Sequence[LineHint]) -> list[str]:
        """FIX (1.3.2): Whole-line entries (for publications)."""
        raw_lines = [re.sub(r"^-\s*", "", line.text).strip() for line in lines]
        raw_lines = [x for x in raw_lines if x]
        if not raw_lines:
            return []
        joined: list[str] = []
        terminal = (".", "!", "?", "\"", ")")
        for text in raw_lines:
            if joined and not joined[-1].rstrip().endswith(terminal):
                joined[-1] = joined[-1].rstrip() + " " + text
            else:
                joined.append(text)
        return RuleBasedExtractor._dedupe(joined)

    @staticmethod
    def languages(lines: Sequence[LineHint]) -> list[dict[str, Optional[str]]]:
        levels = (r"native|fluent|professional|advanced|intermediate|basic|"
                  r"elementary|beginner|conversational|proficient")
        values: list[str] = []
        for line in lines:
            text = re.sub(r"^-\s*", "", line.text).strip()
            text = re.sub(r"^languages?\s*[:\-]\s*", "", text, flags=re.I)
            parts = re.split(r"\s*[;|•·]\s*|,\s+(?=[A-Z])", text)
            values.extend(x.strip() for x in parts if x.strip())

        out: list[dict[str, Optional[str]]] = []
        for value in RuleBasedExtractor._dedupe(values):
            m = re.match(rf"(.+?)(?:\s*[-:|(]\s*({levels})\)?)?$", value, re.I)
            if not m:
                continue
            lang_name = m.group(1).strip()
            proficiency = m.group(2).title() if m.group(2) else None
            for single in re.split(r"\s*(?:&|\band\b)\s*", lang_name):
                single = single.strip()
                if single:
                    out.append({"language": single, "proficiency": proficiency})
        return out

    @staticmethod
    def _company_heuristic(lines: Sequence[str], title: Optional[str]) -> Optional[str]:
        for line in lines[:4]:
            if line.startswith("- "):
                continue
            clean = re.sub(DateParser.RANGE_RE, "", line).strip(" |-—–,")
            if clean and clean != title and not RuleBasedExtractor.JOB_RE.search(clean) \
                    and len(clean.split()) <= 10:
                return clean
        return None

    @staticmethod
    def _employment_type(text: str) -> Optional[str]:
        types = {"full time": "Full-time", "full-time": "Full-time",
                 "part time": "Part-time", "part-time": "Part-time",
                 "internship": "Internship", "intern": "Internship",
                 "freelance": "Freelance", "contract": "Contract",
                 "temporary": "Temporary", "volunteer": "Volunteer",
                 "self-employed": "Self-employed"}
        lower = text.casefold()
        return next((v for k, v in types.items()
                     if re.search(rf"\b{re.escape(k)}\b", lower)), None)

    @staticmethod
    def _without_dates(text: str) -> str:
        return DateParser.RANGE_RE.sub("", text)

    @staticmethod
    def _duration_months(start: Optional[str], end: Optional[str]) -> Optional[int]:
        interval = HybridMerger.to_month_interval(start, end)
        return interval[1] - interval[0] + 1 if interval else None

    @staticmethod
    def _nonempty(items: list[dict[str, Any]],
                  fields: Sequence[str]) -> list[dict[str, Any]]:
        return [x for x in items if any(x.get(f) for f in fields)]


# ============================================================================
# Hybrid merger
# ============================================================================

class HybridMerger:
    @staticmethod
    def to_month_interval(start: Optional[str], end: Optional[str]) -> Optional[tuple[int, int]]:
        def month_index(value: Optional[str], is_end: bool = False) -> Optional[int]:
            if not value:
                return None
            if value == "present":
                now = datetime.now()
                return now.year * 12 + now.month - 1
            m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?", value)
            if not m:
                return None
            year = int(m.group(1))
            month = int(m.group(2) or (12 if is_end else 1))
            return year * 12 + month - 1
        s, e = month_index(start), month_index(end, True)
        return (s, e) if s is not None and e is not None and e >= s else None

    @classmethod
    def total_experience(cls, experience: Sequence[dict[str, Any]]) -> Optional[float]:
        intervals = [cls.to_month_interval(x.get("start_date"), x.get("end_date"))
                     for x in experience]
        valid = sorted(x for x in intervals if x)
        if not valid:
            return None
        merged: list[list[int]] = []
        for start, end in valid:
            if not merged or start > merged[-1][1] + 1:
                merged.append([start, end])
            else:
                merged[-1][1] = max(merged[-1][1], end)
        months = sum(end - start + 1 for start, end in merged)
        return round(months / 12, 2)


# ============================================================================
# Result shape & orchestrator
# ============================================================================

def empty_result(file_path: str | Path) -> dict[str, Any]:
    path = Path(file_path)
    return {
        "personal_information": {
            "full_name": None, "first_name": None, "last_name": None,
            "headline": None,
            "emails": [], "phones": [],
            "location": {"city": None, "state": None, "country": None, "raw": None},
            "links": {"linkedin": None, "github": None, "portfolio": None, "other": []},
            "date_of_birth": None, "nationality": None, "gender": None,
            "marital_status": None,
        },
        "summary": None,
        "skills": {"technical_skills": [], "soft_skills": [],
                   "tools_and_technologies": [], "all_skills": []},
        "education": [], "qualifications": [], "experience": [],
        "total_experience_years": None, "projects": [], "certifications": [],
        "languages": [], "awards_and_achievements": [], "publications": [],
        "volunteer_experience": [], "interests": [], "references": [],
        "additional_sections": {},
        "metadata": {
            "file_name": path.name or None,
            "file_type": path.suffix.lower().lstrip(".") or None,
            "page_count": None,
            "parsed_at": datetime.now().astimezone().isoformat(),
            "parser_version": VERSION,
            "parser_file": __file__,
            "methods_used": [], "ocr_used": False,
            "confidence_scores": {}, "warnings": [], "errors": [],
        },
    }


class CVParser:
    _TECH_LOCATION_BLACKLIST = {
        "openai", "google", "microsoft", "amazon", "aws", "meta", "apple", "ibm",
        "oracle", "sap", "salesforce", "adobe", "groq", "anthropic", "hugging face",
        "langchain", "chromadb", "pinecone", "weaviate", "faiss", "tensorflow",
        "pytorch", "keras", "python", "java", "javascript", "react", "node",
        "django", "flask", "next.js",
    }

    _COUNTRY_HINTS = {
        "pakistan", "india", "bangladesh", "usa", "united states", "uk",
        "united kingdom", "canada", "australia", "germany", "france", "italy",
        "spain", "netherlands", "uae", "united arab emirates", "saudi arabia",
        "china", "japan", "singapore", "malaysia", "turkey", "egypt",
        "brazil", "mexico", "south korea", "ireland", "new zealand",
    }

    _LOC_RE = re.compile(
        r"\b([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){0,2}),\s*"
        r"([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){0,2})"
        r"(?:,\s*([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+){0,2}))?\b"
    )

    # FIX (1.3.2): Skill garbage filter
    _SKILL_BLOCKLIST = {
        # 2-char generic tokens (not skills)
        "ci", "cd", "qa",
        # Generic single words
        "image", "images", "learning", "programming", "coding", "scripting",
        "engineering", "science", "sciences",
        "microsoft", "google",  # companies
        "backend", "frontend", "back end", "front end",
        "database", "databases", "systems", "system",
        "code", "tool", "tools", "development", "design", "designs",
        "web", "app", "apps", "mobile", "desktop",
        "api", "apis", "software", "hardware",
        "the", "and", "or", "for", "with", "from", "to", "of", "in", "on", "at",
        "years", "experience", "skill", "skills", "year",
        "team", "teams", "project", "projects",
        "work", "works", "working",
        "data", "information", "info",
        "build", "building", "test", "testing", "tests",
        "support", "management", "manager", "managing",
        "analysis", "analyzing", "analyze",
        # Fragments from splitting
        "next", "node",  # from Next.js, Node.js
        "web", "systems",  # fragments
        "back", "end",
        "full", "stack",
        "designer", "developer", "engineer", "manager",  # job titles
        "team", "leads", "leader",
        "senior", "junior", "mid", "lead", "principal", "staff",
        "months", "days",
    }

    _LANGUAGE_NAMES = {
        "english", "urdu", "pashto", "pushto", "punjabi", "sindhi", "balochi",
        "saraiki", "hindi", "arabic", "persian", "farsi", "french", "german",
        "spanish", "italian", "chinese", "mandarin", "cantonese", "korean",
        "japanese", "portuguese", "russian", "bengali", "turkish", "tamil",
        "telugu", "swedish", "dutch", "polish", "indonesian", "malay", "thai",
        "vietnamese", "hebrew", "greek", "romanian", "czech", "hungarian",
        "ukrainian", "norwegian", "danish", "finnish", "swahili",
    }

    _ALLOWED_SHORT_SKILLS = {
        "s3", "r", "go", "c", "c#", "c++", "ai", "ml", "dl", "ui", "ux",
        "qa", "db", "os", "js", "ts", "php", "css", "sql", "aws", "gcp",
        "ec2", "iam", "vpc", "rds", "eks", "ecs", "api", "llm", "rag",
        "nlp", "ocr", "gan", "cnn", "rnn", "sns", "sqs",
    }

    def __init__(self) -> None:
        self.loader = DocumentLoader()
        self.cleaner = TextCleaner()
        self.detector = SectionDetector()
        self.rules = RuleBasedExtractor()

    def parse(self, file_path: str | Path) -> dict[str, Any]:
        result = empty_result(file_path)
        loaded = self.loader.load(file_path)
        md = result["metadata"]
        md.update({
            "file_type": loaded.file_type,
            "page_count": loaded.page_count,
            "methods_used": loaded.methods,
            "ocr_used": loaded.ocr_used,
            "warnings": loaded.warnings,
            "errors": loaded.errors,
        })
        if loaded.errors and not loaded.lines:
            return result

        lines = self.cleaner.clean(loaded)
        if not lines:
            md["errors"].append("No usable text remained after normalization")
            return result

        md["methods_used"].append("rules")
        ner = NERExtractor(md["warnings"], md["methods_used"])
        entry_parser = EntryParser(self.rules, ner)

        sections, additional, section_scores, section_headings = self.detector.split(lines)
        full_text = "\n".join(x.text for x in lines)
        contacts = self.rules.extract_contacts(full_text)

        custom_structured = None
        if ner.custom_ner and ner.custom_ner.is_fully_available():
            try:
                custom_structured = ner.custom_ner.parse_structured(full_text)
                if custom_structured:
                    md["methods_used"].append("CustomNER:structured")
            except Exception as exc:
                md["warnings"].append(f"Custom NER structured parse failed: {exc}")

        pi = result["personal_information"]
        pi["emails"] = contacts["emails"]
        pi["phones"] = contacts["phones"]
        pi["links"] = contacts["links"]
        pi.update(self.rules.extract_sensitive_labels(lines))

        self._extract_identity(result, lines, sections.get("preamble", []), ner)
        result["summary"] = self._section_text(sections.get("summary", []))

        skill_text = self._section_text(sections.get("skills", [])) or ""
        result["skills"] = self.rules.extract_skills(skill_text, in_skill_section=True)
        ctx = self.rules.extract_skills(full_text, in_skill_section=False)
        for key in result["skills"]:
            result["skills"][key] = self.rules._dedupe(result["skills"][key] + ctx[key])

        result["education"] = entry_parser.education(sections.get("education", []))
        result["qualifications"] = entry_parser.list_section(sections.get("qualifications", []))
        result["experience"] = entry_parser.experience(sections.get("experience", []))
        result["projects"] = entry_parser.projects(sections.get("projects", []))
        result["certifications"] = entry_parser.certifications(sections.get("certifications", []))
        result["languages"] = entry_parser.languages(sections.get("languages", []))

        # FIX (1.3.2): Publications — whole entries
        result["publications"] = entry_parser.whole_line_section(
            sections.get("publications", [])
        )

        for key in ("awards_and_achievements", "volunteer_experience",
                    "interests", "references"):
            result[key] = entry_parser.list_section(sections.get(key, []))

        edu_heading = (section_headings.get("education") or "").casefold()
        if "education" in edu_heading:
            edu_lines = sections.get("education", [])
            if not result["certifications"] and "certification" in edu_heading:
                cert_segments: list[LineHint] = []
                for line in edu_lines:
                    for seg in re.split(r"\s*[•·]\s*", line.text):
                        if re.search(
                            r"\b(certif\w*|CKA|CKS|AWS Certified|Certified|"
                            r"Specialization|Professional|Solutions Architect)\b",
                            seg, re.I,
                        ) and not re.search(
                            r"\b(BS|BA|B\.S|Bachelor|Master|Degree|University|"
                            r"College|CGPA|GPA)\b",
                            seg, re.I,
                        ):
                            cert_segments.append(LineHint(
                                seg, line.page, line.order, line.bold, line.font_size
                            ))
                if cert_segments:
                    result["certifications"] = entry_parser.certifications(cert_segments)

            if not result["languages"] and "languages" in edu_heading:
                lang_segments: list[LineHint] = []
                for line in edu_lines:
                    for seg in re.split(r"\s*[•·]\s*", line.text):
                        if re.search(r"\blanguages?\s*[:\-]", seg, re.I):
                            lang_segments.append(LineHint(
                                seg, line.page, line.order, line.bold, line.font_size
                            ))
                if lang_segments:
                    result["languages"] = entry_parser.languages(lang_segments)

        result["additional_sections"] = {
            heading: {
                "content": self._section_text(body),
                "raw_text": "\n".join(x.text for x in body),
            }
            for heading, body in additional.items()
        }
        for heading in additional:
            md["warnings"].append(
                f"Section '{heading}' not recognized; stored in additional_sections"
            )

        if custom_structured:
            self._merge_custom_ner(result, custom_structured)

        result["total_experience_years"] = HybridMerger.total_experience(result["experience"])
        md["confidence_scores"] = self._confidence(result, section_scores)
        self._warnings(result)
        md["warnings"] = self.rules._dedupe(md["warnings"])
        md["methods_used"] = self.rules._dedupe(md["methods_used"])
        return result

    def _filter_skill_garbage(self, skills: list[str], full_name: Optional[str]) -> list[str]:
        """FIX (1.3.2): Comprehensive skill garbage filter."""
        name_words: set[str] = set()
        if full_name:
            for word in full_name.lower().split():
                if len(word) > 2:
                    name_words.add(word)

        normalized: list[str] = []
        for skill in skills:
            if not skill:
                continue
            s = skill.strip()

            # Drop BERT subword artifacts
            if s.startswith("##"):
                continue

            # Drop too short
            if len(s) < 2:
                continue

            # Dot+space normalization: "Next. js" -> "Next.js"
            s = re.sub(r"\s*\.\s+", ".", s)

            # Paren normalization: "(GitHub Actions)" -> "GitHub Actions"
            if s.startswith("(") and s.endswith(")"):
                s = s[1:-1].strip()
            s = s.strip("()").strip()

            # Collapse internal spaces
            s = re.sub(r"\s+", " ", s).strip()

            if not s:
                continue

            # Blocklist
            if s.lower() in self._SKILL_BLOCKLIST:
                continue

            # Language names
            if s.lower() in self._LANGUAGE_NAMES:
                continue

            # Short skills — only allow if in allowed set
            if len(s) <= 2 and s.lower() not in self._ALLOWED_SHORT_SKILLS:
                continue

            # Person name fragment
            if s.lower() in name_words:
                continue

            normalized.append(s)

        # Dedupe case-insensitively
        seen: dict[str, str] = {}
        result: list[str] = []
        for s in normalized:
            key = s.lower()
            if key not in seen:
                seen[key] = s
                result.append(s)
        return result

    def _merge_custom_ner(self, result: dict[str, Any], custom: dict[str, Any]) -> None:
        pi = result["personal_information"]
        personal = custom.get("personal") or {}

        if personal.get("name") and not pi.get("full_name"):
            pi["full_name"] = personal["name"]
            parts = personal["name"].split()
            pi["first_name"] = parts[0]
            pi["last_name"] = parts[-1] if len(parts) > 1 else None

        if personal.get("email") and not pi.get("emails"):
            pi["emails"] = [personal["email"]]

        if personal.get("phone") and not pi.get("phones"):
            pi["phones"] = [personal["phone"]]

        if personal.get("location") and not (pi.get("location") or {}).get("raw"):
            loc = personal["location"]
            parts = [p.strip() for p in loc.split(",")]
            if len(parts) >= 3:
                pi["location"] = {
                    "city": parts[0], "state": parts[1],
                    "country": parts[-1], "raw": loc,
                }
            elif len(parts) == 2:
                pi["location"] = {
                    "city": parts[0], "state": None,
                    "country": parts[1], "raw": loc,
                }
            else:
                pi["location"] = {"city": loc, "state": None, "country": None, "raw": loc}

        # --- Experience ---
        custom_exps = custom.get("experience") or []
        if custom_exps and not result.get("experience"):
            result["experience"] = [
                self._convert_custom_experience(e) for e in custom_exps
            ]
        elif custom_exps and result.get("experience"):
            for i, cx in enumerate(custom_exps):
                if i < len(result["experience"]):
                    ex = result["experience"][i]
                    if cx.get("title") and not ex.get("job_title"):
                        ex["job_title"] = cx["title"]
                        ex["position"] = cx["title"]
                    if cx.get("company") and not ex.get("company"):
                        # FIX (1.3.2): Strip location from company
                        company = EntryParser._strip_location_from_company(cx["company"])
                        ex["company"] = company
                    if cx.get("location") and not ex.get("location"):
                        ex["location"] = cx["location"]
                    if cx.get("start_date") and not ex.get("start_date"):
                        ex["start_date"] = cx["start_date"]
                    if cx.get("end_date") and not ex.get("end_date"):
                        ex["end_date"] = cx["end_date"]

        # --- Education ---
        custom_edu = custom.get("education") or []
        if custom_edu and not result.get("education"):
            result["education"] = [
                {
                    "degree": e.get("degree"),
                    "field_of_study": e.get("field"),
                    "institution": e.get("institution"),
                    "location": None,
                    "start_date": None,
                    "end_date": None,
                    "date_raw": None,
                    "grade": None,
                    "description": None,
                    "raw_text": " ".join(filter(None, [
                        e.get("degree"), e.get("field"), e.get("institution")
                    ])),
                }
                for e in custom_edu
            ]

        # --- Skills ---
        custom_skills = custom.get("skills") or []
        if custom_skills:
            full_name = pi.get("full_name") or ""
            custom_skills = self._filter_skill_garbage(custom_skills, full_name)

        if custom_skills:
            skills = result.get("skills") or {}
            existing_all = list(skills.get("all_skills") or [])
            existing_keys = {s.casefold() for s in existing_all}
            for s in custom_skills:
                if s.casefold() not in existing_keys:
                    existing_all.append(s)
                    existing_keys.add(s.casefold())
            skills["all_skills"] = self.rules._dedupe(existing_all)

            existing_tech = list(skills.get("technical_skills") or [])
            tech_keys = {s.casefold() for s in existing_tech}
            soft = {s.casefold() for s in (skills.get("soft_skills") or [])}
            tools = {s.casefold() for s in (skills.get("tools_and_technologies") or [])}
            for s in custom_skills:
                key = s.casefold()
                if key not in soft and key not in tech_keys and key not in tools:
                    existing_tech.append(s)
                    tech_keys.add(key)
            skills["technical_skills"] = self.rules._dedupe(existing_tech)
            result["skills"] = skills

        # --- Certifications ---
        custom_certs = custom.get("certifications") or []
        if custom_certs and not result.get("certifications"):
            result["certifications"] = [
                {
                    "name": c, "issuer": None, "issue_date": None,
                    "expiry_date": None, "credential_id": None,
                    "url": None, "raw_text": c,
                }
                for c in custom_certs
            ]

        # --- Extras ---
        extra = result.setdefault("additional_sections", {})
        if custom.get("seniority"):
            extra["seniority"] = {
                "content": custom["seniority"],
                "raw_text": custom["seniority"],
            }
        if custom.get("country"):
            extra["country"] = {
                "content": custom["country"],
                "raw_text": custom["country"],
            }

        # FIX (1.3.2): Override with HybridMerger (custom NER double-counts)
        if custom.get("experience_years") is not None:
            correct = HybridMerger.total_experience(result.get("experience") or [])
            if correct is not None:
                extra["custom_experience_years"] = {
                    "content": str(correct),
                    "raw_text": str(correct),
                }
            else:
                extra["custom_experience_years"] = {
                    "content": str(custom["experience_years"]),
                    "raw_text": str(custom["experience_years"]),
                }
                result["metadata"]["warnings"].append(
                    f"custom_experience_years={custom['experience_years']} may be inaccurate"
                )

    @staticmethod
    def _convert_custom_experience(exp: dict) -> dict:
        start = exp.get("start_date")
        end = exp.get("end_date")
        return {
            "job_title": exp.get("title"),
            "position": exp.get("title"),
            "company": exp.get("company"),
            "location": exp.get("location"),
            "employment_type": None,
            "start_date": start,
            "end_date": end,
            "date_raw": " ".join(filter(None, [start, end])),
            "is_current": (end or "").lower() in {"present", "current", "now"},
            "duration_months": None,
            "responsibilities": [],
            "technologies": [],
            "raw_text": " ".join(filter(None, [exp.get("title"), exp.get("company")])),
        }

    def _extract_headline(self, top: list[LineHint], name: Optional[str]) -> Optional[str]:
        skip_re = re.compile(
            r"@|https?://|www\.|linkedin|github|\+\d{6,}|^\s*\d[\d\s\-()]{6,}",
            re.I,
        )
        name_lower = (name or "").casefold()

        for line in top[:8]:
            text = line.text.strip()
            if not text or len(text) > 100:
                continue
            if skip_re.search(text):
                continue
            if name and text.casefold() == name_lower:
                continue
            if not self.rules.JOB_RE.search(text):
                continue
            candidate = re.sub(
                r"\s*[-—|·]\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}"
                r"(?:\s*,\s*[A-Z][a-z]+)*\s*$",
                "", text,
            ).strip()
            return candidate or text
        return None

    def _extract_identity(self, result, lines, preamble, ner):
        top = list(preamble[:12])
        if not top:
            sizes = sorted(x.font_size for x in lines if x.font_size)
            mf = sizes[len(sizes) // 2] if sizes else 10.0
            top = [
                x for x in lines[:6]
                if not self.detector.classify_heading(x, mf, "preamble", False)[0]
            ]
        top_text = "\n".join(x.text for x in top)
        entities = ner.entities(top_text)
        rejected = re.compile(
            r"\b(?:curriculum vitae|resume|cv|profile|summary|engineer|manager|"
            r"developer|specialist|consultant|director|designer|analyst|address|"
            r"phone|email)\b", re.I,
        )
        candidates = [x for x in entities["PERSON"]
                      if 1 < len(x.split()) <= 5 and not rejected.search(x)]
        for line in top[:6]:
            text = line.text.strip()
            if (
                2 <= len(text.split()) <= 5
                and re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿ' .-]+", text)
                and not rejected.search(text)
                and not self.rules.DEGREE_RE.search(text)
            ):
                candidates.append(text)

        email_user = (result["personal_information"]["emails"][0].split("@")[0]
                      if result["personal_information"]["emails"] else "")

        def score(name: str) -> float:
            words = [x.casefold() for x in re.findall(r"[A-Za-z]+", name)]
            email_score = sum(1 for x in words if len(x) > 2
                              and x in email_user.casefold()) * 0.2
            line_score = 0.2 if any(
                x.text.strip().casefold() == name.casefold() and (x.bold or x.font_size)
                for x in top) else 0.0
            return 0.55 + email_score + line_score

        name = max(self.rules._dedupe(candidates), key=score, default=None)
        pi = result["personal_information"]
        pi["full_name"] = name
        if name:
            parts = name.split()
            pi["first_name"] = parts[0]
            pi["last_name"] = parts[-1] if len(parts) > 1 else None

        pi["headline"] = self._extract_headline(top, name)

        location_raw: Optional[str] = None
        for line in top:
            for m in self._LOC_RE.finditer(line.text):
                city, second, third = m.group(1), m.group(2), m.group(3)
                if third and third.casefold() in self._COUNTRY_HINTS:
                    location_raw = f"{city}, {second}, {third}"
                    break
                if second.casefold() in self._COUNTRY_HINTS:
                    location_raw = f"{city}, {second}"
                    break
                if re.fullmatch(r"[A-Z]{2}", second):
                    location_raw = f"{city}, {second}"
                    break
            if location_raw:
                break

        if not location_raw:
            for line in top:
                for loc in entities["GPE"] + entities["LOC"]:
                    if loc.casefold() in self._TECH_LOCATION_BLACKLIST:
                        continue
                    if name and loc.casefold() == name.casefold():
                        continue
                    if loc in line.text:
                        location_raw = loc
                        break
                if location_raw:
                    break

        if location_raw:
            parts = [p.strip() for p in location_raw.split(",")]
            if len(parts) >= 3:
                pi["location"] = {
                    "city": parts[0], "state": parts[1],
                    "country": parts[-1], "raw": location_raw,
                }
            elif len(parts) == 2:
                if parts[1].casefold() in self._COUNTRY_HINTS:
                    pi["location"] = {
                        "city": parts[0], "state": None,
                        "country": parts[1], "raw": location_raw,
                    }
                else:
                    pi["location"] = {
                        "city": parts[0], "state": parts[1],
                        "country": None, "raw": location_raw,
                    }

    @staticmethod
    def _section_text(lines: Sequence[LineHint]) -> Optional[str]:
        text = "\n".join(re.sub(r"^-\s*", "", x.text) for x in lines).strip()
        return text or None

    @staticmethod
    def _confidence(result, heading_scores):
        pi = result["personal_information"]
        personal = (0.2 + (0.3 if pi["full_name"] else 0)
                    + (0.25 if pi["emails"] else 0) + (0.15 if pi["phones"] else 0))
        return {
            "personal_information": round(min(personal, 1), 2),
            "summary": round(heading_scores.get("summary", 0.35 if result["summary"] else 0), 2),
            "skills": round(max(heading_scores.get("skills", 0),
                                0.65 if result["skills"]["all_skills"] else 0), 2),
            "education": round(max(heading_scores.get("education", 0),
                                   0.55 if result["education"] else 0), 2),
            "experience": round(max(heading_scores.get("experience", 0),
                                    0.55 if result["experience"] else 0), 2),
            "projects": round(max(heading_scores.get("projects", 0),
                                  0.55 if result["projects"] else 0), 2),
            "certifications": round(max(heading_scores.get("certifications", 0),
                                        0.55 if result["certifications"] else 0), 2),
        }

    @staticmethod
    def _warnings(result):
        w = result["metadata"]["warnings"]
        pi = result["personal_information"]
        if not pi["emails"]:
            w.append("No email found")
        if not pi["full_name"]:
            w.append("Candidate name could not be identified confidently")
        if not result["education"]:
            w.append("No structured education entries found")
        if not result["experience"]:
            w.append("No structured work experience entries found")


# ============================================================================
# Public API
# ============================================================================

def parse_cv(file_path: str | Path) -> dict[str, Any]:
    try:
        return CVParser().parse(file_path)
    except Exception as exc:
        LOGGER.exception("Unexpected parser failure")
        result = empty_result(file_path)
        result["metadata"]["errors"].append(f"Unexpected parser error: {exc}")
        return result


# ============================================================================
# FastAPI app + CLI
# ============================================================================

UPLOAD_HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hybrid CV Parser</title><style>
body{font-family:system-ui,sans-serif;max-width:760px;margin:4rem auto;padding:0 1rem;color:#172033}
.card{border:1px solid #d7dce5;border-radius:14px;padding:2rem;box-shadow:0 8px 28px #15213b12}
h1{margin-top:0}input,button{font:inherit}input{display:block;margin:1rem 0;width:100%}
button{background:#2457d6;color:white;border:0;border-radius:8px;padding:.75rem 1rem;cursor:pointer}
small{color:#5d687c}</style></head><body><div class="card"><h1>Hybrid CV Parser</h1>
<p>Upload a PDF or DOCX resume.</p>
<form action="/parse" method="post" enctype="multipart/form-data">
<input type="file" name="file" accept=".pdf,.docx" required>
<button type="submit">Parse CV</button></form></div></body></html>"""


def create_app() -> Any:
    try:
        from fastapi import FastAPI, File, HTTPException, UploadFile  # type: ignore
        from fastapi.responses import HTMLResponse, JSONResponse  # type: ignore
    except ImportError as exc:
        raise RuntimeError("FastAPI mode requires: pip install fastapi uvicorn python-multipart") from exc

    app = FastAPI(title="Hybrid CV Parser", version=VERSION)

    @app.get("/", response_class=HTMLResponse)
    async def upload_page() -> str:
        return UPLOAD_HTML

    @app.get("/parser-info")
    async def parser_info() -> dict[str, Any]:
        return {
            "file": __file__,
            "version": VERSION,
            "has_blacklist": hasattr(CVParser, "_TECH_LOCATION_BLACKLIST"),
            "has_project_splitter": hasattr(EntryParser, "_split_projects"),
            "has_continuation_joiner": hasattr(RuleBasedExtractor, "_join_continuations"),
            "has_custom_ner": "CustomNERExtractor" in globals(),
            "has_skill_filter": hasattr(CVParser, "_filter_skill_garbage"),
            "has_headline_extractor": hasattr(CVParser, "_extract_headline"),
            "has_company_location_strip": hasattr(EntryParser, "_strip_location_from_company"),
            "has_wrapped_bullet_join": hasattr(EntryParser, "_join_wrapped_bullets"),
        }

    @app.post("/parse")
    async def parse_endpoint(file: UploadFile = File(...)) -> Any:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in {".pdf", ".docx"}:
            raise HTTPException(status_code=415, detail="Only PDF and DOCX files are supported")
        max_size = 20 * 1024 * 1024
        content = await file.read(max_size + 1)
        if len(content) > max_size:
            raise HTTPException(status_code=413, detail="File exceeds the 20 MB limit")
        with tempfile.TemporaryDirectory(prefix="cv-parser-") as tmp:
            safe = re.sub(r"[^A-Za-z0-9_.-]", "_", Path(file.filename or f"u{suffix}").name)
            path = Path(tmp) / safe
            path.write_bytes(content)
            parsed = parse_cv(path)
        return JSONResponse(content=parsed,
                            status_code=422 if parsed["metadata"]["errors"] else 200)

    return app


def _write_json(data: dict[str, Any], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _parse_folder(folder: Path, output: Optional[Path]) -> int:
    files = sorted(x for x in folder.rglob("*")
                   if x.is_file() and x.suffix.lower() in {".pdf", ".docx"})
    if not files:
        LOGGER.error("No PDF or DOCX files found in %s", folder)
        return 1
    target = output or folder / "parsed"
    target.mkdir(parents=True, exist_ok=True)
    failures = 0
    for source in files:
        result = parse_cv(source)
        rel = source.relative_to(folder)
        digest = hashlib.sha1(str(rel).encode()).hexdigest()[:8]
        dest = target / rel.parent / f"{source.stem}_{digest}.json"
        _write_json(result, dest)
        print(f"{source} -> {dest}")
        failures += bool(result["metadata"]["errors"])
    return 2 if failures else 0


def build_cli() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Parse PDF/DOCX resumes into structured JSON")
    p.add_argument("path", nargs="?", help="Resume file or folder")
    p.add_argument("--output", "-o", help="Output JSON file or folder")
    p.add_argument("--serve", action="store_true", help="Start the local FastAPI upload interface")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--verbose", "-v", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_cli().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")
    if args.serve:
        try:
            import uvicorn  # type: ignore
            uvicorn.run(create_app(), host=args.host, port=args.port)
            return 0
        except Exception as exc:
            LOGGER.error("Could not start web interface: %s", exc)
            return 2
    if not args.path:
        build_cli().print_help()
        return 1
    source = Path(args.path).expanduser()
    output = Path(args.output).expanduser() if args.output else None
    if source.is_dir():
        return _parse_folder(source, output)
    result = parse_cv(source)
    if output:
        _write_json(result, output)
        print(output)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result["metadata"]["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())