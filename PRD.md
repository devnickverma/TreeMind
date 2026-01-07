# Product Requirements Document (PRD)
## AI-Assisted Hierarchical Task Decomposition System

**Version:** 1.0  
**Last Updated:** January 2026  
**Target Launch:** 6 weeks from start  
**Developer:** Solo Full-Stack Engineer

---

## 1. EXECUTIVE SUMMARY

### 1.1 Product Vision
Build a local-first AI-powered project planning tool that automatically decomposes complex tasks into hierarchical tree structures. Each node in the tree maintains its own AI-assisted chat context, enabling focused, contextual assistance without the token explosion problems of traditional chatbots.

### 1.2 Core Value Proposition
- **For developers/project managers** who need to break down complex projects
- **Unlike ChatGPT** which has linear, global context that becomes polluted
- **Our system** provides hierarchical, isolated contexts with automatic dependency tracking
- **So that** users can manage 50-100+ task nodes without losing context or coherence

### 1.3 Success Criteria
- ✅ 5-8 tokens/second inference speed on target hardware
- ✅ Support 50-100 nodes per project without performance degradation
- ✅ Context isolation: each node uses <2000 tokens
- ✅ 90%+ uptime for local deployment
- ✅ Complete a full project decomposition in <5 minutes

---

## 2. SYSTEM REQUIREMENTS

### 2.1 Hardware Constraints (FIXED)
```yaml
Processor: Intel Core i5-12500H (12 cores @ 2.50 GHz)
RAM: 16 GB DDR4
Storage: 256 GB SSD minimum
GPU: None (CPU-only inference)
OS: 64-bit x64-based processor (Windows/Linux/macOS)
```

### 2.2 Software Stack

#### Backend
```yaml
Language: Python 3.11+
Framework: FastAPI 0.109+
ORM: SQLAlchemy 2.0+
Database: PostgreSQL 15+
LLM Runtime: Ollama 0.1.20+
Model: Llama 3.2 3B Instruct (Q4_K_M quantization)
Cache: Redis 7+ (optional but recommended)
```

#### Frontend
```yaml
Framework: React 18+
Language: TypeScript 5+
State: React Query + Zustand
Visualization: React Flow 11+
UI Library: Tailwind CSS + shadcn/ui
Build Tool: Vite 5+
```

#### DevOps
```yaml
Containerization: Docker (optional)
Process Manager: PM2 or systemd
Reverse Proxy: Nginx (if web-accessible)
```

---

## 3. FUNCTIONAL REQUIREMENTS

### 3.1 Core Features (MVP)

#### Feature 1: Project Creation & AI Decomposition
**User Story:** As a user, I want to input a high-level task and have the AI automatically break it into 3-7 main phases.

**Acceptance Criteria:**
- User inputs task description (50-500 words)
- System calls Llama 3.2 3B with decomposition prompt
- AI returns 3-7 phases in JSON format
- Each phase has: title, description, estimated subtasks
- User can approve/edit/reject AI suggestions before committing
- System creates root node + phase nodes in database
- Tree visualization updates in real-time

**API Endpoint:**
```http
POST /api/projects
Content-Type: application/json

{
  "name": "Build E-commerce Platform",
  "root_task": "Create a full-stack e-commerce platform with user auth, product catalog, shopping cart, and payment integration",
  "context": {
    "tech_stack": "React, FastAPI, PostgreSQL",
    "deadline": "3 months",
    "team_size": 1
  }
}

Response:
{
  "project_id": 1,
  "status": "decomposing",
  "phases": [
    {
      "id": "phase_1",
      "title": "Project Setup & Architecture",
      "description": "Initialize repositories, setup development environment, design database schema",
      "estimated_subtasks": 4,
      "type": "setup"
    },
    // ... more phases
  ]
}
```

---

#### Feature 2: Hierarchical Node Management
**User Story:** As a user, I want to navigate the task tree and expand any phase into subtasks.

**Acceptance Criteria:**
- Click any node to view details
- "Decompose" button triggers AI to break node into 3-8 subtasks
- Subtasks inherit parent context automatically
- Nodes support 5 levels of depth: root → phase → task → subtask → micro-task
- Visual tree shows parent-child relationships with connecting lines
- Dependency arrows show which tasks block others
- Color coding: pending=gray, active=blue, completed=green, modified=orange, blocked=red

**Data Model:**
```python
class Node:
    id: int
    project_id: int
    parent_id: Optional[int]
    
    # Hierarchy
    path: str  # "1.2.3" - materialized path for fast queries
    level: int  # 0=root, 1=phase, 2=task, etc.
    position: int  # Order among siblings
    
    # Content
    title: str
    description: Optional[str]
    node_type: str  # "root"|"phase"|"task"|"subtask"|"micro-task"
    
    # Status
    status: str  # "pending"|"active"|"completed"|"modified"|"blocked"
    completion_percentage: int
    
    # AI Context
    ai_outputs: dict  # {code: "...", docs: "...", files: [...]}
    summary: Optional[str]  # Generated on completion
    summary_tokens: int
    
    # Dependencies
    depends_on: List[int]  # Node IDs this depends on
    blocks: List[int]  # Node IDs blocked by this
    
    # Metadata
    version: int  # For optimistic locking
    created_at: datetime
    completed_at: Optional[datetime]
    last_modified: datetime
```

---

#### Feature 3: Per-Node AI Chat
**User Story:** As a user, I want to chat with AI about a specific node without polluting other nodes' contexts.

**Acceptance Criteria:**
- Each node has isolated chat history (stored separately)
- Context includes: task description + parent summary + dependency summaries + recent 6 messages
- Total context <2000 tokens per request
- AI responses are specific to current node's scope
- If user asks about other nodes, AI suggests navigating there
- Supports streaming responses for better UX
- Message history paginated (show last 20, load more on scroll)
- Code blocks syntax-highlighted
- Markdown rendering for AI responses

**Context Building Algorithm:**
```python
def build_node_context(node: Node) -> str:
    """
    Token Budget (8192 available, use 2000 max):
    - System prompt: 300 tokens
    - Task description: 500 tokens
    - Parent summary: 400 tokens
    - Dependencies: 600 tokens (3 max)
    - Chat history: 600 tokens (last 6 messages)
    - Buffer: 200 tokens
    Total: ~2600 tokens (within 8K window)
    """
    
    context = f"""SYSTEM ROLE:
You are an AI assistant helping with: {node.title}

CURRENT TASK:
Path: {node.path}
Description: {node.description}
Status: {node.status}

PARENT CONTEXT:
{parent.title}: {truncate(parent.summary, 300)}

COMPLETED DEPENDENCIES:
{format_dependencies(node.depends_on, max=3)}

RECENT CONVERSATION:
{format_messages(node.messages[-6:])}

RULES:
- Focus ONLY on this task's scope
- Reference parent context but don't modify it
- Keep responses under 300 tokens unless code generation
- If user asks about unrelated nodes, suggest navigating there
"""
    
    return context
```

**API Endpoint:**
```http
POST /api/nodes/{node_id}/chat
Content-Type: application/json

{
  "message": "How should I structure the database schema for users?",
  "stream": true,
  "temperature": 0.7
}

Response (streaming):
data: Based on the parent phase requirements, I recommend...
data: 
data: ```python
data: class User(Base):
data:     id = Column(Integer, primary_key=True)
```

Or (non-streaming):
{
  "response": "Based on the parent phase...",
  "tokens_used": 450,
  "model": "llama3.2:3b",
  "latency_ms": 3200
}
```

---

#### Feature 4: Node Completion & Summarization
**User Story:** As a user, I want to mark tasks complete and have the AI auto-summarize what was accomplished.

**Acceptance Criteria:**
- "Mark Complete" button triggers:
  1. Status change to "completed"
  2. Background job to generate summary
  3. Summary stored in node.summary field
  4. Parent node's completion_percentage updates
  5. Descendants that depend on this node become unblocked
- Summary prompt: "Summarize the above conversation and key decisions/outputs in 3-5 sentences"
- Completed nodes become read-only (chat disabled, locked icon)
- User can reopen completed nodes (status → "modified", descendants flagged)
- Visual indication: green checkmark + timestamp

**API Endpoint:**
```http
POST /api/nodes/{node_id}/complete

Response:
{
  "status": "completed",
  "completed_at": "2026-01-15T10:30:00Z",
  "summary": "Designed database schema with 5 main tables: users, products, orders, order_items, payments. Implemented SQLAlchemy models with proper relationships and indexes. Key decisions: UUID for primary keys, soft deletes for audit trail, JSONB for flexible metadata.",
  "summary_tokens": 78,
  "descendants_unblocked": [12, 13, 18]
}
```

---

#### Feature 5: Dependency Tracking & Propagation
**User Story:** As a user, I want the system to automatically track dependencies and notify me when changes affect downstream tasks.

**Acceptance Criteria:**
- User can mark node A as "depends on" node B
- Visual: arrow from B → A in tree view
- Node A shows "blocked" status if B is not completed
- When B completes, A automatically becomes "pending" (unblocked)
- If B is reopened/modified:
  - A and all descendants flagged as "modified"
  - Orange warning icon appears
  - Notification: "This task was affected by changes to [B's title]"
- Circular dependency detection (reject if creates cycle)
- Topological sort for suggested work order

**Propagation Algorithm:**
```python
def propagate_changes(node: Node):
    """When node is modified, flag all descendants"""
    
    # Get all descendants (recursive tree traversal)
    descendants = get_all_descendants(node)
    
    for desc in descendants:
        if desc.status == "completed":
            desc.status = "modified"
            desc.affected_by = {
                "ancestor_id": node.id,
                "ancestor_title": node.title,
                "changed_at": datetime.utcnow()
            }
    
    # Recalculate parent completion percentages
    update_ancestor_progress(node)
    
    db.commit()
    
    # Send notifications (optional)
    notify_user(f"{len(descendants)} tasks affected by changes")
```

---

#### Feature 6: Tree Visualization
**User Story:** As a user, I want an interactive visual representation of my project tree.

**Acceptance Criteria:**
- Uses React Flow for node-based graph
- Layout: hierarchical top-to-bottom (root at top)
- Node appearance:
  - Title (truncated to 40 chars)
  - Status badge (colored dot)
  - Progress bar (if has children)
  - Expand/collapse icon
- Edges show dependencies (dashed = dependency, solid = parent-child)
- Pan and zoom support
- Minimap in bottom-right corner
- Click node → open detail panel (slides in from right)
- Drag to reorder siblings (updates position field)
- Double-click to rename inline
- Right-click context menu: decompose, complete, delete, add sibling

**React Flow Configuration:**
```typescript
const nodeTypes = {
  root: RootNode,
  phase: PhaseNode,
  task: TaskNode,
  subtask: SubtaskNode,
};

const edgeTypes = {
  dependency: DependencyEdge,
  parent: ParentEdge,
};

// Auto-layout using Dagre
const getLayoutedElements = (nodes, edges) => {
  const dagreGraph = new dagre.graphlib.Graph();
  dagreGraph.setDefaultEdgeLabel(() => ({}));
  dagreGraph.setGraph({ rankdir: 'TB', ranksep: 100, nodesep: 80 });
  
  // Add nodes and edges
  nodes.forEach(node => dagreGraph.setNode(node.id, { width: 200, height: 80 }));
  edges.forEach(edge => dagreGraph.setEdge(edge.source, edge.target));
  
  dagre.layout(dagreGraph);
  
  // Apply positions
  return nodes.map(node => {
    const position = dagreGraph.node(node.id);
    return { ...node, position };
  });
};
```

---

### 3.2 Secondary Features (Post-MVP)

#### Feature 7: Code Generation & Export
- Generate boilerplate code based on node description
- Export node outputs to files (zip download)
- Syntax highlighting for 20+ languages
- "Apply to project" button (writes to local filesystem)

#### Feature 8: Search & Filtering
- Full-text search across all nodes
- Filter by status, type, date range
- "Show only blocked tasks"
- "Find nodes with code outputs"

#### Feature 9: Analytics Dashboard
- Project completion percentage
- Nodes completed per day (chart)
- Average time per node
- Token usage statistics
- Most active branches

#### Feature 10: Templates
- Save successful project structures as templates
- Public template marketplace (community)
- "Start from template" option on project creation

---

## 4. NON-FUNCTIONAL REQUIREMENTS

### 4.1 Performance

| Metric | Target | Measurement |
|--------|--------|-------------|
| Inference speed | 5-8 tokens/second | `time ollama run llama3.2 "Generate 100 words"` |
| API response time | <200ms (non-AI endpoints) | 95th percentile |
| Tree load time | <1s for 100 nodes | From API call to render |
| Chat message latency | <5s for 500-token response | Including streaming |
| Database query time | <50ms per query | PostgreSQL explain analyze |
| Memory usage | <4GB (model + app) | `htop` during operation |
| Concurrent users | 1 (single-user MVP) | N/A |

### 4.2 Scalability

| Dimension | Limit | Mitigation |
|-----------|-------|------------|
| Nodes per project | 100 | Lazy loading, pagination |
| Tree depth | 5 levels | Hard limit in decomposition logic |
| Messages per node | 500 | Summarization after 100 messages |
| Projects per user | 50 | Archive old projects |
| Context window | 8192 tokens | Aggressive truncation |
| Concurrent AI requests | 1 | Request queue (FIFO) |

### 4.3 Security
- **Authentication:** Not required (local-only deployment)
- **Data encryption:** Not required (single-user machine)
- **Input validation:** All user inputs sanitized (SQL injection prevention)
- **Prompt injection:** Detect and block attempts to override system prompts
- **File access:** Sandboxed (no arbitrary filesystem access)

### 4.4 Reliability
- **Uptime target:** 99% (excluding maintenance)
- **Data backup:** User-initiated export to JSON
- **Error recovery:** Graceful degradation (if AI fails, show cached response)
- **Model fallback:** If Llama 3.2 unavailable, use TinyLlama (warn user)

### 4.5 Usability
- **Onboarding:** 5-minute interactive tutorial on first launch
- **Keyboard shortcuts:** Full keyboard navigation support
- **Mobile responsive:** No (desktop-first, 1920x1080 minimum)
- **Accessibility:** WCAG 2.1 Level AA compliance
- **Error messages:** User-friendly, actionable (no stack traces)

---

## 5. TECHNICAL ARCHITECTURE

### 5.1 System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend (React)                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Tree View    │  │ Node Detail  │  │ Chat UI      │      │
│  │ (React Flow) │  │ Panel        │  │ (Streaming)  │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                  │                  │              │
│         └──────────────────┴──────────────────┘              │
│                            │                                 │
│                    REST API / SSE                            │
│                            │                                 │
└────────────────────────────┼─────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                    Backend (FastAPI)                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ API Routes   │  │ Services     │  │ Background   │      │
│  │              │  │ - LLMService │  │ Tasks        │      │
│  │ - Projects   │  │ - TreeSvc    │  │ - Summarize  │      │
│  │ - Nodes      │  │ - ContextSvc │  │ - Decompose  │      │
│  │ - Chat       │  │              │  │              │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                  │                  │              │
│         ├──────────────────┴──────────────────┤              │
│         │                                     │              │
│         ▼                                     ▼              │
│  ┌──────────────┐                    ┌──────────────┐       │
│  │ PostgreSQL   │                    │ Ollama       │       │
│  │ - projects   │                    │ (Llama 3.2)  │       │
│  │ - nodes      │                    │              │       │
│  │ - messages   │                    │ localhost:   │       │
│  │ - cache      │                    │ 11434        │       │
│  └──────────────┘                    └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

### 5.2 Database Schema

```sql
-- projects table
CREATE TABLE projects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    root_task TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    tree_snapshot JSONB,
    total_nodes INTEGER DEFAULT 0,
    completed_nodes INTEGER DEFAULT 0
);

-- nodes table
CREATE TABLE nodes (
    id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(id) ON DELETE CASCADE,
    parent_id INTEGER REFERENCES nodes(id) ON DELETE CASCADE,
    
    path VARCHAR(100) UNIQUE NOT NULL,  -- "1.2.3"
    level INTEGER NOT NULL,
    position INTEGER NOT NULL,
    
    title VARCHAR(300) NOT NULL,
    description TEXT,
    node_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    completion_percentage INTEGER DEFAULT 0,
    
    ai_outputs JSONB DEFAULT '{}',
    summary TEXT,
    summary_tokens INTEGER,
    
    depends_on JSONB DEFAULT '[]',
    blocks JSONB DEFAULT '[]',
    
    version INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,
    last_modified TIMESTAMP DEFAULT NOW()
);

-- messages table
CREATE TABLE messages (
    id SERIAL PRIMARY KEY,
    node_id INTEGER REFERENCES nodes(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL,  -- 'user' | 'assistant' | 'system'
    content TEXT NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    model VARCHAR(50),
    temperature FLOAT,
    created_at TIMESTAMP DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- prompt_cache table (optional)
CREATE TABLE prompt_cache (
    id SERIAL PRIMARY KEY,
    cache_key VARCHAR(64) UNIQUE NOT NULL,
    prompt TEXT NOT NULL,
    response TEXT NOT NULL,
    model VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW(),
    access_count INTEGER DEFAULT 0,
    last_accessed TIMESTAMP DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_nodes_project_status ON nodes(project_id, status);
CREATE INDEX idx_nodes_parent_position ON nodes(parent_id, position);
CREATE INDEX idx_nodes_path ON nodes USING btree(path);
CREATE INDEX idx_messages_node_created ON messages(node_id, created_at DESC);
CREATE INDEX idx_cache_key ON prompt_cache(cache_key);
```

### 5.3 API Specification

#### Base URL: `http://localhost:8000/api`

#### Authentication: None (local-only)

#### Endpoints:

```yaml
# Projects
POST   /projects
GET    /projects
GET    /projects/{id}
DELETE /projects/{id}
PATCH  /projects/{id}

# Nodes
POST   /nodes
GET    /nodes/{id}
PATCH  /nodes/{id}
DELETE /nodes/{id}
POST   /nodes/{id}/decompose
POST   /nodes/{id}/complete
POST   /nodes/{id}/reopen
GET    /nodes/{id}/descendants

# Chat
POST   /nodes/{id}/chat
GET    /nodes/{id}/chat/history
POST   /nodes/{id}/chat/summarize

# Dependencies
POST   /nodes/{id}/dependencies
DELETE /nodes/{id}/dependencies/{dep_id}
GET    /nodes/{id}/blocked-by

# AI Operations
POST   /ai/decompose
GET    /ai/models
GET    /ai/health

# Export
GET    /projects/{id}/export/json
GET    /projects/{id}/export/markdown
```

---

## 6. DEVELOPMENT ROADMAP

### Phase 1: Foundation (Week 1) - 20 hours

**Goal:** Setup infrastructure + test AI inference

**Tasks:**
1. Initialize Git repository
2. Setup PostgreSQL database
3. Create SQLAlchemy models + migrations
4. Install Ollama + download Llama 3.2 3B
5. Test inference speed (must hit 5-8 tok/s)
6. Create FastAPI skeleton with health check
7. Setup basic logging

**Acceptance Criteria:**
- Database migrations run successfully
- Ollama responds in <1s for simple prompts
- FastAPI server starts on port 8000
- `/health` endpoint returns 200 OK

---

### Phase 2: Core Backend (Week 2) - 25 hours

**Goal:** Build AI services + CRUD operations

**Tasks:**
1. Implement LLMService with streaming
2. Build ContextBuilder for token management
3. Create TreeService for node operations
4. Implement decomposition endpoint
5. Add prompt caching (optional)
6. Write unit tests for services
7. Add request logging

**Acceptance Criteria:**
- POST /ai/decompose returns valid JSON
- Node CRUD operations work
- Context builder stays under 2000 tokens
- Background tasks execute properly

---

### Phase 3: Frontend Foundation (Week 3) - 25 hours

**Goal:** Build UI with tree visualization

**Tasks:**
1. Initialize React + TypeScript project
2. Setup Tailwind CSS + shadcn/ui
3. Install React Flow
4. Create tree visualization component
5. Build node detail panel (sidebar)
6. Add basic routing (React Router)
7. Setup React Query for API calls

**Acceptance Criteria:**
- Tree renders with mock data
- Click node opens detail panel
- Layout is responsive (1920x1080+)
- API calls work (CORS configured)

---

### Phase 4: Integration (Week 4) - 20 hours

**Goal:** Connect frontend ↔ backend + chat UI

**Tasks:**
1. Build chat interface component
2. Implement streaming responses (SSE)
3. Connect tree to real API data
4. Add node status indicators
5. Implement "Mark Complete" flow
6. Add loading states + error handling
7. Write integration tests

**Acceptance Criteria:**
- Full project creation flow works
- Chat streams responses in real-time
- Node completion triggers summarization
- Tree updates when data changes

---

### Phase 5: Dependencies & Polish (Week 5) - 20 hours

**Goal:** Dependency tracking + UX improvements

**Tasks:**
1. Implement dependency CRUD
2. Add dependency arrows in tree
3. Build blocked status logic
4. Implement change propagation
5. Add keyboard shortcuts
6. Improve error messages
7. Add export to JSON/Markdown

**Acceptance Criteria:**
- Dependencies show visually
- Circular deps rejected
- Changes propagate correctly
- Export downloads work

---

### Phase 6: Testing & Documentation (Week 6) - 15 hours

**Goal:** Production readiness

**Tasks:**
1. End-to-end testing (Playwright)
2. Performance testing (load 100 nodes)
3. Write user documentation
4. Create deployment guide
5. Setup Docker (optional)
6. Record demo video
7. Final bug fixes

**Acceptance Criteria:**
- All tests pass
- Documentation complete
- Deployment takes <30 min
- Demo video uploaded

---

## 7. PROMPTS & TEMPLATES

### 7.1 Task Decomposition Prompt

```python
DECOMPOSITION_PROMPT = """You are a technical project planner. Decompose this task into {max_phases} or fewer main phases.

TASK: {task_description}

CONTEXT: {additional_context}

OUTPUT FORMAT (STRICT JSON):
{{
  "phases": [
    {{
      "title": "Phase name (max 50 chars)",
      "description": "Clear, actionable description (max 200 chars)",
      "estimated_subtasks": 3,
      "type": "setup|development|testing|deployment|documentation",
      "dependencies": []
    }}
  ]
}}

RULES:
- Each phase must be independently completable
- Order by logical dependency (setup before development)
- Be specific and actionable
- NO markdown formatting, ONLY JSON
- Ensure JSON is valid (no trailing commas)

Example:
{{
  "phases": [
    {{"title": "Project Setup", "description": "Initialize repo, setup DB, configure dev environment", "estimated_subtasks": 4, "type": "setup", "dependencies": []}},
    {{"title": "Backend API", "description": "Build FastAPI endpoints with auth and CRUD operations", "estimated_subtasks": 6, "type": "development", "dependencies": [0]}}
  ]
}}
"""
```

### 7.2 Subtask Breakdown Prompt

```python
SUBTASK_PROMPT = """Break this phase into {max_subtasks} or fewer concrete subtasks.

PARENT PHASE: {parent_title}
PHASE DESCRIPTION: {phase_description}

PROJECT CONTEXT:
{project_context}

OUTPUT FORMAT (STRICT JSON):
{{
  "subtasks": [
    {{
      "title": "Subtask name (max 60 chars)",
      "description": "What needs to be done",
      "type": "code|design|research|documentation|testing",
      "estimated_hours": 2,
      "dependencies": [],
      "acceptance_criteria": "How to verify completion"
    }}
  ]
}}

RULES:
- Subtasks should take 1-8 hours each
- Be concrete (e.g. "Implement user login API" not "Do auth stuff")
- Include acceptance criteria
- Order by dependency
- NO markdown, ONLY JSON
"""
```

### 7.3 Chat Context Template

```python
CHAT_CONTEXT = """SYSTEM ROLE:
You are an AI assistant helping with: {node_title}
Stay focused on this specific task. Be concise but helpful.

CURRENT TASK:
Path: {node_path}
Type: {node_type}
Status: {status}
Description: {description}

PARENT CONTEXT (READ-ONLY):
{parent_summary}

COMPLETED DEPENDENCIES (READ-ONLY):
{dependency_summaries}

CONVERSATION HISTORY:
{recent_messages}

RULES:
- Focus ONLY on the current task's scope
- Reference parent/dependency context when relevant
- If user asks about other tasks, suggest navigating there
- Keep responses under 300 tokens unless generating code
- Use markdown for formatting
- For code, always specify language in fences
"""
```

### 7.4 Summarization Prompt

```python
SUMMARIZATION_PROMPT = """Summarize this completed task's conversation and key outcomes.

TASK: {node_title}
DESCRIPTION: {node_description}

CONVERSATION:
{full_chat_history}

Create a 3-5 sentence summary covering:
1. What was decided/implemented
2. Key technical choices made
3. Important notes for dependent tasks
4. Any code artifacts generated

Be concise but include critical details. This summary will be used as context for related tasks.

Example output:
"Implemented JWT-based authentication using FastAPI-JWT-Auth library. Created User model with bcrypt password hashing and refresh token rotation. Added middleware to protect routes requiring authentication. Generated login/register/refresh endpoints returning access tokens with 15-minute expiry. Key decision: using httpOnly cookies instead of localStorage for XSS protection."
"""
```

---

## 8. ERROR HANDLING & EDGE CASES

### 8.1 AI Inference Failures

**Scenario:** Ollama crashes or model fails to respond

**Handling:**
```python
try:
    response = await llm_service.generate(prompt)
except Exception as e:
    logger.error(f"LLM inference failed: {e}")
    
    # Fallback to cached response if available
    cached = get_cached_response(prompt_hash)
    if cached:
        return cached
    
    # Otherwise return error with helpful message
    raise HTTPException(
        status_code=503,
        detail="AI service temporarily unavailable. Please try again in a moment."
    )
```

### 8.2 Token Limit Exceeded

**Scenario:** Context exceeds 8192 tokens

**Handling:**
```python
def build_context(node):
    context = full_context_string
    tokens = estimate_tokens(context)
    
    if tokens > 8000:
        # Aggressive truncation
        context = truncate_context(
            context,
            priority=["system_prompt", "task_description", "parent_summary"],
            max_tokens=7500
        )
    
    return context
```

### 8.3 Circular Dependencies

**Scenario:** User tries to create A→B→C→A dependency

**Handling:**
```python
def add_dependency(node_id, depends_on_id):
    # Check for cycles using DFS
    if creates_cycle(node_id, depends_on_id):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot add dependency: would create circular dependency"
        )
    
    # Add dependency
    node.depends_on.append(depends_on_id)
    db.commit()
```

### 8.4 Malformed AI Output

**Scenario:** AI returns invalid JSON

**Handling:**

```python
try:
    data = json.loads(response)
except JSONDecodeError:
    # Try to extract JSON from markdown
    clean = response.replace("```json", "").replace("```", "").strip()
    try:
        data = json.loads(clean)
    except:
        # Manual parsing fallback
        logger.error(f"Failed to parse AI output: {response}")
        
        # Return structured error with original response
        return {
            "error": "AI returned invalid format",
            "raw_response": response[:500],
            "suggestion": "Please try regenerating or manually create the breakdown"
        }
```

### 8.5 Database Connection Loss

**Scenario:** PostgreSQL connection drops mid-operation

**Handling:**
```python
from sqlalchemy.exc import OperationalError
import time

def with_retry(max_attempts=3, delay=1):
    def decorator(func):
        async def wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except OperationalError as e:
                    if attempt == max_attempts - 1:
                        raise HTTPException(
                            status_code=503,
                            detail="Database temporarily unavailable"
                        )
                    logger.warning(f"DB connection lost, retrying... ({attempt+1}/{max_attempts})")
                    time.sleep(delay * (attempt + 1))
        return wrapper
    return decorator

@router.post("/nodes")
@with_retry(max_attempts=3)
async def create_node(node_data: NodeCreate, db: Session = Depends(get_db)):
    # ... node creation logic
```

### 8.6 Model Loading Timeout

**Scenario:** Ollama takes >30s to load model (cold start)

**Handling:**
```python
async def ensure_model_loaded_with_timeout(timeout=30):
    try:
        await asyncio.wait_for(
            llm_service.ensure_model_loaded(),
            timeout=timeout
        )
    except asyncio.TimeoutError:
        raise HTTPException(
            status_code=503,
            detail="AI model loading timeout. Please restart Ollama service."
        )
```

### 8.7 Concurrent Modification Conflict

**Scenario:** User modifies node while AI is processing completion

**Handling:**
```python
def complete_node(node_id: int, expected_version: int, db: Session):
    node = db.query(Node).filter_by(id=node_id).with_for_update().first()
    
    if node.version != expected_version:
        raise HTTPException(
            status_code=409,
            detail="Node was modified by another operation. Please refresh and try again."
        )
    
    node.status = "completed"
    node.version += 1
    db.commit()
```

### 8.8 Deep Recursion (>5 Levels)

**Scenario:** User tries to create 6th level of tree depth

**Handling:**
```python
MAX_TREE_DEPTH = 5

def create_child_node(parent_id: int, node_data: dict):
    parent = db.query(Node).get(parent_id)
    
    if parent.level >= MAX_TREE_DEPTH:
        raise HTTPException(
            status_code=400,
            detail=f"Maximum tree depth ({MAX_TREE_DEPTH}) reached. Cannot create deeper nodes."
        )
    
    # Create child node
    child = Node(
        parent_id=parent_id,
        level=parent.level + 1,
        **node_data
    )
    db.add(child)
    db.commit()
```

---

## 9. TESTING STRATEGY

### 9.1 Unit Tests

**Coverage Target:** 80%+ for business logic

```python
# tests/test_context_builder.py
import pytest
from services.context_service import ContextBuilder

def test_context_builder_token_limit():
    """Ensure context never exceeds token budget"""
    builder = ContextBuilder(db_session)
    
    # Create node with long chat history
    node = create_test_node_with_messages(count=50)
    
    context = builder.build_node_context(node)
    tokens = builder.estimate_tokens(context)
    
    assert tokens <= 2000, f"Context exceeded limit: {tokens} tokens"

def test_dependency_cycle_detection():
    """Verify circular dependencies are blocked"""
    # Create chain: A → B → C
    node_a = create_node("A")
    node_b = create_node("B", depends_on=[node_a.id])
    node_c = create_node("C", depends_on=[node_b.id])
    
    # Try to create C → A (would create cycle)
    with pytest.raises(HTTPException) as exc:
        add_dependency(node_c.id, node_a.id)
    
    assert exc.value.status_code == 400
    assert "circular dependency" in exc.value.detail.lower()

def test_summarization_trigger():
    """Complete node triggers background summarization"""
    node = create_test_node()
    
    with patch('services.llm_service.generate') as mock_llm:
        mock_llm.return_value = "Test summary"
        
        complete_node(node.id)
        
        mock_llm.assert_called_once()
        assert "summarize" in mock_llm.call_args[0][0].lower()
```

### 9.2 Integration Tests

**Test Database:** Use separate PostgreSQL test DB

```python
# tests/test_api_integration.py
from fastapi.testclient import TestClient

def test_project_creation_flow():
    """End-to-end test: create project → decompose → chat"""
    client = TestClient(app)
    
    # 1. Create project
    response = client.post("/api/projects", json={
        "name": "Test Project",
        "root_task": "Build a simple web app"
    })
    assert response.status_code == 200
    project_id = response.json()["project_id"]
    
    # 2. Wait for decomposition
    time.sleep(2)
    response = client.get(f"/api/projects/{project_id}")
    assert len(response.json()["phases"]) >= 3
    
    # 3. Chat with first phase
    phase_id = response.json()["phases"][0]["id"]
    response = client.post(f"/api/nodes/{phase_id}/chat", json={
        "message": "What should I do first?"
    })
    assert response.status_code == 200
    assert len(response.json()["response"]) > 50

def test_dependency_blocking():
    """Verify blocked nodes cannot be started"""
    # Create nodes with dependency
    node_a = create_node_via_api("Task A")
    node_b = create_node_via_api("Task B", depends_on=[node_a.id])
    
    # Try to complete B before A
    response = client.post(f"/api/nodes/{node_b.id}/complete")
    
    assert response.status_code == 400
    assert "blocked" in response.json()["detail"].lower()
```

### 9.3 Performance Tests

**Tool:** Locust or Apache Bench

```python
# tests/performance/locustfile.py
from locust import HttpUser, task, between

class ProjectUser(HttpUser):
    wait_time = between(1, 3)
    
    @task(3)
    def view_tree(self):
        """Most common operation"""
        self.client.get(f"/api/projects/{self.project_id}")
    
    @task(2)
    def chat_with_node(self):
        """Medium frequency"""
        self.client.post(f"/api/nodes/{self.node_id}/chat", json={
            "message": "Test message"
        })
    
    @task(1)
    def decompose_node(self):
        """Heavy operation"""
        self.client.post(f"/api/nodes/{self.node_id}/decompose")
    
    def on_start(self):
        """Setup test data"""
        response = self.client.post("/api/projects", json={
            "name": "Perf Test Project",
            "root_task": "Test task"
        })
        self.project_id = response.json()["project_id"]
        self.node_id = response.json()["phases"][0]["id"]
```

**Performance Benchmarks:**
```bash
# Run with 10 concurrent users for 5 minutes
locust -f tests/performance/locustfile.py --users 10 --spawn-rate 2 --run-time 5m

# Expected results:
# - /api/projects/{id}: <200ms (95th percentile)
# - /api/nodes/{id}/chat: <5s (streaming disabled)
# - /api/nodes/{id}/decompose: <10s
```

### 9.4 End-to-End Tests

**Tool:** Playwright

```typescript
// tests/e2e/project-flow.spec.ts
import { test, expect } from '@playwright/test';

test('complete project creation flow', async ({ page }) => {
  // 1. Navigate to home
  await page.goto('http://localhost:3000');
  
  // 2. Click "New Project"
  await page.click('button:has-text("New Project")');
  
  // 3. Fill form
  await page.fill('input[name="name"]', 'E2E Test Project');
  await page.fill('textarea[name="root_task"]', 'Build a todo app');
  await page.click('button:has-text("Create")');
  
  // 4. Wait for decomposition
  await page.waitForSelector('.phase-node', { timeout: 10000 });
  
  // 5. Verify phases created
  const phases = await page.$$('.phase-node');
  expect(phases.length).toBeGreaterThanOrEqual(3);
  
  // 6. Click first phase
  await phases[0].click();
  
  // 7. Open chat panel
  await expect(page.locator('.chat-panel')).toBeVisible();
  
  // 8. Send chat message
  await page.fill('textarea[placeholder="Ask AI..."]', 'What should I do first?');
  await page.press('textarea', 'Enter');
  
  // 9. Verify AI response
  await page.waitForSelector('.ai-message', { timeout: 15000 });
  const response = await page.textContent('.ai-message:last-child');
  expect(response.length).toBeGreaterThan(50);
});

test('dependency blocking works', async ({ page }) => {
  // Setup: Create project with 2 dependent nodes
  await createProjectWithDependency(page, 'Task A', 'Task B');
  
  // Try to complete Task B (blocked by Task A)
  await page.click('[data-node-id="task-b"]');
  await page.click('button:has-text("Mark Complete")');
  
  // Verify error shown
  await expect(page.locator('.error-toast')).toContainText('blocked');
  
  // Complete Task A first
  await page.click('[data-node-id="task-a"]');
  await page.click('button:has-text("Mark Complete")');
  await page.waitForSelector('[data-node-id="task-a"][data-status="completed"]');
  
  // Now complete Task B (should succeed)
  await page.click('[data-node-id="task-b"]');
  await page.click('button:has-text("Mark Complete")');
  await expect(page.locator('[data-node-id="task-b"]')).toHaveAttribute('data-status', 'completed');
});
```

---

## 10. DEPLOYMENT GUIDE

### 10.1 Local Development Setup

```bash
# 1. Clone repository
git clone <repo-url>
cd ai-task-decomposer

# 2. Backend setup
cd backend
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Database setup
createdb ai_task_decomposer
alembic upgrade head

# 4. Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 5. Download model
ollama pull llama3.2:3b-instruct-q4_K_M

# 6. Test model speed
time ollama run llama3.2:3b-instruct-q4_K_M "Count to 100"
# Expected: 5-8 tokens/second

# 7. Start backend
uvicorn main:app --reload --port 8000

# 8. Frontend setup (new terminal)
cd ../frontend
npm install
npm run dev

# 9. Open browser
open http://localhost:3000
```

### 10.2 Production Deployment (Local Machine)

```bash
# 1. Build frontend
cd frontend
npm run build
# Output: frontend/dist

# 2. Configure backend to serve frontend
# In backend/main.py:
from fastapi.staticfiles import StaticFiles

app.mount("/", StaticFiles(directory="../frontend/dist", html=True), name="static")

# 3. Create production config
# backend/.env.production
DATABASE_URL=postgresql://user:pass@localhost:5432/ai_task_decomposer
OLLAMA_HOST=http://localhost:11434
LOG_LEVEL=INFO
ENVIRONMENT=production

# 4. Setup systemd service
sudo nano /etc/systemd/system/ai-task-decomposer.service
```

**Systemd Service File:**
```ini
[Unit]
Description=AI Task Decomposer Backend
After=network.target postgresql.service

[Service]
Type=simple
User=your-username
WorkingDirectory=/home/your-username/ai-task-decomposer/backend
Environment="PATH=/home/your-username/ai-task-decomposer/backend/venv/bin"
ExecStart=/home/your-username/ai-task-decomposer/backend/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# 5. Enable and start service
sudo systemctl enable ai-task-decomposer
sudo systemctl start ai-task-decomposer
sudo systemctl status ai-task-decomposer

# 6. Setup Nginx reverse proxy (optional)
sudo apt install nginx

sudo nano /etc/nginx/sites-available/ai-task-decomposer
```

**Nginx Configuration:**
```nginx
server {
    listen 80;
    server_name localhost;

    location /api {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 300s;
    }

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
    }
}
```

```bash
# 7. Enable Nginx config
sudo ln -s /etc/nginx/sites-available/ai-task-decomposer /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# 8. Access application
open http://localhost
```

### 10.3 Docker Deployment (Optional)

**backend/Dockerfile:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**frontend/Dockerfile:**
```dockerfile
FROM node:18-alpine as builder

WORKDIR /app
COPY package*.json .
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

**docker-compose.yml:**
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: ai_task_decomposer
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: your_secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  backend:
    build: ./backend
    depends_on:
      - postgres
    environment:
      DATABASE_URL: postgresql://admin:your_secure_password@postgres:5432/ai_task_decomposer
      OLLAMA_HOST: http://host.docker.internal:11434
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app

  frontend:
    build: ./frontend
    depends_on:
      - backend
    ports:
      - "3000:80"

volumes:
  postgres_data:
```

```bash
# Deploy with Docker
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down
```

---

## 11. MONITORING & MAINTENANCE

### 11.1 Health Checks

```python
# backend/api/health.py
from fastapi import APIRouter
import psutil
import ollama

router = APIRouter()

@router.get("/health")
async def health_check():
    """Comprehensive health check"""
    
    # 1. Database check
    try:
        db.execute("SELECT 1")
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
    
    # 2. Ollama check
    try:
        response = await ollama.AsyncClient().list()
        ollama_status = "healthy"
        model_loaded = any(m.name.startswith("llama3.2") for m in response.models)
    except Exception as e:
        ollama_status = f"unhealthy: {str(e)}"
        model_loaded = False
    
    # 3. System resources
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    return {
        "status": "healthy" if db_status == "healthy" and ollama_status == "healthy" else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "components": {
            "database": db_status,
            "ollama": ollama_status,
            "model_loaded": model_loaded
        },
        "resources": {
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_available_gb": round(memory.available / (1024**3), 2),
            "disk_percent": disk.percent
        }
    }
```

### 11.2 Logging Configuration

```python
# backend/config/logging.py
import logging
from logging.handlers import RotatingFileHandler

def setup_logging():
    """Configure application logging"""
    
    # Create logger
    logger = logging.getLogger("ai_task_decomposer")
    logger.setLevel(logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)
    
    # File handler (rotate at 10MB, keep 5 backups)
    file_handler = RotatingFileHandler(
        'logs/app.log',
        maxBytes=10*1024*1024,
        backupCount=5
    )
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(file_formatter)
    
    # Add handlers
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    return logger
```

### 11.3 Metrics Collection

```python
# backend/middleware/metrics.py
from fastapi import Request
import time
import prometheus_client as prom

# Metrics
request_count = prom.Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

request_latency = prom.Histogram(
    'http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint']
)

llm_inference_time = prom.Histogram(
    'llm_inference_duration_seconds',
    'LLM inference time',
    ['model']
)

@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    """Track request metrics"""
    
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    
    # Record metrics
    request_count.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()
    
    request_latency.labels(
        method=request.method,
        endpoint=request.url.path
    ).observe(duration)
    
    return response

# Expose metrics endpoint
@app.get("/metrics")
async def metrics():
    return Response(
        prom.generate_latest(),
        media_type="text/plain"
    )
```

### 11.4 Backup Strategy

```bash
#!/bin/bash
# scripts/backup.sh

BACKUP_DIR="/home/user/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# 1. Backup database
pg_dump ai_task_decomposer > "$BACKUP_DIR/db_$TIMESTAMP.sql"

# 2. Backup uploaded files (if any)
tar -czf "$BACKUP_DIR/files_$TIMESTAMP.tar.gz" /path/to/uploads

# 3. Keep only last 7 days of backups
find "$BACKUP_DIR" -name "db_*.sql" -mtime +7 -delete
find "$BACKUP_DIR" -name "files_*.tar.gz" -mtime +7 -delete

# 4. Log backup completion
echo "Backup completed: $TIMESTAMP" >> "$BACKUP_DIR/backup.log"
```

```bash
# Add to crontab (daily at 2 AM)
crontab -e
0 2 * * * /home/user/ai-task-decomposer/scripts/backup.sh
```

---

## 12. USER DOCUMENTATION

### 12.1 Quick Start Guide

**Getting Started in 5 Minutes:**

1. **Create Your First Project**
   - Click "New Project" button
   - Enter project name (e.g., "Build Portfolio Website")
   - Describe your task in the text area (2-3 sentences minimum)
   - Click "Create & Decompose"
   - Wait 5-10 seconds while AI generates phases

2. **Navigate the Tree**
   - See your project broken into 3-7 main phases
   - Each phase shows: title, description, status badge
   - Green = completed, Blue = active, Gray = pending, Orange = modified

3. **Break Down a Phase**
   - Click any phase node
   - Right panel opens with details
   - Click "Break Down This Phase"
   - AI generates 3-8 subtasks
   - Review and approve suggested tasks

4. **Chat with AI About a Task**
   - Select any task node
   - Type questions in chat box at bottom
   - AI has full context of: parent phase, dependencies, previous chat
   - Ask for code examples, clarifications, suggestions

5. **Complete Tasks**
   - Click "Mark Complete" when done
   - AI auto-generates summary
   - Dependent tasks become unblocked
   - Progress bar updates

### 12.2 Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl + N` | New project |
| `Ctrl + /` | Focus search |
| `Ctrl + Enter` | Send chat message |
| `Escape` | Close detail panel |
| `Arrow Keys` | Navigate tree nodes |
| `Enter` | Open selected node |
| `Ctrl + D` | Decompose selected node |
| `Ctrl + Shift + C` | Mark node complete |
| `Ctrl + Z` | Undo last action |
| `Ctrl + F` | Find in tree |

### 12.3 Best Practices

