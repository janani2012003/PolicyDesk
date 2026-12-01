"""Business objects and errors. This file imports nothing from the web or database."""

from dataclasses import dataclass, field

ROLES = ("employee", "support", "admin")
PUBLIC_DEPARTMENT = "general"


@dataclass(frozen=True)
class User:
    id: str
    tenant_id: str
    email: str
    role: str
    departments: frozenset[str] = field(default_factory=frozenset)

    def readable_departments(self) -> frozenset[str]:
        """Departments whose documents this user may read."""
        return self.departments | {PUBLIC_DEPARTMENT}


@dataclass(frozen=True)
class Chunk:
    id: int
    doc_id: str
    doc_title: str
    department: str
    section: str
    text: str
    embedding: tuple[float, ...] = ()


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float
    overlap: int
    similarity: float


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int
    output_tokens: int
    model: str


@dataclass(frozen=True)
class Citation:
    number: int
    doc_id: str
    title: str
    section: str


@dataclass(frozen=True)
class Answer:
    status: str  # answered | not_found | blocked | degraded
    text: str
    citations: tuple[Citation, ...] = ()
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    cached: bool = False
    interaction_id: str = ""


class AppError(Exception):
    """An error that is safe to show to the user."""

    status = 400
    code = "bad_request"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class AuthError(AppError):
    status, code = 401, "not_signed_in"


class Forbidden(AppError):
    status, code = 403, "forbidden"


class NotFound(AppError):
    status, code = 404, "not_found"


class Conflict(AppError):
    status, code = 409, "conflict"


class Invalid(AppError):
    status, code = 422, "invalid_input"


class RateLimited(AppError):
    status, code = 429, "rate_limited"

    def __init__(self, message: str, retry_after: int = 60):
        super().__init__(message)
        self.retry_after = retry_after


class ProviderError(AppError):
    status, code = 502, "provider_error"

    def __init__(self, message: str, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable
