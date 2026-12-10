# empty form, and the AI fills it in after reading the email. 


from typing import Literal

from pydantic import BaseModel, Field

Section = Literal[
    "chargers-nano-30w", "chargers-nano-65w", "powerbank-prime-20k",
    "powerbank-maggo-10k", "cable-765-140w",
    "returns-and-warranty", "shipping", "other",
]


class Classification(BaseModel):
    section: Section
    language: str = Field(description="Language of the latest customer message, e.g. English")
    needs_human: bool = Field(description="True when an always-escalate rule applies")
    reason: str = Field(description="One sentence explaining the classification")
    acknowledgement: str = Field(
        description="Short note to the customer, in their language, that a colleague replies"
    )


class Issue(BaseModel):
    product: Literal[
        "charger-30w", "charger-65w", "powerbank-prime-20k",
        "powerbank-maggo-10k", "cable-765",
    ]
    problem: Literal[
        "not-charging", "slow-charging", "port-not-working",
        "wireless-not-working", "damaged-on-arrival", "missing-item",
    ]
    order_number: str | None = None
    months_since_delivery: int | None = None
    troubleshooting_done: bool = Field(
        default=False, description="True when the customer already tried the troubleshooting steps"
    )


class AgentReply(BaseModel):
    action: Literal["reply", "escalate"]
    reply: str = Field(description="The email to the customer, plain text")
    reasoning: str = Field(description="Which knowledge base entries you used, and why")
    enough_information: bool = Field(description="True when the knowledge base answers the question") 
    # the agent shouldnt promise anything to the customer
    promises_an_action: bool = Field(
        description="True when the reply promises a refund, shipment, replacement, date, or call"
    )
    issue: Issue | None = Field(
        default=None, description="Fill in when the customer reports a problem with a product"
    )


class Decision(BaseModel):
    action: Literal["reply", "escalate"]
    section: str
    reply: str
    reason: str
    proposed_action: str | None = None