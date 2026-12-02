import logging

import oracledb
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from app.classifier import TicketClassifier
from app.repository import TicketRepository
from app.schemas import TicketCreate, TicketOut

logger = logging.getLogger("ticket_assistant")

app = FastAPI(title="Support Ticket Assistant", version="0.1.0")

classifier = TicketClassifier()  # loaded once, when the server starts
repository = TicketRepository()


@app.exception_handler(oracledb.DatabaseError)
async def database_error_handler(request, exc):
    logger.error("Database error: %s", exc)
    return JSONResponse(
        status_code=503,
        content={"detail": "Database error. Please try again later."},
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/tickets", response_model=TicketOut, status_code=201)
def create_ticket(ticket: TicketCreate):
    queue, confidence = classifier.predict(ticket.subject, ticket.body)
    ticket_id = repository.add_ticket(
        ticket.subject, ticket.body, queue, round(confidence, 4)
    )
    return repository.get_ticket(ticket_id)


@app.get("/tickets", response_model=list[TicketOut])
def list_tickets(limit: int = Query(20, ge=1, le=100)):
    return repository.list_tickets(limit)


@app.get("/tickets/{ticket_id}", response_model=TicketOut)
def read_ticket(ticket_id: int):
    ticket = repository.get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket
