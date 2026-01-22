from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import date

@dataclass
class Link:
    url: str
    title: str
    text: str

    def to_dict(self):
        return {
            "url": self.url,
            "title": self.title,
            "text": self.text
        }


@dataclass
class Subsection:
    title: str
    description: Optional[str] = None
    fecha_actualizacion: Optional[date] = None
    link: Optional[Link] = None

    def to_dict(self):
        return {
            "title": self.title,
            "description": self.description,
            "fecha_actualizacion": self.fecha_actualizacion,
            "link": self.link.to_dict() if self.link else None
        }


@dataclass
class Section:
    name: str
    subsections: List[Subsection] = field(default_factory=list)

    def to_dict(self):
        return {
            "name": self.name,
            "subsections": [s.to_dict() for s in self.subsections]
        }


@dataclass
class Annex:
    asset_id: Optional[str]
    title: Optional[str]
    type: Optional[str]
    text: Optional[str] = None
    links: List[Dict[str, str]] = field(default_factory=list)
    meta: Optional[str] = None
    published_date: Optional[date] = None
    scraped_at: Optional[str] = None
    sections: List[Section] = field(default_factory=list)

    def to_dict(self):
        return {
            "asset_id": self.asset_id,
            "title": self.title,
            "type": self.type,
            "text": self.text,
            "links": self.links,
            "meta": self.meta,
            "published_date": self.published_date,
            "scraped_at": self.scraped_at,
            "sections": [section.to_dict() for section in self.sections]
        }
