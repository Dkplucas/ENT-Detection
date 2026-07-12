# System Architecture

## High-Level Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                      Social Media Platforms                       │
│              Reddit    YouTube    TikTok    Instagram             │
└────────────────────────┬─┬─────────────────┬───────────────────┘
                         │ │                 │
                ┌────────▼─▼─────────────────▼────────┐
                │      Collector Layer                 │
                │  • Reddit API (OAuth-less)           │
                │  • YouTube Data API (key required)   │
                │  • TikTok API (with fallback)        │
                │  • Instagram Graph API (optional)    │
                └────────┬──────────────────────────────┘
                         │
        ┌────────────────▼────────────────┐
        │  ItemCreate Models              │
        │  (Pydantic validation)          │
        └────────┬───────────────────────┘
                 │
        ┌────────▼──────────────┐
        │    SQLite Database    │
        │  (or PostgreSQL prod) │
        │  • Items table        │
        │  • Assessments table  │
        └────────┬──────────────┘
                 │
        ┌────────▼──────────────────────┐
        │   Assessment Pipeline          │
        │  1. Text preprocessing         │
        │  2. spaCy NLP pipeline         │
        │  3. Keyword detection          │
        │  4. scikit-learn classifier    │
        └────────┬──────────────────────┘
                 │
    ┌────────────▼────────────────┐
    │  Classification Result       │
    │  • Label (HARMFUL/SAFE)      │
    │  • Probability (0.0-1.0)     │
    └────┬──────────────────┬──────┘
         │                  │
    ┌────▼──────┐      ┌────▼──────────────┐
    │   Email    │      │   SSE Stream      │
    │  (SendGrid)│      │   (Real-time)     │
    └────┬──────┘      └────┬──────────────┘
         │                  │
    ┌────▼─────────────────▼────────┐
    │   Clinician Interfaces        │
    │  • Email notifications        │
    │  • Next.js dashboard          │
    │  • Live alert stream          │
    └───────────────────────────────┘
```

## Component Architecture

### 1. Backend API (FastAPI)

```
app/
├── main.py                 # App initialization, startup/shutdown
├── routes.py              # API endpoints
├── config.py              # Environment variable validation
├── logging_config.py      # Structured logging setup
├── database.py            # Database connection and session
├── models.py              # SQLModel ORM models
├── services.py            # Collectors, assessment, alerts
├── pipeline.py            # NLP classification pipeline
└── scheduler.py           # APScheduler background jobs
```

**Key Dependencies**:
- FastAPI: Web framework
- SQLModel: ORM + validation
- APScheduler: Background job scheduling
- Alembic: Database migrations
- spaCy: NLP and text processing
- scikit-learn: ML classification
- SendGrid: Email delivery
- Requests: HTTP client for API calls

### 2. Frontend Dashboard (Next.js)

```
frontend/
├── app/
│   ├── page.tsx           # Home page with dashboard
│   ├── layout.tsx         # Root layout
│   ├── globals.css        # Global styles
│   └── components/
│       └── AlertStream.tsx # Real-time alert component
├── .env.local             # Frontend env vars
└── next.config.mjs        # Next.js configuration
```

**Key Features**:
- Server-side rendering for initial page load
- Client-side EventSource for SSE alerts
- Responsive dashboard design
- API calls for items and assessments

### 3. Database Schema

```sql
-- Items collected from social media
CREATE TABLE item (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source VARCHAR NOT NULL,        -- 'reddit', 'youtube', 'tiktok', 'instagram'
  external_id VARCHAR NOT NULL,   -- ID from source platform
  title TEXT,                     -- Post/video title
  text TEXT,                      -- Full content
  author VARCHAR,                 -- Author name
  url VARCHAR NOT NULL,           -- Link to original
  published_at TIMESTAMP,         -- When posted
  classification VARCHAR,         -- 'harmful', 'concerning', 'safe' (nullable)
  score FLOAT,                    -- Confidence score 0.0-1.0
  harmful BOOLEAN,                -- Fast flag for alerts
  alert_sent BOOLEAN DEFAULT 0,   -- Was email sent?
  assessed_at TIMESTAMP,          -- When assessed
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(source, external_id)
);

-- Assessment results from classifier
CREATE TABLE assessment (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id INTEGER NOT NULL,
  label VARCHAR NOT NULL,         -- 'harmful', 'concerning', 'safe'
  probability FLOAT NOT NULL,     -- 0.0-1.0
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY(item_id) REFERENCES item(id)
);

-- APScheduler job store for persistent scheduling
CREATE TABLE apscheduler_jobs (
  id VARCHAR(191) PRIMARY KEY,
  next_run_time FLOAT,            -- Unix timestamp of next execution
  job_state BLOB NOT NULL         -- Pickled job state
);
```

### 4. Data Collectors

```
Reddit Collector
├── Input: Search terms (env var)
├── API: https://www.reddit.com/search.json
├── Auth: User-Agent header only
├── Rate: ~10 requests per minute
└── Output: Unparsed posts with comments

YouTube Collector
├── Input: Search terms (env var)
├── API: YouTube Data API v3
├── Auth: API key required
├── Rate: 100-1000 quota units per request
└── Output: Video metadata from snippets

TikTok Collector
├── Input: Search terms (env var)
├── API: Official TikTok API (recommended)
├── Auth: API key required
├── Fallback: Hashtag metadata without auth
├── Rate: Depends on API tier
└── Output: Video metadata and description

Instagram Collector
├── Input: Search terms (env var)
├── API: Instagram Graph API
├── Auth: Business account + API access token
├── Fallback: Hashtag metadata
├── Rate: 200 requests per hour
└── Output: Post content and engagement metrics
```

### 5. Assessment Pipeline

```
Assessment Flow
│
├─ Text Preprocessing
│  ├─ Lowercase
│  ├─ Whitespace normalization
│  ├─ Special character removal
│  └─ spaCy tokenization
│
├─ Keyword Detection (Fast path)
│  ├─ Check for ENT-specific keywords
│  │  └─ Keywords: ear infection, hearing loss, tonsillitis, ...
│  └─ If match: immediate classification as HARMFUL
│
├─ Machine Learning Classification (Full path)
│  ├─ TF-IDF vectorization (unigrams + bigrams)
│  ├─ Logistic Regression prediction
│  └─ Output: [probability of each class]
│
└─ Final Decision
   ├─ Label: argmax(probabilities)
   ├─ Score: max(probabilities)
   └─ Harmful flag: (label == 'harmful')
```

**Model Architecture**:
- Input: Raw text (title + body)
- Preprocessing: scikit-learn TfidfVectorizer
- Classification: LogisticRegression
- Output: {label, probability, harmful}

## Request/Response Flow

### 1. Manual Collection Request

```http
POST /api/collect
X-API-Key: your-api-key

Response:
{
  "status": "collection started",
  "message": "Collection jobs queued"
}
```

Flow:
1. Verify API key
2. Call services.run_collectors()
3. For each collector (Reddit, YouTube, TikTok, Instagram):
   - Fetch items from platform
   - Save to database
   - Emit SSE event
4. Return response

### 2. Manual Assessment Request

```http
GET /api/assess
X-API-Key: your-api-key

Response:
{
  "status": "assessment started",
  "message": "Assessment jobs queued"
}
```

Flow:
1. Verify API key
2. Call services.assess_pending()
3. Load spaCy model
4. For each unclassified item:
   - Classify with pipeline
   - Save classification
   - If harmful: send email alert
   - Emit SSE event
5. Return response

### 3. Items List Request

```http
GET /api/items?limit=50

Response:
[
  {
    "id": 1,
    "source": "reddit",
    "title": "Ear infection home remedy",
    "text": "Using apple cider vinegar...",
    "url": "https://reddit.com/...",
    "classification": "harmful",
    "score": 0.92,
    "created_at": "2026-07-05T10:30:00"
  },
  ...
]
```

### 4. Real-time Alert Stream (SSE)

```http
GET /api/alerts

Server events:
data: New item collected: reddit abc123

data: Item assessed: 1 label=harmful score=0.92

data: Alert email sent: 1
```

Connection setup:
1. Client opens EventSource connection
2. Server adds client to active connections
3. Server emits events to all connected clients
4. Events: collection, assessment, alerts
5. Client closes: EventSource.close()

## Security Architecture

```
Internet
    │
    ├─ HTTPS/TLS (in production)
    │
Reverse Proxy (Nginx)
    │
    ├─ Rate limiting (slowapi)
    ├─ CORS validation (restricted origins)
    ├─ Security headers
    │   ├─ X-Content-Type-Options: nosniff
    │   ├─ X-Frame-Options: DENY
    │   └─ Strict-Transport-Security
    │
FastAPI Application
    │
    ├─ API Key authentication (sensitive endpoints)
    ├─ Input validation (Pydantic models)
    ├─ SQL injection prevention (SQLModel ORM)
    ├─ Error handling (no stack traces in response)
    │
Database
    └─ No plaintext credentials in code
    └─ Environment variables for secrets
    └─ Connection string from config
```

## Scaling Strategy

### Current (Development)
- Single backend process
- SQLite database
- In-memory job queue
- Synchronous API

### Production Scaling
1. **Database Layer**
   - PostgreSQL instead of SQLite
   - Connection pooling (pgBouncer)
   - Read replicas for high volume

2. **Backend Layer**
   - Multiple FastAPI instances
   - Load balancer (Nginx, AWS ELB)
   - Horizontal scaling with Docker

3. **Job Scheduling**
   - APScheduler with database backend
   - Distributed job execution
   - Task queue (Celery + Redis) for future

4. **Caching**
   - Redis for session data
   - CDN for static assets
   - API response caching

## Performance Considerations

### Bottlenecks & Solutions

| Bottleneck | Cause | Solution |
|------------|-------|----------|
| Slow collection | API timeouts | Retry logic, async requests |
| Memory: spaCy model | Loaded once per assessment | Cache in memory or process |
| Database locked | Concurrent writes | PostgreSQL instead of SQLite |
| SSE delays | Single-threaded queue | Background task pool |
| High CPU: classification | Large vectorization | Model pruning, GPU support |

### Optimization Techniques

1. **Collection**
   - Parallel requests per collector
   - Retry with exponential backoff
   - Timeout management

2. **Assessment**
   - Batch processing (assess multiple items at once)
   - Cache spaCy model in memory
   - Async classification

3. **Database**
   - Index on frequently queried columns
   - Partition large tables by source
   - Regular vacuum/analyze

## Technology Stack Summary

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Backend | FastAPI | Web framework |
| Database | SQLite / PostgreSQL | Data persistence |
| ORM | SQLModel | Database abstraction |
| Migrations | Alembic | Schema management |
| NLP | spaCy | Text processing |
| ML | scikit-learn | Classification |
| Scheduling | APScheduler | Background jobs |
| Frontend | Next.js 14 | Dashboard UI |
| Communication | SSE | Real-time alerts |
| Email | SendGrid | Notifications |
| Containerization | Docker | Deployment |

## Module Dependencies

```
app/main.py
├── config.py
├── logging_config.py
├── routes.py
│   ├── services.py
│   │   ├── pipeline.py
│   │   ├── database.py
│   │   └── models.py
│   └── database.py
├── database.py
├── scheduler.py
│   └── services.py
└── Alembic

frontend/app/page.tsx
├── components/AlertStream.tsx
│   └── (EventSource to /api/alerts)
└── globals.css
```

## Error Handling & Recovery

```
Collection Error
├─ Network timeout → Retry with backoff
├─ API rate limit → Respect headers, backoff
├─ Invalid response → Log and continue
└─ Database error → Rollback, log, retry

Assessment Error
├─ Missing spaCy model → Error log, abort
├─ Classification failure → Log, mark failed
├─ Email send failure → Log, continue
└─ Database error → Rollback, log, retry

Recovery Mechanisms
├─ APScheduler retries failed jobs
├─ Alembic migrations on startup
├─ Structured error logging
└─ Health checks on all dependencies
```
