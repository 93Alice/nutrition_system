from fastapi import APIRouter

from app.api.contract import build_contract_payload

router = APIRouter(prefix="/api", tags=["contract"])


@router.get("/contract")
def get_contract() -> dict:
    return build_contract_payload()