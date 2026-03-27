from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Any, List
from titan_core.app.db.session import get_db
from titan_core.app.db.models import Client, MetricLog
from titan_core.app.schemas.dtos import (
    ConnectManualRequest, ConnectManualResponse,
    BrainConsultRequest, BrainConsultResponse,
    AgencyStatusResponse, ClientHealth
)
from titan_core.app.services.black_ops.scraper import ShadowLogin
from titan_core.app.services.neural.brain import TitanBrain

router = APIRouter()

# Initialize services (Singleton pattern preferred in real app, instantiating here for simplicity)
brain = TitanBrain()

@router.post("/connect/manual", response_model=ConnectManualResponse)
async def connect_manual(
    request: ConnectManualRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Triggers ShadowLogin to manually connect and scrape data.
    """
    scraper = ShadowLogin()

    # We attempt login
    success = await scraper.login_with_creds(request.username, request.password)

    if not success:
        await scraper.close()
        raise HTTPException(status_code=401, detail="Shadow Login Failed. Check credentials or 2FA.")

    # Scrape Insights (could be backgrounded, but user might want immediate feedback or we await it)
    # The prompt implies "triggers ShadowLogin".

    try:
        insights = await scraper.scrape_insights()

        # Save to DB if client_id is provided
        if request.client_id:
            # Check if client exists
            stmt = select(Client).where(Client.id == request.client_id)
            result = await db.execute(stmt)
            client = result.scalar_one_or_none()

            if client:
                metric = MetricLog(
                    client_id=client.id,
                    reach=insights.get("reach", 0),
                    spend=insights.get("spend", 0.0),
                    roi=0.0 # Calculate based on revenue/spend
                )
                # ROI Calc
                revenue = insights.get("revenue", 0.0)
                if metric.spend > 0:
                    metric.roi = (revenue - metric.spend) / metric.spend

                db.add(metric)
                await db.commit()

    except Exception as e:
        await scraper.close()
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")

    await scraper.close()

    return ConnectManualResponse(
        status="success",
        message="Connected and scraped successfully.",
        data=insights
    )

@router.post("/brain/consult", response_model=BrainConsultResponse)
async def brain_consult(
    request: BrainConsultRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Routes text to TitanBrain.
    """
    try:
        result = await brain.consult(request.query, db, request.client_id)
        return BrainConsultResponse(
            response=result["response"],
            sources=result["sources"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Brain failure: {str(e)}")

@router.get("/agency/status", response_model=AgencyStatusResponse)
async def agency_status(db: AsyncSession = Depends(get_db)):
    """
    Returns a massive JSON of all client health scores.
    """
    stmt = select(Client)
    result = await db.execute(stmt)
    clients = result.scalars().all()

    client_healths = []
    total_health = 0.0

    for client in clients:
        # Fetch latest metric
        stmt_metric = select(MetricLog).where(MetricLog.client_id == client.id).order_by(MetricLog.date.desc()).limit(1)
        res_metric = await db.execute(stmt_metric)
        metric = res_metric.scalar_one_or_none()

        health_score = 0.0
        # Simple health algo
        if metric:
            if metric.roi > 2.0: health_score = 90.0
            elif metric.roi > 1.0: health_score = 70.0
            else: health_score = 40.0

        client_healths.append(ClientHealth(
            client_id=client.id,
            name=client.name,
            health_score=health_score,
            last_metric_date=metric.date if metric else None,
            recent_roi=metric.roi if metric else None
        ))
        total_health += health_score

    avg_health = total_health / len(clients) if clients else 0.0

    return AgencyStatusResponse(
        clients=client_healths,
        total_clients=len(clients),
        global_health=avg_health
    )
