from datetime import date
from pydantic import BaseModel, Field

class StudentSummary(BaseModel):
    id: str
    name: str
    year: int
    completed: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)

class StudentProfile(StudentSummary):
    completed: list[str]
    interests: list[str]

class StudentInput(BaseModel):
    id: str | None = Field(default=None, pattern=r'^s[a-zA-Z0-9_-]{1,30}$')
    name: str = Field(min_length=1, max_length=100)
    year: int = Field(ge=1, le=8)
    interests: list[str] = Field(default_factory=list, max_length=20)

class StudentsPage(BaseModel):
    items: list[StudentSummary]
    total: int

class Course(BaseModel):
    id: str
    code: str
    title: str
    description: str
    credits: int
    semester: int
    topics: list[str]
    skills: list[str]
    department: str

class CourseDetail(Course):
    prerequisites: list[str]

class CatalogItemInput(BaseModel):
    id: str | None = Field(default=None, min_length=1, max_length=120, pattern=r'^[a-zA-Z0-9_-]+$')
    name: str = Field(min_length=1, max_length=120)

class CourseInput(BaseModel):
    id: str | None = Field(default=None, pattern=r'^cs[0-9]{3}$')
    code: str | None = Field(default=None, min_length=3, max_length=20)
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default='', max_length=2000)
    credits: int = Field(ge=0, le=30)
    semester: int = Field(ge=1, le=12)
    topics: list[str] = Field(default_factory=list, max_length=20)
    skills: list[str] = Field(default_factory=list, max_length=30)
    department: str = Field(min_length=1, max_length=100)
    prerequisites: list[str] = Field(default_factory=list, max_length=50)

class CoursesPage(BaseModel):
    items: list[Course]
    total: int

class Recommendation(Course):
    score: int = Field(ge=0)
    matching_topics: list[str]
    explanation: str

class RecommendationsPage(BaseModel):
    items: list[Recommendation]
    total: int

class PlanStep(Course):
    shared: bool

class LearningPlan(BaseModel):
    steps: list[PlanStep]
    message: str

class GraphNode(BaseModel):
    id: str
    kind: str | None = None
    code: str | None = None
    title: str | None = None
    name: str | None = None
    status: str | None = None
    direct: bool | None = None

class Edge(BaseModel):
    source: str
    target: str
    label: str = 'PREREQUISITE_FOR'

class Graph(BaseModel):
    nodes: list[GraphNode]
    edges: list[Edge]
    truncated: bool

class PrerequisiteGraph(Graph):
    direct: list[str]
    missing: list[str]
    total_prerequisites: int

class Overview(Graph):
    node_count: int
    relationship_count: int
