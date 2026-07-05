import re
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]

class AssetInput(BaseModel):
    serial_number: str
    model: str
    stock_available: int
    status: str

class AllocationInput(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int
    start_date: str
    duration_months: int

@app.post("/assets", status_code=201)
def add_asset(data: AssetInput):
    if any(a['serial_number'] == data.serial_number for a in assets):
        raise HTTPException(status_code=400, detail="Serial number đã tồn tại")
    
    if not (2 <= len(data.model.strip()) <= 255):
        raise HTTPException(status_code=400, detail="Model phải từ 2 đến 255 ký tự")
    
    if data.stock_available < 0:
        raise HTTPException(status_code=400, detail="Stock available phải >= 0")
    
    if data.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")

    new_asset = {
        "id": len(assets) + 1 if assets else 1,
        "serial_number": data.serial_number,
        "model": data.model.strip(),
        "stock_available": data.stock_available,
        "status": data.status
    }
    assets.append(new_asset)
    return new_asset

@app.get("/assets")
def get_assets(keyword: str = "", status: Optional[str] = None, min_stock: Optional[int] = None):
    result = assets
    
    if keyword:
        keyword = keyword.lower()
        result = [a for a in result if keyword in a['serial_number'].lower() or keyword in a['model'].lower()]
    
    if status:
        result = [a for a in result if a['status'] == status]
    
    if min_stock is not None:
        result = [a for a in result if a['stock_available'] >= min_stock]

    return result

@app.get("/assets/{asset_id}")
def get_asset_by_id(asset_id: int):
    asset = next((a for a in assets if a['id'] == asset_id), None)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset

@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, data: AssetInput):
    asset = next((a for a in assets if a['id'] == asset_id), None)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    if data.serial_number != asset['serial_number'] and any(a['serial_number'] == data.serial_number for a in assets):
        raise HTTPException(status_code=400, detail="Serial number đã tồn tại")
    if not (2 <= len(data.model.strip()) <= 255):
        raise HTTPException(status_code=400, detail="Model phải từ 2 đến 255 ký tự")
    if data.stock_available < 0:
        raise HTTPException(status_code=400, detail="Stock available phải >= 0")
    if data.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")
    
    asset["serial_number"] = data.serial_number
    asset["model"] = data.model.strip()
    asset["stock_available"] = data.stock_available
    asset["status"] = data.status
    
    return asset

@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):
    global assets
    asset = next((a for a in assets if a['id'] == asset_id), None)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    assets = [a for a in assets if a['id'] != asset_id]
    return {"message": "Xóa thành công"}

@app.post("/allocations", status_code=201)
def add_allocation(data: AllocationInput):
    asset = next((a for a in assets if a['id'] == data.asset_id), None)
    
    if not asset:
        raise HTTPException(status_code=400, detail="Asset ID không tồn tại")
    
    if asset['status'] != "READY":
        raise HTTPException(status_code=400, detail="Thiết bị không ở trạng thái READY")
    
    if data.allocated_quantity <= 0:
        raise HTTPException(status_code=400, detail="Số lượng cấp phát phải > 0")
    
    if data.allocated_quantity > asset['stock_available']:
        raise HTTPException(status_code=400, detail="Số lượng cấp phát vượt quá tồn kho")
    
    email_regex = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    if not re.match(email_regex, data.employee_email):
        raise HTTPException(status_code=400, detail="Email không hợp lệ")
    
    if not (1 <= data.duration_months <= 12):
        raise HTTPException(status_code=400, detail="Thời gian mượn phải từ 1 đến 12 tháng")

    asset['stock_available'] -= data.allocated_quantity

    new_allocation = {
        "id": len(allocations) + 1 if allocations else 1,
        "asset_id": data.asset_id,
        "employee_email": data.employee_email,
        "allocated_quantity": data.allocated_quantity,
        "start_date": data.start_date,
        "duration_months": data.duration_months
    }
    allocations.append(new_allocation)
    
    return new_allocation

@app.get("/allocations")
def get_allocations():
    return allocations