**Writing Good Task Descriptions:**
```
❌ Bad: "Do the backend"
✅ Good: "Build FastAPI backend with user authentication, CRUD endpoints for products, and PostgreSQL database integration"

❌ Bad: "Fix bugs"
✅ Good: "Debug login form validation errors: email format check failing, password strength indicator not updating"
```

**When to Decompose Further:**
- Task seems too large (>8 hours of work)
- You're unsure where to start
- Task has multiple distinct parts
- You need to delegate subtasks

**When to Stop Decomposing:**
- Task is concrete and actionable
- Estimated time: 1-4 hours
- You know exactly what to do
- Further breakdown = micromanagement

**Managing Dependencies:**
- Add dependency if Task B needs output from Task A
- Example: "API Integration" depends on "API Design"
- Avoid over-constraining (not everything needs dependencies)
- System prevents circular dependencies automatically

---

## 13. TROUBLESHOOTING

### 13.1 Common Issues

**Problem:** AI responses are very slow (>20 seconds)

**Solutions:**
1. Check Ollama is running: `curl http://localhost:11434/api/tags`
2. Verify model loaded: `ollama list`
3. Check CPU usage: `htop` - should be 80-100% during inference
4. Reduce context size: Edit `MAX_CONTEXT_TOKENS` in config
5. Use smaller model: `ollama pull llama3.2:3b-instruct-q4_0`

---

**Problem:** Database connection errors

**Solutions:**
1. Check PostgreSQL is running: `systemctl status postgresql`
2. Verify connection string: `psql -h localhost -U your_user -d ai_task_decomposer`
3. Check logs: `tail -f logs/app.log`
4. Reset connection pool: Restart backend service

---

**Problem:** Tree visualization not loading

**Solutions:**
1. Open browser console (F12) - check for errors
2. Verify API is reachable: `curl http://localhost:8000/api/health`
3. Clear browser cache: Ctrl+Shift+Delete
4. Rebuild frontend: `npm run build`

---

**Problem:** AI generates irrelevant suggestions

**Solutions:**
1. Provide more context in initial task description
2. Edit AI suggestions before approving
3. Adjust temperature: Lower = more focused (try 0.5)
4. Try different prompt: Click "Regenerate"

---

**Problem:** "Model not found" error

**Solutions:**
```bash
# List available models
ollama list

# Pull correct model
ollama pull llama3.2:3b-instruct-q4_K_M

# Verify it works
ollama run llama3.2:3b-instruct-q4_K_M "test"

# Restart backend
systemctl restart ai-task-decomposer
```

---

## 14. FUTURE ENHANCEMENTS (Post-MVP)

### 14.1 Roadmap (6-12 Months)

**Q1 2026 (Weeks 7-12):**
- [ ] Code execution within nodes (sandboxed)
- [ ] File upload support (attach images, docs to nodes)
- [ ] Export to GitHub Issues/Jira
- [ ] Template library (save/share project structures)
- [ ] Dark mode UI

**Q2 2026:**
- [ ] Multi-project dashboard
- [ ] Gantt chart view (timeline visualization)
- [ ] Collaboration (share project read-only link)
- [ ] Mobile app (React Native)
- [ ] Voice input for chat

**Q3 2026:**
- [ ] Git integration (auto-commit on node completion)
- [ ] Calendar integration (deadlines, reminders)
- [ ] Advanced analytics (velocity, burndown charts)
- [ ] Plugin system (extensibility)
- [ ] Cloud sync (optional, encrypted)

**Q4 2026:**
- [ ] Team version (multi-user support)
- [ ] Real-time collaboration (WebSocket)
- [ ] Role-based access control
- [ ] Audit logs
- [ ] SSO integration

### 14.2 Research Explorations

**AI Model Upgrades:**
- Experiment with Llama 3.1 70B (if hardware upgraded)
- Fine-tune model on successful project decompositions
- Multi-model ensemble (use different models for different tasks)

**Advanced Features:**
- Automatic task prioritization (AI suggests optimal work order)
- Risk prediction (identify likely blockers before they occur)
- Code review integration (AI checks code in completed tasks)
- Smart notifications (alert when dependent task completes)

**Performance Optimizations:**
- Model quantization experiments (2-bit, 3-bit)
- Prompt compression techniques
- Context caching at multiple levels
- Incremental tree loading (virtualization)

---

## 15. APPENDIX

### 15.1 Technology Justifications

**Why Llama 3.2 3B over GPT-4?**
- ✅ Zero API costs (local inference)
- ✅ Complete data privacy
- ✅ No rate limits
- ✅ Offline capability
- ✅ 128K context window (sufficient for hierarchical trees)
- ❌ Slower inference (acceptable with streaming UX)
- ❌ Slightly lower quality (but "good enough" for task planning)

**Why PostgreSQL over MongoDB?**
- ✅ JSONB combines relational + document flexibility
- ✅ Recursive queries for tree operations (WITH RECURSIVE)
- ✅ Better transaction support (ACID compliance)
- ✅ Mature ecosystem (pgAdmin, backups, replication)
- ✅ Better for structured relationships (nodes, messages, projects)

**Why React Flow over D3.js?**
- ✅ Built for interactive node graphs
- ✅ Less code to maintain
- ✅ Better DX (developer experience)
- ✅ Built-in features: zoom, pan, minimap
- ✅ React-native integration (future mobile app)

**Why FastAPI over Flask/Django?**
- ✅ Native async support (critical for streaming responses)
- ✅ Automatic API docs (Swagger UI)
- ✅ Type safety (Pydantic models)
- ✅ Modern Python (3.11+ features)
- ✅ WebSocket support (future real-time features)

### 15.2 Glossary

**Node:** A single task/phase in the project tree
**Decomposition:** Breaking a high-level task into smaller subtasks
**Context:** The information provided to AI (parent summary, dependencies, chat history)
**Token:** Unit of text processed by AI (~4 characters)
**Materialized Path:** Tree representation using path strings (e.g., "1.2.3")
**Streaming Response:** AI output sent incrementally (SSE protocol)
**Quantization:** Model compression technique (reduces size/memory)
**Prompt Caching:** Storing AI responses to avoid recomputation
**Dependency:** Relationship where Task B requires Task A to complete first
**Status Propagation:** Automatic updating of descendant statuses when ancestor changes

### 15.3 References

**Documentation:**
- Ollama: https://ollama.com/docs
- Llama 3.2: https://ai.meta.com/llama
- FastAPI: https://fastapi.tiangolo.com
- React Flow: https://reactflow.dev/docs
- SQLAlchemy: https://docs