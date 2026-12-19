import os
import hmac
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from supabase import create_client

app = FastAPI()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
API_SECRET = os.getenv("API_SECRET")

if not all([SUPABASE_URL, SUPABASE_KEY, API_SECRET]):
    raise RuntimeError("Variáveis de ambiente não configuradas.")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


def check_secret(secret):
    if not secret or not hmac.compare_digest(secret, API_SECRET):
        raise HTTPException(status_code=401, detail="Acesso não autorizado")


class Player(BaseModel):
    city_id: str
    roblox_user_id: int
    roblox_username: str
    verification_code: str


@app.get("/health")
def health():
    return {"status": "online"}


@app.post("/register")
def register(
    player: Player,
    x_api_secret: str = Header(None)
):
    check_secret(x_api_secret)

    existing = (
        supabase.table("players")
        .select("city_id, roblox_user_id")
        .eq("city_id", player.city_id)
        .execute()
    )

    if existing.data:
        if existing.data[0]["roblox_user_id"] != player.roblox_user_id:
            raise HTTPException(
                status_code=409,
                detail="ID já pertence a outro jogador"
            )

    else:
        supabase.table("players").insert({
            "city_id": player.city_id,
            "roblox_user_id": player.roblox_user_id,
            "roblox_username": player.roblox_username,
            "verification_code": player.verification_code,
            "authorized": False
        }).execute()

    return {"success": True, "message": "Jogador registrado"}


@app.get("/status/{city_id}")
def status(
    city_id: str,
    x_api_secret: str = Header(None)
):
    check_secret(x_api_secret)

    result = (
        supabase.table("players")
        .select("city_id, authorized")
        .eq("city_id", city_id)
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="Jogador não encontrado")

    return {
        "city_id": city_id,
        "authorized": result.data[0]["authorized"]
    }
