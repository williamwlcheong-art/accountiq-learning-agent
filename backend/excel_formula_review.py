"""Inspect saved Excel formula results without evaluating formulas or macros."""

import posixpath
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile


_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PACKAGE = "http://schemas.openxmlformats.org/package/2006/relationships"


def scan_excel_formula_cache(filepath: str) -> dict:
    """Find unusable formula caches and workbooks marked uncalculated."""
    cells = []
    count = 0
    with ZipFile(filepath) as archive:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        calculation = workbook.find(f"{{{_MAIN}}}calcPr")
        cache_warning = None
        if calculation is not None:
            if calculation.get("calcCompleted", "").lower() in {"0", "false"}:
                cache_warning = "workbook calculation incomplete"
            elif calculation.get("calcMode") == "manual":
                cache_warning = "workbook uses manual calculation"
        relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {rel.attrib["Id"]: rel.attrib["Target"] for rel in relationships
                   if rel.tag == f"{{{_PACKAGE}}}Relationship" and rel.attrib.get("TargetMode") != "External"}
        for sheet in workbook.findall(f"{{{_MAIN}}}sheets/{{{_MAIN}}}sheet"):
            target = targets.get(sheet.attrib.get(f"{{{_REL}}}id"), "")
            if not target:
                continue
            member = posixpath.normpath(target.lstrip("/") if target.startswith("/") else posixpath.join("xl", target))
            if not member.startswith("xl/worksheets/") or not member.endswith(".xml"):
                continue
            with archive.open(member) as source:
                for _, element in ET.iterparse(source, events=("end",)):
                    if element.tag == f"{{{_MAIN}}}c":
                        formula = element.find(f"{{{_MAIN}}}f")
                        value = element.find(f"{{{_MAIN}}}v")
                        if formula is not None and (cache_warning or element.attrib.get("t") == "e" or value is None or not (value.text or "").strip()):
                            count += 1
                            address = element.attrib.get("r", "")
                            if len(cells) < 12 and re.fullmatch(r"[A-Z]{1,3}[1-9]\d{0,6}", address):
                                reason = ("Excel error" if element.attrib.get("t") == "e" else
                                          "no saved result" if value is None or not (value.text or "").strip() else cache_warning)
                                cells.append({"sheet": sheet.attrib.get("name", "Worksheet")[:100], "cell": address,
                                              "reason": reason})
                        element.clear()
                    elif element.tag == f"{{{_MAIN}}}row":
                        element.clear()
    return {"count": count, "cells": cells}
