# ADR 6: A small agent loop with approval
Status: accepted

## Context
Three tools, one of which changes data.

## Options
A fixed workflow; our own loop; an agent framework.

## Decision
Our own short loop: allow list, checked arguments, step and token limits, approval before writing.

## Consequences
Every control is visible and testable. No built-in resume or multi-agent features.

## Revisit when
Long-running or branching flows appear: evaluate a framework such as LangGraph.
