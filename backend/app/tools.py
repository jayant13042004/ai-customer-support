from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .db import one
from .rules import eligibility

Intent = Literal[
    "order_status",
    "refund",
    "cancellation",
    "product_question",
    "account_issue",
    "other",
]
Priority = Literal["low", "medium", "high"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Empty(Strict):
    pass


class OrderArg(Strict):
    order_id: str = Field(pattern=r"^ORD-\d{4}$")


class Customer(Strict):
    name: str


class Order(Strict):
    status: str
    product: str


class Decision(Strict):
    reason: Literal[
        "eligible",
        "already_refunded",
        "not_delivered",
        "missing_date",
        "outside_window",
    ]


class TicketArg(Strict):
    category: Intent
    priority: Priority
    summary: str = Field(min_length=1, max_length=500)


class Ticket(Strict):
    id: int
    status: Literal["open", "reviewing", "closed"]


class Tools:
    def __init__(self, conn, customer: int, conversation: UUID, events: list):
        self.conn, self.customer, self.conversation, self.events = (
            conn,
            customer,
            conversation,
            events,
        )

    def call(self, name, **args):
        event = {"tool": name, "result": "denied"}
        self.events.append(event)
        match name:
            case "lookup_customer":
                Empty(**args)
                out = Customer(
                    **one(
                        self.conn,
                        "select name from customers where id=:i",
                        i=self.customer,
                    )
                )
            case "lookup_order" | "check_refund_eligibility":
                a = OrderArg(**args)
                row = one(
                    self.conn,
                    """select o.status,p.name product,o.delivered,o.refunded,current_date today
                from orders o join order_items i on i.order_id=o.id join products p on p.id=i.product
                where o.customer=:c and o.id=:i""",
                    c=self.customer,
                    i=a.order_id,
                )
                if not row:
                    return None
                product = row.pop("product")
                out = (
                    Order(status=row["status"], product=product)
                    if name == "lookup_order"
                    else Decision(reason=eligibility(**row))
                )
            case "create_support_ticket":
                a = TicketArg(**args)
                out = Ticket(
                    **one(
                        self.conn,
                        """insert into tickets(conversation,category,priority,summary)
                select id,:category,:priority,:summary from conversations where id=:cid
                on conflict(conversation,category) where status <> 'closed'
                do update set summary=excluded.summary,priority=case when tickets.priority='high' then 'high' else excluded.priority end returning id,status""",
                        cid=self.conversation,
                        **a.model_dump(),
                    )
                )
            case _:
                raise ValueError("Tool not allowed")
        event["result"] = "ok"
        event["output"] = out.model_dump()
        return out
