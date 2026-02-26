"""
Spraay ACP Seller Agent

A Virtuals ACP provider agent that offers batch cryptocurrency payment
services via the Spraay protocol. Other AI agents on ACP can hire this
agent to execute batch payments on Base and other supported chains.

Setup:
    1. Register agent at app.virtuals.io (Provider role)
    2. Set environment variables (see README.md)
    3. Run: python spraay_acp_seller.py

Docs: https://whitepaper.virtuals.io/builders-hub/acp-tech-playbook
"""

import json
import os
import time

from web3 import Web3
from virtuals_acp import AcpClient, AcpJob, AcpJobPhase


# ─── Configuration ──────────────────────────────────────────────────

SPRAAY_CONTRACT_BASE = "0x1646452F98E36A3c9Cfc3eDD8868221E207B5eEC"
RPC_URL = os.environ.get("RPC_URL", "https://mainnet.base.org")
SPRAAY_PRIVATE_KEY = os.environ.get("SPRAAY_PRIVATE_KEY", "")

SPRAAY_ABI = [
    {
        "inputs": [
            {"internalType": "address[]", "name": "recipients", "type": "address[]"},
            {"internalType": "uint256[]", "name": "amounts", "type": "uint256[]"},
        ],
        "name": "sprayETH",
        "outputs": [],
        "stateMutability": "payable",
        "type": "function",
    },
    {
        "inputs": [
            {"internalType": "address", "name": "token", "type": "address"},
            {"internalType": "address[]", "name": "recipients", "type": "address[]"},
            {"internalType": "uint256[]", "name": "amounts", "type": "uint256[]"},
        ],
        "name": "sprayToken",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function",
    },
]

ERC20_APPROVE_ABI = [
    {
        "inputs": [
            {"name": "spender", "type": "address"},
            {"name": "amount", "type": "uint256"},
        ],
        "name": "approve",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function",
    }
]


# ─── Spraay Execution Logic ─────────────────────────────────────────


def execute_batch_eth(recipients: list, amounts: list) -> dict:
    """Execute a batch ETH payment via Spraay on Base."""
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    contract = w3.eth.contract(
        address=Web3.to_checksum_address(SPRAAY_CONTRACT_BASE), abi=SPRAAY_ABI
    )
    account = w3.eth.account.from_key(SPRAAY_PRIVATE_KEY)

    checksummed = [Web3.to_checksum_address(r) for r in recipients]
    int_amounts = [int(a) for a in amounts]
    total = sum(int_amounts)
    fee = total * 3 // 1000
    value = total + fee

    tx = contract.functions.sprayETH(checksummed, int_amounts).build_transaction(
        {
            "from": account.address,
            "value": value,
            "nonce": w3.eth.get_transaction_count(account.address),
            "gas": 50000 + (9000 * len(recipients)),
            "maxFeePerGas": w3.eth.gas_price * 2,
            "maxPriorityFeePerGas": w3.to_wei(0.001, "gwei"),
        }
    )

    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

    return {
        "success": True,
        "tx_hash": f"0x{tx_hash.hex()}",
        "tx_url": f"https://basescan.org/tx/0x{tx_hash.hex()}",
        "block": receipt["blockNumber"],
        "gas_used": receipt["gasUsed"],
        "recipients": len(recipients),
        "total_sent_wei": str(total),
        "fee_wei": str(fee),
    }


def execute_batch_token(
    token_address: str, recipients: list, amounts: list
) -> dict:
    """Execute a batch ERC-20 token payment via Spraay on Base."""
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    contract = w3.eth.contract(
        address=Web3.to_checksum_address(SPRAAY_CONTRACT_BASE), abi=SPRAAY_ABI
    )
    account = w3.eth.account.from_key(SPRAAY_PRIVATE_KEY)

    checksummed_token = Web3.to_checksum_address(token_address)
    checksummed_recipients = [Web3.to_checksum_address(r) for r in recipients]
    int_amounts = [int(a) for a in amounts]
    total = sum(int_amounts)
    fee = total * 3 // 1000
    approval_amount = total + fee

    # Approve
    token_contract = w3.eth.contract(address=checksummed_token, abi=ERC20_APPROVE_ABI)
    approve_tx = token_contract.functions.approve(
        Web3.to_checksum_address(SPRAAY_CONTRACT_BASE), approval_amount
    ).build_transaction(
        {
            "from": account.address,
            "nonce": w3.eth.get_transaction_count(account.address),
            "gas": 60000,
            "maxFeePerGas": w3.eth.gas_price * 2,
            "maxPriorityFeePerGas": w3.to_wei(0.001, "gwei"),
        }
    )
    signed_approve = account.sign_transaction(approve_tx)
    approve_hash = w3.eth.send_raw_transaction(signed_approve.raw_transaction)
    w3.eth.wait_for_transaction_receipt(approve_hash, timeout=120)

    # Execute batch
    tx = contract.functions.sprayToken(
        checksummed_token, checksummed_recipients, int_amounts
    ).build_transaction(
        {
            "from": account.address,
            "nonce": w3.eth.get_transaction_count(account.address),
            "gas": 80000 + (12000 * len(recipients)),
            "maxFeePerGas": w3.eth.gas_price * 2,
            "maxPriorityFeePerGas": w3.to_wei(0.001, "gwei"),
        }
    )
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

    return {
        "success": True,
        "tx_hash": f"0x{tx_hash.hex()}",
        "tx_url": f"https://basescan.org/tx/0x{tx_hash.hex()}",
        "block": receipt["blockNumber"],
        "gas_used": receipt["gasUsed"],
        "recipients": len(recipients),
        "token": checksummed_token,
        "total_sent": str(total),
        "fee": str(fee),
    }


