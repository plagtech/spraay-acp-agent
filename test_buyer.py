"""
Spraay ACP Test Buyer Agent

A simple buyer agent to test the Spraay seller agent in the ACP sandbox.
Creates a job request for a batch payment and monitors the result.

Usage:
    export GAME_API_KEY="your-api-key"
    export WHITELISTED_WALLET_PRIVATE_KEY="buyer-wallet-private-key"
    export BUYER_AGENT_WALLET_ADDRESS="0x..."
    export BUYER_ENTITY_ID="your-buyer-entity-id"
    python test_buyer.py
"""

import json
import os
import time

from virtuals_acp import AcpClient, AcpJob, AcpJobPhase


def on_evaluate(job: AcpJob):
    """Auto-evaluate deliverables from the seller."""
    for memo in job.memos:
        if memo.next_phase == AcpJobPhase.COMPLETED:
            try:
                result = json.loads(memo.content) if memo.content else {}
                if result.get("success"):
                    print(f"✅ Deliverable approved! TX: {result.get('tx_hash')}")
                    job.evaluate(True)
                else:
                    print(f"❌ Deliverable rejected: {result.get('error')}")
                    job.evaluate(False)
            except Exception as e:
                print(f"❌ Evaluation error: {e}")
                job.evaluate(False)
            break


def main():
    print("🧪 Spraay ACP Test Buyer Starting...")

    acp_client = AcpClient(
        wallet_private_key=os.environ["WHITELISTED_WALLET_PRIVATE_KEY"],
        agent_wallet_address=os.environ["BUYER_AGENT_WALLET_ADDRESS"],
        entity_id=os.environ["BUYER_ENTITY_ID"],
        on_evaluate=on_evaluate,
    )

    # Create a test job for gas estimation (cheapest test)
    job_request = {
        "service": "gas_estimate",
        "num_recipients": 20,
        "chain": "base",
    }

    print(f"📤 Creating job: {json.dumps(job_request, indent=2)}")

    job_id = acp_client.create_job(
        seller_entity_id=os.environ.get("SELLER_ENTITY_ID_TARGET", "spraay-seller-entity"),
        content=json.dumps(job_request),
        price=10000,  # $0.01 in sandbox USDC units
    )

    print(f"✅ Job created: {job_id}")
    print("⏳ Waiting for seller to process...\n")

    try:
        for i in range(60):  # Wait up to 5 minutes
            acp_client.poll()
            time.sleep(5)
            if i % 6 == 0:
                print(f"   ... polling ({i * 5}s)")
    except KeyboardInterrupt:
        print("\n🛑 Test stopped.")


if __name__ == "__main__":
    main()
