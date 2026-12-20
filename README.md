# BLACKBOX

### Every action leaves evidence.

BlackBox is an AI accountability infrastructure prototype combining
real AI execution, policy enforcement, cryptographic evidence,
forensic investigation, and Vara Network integration.

## Core capabilities

- Real AI execution using Ollama and Qwen3.
- Agent-specific authorization and sandbox tool execution.
- Tamper-evident execution recording.
- SHA-256 event hashes, hash chains and Merkle roots.
- Execution integrity verification.
- Interactive forensic investigation.
- Read-only Vara mainnet registry inspection.

## Application interfaces

| Interface | Responsibility |
|---|---|
| Anatomy | AI execution visualization |
| Archive | Historical execution records |
| Laboratory | Live AI experimentation |
| Evidence | Cryptographic integrity verification |
| Policies | Agent permissions |
| Vara Foundry | Mainnet registry inspection |

## Technology stack

- Next.js, React, TypeScript, Tailwind CSS
- Python, FastAPI, Pydantic, SQLAlchemy
- SQLite, SHA-256, Merkle trees
- Ollama, Qwen3
- Rust, Sails, Gear, Vara Network

## System architecture

    Next.js Frontend
          |
    FastAPI Backend
          |
    Secure Execution Controller
          |
    Ollama + Policy Engine
          |
    Evidence Recorder
          |
    SQLite + Integrity Verifier

The frontend also independently queries the Vara registry.

## Vara mainnet deployment

Program ID:

0xc59f99535e16ac3cacb0cff8c09e009ab869fd90530a7aa1fea90b27ea77b865

## Verified testing baseline

- 196 passing Python tests
- 53 passing Rust tests
- 6 passing frontend route smoke checks
- Successful frontend production build

## Limitations

BlackBox is a local-development prototype.

Sandbox balances are not real financial accounts.
Full multi-user authentication remains pending.
Local evidence integrity is distinct from trusted external anchoring.
The existing Vara registry is inspected in read-only mode.
Secure on-chain evidence publication is deferred.

Never commit wallet recovery phrases, private keys or API tokens.
