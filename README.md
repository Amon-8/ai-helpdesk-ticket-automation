
# AI Helpdesk Ticket Automation

### Local AI-Powered IT Support and Security Ticket Triage

A locally hosted AI-assisted IT helpdesk system built using **Python, osTicket, MySQL, Ollama Qwen3 8B, SQLite and Streamlit**.

The project automates the collection and initial analysis of IT support tickets, recommends priorities and support teams, and provides a dashboard where technicians can investigate tickets and review AI-generated recommendations.

It was developed as a hands-on portfolio project demonstrating practical IT support, cybersecurity, automation, database integration and responsible AI implementation.

**Key principles:**
- Free, locally hosted AI processing without paid API credits
- Automated ticket monitoring and initial triage
- Security-focused incident classification
- Human oversight of AI-generated recommendations
- Read-only integration with the osTicket database
- No automatic customer responses or account changes

This is a personal laboratory project, not a production deployment.

---

## 1. System Architecture

The system collects tickets from a locally hosted osTicket environment, processes them using Python and an optional local AI model, and stores the resulting analysis for technician review.

```mermaid
flowchart TD
    A["osTicket Support Portal"] --> B["MySQL Database"]
    B -->|"Read-only SQL access"| C["Python Ticket Watcher"]
    C -->|"New tickets every 60 seconds"| D["Python Triage Pipeline"]
    E["Synthetic JSONL Tickets"] --> D
    D <-->|"Local AI inference"| F["Ollama Qwen3 8B"]
    D --> G["SQLite Ticket Database"]
    G --> H["Streamlit Dashboard"]
    H --> I["Technician Review"]
    I -->|"Approval or changes requested"| G
```

### How the workflow operates

1. A support ticket is created in the osTicket portal.
2. The Python watcher checks the osTicket MySQL database every 60 seconds.
3. New tickets are retrieved using a read-only database account.
4. Python extracts the ticket information and performs initial triage.
5. The local Ollama Qwen3 8B model can generate a summary, classification and draft response.
6. Classification results and recommendations are stored in SQLite.
7. The Streamlit dashboard displays ticket statistics and investigation details.
8. A technician reviews the recommendations and either approves them or requests changes.
9. The application records the review decision, notes and status changes locally.

The dashboard does not automatically update osTicket or send the AI-generated draft responses.

---

## 2. Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.13 | Ticket ingestion, automation, classification and processing |
| osTicket | Web-based IT support ticketing platform |
| Docker | Hosting the separate local osTicket and MySQL lab |
| MySQL | Source database for osTicket tickets |
| PyMySQL | Read-only database integration |
| Ollama | Local AI model execution |
| Qwen3 8B | AI-assisted ticket analysis and draft responses |
| SQLite | Local storage for processed tickets and reviews |
| Streamlit | Interactive technician dashboard |
| pandas | Dashboard data processing and presentation |
| Git and GitHub | Version control and portfolio documentation |

The original rules-based ticket pipeline uses Python's standard library and can run without Docker, Ollama or additional Python packages.

---

## 3. Implemented Features

### Automatic Ticket Monitoring

The `osticket_watch.py` script monitors the local osTicket database for newly created tickets.

- Polling interval: 60 seconds
- Read-only MySQL access
- Ticket subject and message extraction
- Basic HTML-to-text conversion
- Incremental ticket processing using checkpoint tracking
- Duplicate ticket ID prevention during ingestion
- Error handling and retry on the next polling cycle

The watcher runs in an open PowerShell window and can be stopped using `Ctrl+C`.

It does not install a Windows scheduled task or background service.

### AI-Assisted Ticket Triage

The Python pipeline uses deterministic classification rules and optional AI analysis.

The local Qwen3 8B model can generate:

- Ticket summaries
- Suggested priorities
- Incident categories
- Recommended support teams
- Draft technician responses

Supported categories include:

- Security
- Identity & Access
- Network
- Hardware
- Software
- Other

Security and outage rules provide a baseline classification. The AI cannot downgrade explicit high-priority or critical conditions identified by those rules.

If Ollama is unavailable, the pipeline falls back to rule-based triage.

### Ticket Prioritisation and Routing

The system recommends priorities using four levels:

| Priority | Example |
|---|---|
| Low | Routine hardware or general support request |
| Medium | Individual user unable to access a service |
| High | Suspicious authentication activity or potential compromise |
| Critical | Organisation-wide outage affecting essential operations |

Suggested teams include Security Operations, IAM / Service Desk, Network Support, Desktop Support and Applications Support.

Team assignments are recommendations within the local application. They are not automatically applied to osTicket.

