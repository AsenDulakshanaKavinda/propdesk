from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from server.core.dependencies import CurrentUser, get_current_user, get_tickets_repo
from server.store.repos.tickets_logs_repo import TicketCreate, TicketsRepository


tenant_route = APIRouter()



@tenant_route.post("/report-issue")
async def create_ticket(
    payload: TicketCreate,
    current_user: CurrentUser = Depends(get_current_user),
    ticket_repo: TicketsRepository = Depends(get_tickets_repo),
):
    try:
        data = await ticket_repo.create_new_ticket(
            payload, current_user
        )
        return {"data": data.ticket_id}
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))


@tenant_route.get("/my-tickets")
async def active_ticket(
    current_user: CurrentUser = Depends(get_current_user),
    ticket_repo: TicketsRepository = Depends(get_tickets_repo),
):
    try:
        result = await ticket_repo.get_all_tickets(current_user)
        return {"data": result}
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    

