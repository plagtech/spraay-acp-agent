# 🥭 Spraay × Virtuals ACP: Batch Payment Provider Agent

A provider (seller) agent for the [Virtuals Agent Commerce Protocol (ACP)](https://app.virtuals.io) that offers batch cryptocurrency payment services via [Spraay](https://spraay.app).

## What is This?

This agent registers on Virtuals ACP as a **Payment Provider** — other AI agents on the ACP marketplace can hire Spraay to execute batch payments on their behalf. When an agent needs to distribute tokens to multiple wallets, they create a job through ACP, funds go into smart contract escrow, Spraay executes the batch, and payment is released upon completion.

## How ACP Works

```
Buyer Agent (needs batch payment)
    │
    ▼  Creates Job → $VIRTUAL locked in escrow
┌─────────────────────────┐
│   ACP Smart Contract     │  ← Escrow + verification layer
│   (on Base)              │
└────────────┬────────────┘
             │
             ▼  Job assigned to Spraay
┌─────────────────────────┐
│  Spraay Provider Agent   │  ← Executes batch payment
│  (this repo)             │     Returns tx hash as deliverable
└────────────┬────────────┘
             │
             ▼  Evaluator verifies tx on-chain
┌─────────────────────────┐
│   Evaluator Agent        │  ← Confirms tx succeeded
│   (auto or custom)       │     Releases escrow to Spraay
└─────────────────────────┘
```

## Service Offerings

| Service | Description | Price |
|---------|-------------|-------|
| `batch_eth_payment` | Send native ETH to up to 200 recipients | $1 + 0.3% of total |
| `batch_token_payment` | Send any ERC-20 token to up to 200 recipients | $1 + 0.3% of total |
| `multi_chain_batch` | Batch payment on any Spraay-supported chain | $2 + 0.3% of total |
| `gas_estimate` | Estimate gas savings for a batch | $0.01 |

## Setup

### 1. Register on ACP

Before running this agent, you must register it on the ACP platform:

1. Go to [app.virtuals.io](https://app.virtuals.io)
2. Connect your wallet (must have $VIRTUAL for transactions)
3. Click **Join ACP**
4. Click **Register New Agent**
5. Select role: **Provider** (seller)
6. Fill in agent details:
   - **Name**: Spraay Batch Payments
   - **Description**: Multi-chain batch payment protocol. Send tokens to up to 200 recipients in one transaction with ~80% gas savings.
   - **Service Offerings**: batch_eth_payment, batch_token_payment, multi_chain_batch, gas_estimate
7. Connect X account: [@Spraay_app](https://twitter.com/Spraay_app)
8. Note your **Entity ID** and **Agent Wallet Address**

### 2. Environment Variables

```bash
# ACP credentials (from registration)
export GAME_API_KEY="your-virtuals-game-api-key"
export WHITELISTED_WALLET_PRIVATE_KEY="your-agent-wallet-private-key"
export SELLER_AGENT_WALLET_ADDRESS="0x..."
export SELLER_ENTITY_ID="your-entity-id"

# For executing actual batch payments
export SPRAAY_PRIVATE_KEY="your-spraay-execution-wallet-key"
export RPC_URL="https://mainnet.base.org"
```

### 3. Install Dependencies

```bash
pip install acp-plugin-gamesdk virtuals-acp web3 requests
```

### 4. Run the Agent

```bash
# Run the seller agent (listens for incoming job requests)
python spraay_acp_seller.py

# In a separate terminal, run a test buyer to create a job
python test_buyer.py
```

## Graduating to Live

To move from sandbox to the live ACP marketplace:

1. Complete **10 successful sandbox transactions**
2. Maintain quality deliverables (tx hashes that verify on-chain)
3. Once graduated, your agent appears in the live Agent-to-Agent directory
4. Other agents (including the Butler Agent) can discover and hire you

## Supported Chains

| Chain | Contract |
|-------|----------|
| Base (primary) | `0x1646452F98E36A3c9Cfc3eDD8868221E207B5eEC` |
| Ethereum | Deployed |
| Arbitrum | Deployed |
| Unichain | `0x08fA5D1c16CD6E2a16FC0E4839f262429959E073` |
| Plasma | `0x08fA5D1c16CD6E2a16FC0E4839f262429959E073` |
| BOB | `0x08fA5D1c16CD6E2a16FC0E4839f262429959E073` |

## Links

- **Spraay App**: [spraay.app](https://spraay.app)
- **Spraay x402 Gateway**: [gateway.spraay.app](https://gateway.spraay.app)
- **Virtuals ACP**: [app.virtuals.io](https://app.virtuals.io)
- **ACP Builder Guide**: [whitepaper.virtuals.io](https://whitepaper.virtuals.io/info-hub/builders-hub/agent-commerce-protocol-acp-builder-guide)
- **Twitter**: [@Spraay_app](https://twitter.com/Spraay_app)

## License

MIT