### Streamlit Dashboard

The dashboard provides:

- Total ticket count
- Tickets pending review
- High- and critical-priority counts
- Possible duplicate ticket counts
- Live ticket queue
- Priority, category and status filters
- Ticket analytics
- Individual ticket investigation
- AI-generated summaries and draft responses
- Technician review controls
- Review history

The main ticket queue refreshes every 30 seconds.

A **Reload Ticket Details** button is available to update the ticket selection interface after new imports.

### Technician Review and Audit Trail

Technicians can:

1. Select a ticket for investigation.
2. Read the original support request.
3. Examine the AI-generated analysis.
4. Review the suggested response.
5. Approve the recommendation or request changes.
6. Record review notes.

Review history includes timestamps, reviewer details, decisions, notes and status transitions.

Review decisions are stored locally in SQLite.

They do not automatically modify osTicket records, send emails or resolve support tickets.

---

## 4. Requirements

### Basic Python Lab

- Windows 11
- Python 3.13
- PowerShell

No Docker, additional Python packages or paid AI services are required for the initial rules-based demonstration.

### Extended AI and osTicket Lab

- Ollama with the `qwen3:8b` model
- Running local osTicket and MySQL environment
- Python packages: PyMySQL, pandas and Streamlit
- Read-only MySQL account with access to the required osTicket tables

The osTicket Docker environment is maintained as a separate lab project and is not included in this repository.

Related project:

