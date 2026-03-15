"""Kundali matching - UAT: sandbox/kundali/match. Production: guna-milan, nakshatra-porutham, ashtakoot-match."""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ApiLog, CompatibilityReport, KundaliMatchingResult
from ..services.vedika_client import VedikaClient, get_vedika_client
from ..schemas.vedika import MatchingRequest

router = APIRouter()

# UAT: POST https://api.vedika.io/sandbox/kundali/match
# Production: POST v2/astrology/guna-milan, v2/astrology/nakshatra-porutham, v2/astrology/ashtakoot-match


def _to_vedika_person(p):
    """Build payload for Vedika: dateOfBirth, timeOfBirth, placeOfBirth."""
    return {
        "dateOfBirth": p.date_of_birth,
        "timeOfBirth": p.time_of_birth,
        "placeOfBirth": p.place_of_birth,
    }


def _extract_guna_score(data):
    """Extract numeric guna score from any of the result dicts."""
    if not isinstance(data, dict):
        return None
    score = data.get("gunaMilan", data.get("gunaScore", data.get("score")))
    if score is not None and isinstance(score, (int, float)):
        return float(score)
    if isinstance(score, dict):
        return score.get("total") or score.get("score")
    return None


@router.post("/", response_model=dict)
async def matching(
    payload: MatchingRequest,
    db: Session = Depends(get_db),
    client: VedikaClient = Depends(get_vedika_client),
):
    """Kundali matching. UAT: single sandbox/kundali/match. Production: all three v2 endpoints, saved to DB."""
    if not client.api_key and not getattr(client, "_sandbox", False):
        raise HTTPException(
            status_code=400,
            detail="VEDIKA_API_KEY required for production. Set VEDIKA_USE_SANDBOX=true for UAT.",
        )

    p1 = _to_vedika_person(payload.person1)
    p2 = _to_vedika_person(payload.person2)

    result = {}
    guna_milan_data = None
    nakshatra_porutham_data = None
    ashtakoot_match_data = None

    if getattr(client, "_sandbox", False):
        try:
            result = await client.compatibility(person1=p1, person2=p2)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Vedika compatibility error: {str(e)}")
        result["source"] = "vedika_sandbox"
    else:
        # Production: call all three endpoints
        try:
            guna_milan_data = await client.guna_milan(p1, p2)
            nakshatra_porutham_data = await client.nakshatra_porutham(p1, p2)
            ashtakoot_match_data = await client.ashtakoot_match(p1, p2)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Vedika matching error: {str(e)}")
        result = {
            "guna_milan": guna_milan_data,
            "nakshatra_porutham": nakshatra_porutham_data,
            "ashtakoot_match": ashtakoot_match_data,
            "source": "vedika_production",
        }
        result["gunaMilan"] = _extract_guna_score(guna_milan_data) or _extract_guna_score(ashtakoot_match_data)
        result["report"] = result.get("report") or (str(guna_milan_data) if guna_milan_data else "")

    # Save to kundali_matching_results (all modes)
    try:
        row = KundaliMatchingResult(
            male_kundli_id=payload.male_kundli_id,
            female_kundli_id=payload.female_kundli_id,
            guna_milan_data=guna_milan_data or result.get("guna_milan"),
            nakshatra_porutham_data=nakshatra_porutham_data or result.get("nakshatra_porutham"),
            ashtakoot_match_data=ashtakoot_match_data or result.get("ashtakoot_match"),
            combined_data=result,
            guna_score=_extract_guna_score(result) or result.get("gunaMilan"),
            source=result.get("source", "vedika_sandbox"),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        result["matching_result_id"] = row.id
    except Exception:
        db.rollback()

    # Legacy: save to compatibility_reports when kundli ids provided
    if payload.male_kundli_id and payload.female_kundli_id:
        guna_score = _extract_guna_score(result) or result.get("gunaMilan")
        report_text = result.get("report", result.get("description", str(result)))
        try:
            report = CompatibilityReport(
                male_kundli_id=payload.male_kundli_id,
                female_kundli_id=payload.female_kundli_id,
                guna_score=float(guna_score) if guna_score is not None else None,
                report_text=report_text if isinstance(report_text, str) else str(report_text),
                guna_milan_data=guna_milan_data or result.get("guna_milan"),
                nakshatra_porutham_data=nakshatra_porutham_data or result.get("nakshatra_porutham"),
                ashtakoot_match_data=ashtakoot_match_data or result.get("ashtakoot_match"),
            )
            db.add(report)
            db.commit()
            db.refresh(report)
            result["report_id"] = report.id
        except Exception:
            db.rollback()

    log = ApiLog(
        api_type="matching",
        request_data={"person1": payload.person1.model_dump(), "person2": payload.person2.model_dump()},
        response_data=result,
    )
    db.add(log)
    db.commit()

    return result
