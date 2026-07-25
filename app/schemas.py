from typing import Any, Literal

from pydantic import BaseModel, Field


class StudentProfile(BaseModel):
    role: Literal["student", "parent"] = "student"
    campus: str | None = None
    grade: str | None = None
    college: str | None = None
    major: str | None = None
    dorm_area: str | None = None
    international_student: bool = False


class UserLocation(BaseModel):
    lng: float
    lat: float
    accuracy: float | None = None


class DiningPreference(BaseModel):
    canteen_id: str | None = None
    canteen_name: str
    count: int = 1
    last_visited_at: str | None = None


class KnowledgeContext(BaseModel):
    title: str
    source: str
    content: str
    score: float


class ResponseCard(BaseModel):
    type: str
    title: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    history: list[ChatMessage] = Field(default_factory=list)
    profile: StudentProfile | None = None
    location: UserLocation | None = None
    dining_preferences: list[DiningPreference] = Field(default_factory=list)
    model: str | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[KnowledgeContext] = Field(default_factory=list)
    used_llm: bool = False
    cards: list[ResponseCard] = Field(default_factory=list)
    session_id: str | None = None


class SearchRequest(BaseModel):
    query: str


class SearchResponse(BaseModel):
    query: str
    results: list[KnowledgeContext]


class ProfileUpdate(BaseModel):
    campus: str | None = None
    grade: str | None = None
    major: str | None = None
    role: Literal["student", "parent", "unknown"] = "unknown"


class ProfileResponse(ProfileUpdate):
    pass


class SessionCreateRequest(BaseModel):
    title: str | None = None


class ChatSessionSummary(BaseModel):
    id: str
    title: str | None = None
    created_at: str
    updated_at: str


class ChatMessageStored(BaseModel):
    id: int
    session_id: str
    role: Literal["user", "assistant", "system"]
    content: str
    sources: list[dict[str, Any]] = Field(default_factory=list)
    cards: list[dict[str, Any]] = Field(default_factory=list)
    used_llm: bool | None = None
    created_at: str


class ChatMessagesResponse(BaseModel):
    session_id: str
    messages: list[ChatMessageStored] = Field(default_factory=list)


class ChecklistProgressItem(BaseModel):
    item_key: str
    completed: bool = False


class ChecklistProgressUpdate(BaseModel):
    items: list[ChecklistProgressItem] = Field(default_factory=list)


class ChecklistProgressResponse(BaseModel):
    checklist_key: str
    progress: dict[str, bool] = Field(default_factory=dict)


class FeedbackCreate(BaseModel):
    session_id: str | None = None
    rating: Literal[1, -1]
    comment: str | None = None


class FeedbackResponse(BaseModel):
    id: int
    created_at: str


