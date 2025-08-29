import asyncio
import re
from agents import Agent, Runner, function_tool
from app import config
from pydantic import BaseModel


# ===========================
# Context
# ===========================
class BankContext(BaseModel):
    account_number: str = ""
    is_verified: bool = False
    last_action: str = ""


CTX = BankContext()


# ===========================
# Guardrails
# ===========================
BANNED_OUTPUT = re.compile(r"\bsorry\b", re.IGNORECASE)


def guard_output(text: str) -> str:
    return BANNED_OUTPUT.sub("(restricted)", text)


def guard_input_account(acct: str) -> bool:
    return acct.isdigit() and len(acct) == 6


# ===========================
# Tools
# ===========================
@function_tool
def check_balance(input_text: str) -> str:
    if not CTX.is_verified:
        return "Account not verified. Please verify first."
    return f"Balance for account {CTX.account_number}: $1,250.00"


@function_tool
def transfer_money(details: str) -> str:
    if not CTX.is_verified:
        return "Account not verified. Cannot transfer."
    return f"Transfer request processed for account {CTX.account_number}. {details}"


@function_tool
def verify_account(account_number: str) -> str:
    if guard_input_account(account_number):
        CTX.account_number = account_number
        CTX.is_verified = True
        return f"Account {account_number} verified successfully."
    return "Invalid account number. Please provide a 6-digit numeric account."


# ===========================
# Agents
# ===========================
triage_agent = Agent(
    name="Bank Triage Agent",
    instructions="Decide if the request is balance inquiry, money transfer, or other.",
    tools=[],
)

balance_agent = Agent(
    name="Balance Agent",
    instructions="Handles balance inquiries.",
    tools=[check_balance],
)

transfer_agent = Agent(
    name="Transfer Agent",
    instructions="Handles money transfers.",
    tools=[transfer_money],
)

verify_agent = Agent(
    name="Verification Agent",
    instructions="Handles account verification.",
    tools=[verify_account],
)


# ===========================
# Async Runner
# ===========================
async def main():
    print("🏦 Welcome to the Bank Agent System")
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break

        # STEP 1: Ensure account verification first
        if not CTX.is_verified:
            print("→ Redirecting to Verification Agent...")
            res = await Runner.run(verify_agent, user_input, run_config=config)

        elif "balance" in user_input.lower():
            print("→ Redirecting to Balance Agent...")
            res = await Runner.run(balance_agent, user_input, run_config=config)

        elif "transfer" in user_input.lower():
            print("→ Redirecting to Transfer Agent...")
            res = await Runner.run(transfer_agent, user_input, run_config=config)

        else:
            res = type("R", (), {"final_output": "This request is not supported yet."})()

        print("Agent:", guard_output(res.final_output))
        CTX.last_action = user_input


if __name__ == "__main__":
    asyncio.run(main())