[osTicket Docker Helpdesk Lab](https://github.com/Amon-8/osticket-docker-helpdesk-lab)

---

## 5. Installation and Setup

Open PowerShell and navigate to the project directory.

For an existing local installation:

```powershell
cd "$HOME\Documents\helpdesk-ai-pipeline"
```

Alternatively, clone this repository:

```powershell
git clone https://github.com/Amon-8/ai-helpdesk-ticket-automation.git
cd ai-helpdesk-ticket-automation
```

### Install Additional Python Packages

For the extended osTicket and dashboard functionality:

```powershell
py -3.13 -m pip install pymysql pandas streamlit
```

### Prepare Local AI

Install Ollama separately if required.

Download the Qwen3 8B model:

```powershell
ollama pull qwen3:8b
```

Verify the model is installed:

```powershell
ollama list
```

Ollama normally exposes its local API at:

`http://127.0.0.1:11434`

The local AI component is optional for the initial rules-based pipeline.

---

## 6. First Run — Synthetic Ticket Demonstration

The repository includes `sample_tickets.jsonl`, containing five fictional IT support requests.

Run:

```powershell
py -3.13 pipeline.py ingest --file sample_tickets.jsonl
```

Display the imported tickets:

```powershell
py -3.13 pipeline.py list
```

Generate a Markdown report:

```powershell
py -3.13 pipeline.py export
```

Open the report:

```powershell
notepad .\reports\triage.md
```

The pipeline stores ticket information in:

`data/tickets.sqlite3`

Tickets with previously imported IDs are skipped. The system also flags possible duplicate subjects from the same email address.

Possible duplicates are not automatically merged or deleted.

### Run the Synthetic Demonstration with AI

To run a separate AI demonstration without deleting existing ticket data:

```powershell
py -3.13 pipeline.py --db .\data\ai-demo.sqlite3 ingest --file sample_tickets.jsonl --ai
```

Then inspect the AI demonstration queue:

```powershell
py -3.13 pipeline.py --db .\data\ai-demo.sqlite3 list
```

This uses local Ollama where available.

If the model is unavailable, the pipeline records a rules-based fallback.

---

## 7. Automatic osTicket Integration

The completed lab includes a working integration with a separately hosted osTicket installation.

### Database Connection

The current laboratory configuration uses:

| Setting | Configuration |
|---|---|
| Database host | `127.0.0.1` |
| MySQL host port | `3307` |
| Database | `osticket` |
| Database account | `ai_ticket_reader` |
| Permissions | Read-only access to required tables |

These values reflect the local lab configuration and may need changing for another installation.

The database password is requested interactively and is not hardcoded in the watcher.

### Start the Ticket Watcher

Make sure the local osTicket MySQL service is running.

Open PowerShell in the project directory:

```powershell
py -3.13 osticket_watch.py
```

Enter the read-only database account password when prompted.

The watcher checks for newly created tickets every 60 seconds and passes eligible records to the Python triage pipeline.

Imported tickets are stored in SQLite and become available in the dashboard.

Checkpoint information is stored locally to help prevent repeated imports.

Press `Ctrl+C` to stop monitoring.

**Important:** This lab currently substitutes fictional placeholder identity information during osTicket imports rather than reproducing the original requester's name and email. However, ticket subjects and message bodies are still processed. The watcher does not automatically redact all sensitive content.

Use fictional or explicitly authorised lab tickets only.

---

## 8. Start the AI Helpdesk Dashboard

Open a second PowerShell window while leaving the ticket watcher running.

Navigate to the project directory:

```powershell
cd "$HOME\Documents\helpdesk-ai-pipeline"
```

Start Streamlit:

```powershell
py -3.13 -m streamlit run dashboard.py
```

Open the dashboard in your local browser:

`http://127.0.0.1:8501`

The dashboard allows technicians to view incoming tickets, inspect AI recommendations and record review decisions.

Ticket data is read from the local SQLite database.

Review decisions are stored locally and do not automatically change osTicket tickets.

Keep the Streamlit PowerShell window open while using the dashboard.

---

## 9. Security Incident Demonstration — MFA Fatigue

One fictional test scenario involves a user receiving repeated unexpected Microsoft Authenticator approval requests.

### Original Incident

The user reports receiving several Microsoft Authenticator notifications that they did not initiate.

They deny the requests but continue receiving additional prompts.

### AI Classification

| Field | Result |
|---|---|
| Category | Security |
| Priority | High |
| Suggested Team | Security Operations |
| Potential Threat | MFA fatigue / account compromise |
| Analysis Engine | Ollama Qwen3 8B |

### Security Investigation Considerations

The dashboard highlights several recommended investigation steps:

- Advise the user not to approve unexpected MFA requests.
- Verify Microsoft Entra sign-in and authentication logs.
- Investigate unfamiliar authentication attempts and sessions.
- Escalate suspicious activity to Security Operations.
- Follow documented incident-response procedures.
- Require appropriate authorisation before account or session containment actions.

### Human Review

The technician reviews the AI-generated response and selects **Request changes**.

The review notes explain that the draft should provide clearer guidance about unexpected MFA prompts, incident reporting and investigation requirements.

The change request is recorded in the local review history.

This demonstrates the importance of validating AI recommendations instead of automatically accepting them.

---

## 10. Optional Local JSONL Inbox Monitoring

In addition to the osTicket MySQL watcher, the original pipeline supports monitoring a local folder for JSONL ticket files.

Run:

```powershell
py -3.13 pipeline.py watch --dir inbox --interval 60 --ai
```

Place new `.jsonl` files in the `inbox` folder.

Each JSON line should contain:

- `name`
- `email`
- `subject`
- `message`

Optional fields include `id` and `submitted_at`.

The pipeline checks the folder every 60 seconds and skips previously ingested ticket IDs.

Press `Ctrl+C` to stop.

This is a separate input method from `osticket_watch.py`.

---

## 11. Optional osTicket API Ticket Creation

The project also includes a separate, opt-in function for creating an osTicket ticket through its API.

This feature is distinct from the read-only database watcher.

It is disabled unless an individual ticket is approved and the user explicitly runs the posting command.

The osTicket API supports ticket creation but does not provide a general-purpose interface for modifying or closing existing tickets.

### Configuration

Configure an enabled API key in the osTicket administration interface and associate it with the permitted source IP.

Set the required environment variables in your current PowerShell session:

```powershell
$env:OSTICKET_URL = 'http://localhost:8080'
$env:OSTICKET_API_KEY = 'YOUR_PRIVATE_API_KEY'
```

These are examples. Never commit an actual API key.

To approve a local ticket using the command-line interface:

```powershell
py -3.13 pipeline.py approve LAB-002
```

To explicitly create the approved ticket in osTicket:

```powershell
py -3.13 pipeline.py post LAB-002 --confirm
```

The posting function creates a new ticket. It does not update the original osTicket ticket or send the AI draft response.

The optional API posting integration has not been validated end-to-end against every osTicket configuration.

Do not use it with real support tickets until the relevant configuration, permissions and safeguards have been verified.

---

## 12. Testing

Run the included Python unit tests:

```powershell
py -3.13 -m unittest discover -s tests -v
```

The tests cover core pipeline behaviour.

### Lab Data and Reset

Local data is stored in:

`data/tickets.sqlite3`

The local database can contain ticket history and technician review decisions.

Deleting it permanently removes that local data.

Only reset or delete the database when you intentionally want to start a fresh test environment.

Do not delete production or unrelated database files.

---

## 13. Screenshots & Demonstration

The following screenshots show the working Streamlit dashboard and technician review workflow.

All demonstrated scenarios are intended for laboratory use.

### 13.1 AI Helpdesk Dashboard

![AI Helpdesk Dashboard](screenshots/dashboard-overview.png)

The dashboard provides ticket statistics, high-priority incident counts, potential duplicate detection and a live support ticket queue.

The queue automatically refreshes every 30 seconds.

### 13.2 AI Ticket Investigation

![AI Ticket Investigation](screenshots/ticket-investigation1.png)

Technicians can inspect the original support request and review the suggested priority, category, support team and AI analysis source.

### 13.3 AI Investigation Summary and Security Review

![AI Investigation Summary and Security Review](screenshots/ticket-investigation2.png)

The local Qwen3 8B model generates an investigation summary and a draft response.

This example highlights a potential MFA fatigue attack and provides additional security investigation guidance.

The draft response is not automatically sent.

### 13.4 Technician Review

![Technician Review](screenshots/technician-review.png)

Technicians can approve AI recommendations or request changes and provide review notes explaining their decisions.

### 13.5 Review History and Audit Trail

![Review History](screenshots/review-history.png)

Review history records the technician's decision, timestamp, notes, previous status and updated status.

In this example, the technician requests changes to an AI-generated recommendation involving suspicious authentication activity.

---

## 14. Security and Privacy Considerations

This project incorporates several safeguards appropriate for a controlled laboratory environment.

### Read-Only Database Access

The osTicket watcher uses a restricted database account for reading ticket information.

It does not directly modify osTicket database records.

### Local AI Processing

AI analysis is performed through a locally hosted Ollama model.

No paid external AI API is required.

### Human Oversight

AI-generated classifications and responses are recommendations.

Technicians are responsible for reviewing the information before taking action.

### Controlled External Actions

The dashboard does not automatically send responses, change accounts or modify osTicket records.

The optional osTicket API ticket-creation operation requires a separate explicit command.

### Local Data Protection

The `.gitignore` file excludes local databases, checkpoints, temporary ticket exports, environment files and selected backup files from normal Git staging.

These exclusions do not replace the need for a manual security review before publishing.

### Limitations

- The system is not production-hardened.
- AI recommendations can be inaccurate and require verification.
- Imported ticket contents are not comprehensively anonymised.
- Duplicate detection uses simplified matching and can produce false positives.
- The dashboard does not include a production authentication or authorisation system.
- Review decisions do not automatically resolve incidents.
- Additional access controls, privacy protections, monitoring and testing would be required for production deployment.

---

## 15. Future Improvements

Potential next steps include:

- Add authentication and role-based access to the Streamlit dashboard.
- Expand incident-response workflows and escalation procedures.
- Improve duplicate detection using semantic similarity.
- Add SLA monitoring and business-hours escalation.
- Implement metrics for classification accuracy and false positives.
- Add automated tests for the osTicket watcher and dashboard.
- Implement improved sensitive-data detection and redaction.
- Create a supervised feedback dataset from technician review decisions.
- Add support for attachments with appropriate security controls.
- Improve installation automation and configurable database settings.

Any future integration that modifies osTicket tickets should require appropriate permissions, validation and human approval.

---

## 16. Project Files

```text
helpdesk-ai-pipeline/
|
|-- pipeline.py
|-- osticket_watch.py
|-- osticket_sync.py
|-- osticket_import.py
|-- test_osticket_connection.py
|-- dashboard.py
|-- sample_tickets.jsonl
|-- QUICKSTART.txt
|-- README.md
|-- .gitignore
|
|-- tests/
|   `-- test_pipeline.py
|
|-- example_output/
|   `-- example_triage.md
|
`-- screenshots/
    |-- dashboard-overview.png
    |-- ticket-investigation1.png
    |-- ticket-investigation2.png
    |-- technician-review.png
    `-- review-history.png
```

Additional local runtime directories are created as needed and are excluded from the repository.

---

## 17. References

- [osTicket API — Tickets](https://docs.osticket.com/en/latest/Developer%20Documentation/API/Tickets.html)
- [osTicket API Documentation](https://docs.osticket.com/en/latest/Developer%20Documentation/API%20Docs.html)
- [Ollama API Documentation](https://docs.ollama.com/api)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Python Documentation](https://docs.python.org/3/)

---

## Project Summary

This project demonstrates the integration of traditional IT support systems with locally hosted AI-assisted analysis.

It combines Python automation, MySQL data retrieval, rule-based classification, local LLM inference, SQLite storage and an interactive Streamlit dashboard.

The main objective is to improve initial ticket visibility, prioritisation and investigation while maintaining human control over support and security decisions.

**Status:** Functional local laboratory demonstration with ongoing improvements.
