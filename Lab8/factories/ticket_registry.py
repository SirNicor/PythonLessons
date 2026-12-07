# factories/ticket_registry.py
from models.entities import RegularTicket, StudentTicket, Ticket, VipTicket
from models.enums import TicketKind, parse_kind

TICKET_TYPES = {
    TicketKind.REGULAR: RegularTicket,
    TicketKind.VIP: VipTicket,
    TicketKind.STUDENT: StudentTicket,
}


def resolve_type(kind):
    return TICKET_TYPES[parse_kind(kind)]


def register_type(kind, ticket_type):
    TICKET_TYPES[kind] = ticket_type