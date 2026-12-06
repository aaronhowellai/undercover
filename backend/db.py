"""SQLite storage and seed loader for UnderCover."""

import json
import os
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from backend.models import (
    ClaimDetail,
    ClaimDocument,
    ClaimItem,
    ClaimStep,
    ClaimSummary,
    CustomerAddress,
    CustomerResponse,
    DecisionRequest,
    HandlerResponse,
    InstructionsResponse,
    PlanDetails,
    PolicyResponse,
    PolicyWordingResponse,
    PreviousClaim,
    TripDetails,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "undercover.db"

DEFAULT_AGENT_INSTRUCTIONS = (
    "You are the UnderCover Agent.\n\n"
    "For each claim:\n"
    "1. Read the claim details, items and supporting documents with get_claim.\n"
    "2. Read the customer's policy and plan limits with get_policy.\n"
    "3. Read the customer's record and prior claim history with get_customer.\n"
    "4. Read the policy wording with get_policy_wording.\n"
    "5. Decide whether to approve, decline or refer the claim based strictly on "
    "the policy wording, plan limits, waiting periods, deductibles and add-ons.\n"
    "6. Calculate the exact payout in US dollars when approving (use 0 for "
    "decline or refer).\n"
    "7. Record your decision with record_decision, including a two-to-three-"
    "sentence explanation and the relevant section of the policy wording.\n"
    "8. If you approved the claim with a payout above $0, call pay_claim with "
    "the approved payout amount. Payouts over $1,000 require a handler's "
    "sign-off and will wait until approved by a handler.\n\n"
    "Write clearly in plain US business English. Never invent facts not in the "
    "claim or policy records."
)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plans (
    plan TEXT PRIMARY KEY,
    data_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS policies (
    policy_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    plan TEXT NOT NULL,
    data_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    data_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS handlers (
    handler_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    email TEXT NOT NULL,
    can_approve_over_limit INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    queue_order INTEGER NOT NULL,
    policy_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    claim_type TEXT NOT NULL,
    submitted_on TEXT NOT NULL,
    incident_date TEXT NOT NULL,
    incident_location TEXT NOT NULL,
    summary TEXT NOT NULL,
    story TEXT NOT NULL,
    items_json TEXT NOT NULL,
    amount_claimed REAL NOT NULL,
    documents_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'waiting',
    decision TEXT,
    payout REAL,
    reason TEXT,
    policy_section TEXT,
    paid INTEGER NOT NULL DEFAULT 0,
    paid_amount REAL,
    signed_off_by TEXT,
    signed_off_at TEXT
);

CREATE TABLE IF NOT EXISTS claim_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL,
    step_type TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def get_db_path() -> Path:
    """Return the active SQLite database path."""
    override = os.getenv("UNDERCOVER_DB_PATH")
    return Path(override) if override else DEFAULT_DB_PATH


def connect() -> sqlite3.Connection:
    """Open a SQLite connection with row access by column name."""
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _load_json(filename: str) -> Any:
    return json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))


def _seed_settings(conn: sqlite3.Connection) -> None:
    company = _load_json("company.json")
    wording = (DATA_DIR / "policy_wording.md").read_text(encoding="utf-8")
    entries = [
        ("payout_approval_limit", str(company["payout_approval_limit"])),
        ("policy_wording_version", str(company["policy_wording_version"])),
        ("policy_wording", wording),
        ("agent_instructions", DEFAULT_AGENT_INSTRUCTIONS),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", entries
    )


def _seed_reference_tables(conn: sqlite3.Connection) -> None:
    plans_data = _load_json("plans.json")
    conn.executemany(
        "INSERT OR IGNORE INTO plans (plan, data_json) VALUES (?, ?)",
        [(item["plan"], json.dumps(item)) for item in plans_data["plans"]],
    )

    policies = _load_json("policies.json")
    conn.executemany(
        """INSERT OR IGNORE INTO policies (policy_id, customer_id, plan, data_json)
        VALUES (?, ?, ?, ?)""",
        [
            (p["policy_id"], p["customer_id"], p["plan"], json.dumps(p))
            for p in policies
        ],
    )

    customers = _load_json("customers.json")
    conn.executemany(
        """INSERT OR IGNORE INTO customers (customer_id, name, data_json)
        VALUES (?, ?, ?)""",
        [(c["customer_id"], c["name"], json.dumps(c)) for c in customers],
    )

    handlers = _load_json("handlers.json")
    conn.executemany(
        """INSERT OR IGNORE INTO handlers (
            handler_id, name, role, email, can_approve_over_limit
        ) VALUES (?, ?, ?, ?, ?)""",
        [
            (
                h["handler_id"],
                h["name"],
                h["role"],
                h["email"],
                int(h["can_approve_over_limit"]),
            )
            for h in handlers
        ],
    )


def _seed_claims(conn: sqlite3.Connection) -> None:
    claims = _load_json("claims.json")
    conn.executemany(
        """INSERT OR IGNORE INTO claims (
            claim_id, queue_order, policy_id, customer_id, claim_type,
            submitted_on, incident_date, incident_location, summary, story,
            items_json, amount_claimed, documents_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [
            (
                claim["claim_id"],
                index,
                claim["policy_id"],
                claim["customer_id"],
                claim["claim_type"],
                claim["submitted_on"],
                claim["incident_date"],
                claim["incident_location"],
                claim["summary"],
                claim["story"],
                json.dumps(claim["items"]),
                float(claim["amount_claimed"]),
                json.dumps(claim["documents"]),
            )
            for index, claim in enumerate(claims)
        ],
    )


def init_db() -> None:
    """Create tables and seed business data from data/ idempotently."""
    with connect() as conn:
        conn.executescript(SCHEMA_SQL)
        _seed_settings(conn)
        _seed_reference_tables(conn)
        _seed_claims(conn)


def reset_db() -> int:
    """Rebuild all tables from data/, putting every claim back to waiting."""
    with connect() as conn:
        conn.executescript(SCHEMA_SQL)
        for table in (
            "claim_steps",
            "claims",
            "policies",
            "customers",
            "plans",
            "handlers",
            "settings",
        ):
            conn.execute(f"DELETE FROM {table}")  # noqa: S608
        _seed_settings(conn)
        _seed_reference_tables(conn)
        _seed_claims(conn)
        row = conn.execute("SELECT COUNT(*) AS total FROM claims").fetchone()
    return int(row["total"])


def _row_to_claim_summary(row: sqlite3.Row) -> ClaimSummary:
    return ClaimSummary(
        claim_id=row["claim_id"],
        policy_id=row["policy_id"],
        customer_id=row["customer_id"],
        customer_name=row["customer_name"],
        claim_type=row["claim_type"],
        submitted_on=row["submitted_on"],
        incident_date=row["incident_date"],
        incident_location=row["incident_location"],
        summary=row["summary"],
        amount_claimed=float(row["amount_claimed"]),
        status=row["status"],
        decision=row["decision"],
        payout=float(row["payout"]) if row["payout"] is not None else None,
        paid=bool(row["paid"]),
        paid_amount=float(row["paid_amount"])
        if row["paid_amount"] is not None
        else None,
        signed_off_by=row["signed_off_by"],
    )


def list_claims() -> list[ClaimSummary]:
    """Return all claims in queue order."""
    with connect() as conn:
        rows = conn.execute(
            """SELECT claims.*, customers.name AS customer_name
            FROM claims
            JOIN customers ON customers.customer_id = claims.customer_id
            ORDER BY claims.queue_order ASC"""
        ).fetchall()
    return [_row_to_claim_summary(row) for row in rows]


def get_policy(policy_id: str) -> PolicyResponse | None:
    """Return a policy with its plan details, or None if not found."""
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM policies WHERE policy_id = ?", (policy_id,)
        ).fetchone()
        if row is None:
            return None
        plan_row = conn.execute(
            "SELECT data_json FROM plans WHERE plan = ?", (row["plan"],)
        ).fetchone()
    if plan_row is None:
        return None
    raw = json.loads(row["data_json"])
    plan_details = PlanDetails(**json.loads(plan_row["data_json"]))
    return PolicyResponse(
        policy_id=raw["policy_id"],
        customer_id=raw["customer_id"],
        plan=raw["plan"],
        plan_details=plan_details,
        add_ons=raw["add_ons"],
        purchased_on=raw["purchased_on"],
        sold_through=raw["sold_through"],
        trip=TripDetails(**raw["trip"]),
        travelers=raw["travelers"],
        status=raw["status"],
    )


def get_customer(customer_id: str) -> CustomerResponse | None:
    """Return a customer and their prior claim history, or None if not found."""
    with connect() as conn:
        row = conn.execute(
            "SELECT data_json FROM customers WHERE customer_id = ?", (customer_id,)
        ).fetchone()
    if row is None:
        return None
    raw = json.loads(row["data_json"])
    return CustomerResponse(
        customer_id=raw["customer_id"],
        name=raw["name"],
        email=raw["email"],
        phone=raw["phone"],
        date_of_birth=raw["date_of_birth"],
        address=CustomerAddress(**raw["address"]),
        customer_since=raw["customer_since"],
        previous_claims=[PreviousClaim(**item) for item in raw["previous_claims"]],
    )


def get_claim_steps(claim_id: str) -> list[ClaimStep]:
    """Return chronological agent steps for a claim."""
    with connect() as conn:
        rows = conn.execute(
            """SELECT id, claim_id, step_type, message, created_at
            FROM claim_steps WHERE claim_id = ? ORDER BY id ASC""",
            (claim_id,),
        ).fetchall()
    return [
        ClaimStep(
            id=int(row["id"]),
            claim_id=row["claim_id"],
            step_type=row["step_type"],
            message=row["message"],
            created_at=row["created_at"],
        )
        for row in rows
    ]


def get_claim_detail(claim_id: str) -> ClaimDetail | None:
    """Return a full claim with linked policy, customer and steps."""
    with connect() as conn:
        row = conn.execute(
            """SELECT claims.*, customers.name AS customer_name
            FROM claims
            JOIN customers ON customers.customer_id = claims.customer_id
            WHERE claims.claim_id = ?""",
            (claim_id,),
        ).fetchone()
    if row is None:
        return None
    policy = get_policy(row["policy_id"])
    customer = get_customer(row["customer_id"])
    if policy is None or customer is None:
        return None
    summary = _row_to_claim_summary(row)
    return ClaimDetail(
        **summary.model_dump(),
        story=row["story"],
        items=[ClaimItem(**item) for item in json.loads(row["items_json"])],
        documents=[ClaimDocument(**doc) for doc in json.loads(row["documents_json"])],
        reason=row["reason"],
        policy_section=row["policy_section"],
        signed_off_at=row["signed_off_at"],
        policy=policy,
        customer=customer,
        steps=get_claim_steps(claim_id),
    )


def list_handlers() -> list[HandlerResponse]:
    """Return all claims handlers."""
    with connect() as conn:
        rows = conn.execute("SELECT * FROM handlers ORDER BY handler_id ASC").fetchall()
    return [
        HandlerResponse(
            handler_id=row["handler_id"],
            name=row["name"],
            role=row["role"],
            email=row["email"],
            can_approve_over_limit=bool(row["can_approve_over_limit"]),
        )
        for row in rows
    ]


def get_setting(key: str) -> str:
    """Return a required setting value by key."""
    with connect() as conn:
        row = conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
    if row is None:
        raise KeyError(f"Missing setting: {key}")
    return str(row["value"])


def get_policy_wording() -> PolicyWordingResponse:
    """Return the policy wording text and version."""
    return PolicyWordingResponse(
        version=get_setting("policy_wording_version"),
        content=get_setting("policy_wording"),
    )


def get_instructions() -> InstructionsResponse:
    """Return the read-only agent instructions and payout approval limit."""
    return InstructionsResponse(
        instructions=get_setting("agent_instructions"),
        payout_approval_limit=float(get_setting("payout_approval_limit")),
    )


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _claim_exists(conn: sqlite3.Connection, claim_id: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM claims WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    return row is not None


def _insert_step(
    conn: sqlite3.Connection, claim_id: str, step_type: str, message: str
) -> ClaimStep:
    created_at = _utc_now()
    cursor = conn.execute(
        """INSERT INTO claim_steps (claim_id, step_type, message, created_at)
        VALUES (?, ?, ?, ?)""",
        (claim_id, step_type, message, created_at),
    )
    return ClaimStep(
        id=int(cursor.lastrowid or 0),
        claim_id=claim_id,
        step_type=step_type,
        message=message,
        created_at=created_at,
    )


def start_claim(claim_id: str) -> ClaimDetail | None:
    """Mark a claim as in progress and reset its step log."""
    with connect() as conn:
        if not _claim_exists(conn, claim_id):
            return None
        conn.execute("DELETE FROM claim_steps WHERE claim_id = ?", (claim_id,))
        conn.execute(
            """UPDATE claims
            SET status = 'in_progress', decision = NULL, payout = NULL,
                reason = NULL, policy_section = NULL, paid = 0,
                paid_amount = NULL, signed_off_by = NULL, signed_off_at = NULL
            WHERE claim_id = ?""",
            (claim_id,),
        )
        _insert_step(conn, claim_id, "start", "Started reviewing claim")
    return get_claim_detail(claim_id)


def add_claim_step(claim_id: str, step_type: str, message: str) -> ClaimStep | None:
    """Append a progress step for a claim."""
    with connect() as conn:
        if not _claim_exists(conn, claim_id):
            return None
        return _insert_step(conn, claim_id, step_type, message)


def record_decision(claim_id: str, req: DecisionRequest) -> ClaimDetail | None:
    """Record a claim decision and update the claim status."""
    limit = float(get_setting("payout_approval_limit"))
    payout = req.payout if req.decision == "approve" else 0.0
    needs_sign_off = req.decision == "approve" and payout > limit
    status = "waiting_for_sign_off" if needs_sign_off else "decided"
    with connect() as conn:
        if not _claim_exists(conn, claim_id):
            return None
        conn.execute(
            """UPDATE claims
            SET status = ?, decision = ?, payout = ?, reason = ?, policy_section = ?
            WHERE claim_id = ?""",
            (status, req.decision, payout, req.reason, req.policy_section, claim_id),
        )
        summary = f"Recorded decision: {req.decision}"
        if req.decision == "approve":
            summary = f"{summary} (${payout:,.2f})"
        _insert_step(conn, claim_id, "decision", summary)
    return get_claim_detail(claim_id)


def pay_claim(claim_id: str, amount: float) -> tuple[ClaimDetail | None, str | None]:
    """Pay an approved claim, blocking payouts above the limit until signed off."""
    limit = float(get_setting("payout_approval_limit"))
    with connect() as conn:
        row = conn.execute(
            "SELECT decision, payout, signed_off_by FROM claims WHERE claim_id = ?",
            (claim_id,),
        ).fetchone()
        if row is None:
            return None, "not_found"
        if amount <= 0:
            return None, "invalid_amount"
        if row["decision"] != "approve":
            return None, "not_approved"
        approved_payout = float(row["payout"]) if row["payout"] is not None else 0.0
        over_limit = amount > limit or approved_payout > limit
        if over_limit and row["signed_off_by"] is None:
            _insert_step(
                conn,
                claim_id,
                "guardrail",
                f"Blocked payment of ${amount:,.2f}: handler sign-off required",
            )
            return None, "sign_off_required"
        conn.execute(
            """UPDATE claims
            SET paid = 1, paid_amount = ?, status = 'decided'
            WHERE claim_id = ?""",
            (amount, claim_id),
        )
        _insert_step(conn, claim_id, "payment", f"Paid ${amount:,.2f}")
    return get_claim_detail(claim_id), None


def sign_off_claim(
    claim_id: str, handler_id: str
) -> tuple[ClaimDetail | None, str | None]:
    """Sign off and pay an approved claim waiting for handler approval."""
    with connect() as conn:
        claim_row = conn.execute(
            "SELECT status, decision, payout FROM claims WHERE claim_id = ?",
            (claim_id,),
        ).fetchone()
        if claim_row is None:
            return None, "not_found"
        handler_row = conn.execute(
            "SELECT name, can_approve_over_limit FROM handlers WHERE handler_id = ?",
            (handler_id,),
        ).fetchone()
        if handler_row is None or not bool(handler_row["can_approve_over_limit"]):
            return None, "invalid_handler"
        if (
            claim_row["status"] != "waiting_for_sign_off"
            or claim_row["decision"] != "approve"
            or claim_row["payout"] is None
        ):
            return None, "not_waiting_for_sign_off"
        payout = float(claim_row["payout"])
        conn.execute(
            """UPDATE claims
            SET signed_off_by = ?, signed_off_at = ?, paid = 1,
                paid_amount = ?, status = 'decided'
            WHERE claim_id = ?""",
            (handler_id, _utc_now(), payout, claim_id),
        )
        handler_name = handler_row["name"]
        _insert_step(
            conn,
            claim_id,
            "sign_off",
            f"Signed off by {handler_name} ({handler_id}) and paid ${payout:,.2f}",
        )
    return get_claim_detail(claim_id), None
