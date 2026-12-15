from datetime import date
from pydantic import BaseModel, Field

class StudentSummary(BaseModel):
    id: str
    name: str
    year: int

class StudentProfile(StudentSummary):
    completed: list[str]
    interests: list[str]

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
