# ADR 5: No streaming in version 1
Status: accepted

## Context
Streaming feels faster, but the citation and safety checks need the whole answer.

## Options
Stream raw text; stream after checking each sentence; send the checked answer.

## Decision
Send only the checked answer.

## Consequences
Users wait for the full reply, so keep answers short.

## Revisit when
p95 latency misses 3 seconds because of generation time.
