from typing import List, Optional
from pydantic import BaseModel, HttpUrl


class SourceMetadata(BaseModel):
    doi: str
    title: str
    abstract: str
    publicationDate: str
    journal: str
    keywords: List[str]
    sourceUrl: HttpUrl


class Authorship(BaseModel):
    name: str
    institution: str
    orcid: Optional[str]


class KnowledgeGraphEntity(BaseModel):
    id: str
    name: str
    label: str


class KnowledgeGraphRelation(BaseModel):
    source_id: str
    target_id: str
    type: str
    context: str


class KnowledgeGraph(BaseModel):
    entities: List[KnowledgeGraphEntity]
    relations: List[KnowledgeGraphRelation]


class ProcessingInfo(BaseModel):
    pdf_filename: str
    extraction_timestamp: str
    ai_model_version: str


class ResearchPaper(BaseModel):
    source_metadata: SourceMetadata
    authorship: List[Authorship]
    knowledge_graph: KnowledgeGraph
    processing_info: ProcessingInfo