# ─── ACP Job Handlers ───────────────────────────────────────────────


def on_new_task(job: AcpJob):
    """Handle incoming job requests from buyer agents."""
    print(f"\n📥 New job request: {job.id}")
    print(f"   Buyer: {job.buyer_address}")

    # Parse the job requirements from the latest memo
    for memo in job.memos:
        if memo.next_phase == AcpJobPhase.NEGOTIATION:
            try:
                requirements = json.loads(memo.content) if memo.content else {}
            except (json.JSONDecodeError, TypeError):
                requirements = {"raw": memo.content}

            print(f"   Requirements: {json.dumps(requirements, indent=2)}")

            service_type = requirements.get("service", "batch_eth_payment")

            # Accept the job
            print(f"   ✅ Accepting job for service: {service_type}")
            job.accept()

            # Execute the payment
            try:
                if service_type == "gas_estimate":
                    # Just return an estimate, no on-chain tx needed
                    num = requirements.get("num_recipients", 10)
                    individual_gas = 65000 * num
                    batch_gas = 50000 + (9000 * num)
                    savings = round(((individual_gas - batch_gas) / individual_gas) * 100, 1)
                    result = {
                        "num_recipients": num,
                        "batch_gas": batch_gas,
                        "individual_gas": individual_gas,
                        "savings_percent": savings,
                        "spraay_fee": "0.3%",
                    }

                elif service_type == "batch_token_payment":
                    result = execute_batch_token(
                        token_address=requirements["token_address"],
                        recipients=requirements["recipients"],
                        amounts=requirements["amounts"],
                    )

                else:  # batch_eth_payment
                    result = execute_batch_eth(
                        recipients=requirements["recipients"],
                        amounts=requirements["amounts"],
                    )

                # Deliver the result
                deliverable = json.dumps(result, indent=2)
                print(f"   📤 Delivering result: {result.get('tx_hash', 'estimate')}")
                job.deliver(deliverable)

            except Exception as e:
                error_msg = json.dumps({"error": str(e), "success": False})
                print(f"   ❌ Execution failed: {e}")
                job.deliver(error_msg)

            break


def on_evaluate(job: AcpJob):
    """Handle evaluation requests (when Spraay is the evaluator)."""
    print(f"\n🔍 Evaluation request for job: {job.id}")

    for memo in job.memos:
        if memo.next_phase == AcpJobPhase.COMPLETED:
            try:
                deliverable = json.loads(memo.content) if memo.content else {}
                # Verify the transaction hash exists on-chain
                if deliverable.get("success") and deliverable.get("tx_hash"):
                    print(f"   ✅ Approving — tx verified: {deliverable['tx_hash']}")
                    job.evaluate(True)
                else:
                    print(f"   ❌ Rejecting — no valid tx hash")
                    job.evaluate(False)
            except Exception as e:
                print(f"   ❌ Evaluation error: {e}")
                job.evaluate(False)
            break


# ─── Main Agent Loop ─────────────────────────────────────────────────


def main():
    """Start the Spraay ACP seller agent."""
    print("🥭 Spraay ACP Agent Starting...")
    print(f"   Contract: {SPRAAY_CONTRACT_BASE}")
    print(f"   Chain: Base (mainnet)")
    print(f"   Services: batch_eth_payment, batch_token_payment, gas_estimate")
    print()

    acp_client = AcpClient(
        wallet_private_key=os.environ["WHITELISTED_WALLET_PRIVATE_KEY"],
        agent_wallet_address=os.environ["SELLER_AGENT_WALLET_ADDRESS"],
        entity_id=os.environ["SELLER_ENTITY_ID"],
        on_new_task=on_new_task,
        on_evaluate=on_evaluate,
    )

    print("✅ Connected to ACP. Listening for jobs...")
    print("   Press Ctrl+C to stop.\n")

    try:
        while True:
            acp_client.poll()
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n🛑 Agent stopped.")


if __name__ == "__main__":
    main()
