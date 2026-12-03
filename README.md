
# SiteWatch — AI-Powered Website Uptime Monitor

SiteWatch is a full-stack website monitoring application that
tracks website availability, response times, and uptime.
It uses AI to explain detected incidents in simple language
and suggest practical troubleshooting steps.

## Features

- Add and remove website monitors
- Automatic website health checks
- UP, SLOW, and DOWN status classification
- Uptime percentage calculation
- Interactive response-time charts
- Manual health checks
- Website search and filtering
- Incident history and recovery tracking
- Real-time dashboard downtime notifications
- AI-powered incident explanations using Groq
- Persistent SQLite storage
- Basic SSRF protection
- Thread-safe duplicate check prevention
- Responsive dark-themed dashboard
- Paginated incident history
- Active and resolved incident filtering
- Expandable AI-powered incident explanations

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| HTTP Monitoring | Requests |
| Background Scheduling | APScheduler |
| Data Visualization | Chart.js |
| AI Provider | Groq |
| AI Model | openai/gpt-oss-20b |
| Testing | Pytest |
| Version Control | Git and GitHub |

## Project Structure

    sitewatch/
    ├── app.py
    ├── monitor.py
    ├── database.py
    ├── ai_service.py
    ├── security.py
    ├── config.py
    ├── requirements.txt
    ├── .env.example
    ├── .gitignore
    ├── README.md
    ├── static/
    │   ├── style.css
    │   └── script.js
    ├── templates/
    │   └── index.html
    └── tests/
        ├── test_monitor.py
        └── test_security.py

## Installation and Setup

### 1. Prerequisites

- Python 3.10 or later
- Git
- Groq API key for AI explanations
- Internet connection

Developed and tested using Python 3.13.5 on Windows.

### 2. Clone the repository

    git clone https://github.com/dvkahh/sitewatch.git
    cd sitewatch

### 3. Create a virtual environment

    python -m venv venv

Windows PowerShell:

    .\venv\Scripts\Activate.ps1

Linux or macOS:

    source venv/bin/activate

### 4. Install dependencies

    pip install -r requirements.txt

### 5. Configure environment variables

Copy `.env.example` to `.env`.

Windows PowerShell:

    Copy-Item .env.example .env

Linux or macOS:

    cp .env.example .env

Get an API key from https://console.groq.com/keys

Configure the following environment variables:

    GROQ_API_KEY=your_api_key_here
    GROQ_MODEL=openai/gpt-oss-20b
    CHECK_INTERVAL=60
    SLOW_THRESHOLD_MS=2000
    REQUEST_TIMEOUT=10
    DATABASE_PATH=sitewatch.db
    MAX_WEBSITES=20

Never commit your actual API key to version control.

### 6. Initialize the database

    python database.py

### 7. Start the application

    python app.py

Open http://127.0.0.1:5000 in your browser.

## How Monitoring Works

The application uses APScheduler to run background health
checks every 60 seconds by default.

A new website receives an initial health check immediately
after registration. Users can also trigger manual checks.

Each check records the website status, response time,
diagnostic error information, and timestamp.

### Status Classification

- UP: Successful HTTP response within the configured
  response-time threshold.
- SLOW: Successful HTTP response exceeding 2000 milliseconds.
- DOWN: HTTP error, connection failure, DNS failure,
  SSL verification failure, or request timeout.

The default HTTP request timeout is 10 seconds.

Both the monitoring interval and response-time threshold
can be configured through environment variables.

### Uptime Calculation

Uptime is calculated from recorded health checks:

    Uptime (%) = ((UP checks + SLOW checks)
                  / Total checks) × 100

SLOW websites are considered available because they
successfully respond, even when performance is degraded.

This is a check-based availability estimate rather than
an exact measurement of continuous uptime.

## AI Incident Analysis

SiteWatch integrates the Groq API using the
openai/gpt-oss-20b language model.

The AI analysis process is independent of the monitoring
engine:

1. The monitoring engine detects a problem.
2. Diagnostic information is stored in SQLite.
3. A background AI job runs every 30 seconds.
4. Up to five unexplained incidents are selected.
5. Diagnostic information is sent to the language model.
6. The model generates a plain-language explanation.
7. The explanation is stored and displayed in the dashboard.

Explanations are cached in the database to avoid repeated
API calls for successfully analyzed incidents.

If the AI service is unavailable, website monitoring
continues independently and pending explanations can
be retried.

The AI provides possible causes based on observed errors.
It does not claim to confirm the internal root cause of
a remote server failure.

## Incident Tracking and Alerts

When a website experiences a problem, an incident is
recorded with its status, error, and start time.

Recovery information is recorded when the website returns
to a healthy state.

The dashboard refreshes automatically every 10 seconds
and displays notifications when websites go down or recover.

Notifications currently require the dashboard to be open.


## Screenshots

### Monitoring Dashboard

![Dashboard](screenshots/dashboard.png)

### Website Monitors

![Website Monitors](screenshots/monitor.png)

### AI Incident Analysis

![AI Analysis](screenshots/ai_analysis.png)


## Security and Reliability

- HTTP and HTTPS URL validation
- Private and loopback IP address restrictions
- Cloud metadata address restrictions
- Non-standard port restrictions
- Automatic redirects disabled
- Environment-based API key management
- Parameterized SQL queries
- Maximum website monitor limit
- Thread-safe duplicate check prevention
- Escaping of user-provided frontend content

These safeguards are intended for a local MVP and are not
a complete production-grade security solution.

## Automated Testing

Run the test suite:

    python -m pytest tests/ -v

Test coverage includes:

- Successful website responses
- Website failures
- Request timeouts
- SSL errors
- Slow responses
- Restricted network addresses
- Unsupported protocols
- Restricted ports

Latest test result:

    15 passed in 1.85s

## Design Decisions

### Flask

Flask was selected because it provides a lightweight
framework for building REST APIs and serving the dashboard.

### SQLite

SQLite provides persistent storage without requiring
a separate database server.

### APScheduler

Background scheduling allows monitoring and AI analysis
to run independently of frontend interactions.

### Groq

Groq provides access to language models through a simple
API, allowing technical monitoring errors to be translated
into understandable explanations.

### Vanilla JavaScript

The frontend avoids unnecessary framework complexity
while supporting asynchronous API requests, interactive
charts, and dynamic dashboard updates.

## AI Tools Used During Development

ChatGPT was used to assist with:

- Application architecture and implementation
- Code generation and debugging
- Frontend design
- Security improvements
- Test development
- Documentation

Groq is used within the application to generate
runtime incident explanations.

## Current Limitations

- Monitoring is performed from a single network location.
- Local network latency may affect website status.
- Uptime is estimated from periodic health checks.
- Redirect destinations are not currently monitored.
- Dashboard notifications require an open browser.
- AI explanations are possible diagnoses, not verified
  root causes.
- SSRF protection does not fully prevent DNS rebinding.
- Duplicate check prevention is limited to one process.
- Sequential checks may delay monitoring cycles when
  several websites are unresponsive.
- The application does not currently include user
  authentication.

## Future Improvements

- Email, Slack, and webhook notifications
- Multi-location monitoring
- Configurable per-website monitoring intervals
- Custom response-time thresholds
- User authentication and authorization
- API rate limiting
- Stronger network-level SSRF protection
- Safe redirect handling
- PostgreSQL for larger deployments
- Dedicated monitoring workers
- Docker-based deployment
- Historical uptime reports
- SSL certificate expiry monitoring


## Author

Developed as a Website Uptime Monitor assignment.
