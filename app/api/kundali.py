from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ApiLog, Kundali, Planet
from ..schemas.kundali import KundaliRequest
from ..services.vedika_client import VedikaClient, get_vedika_client

router = APIRouter()


@router.get("/", response_model=dict)
async def get_kundali(
    date_of_birth: str = Query(..., description="DD-MM-YYYY or YYYY-MM-DD"),
    time_of_birth: str = Query(default="00:00:00"),
    place_of_birth: str = Query(...),
    db: Session = Depends(get_db),
):
    """Fetch existing Kundali from table by birth details. Returns 404 if not found."""
    kundali = (
        db.query(Kundali)
        .filter(
            Kundali.date_of_birth == date_of_birth,
            Kundali.time_of_birth == time_of_birth,
            Kundali.place_of_birth == place_of_birth,
        )
        .order_by(Kundali.id.desc())
        .first()
    )
    if not kundali:
        raise HTTPException(status_code=404, detail="Kundali not found")
    lagna = kundali.lagna_chart or {}
    planets_db = db.query(Planet).filter(Planet.kundali_id == kundali.id).all()
    if planets_db:
        planet_list = [
            {"name": p.name, "sign": p.sign, "house": p.house, "degrees": getattr(p, "degrees", None)}
            for p in planets_db
        ]
    else:
        planet_list = lagna.get("planets", lagna.get("planetPositions", [])) or []
    return {
        "user": kundali.name,
        "kundali": {
            "id": kundali.id,
            "lagna_chart": lagna,
            "navamsa_chart": kundali.navamsa_chart or {},
            "planets": planet_list,
            "ascendant": lagna.get("ascendant") if lagna else None,
            "houses": lagna.get("houses", []) if lagna else [],
            "dashas": lagna.get("dashas") if lagna else None,
            "yogas": lagna.get("yogas", []) if lagna else [],
            "birth_details": lagna.get("birth_details") if lagna else None,
        },
    }


@router.post("/", response_model=dict)
async def generate_kundali(
    payload: KundaliRequest,
    db: Session = Depends(get_db),
    vedika: VedikaClient = Depends(get_vedika_client),
):
    """Generate birth chart: uses Vedika API (sandbox or production when API key set)."""
    lagna_chart = {}
    navamsa_chart = {}
    chart_response = None

    # Call Vedika when: sandbox (no key needed) OR api_key set, and place provided
    use_vedika = payload.place_of_birth and (vedika.api_key or getattr(vedika, "_sandbox", False))
    if use_vedika:
        try:
            chart_response = await vedika.get_chart(
                date_of_birth=payload.date_of_birth,
                time_of_birth=payload.time_of_birth or "00:00:00",
                place_of_birth=payload.place_of_birth,
                chart_type="D1",
            )
            lagna_chart = chart_response if isinstance(chart_response, dict) else {}
            log = ApiLog(
                api_type="kundali_chart",
                request_data={"date_of_birth": payload.date_of_birth, "time_of_birth": payload.time_of_birth, "place_of_birth": payload.place_of_birth},
                response_data=chart_response if isinstance(chart_response, dict) else {},
                user_id=payload.user_id,
            )
            db.add(log)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Vedika chart API error: {str(e)}")

    kundali_db = Kundali(
        user_id=payload.user_id,
        name=payload.name,
        date_of_birth=payload.date_of_birth,
        time_of_birth=payload.time_of_birth or "00:00:00",
        place_of_birth=payload.place_of_birth,
        lagna_chart=lagna_chart,
        navamsa_chart=navamsa_chart,
    )
    db.add(kundali_db)
    db.commit()
    db.refresh(kundali_db)

    planets = lagna_chart.get("planets", lagna_chart.get("planetPositions", [])) if lagna_chart else []
    # Save planets to Planet table for structured query
    for p in planets:
        if isinstance(p, dict) and p.get("name"):
            try:
                house_val = p.get("house")
                degree_val = p.get("degree")
                planet_row = Planet(
                    kundali_id=kundali_db.id,
                    name=str(p.get("name", "")),
                    sign=str(p.get("sign", "")) if p.get("sign") else None,
                    house=int(house_val) if house_val is not None else None,
                    degrees=float(degree_val) if degree_val is not None else None,
                )
                db.add(planet_row)
            except (TypeError, ValueError):
                pass
    db.commit()

    return {
        "user": payload.name,
        "kundali": {
            "lagna_chart": lagna_chart,
            "navamsa_chart": navamsa_chart,
            "planets": planets,
            "ascendant": lagna_chart.get("ascendant") if lagna_chart else None,
            "houses": lagna_chart.get("houses", []) if lagna_chart else [],
            "dashas": lagna_chart.get("dashas") if lagna_chart else None,
            "yogas": lagna_chart.get("yogas", []) if lagna_chart else [],
            "birth_details": lagna_chart.get("birth_details") if lagna_chart else None,
        },
    }
