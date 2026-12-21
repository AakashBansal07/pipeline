"""Tally XML parser and idempotent importer."""
import hashlib
import xml.etree.ElementTree as ET
from decimal import Decimal
from .validators import money, tally_date, validate_balance

def _text(node, tag, default=""):
    found = node.find(".//" + tag)
    return found.text.strip() if found is not None and found.text else default

def parse_vouchers(xml_bytes: bytes):
    root = ET.fromstring(xml_bytes)
    for voucher in root.findall(".//VOUCHER"):
        lines=[]
        for entry in voucher.findall(".//ALLLEDGERENTRIES.LIST"):
            amount=money(_text(entry,"AMOUNT")); positive=_text(entry,"ISDEEMEDPOSITIVE").lower()=="yes"
            allocation=entry.find(".//COSTCENTREALLOCATIONS.LIST")
            cost_centre=_text(entry,"COSTCENTRE") or (_text(allocation,"NAME") if allocation is not None else "")
            lines.append({"ledger":_text(entry,"LEDGERNAME"), "segment":cost_centre,
              "debit": abs(amount) if positive else Decimal("0"), "credit": abs(amount) if not positive else Decimal("0")})
        yield {"guid":_text(voucher,"GUID"), "number":_text(voucher,"VOUCHERNUMBER"), "type":voucher.attrib.get("VCHTYPE","Journal"), "date":tally_date(_text(voucher,"DATE")), "party":_text(voucher,"PARTYLEDGERNAME"), "lines":lines, "raw":ET.tostring(voucher,encoding="unicode")}

def ingest(xml_bytes, filename, db, models):
    run=models.IngestionRun(file_name=filename,file_sha256=hashlib.sha256(xml_bytes).hexdigest()); db.add(run); db.flush()
    try: records=list(parse_vouchers(xml_bytes))
    except Exception as exc:
        db.add(models.RejectedRecord(run_id=run.id,tally_guid=None,reason_code=str(exc),reason_text="Malformed XML",raw_xml=xml_bytes.decode(errors="replace"))); run.rows_rejected=1; db.commit(); return run
    run.rows_parsed=len(records)
    for item in records:
        try:
            validate_balance(item["lines"])
            for line in item["lines"]:
                if line["segment"] and not db.get(models.Segment, line["segment"]):
                    raise ValueError("UNMAPPED_COST_CENTRE")
            if db.query(models.Voucher).filter_by(tally_guid=item["guid"]).first(): run.rows_skipped+=1; continue
            v=models.Voucher(tally_guid=item["guid"],voucher_num=item["number"],voucher_type=item["type"],entry_date=item["date"],party_ledger=item["party"],run_id=run.id)
            for line in item["lines"]: v.lines.append(models.VoucherLine(ledger_name=line["ledger"],segment_id=line["segment"] or None,debit=line["debit"],credit=line["credit"]))
            db.add(v); run.rows_inserted+=1
        except ValueError as exc:
            db.add(models.RejectedRecord(run_id=run.id,tally_guid=item.get("guid"),reason_code=str(exc),reason_text="Voucher validation failed",raw_xml=item.get("raw",""))); run.rows_rejected+=1
    db.commit(); return run
