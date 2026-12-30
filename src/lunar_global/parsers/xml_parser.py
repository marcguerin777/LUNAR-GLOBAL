"""Parseur pour les fichiers XML."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog
from lxml import etree

logger = structlog.get_logger()


class XMLParser:
    """Parseur de fichiers XML."""
    
    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)
        self.logger = logger.bind(parser="XMLParser", file=str(self.file_path))
    
    def parse(self) -> dict[str, Any]:
        """Parse le fichier XML.
        
        Returns:
            Dictionnaire avec les données et métadonnées
        """
        try:
            tree = etree.parse(str(self.file_path))
            root = tree.getroot()
            
            return {
                "success": True,
                "format": "xml",
                "root_tag": root.tag,
                "root_attributes": dict(root.attrib),
                "data": self._element_to_dict(root),
                "metadata": {
                    "file_path": str(self.file_path),
                    "file_size": self.file_path.stat().st_size,
                    "namespaces": root.nsmap,
                },
            }
        except etree.XMLSyntaxError as e:
            self.logger.error("XML syntax error", error=str(e))
            return {
                "success": False,
                "error": f"XML syntax error: {str(e)}",
                "format": "xml",
            }
        except Exception as e:
            self.logger.error("XML parsing failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "format": "xml",
            }
    
    def _element_to_dict(self, element: etree._Element) -> dict[str, Any]:
        """Convertit un élément XML en dictionnaire."""
        result = {}
        
        # Attributs
        if element.attrib:
            result["@attributes"] = dict(element.attrib)
        
        # Enfants
        children = list(element)
        if children:
            child_dict = {}
            for child in children:
                child_data = self._element_to_dict(child)
                if child.tag in child_dict:
                    # Plusieurs enfants avec le même tag -> liste
                    if not isinstance(child_dict[child.tag], list):
                        child_dict[child.tag] = [child_dict[child.tag]]
                    child_dict[child.tag].append(child_data)
                else:
                    child_dict[child.tag] = child_data
            result.update(child_dict)
        
        # Texte
        if element.text and element.text.strip():
            if result:
                result["#text"] = element.text.strip()
            else:
                return element.text.strip()
        
        return result if result else (element.text.strip() if element.text else {})
    
    def get_namespaces(self) -> dict[str, str]:
        """Récupère les namespaces XML.
        
        Returns:
            Dictionnaire des namespaces
        """
        try:
            tree = etree.parse(str(self.file_path))
            return tree.getroot().nsmap
        except Exception:
            return {}
    
    def xpath(self, query: str, namespaces: dict[str, str] | None = None) -> list[Any]:
        """Exécute une requête XPath.
        
        Args:
            query: Requête XPath
            namespaces: Namespaces à utiliser
        
        Returns:
            Liste des éléments trouvés
        """
        try:
            tree = etree.parse(str(self.file_path))
            return tree.xpath(query, namespaces=namespaces or {})
        except Exception as e:
            self.logger.error("XPath query failed", query=query, error=str(e))
            return []
