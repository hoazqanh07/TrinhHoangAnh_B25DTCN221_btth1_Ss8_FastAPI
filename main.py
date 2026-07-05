from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import date

app = FastAPI(title="Logistics API")
carriers = [
    {
        "id": 1,
        "code": "GHN",
        "name": "Giao Hang Nhanh",
        "max_weight_capacity": 5000,
        "status": "ACTIVE",
    },
    {
        "id": 2,
        "code": "GHTK",
        "name": "Giao Hang Tiet Kiem",
        "max_weight_capacity": 3000,
        "status": "ACTIVE",
    },
    {
        "id": 3,
        "code": "VTP",
        "name": "Viettel Post",
        "max_weight_capacity": 10000,
        "status": "SUSPENDED",
    },
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING",
    }
]
class CarrierCreate(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: Literal["ACTIVE", "INACTIVE", "SUSPENDED"]

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: date
    shift: Literal["MORNING", "AFTERNOON", "NIGHT"]

@app.post("/carriers")
def create_carrier(carrier: CarrierCreate):
    for c in carriers:
        if c["code"].lower() == carrier.code.lower():
            raise HTTPException(status_code=400, detail="Carrier code already exists")
    new_carrier = carrier.model_dump()
    new_carrier["id"] = len(carriers) + 1
    carriers.append(new_carrier)
    return {"message": "Carrier created successfully", "data": new_carrier}

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    min_weight: Optional[int] = Query(None)
):
    result = carriers

    if keyword:
        keyword = keyword.lower()
        result = [
            c for c in result
            if keyword in c["code"].lower()
            or keyword in c["name"].lower()
        ]

    if status:
        result = [
            c for c in result
            if c["status"] == status
        ]

    if min_weight is not None:
        result = [
            c for c in result
            if c["max_weight_capacity"] >= min_weight
        ]
    return result

@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    for carrier in carriers:
        if carrier["id"] == carrier_id:
            return carrier
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier: CarrierCreate):
    for index, item in enumerate(carriers):

        if item["id"] == carrier_id:

            for c in carriers:
                if (
                    c["id"] != carrier_id
                    and c["code"].lower() == carrier.code.lower()
                ):
                    raise HTTPException(status_code=400, detail="Carrier code already exists")
            updated = carrier.model_dump()
            updated["id"] = carrier_id
            carriers[index] = updated
            return {"message": "Carrier updated successfully", "data": updated}
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    for index, carrier in enumerate(carriers):
        if carrier["id"] == carrier_id:
            carriers.pop(index)
            return {"message": "Carrier deleted successfully"}
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.post("/shipments")
def create_shipment(shipment: ShipmentCreate):
    carrier = None
    for c in carriers:
        if c["id"] == shipment.carrier_id:
            carrier = c
            break

    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    if carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Carrier is not active")
    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Shipment weight exceeds carrier capacity")

    for s in shipments:
        if (
            s["carrier_id"] == shipment.carrier_id
            and s["dispatch_date"] == str(shipment.dispatch_date)
            and s["shift"] == shipment.shift
        ):
            raise HTTPException(status_code=400, detail="Carrier already has a shipment in this date and shift")

    new_shipment = shipment.model_dump()
    new_shipment["dispatch_date"] = str(new_shipment["dispatch_date"])
    new_shipment["id"] = len(shipments) + 1
    shipments.append(new_shipment)
    return {"message": "Shipment created successfully", "data": new_shipment}

@app.get("/shipments")
def get_shipments():
    return shipments