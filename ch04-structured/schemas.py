"""Pydantic schemas used by extract.py.

Each schema models the shape of the JSON we want Gemini to return. Because
we hand these classes directly to the SDK as `response_schema`, the model
is constrained to return JSON that parses back into these types.
"""

from typing import Optional, List
from pydantic import BaseModel, Field


class Address(BaseModel):
    street: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None


class Contact(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    title: Optional[str] = None
    company: Optional[str] = None
    address: Optional[Address] = None


class Event(BaseModel):
    title: str
    start: Optional[str] = Field(
        default=None,
        description="ISO 8601 start time if present in the text.",
    )
    end: Optional[str] = Field(
        default=None,
        description="ISO 8601 end time if present in the text.",
    )
    location: Optional[str] = None
    description: Optional[str] = None


class LineItem(BaseModel):
    description: str
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    total: Optional[float] = None


class Invoice(BaseModel):
    invoice_number: Optional[str] = None
    vendor: Optional[str] = None
    customer: Optional[str] = None
    issue_date: Optional[str] = None
    due_date: Optional[str] = None
    currency: Optional[str] = None
    subtotal: Optional[float] = None
    tax: Optional[float] = None
    total: Optional[float] = None
    line_items: List[LineItem] = Field(default_factory=list)


# Handy when the caller asks for multiple items of one shape.
SCHEMAS = {
    "contacts": list[Contact],
    "events": list[Event],
    "invoice": Invoice,
}
