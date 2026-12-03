# AI Helpdesk Support Ticket Pipeline — Free Local Lab

A local-first, portfolio-friendly IT support ticket triage system using **Python 3.13 + optional Ollama Qwen3 8B**. Starts with synthetic tickets and needs **no API credits, pip installs or Docker** for the first run.

## 1. Requirements
- Windows 11 and Python 3.13 (`py -3.13`), already installed in the user's SOC lab.
- Optional: Ollama running locally with `qwen3:8b` downloaded (`ollama list`).
- Optional later: osTicket Docker lab for **approved ticket creation** using API credentials.

## 2. First run (no Ollama required)
Open PowerShell in this extracted folder:

```powershell
py -3.13 pipeline.py ingest --file sample_tickets.jsonl
py -3.13 pipeline.py list
py -3.13 pipeline.py export
notepad .\reports\triage.md
```

Five synthetic requests are loaded, classified, prioritised and stored in `data/tickets.sqlite3`.
Repeated ingest is safe: ticket IDs already seen will be skipped. Duplicate *subjects* under the same email are flagged, never silently merged.

## 3. Run with free local AI
Reset your synthetic test database (only if you want to re-triage the fixture):

```powershell
Remove-Item .\data\tickets.sqlite3
py -3.13 pipeline.py ingest --file sample_tickets.jsonl --ai
py -3.13 pipeline.py export
notepad .\reports\triage.md
```

This calls Ollama on `127.0.0.1:11434`, model `qwen3:8b`, to suggest categories, priorities and replies. Deterministic rules still enforce high/critical security/outage signals. If Ollama isn't running, the program falls back to rules and labels its method. **AI drafts are not sent.**

## 4. Approve a ticket (local review only)

```powershell
py -3.13 pipeline.py show LAB-002
py -3.13 pipeline.py approve LAB-002
```

This records review approval in SQLite. No email is sent, and no change is made in osTicket.

## 5. Continuous local inbox without Task Scheduler

```powershell
py -3.13 pipeline.py watch --dir inbox --interval 60 --ai
```

Place new `.jsonl` files in the `inbox` folder. A line of JSON is one ticket, with `name`, `email`, `subject`, `message`; optional `id`, `submitted_at`.
The open PowerShell window handles imports once per minute; press **Ctrl+C** to stop. It does not install a background task or create the flashing blue windows from the earlier SOC project.

## 6. Optional: create an approved ticket in your osTicket Docker instance

Official osTicket API supports **ticket creation only**, not general editing, closing or assigning. The external posting feature is **off by default** and sends a ticket only after `approve` plus `post --confirm`.

1. In osTicket admin panel, go to **Manage → API Keys**; create an enabled ticket-creation key associated with the *actual source IP* osTicket sees (may differ due to Docker/NAT).
2. From PowerShell in your active session:

```powershell
$env:OSTICKET_URL = 'http://localhost:8080'  # Example ONLY; replace with your real osTicket address
$env:OSTICKET_API_KEY = 'PASTE_PRIVATE_KEY_HERE'
py -3.13 pipeline.py post LAB-002 --confirm
```

Only `http://localhost` / `127.0.0.1` and HTTPS addresses are accepted. `post` expects HTTP 201 from osTicket. This integration is untested against your specific Docker instance until the correct URL, permissions and API key are configured. Do not paste or commit keys into GitHub. Staff alerts and user autoresponses are disabled for the API-created tickets in this starter; adjust them in osTicket if desired.

**Team routing is a local recommendation**; map the team to osTicket's help topics / auto-assignment configuration yourself. The stock API does not provide generic updates to existing tickets.

## 7. Test and reset

```powershell
py -3.13 -m unittest discover -s tests -v
```

For a clean lab reset, delete `data/tickets.sqlite3` (this permanently deletes only the starter's local queue). Do not delete production ticket data.

## Safety and privacy
- All example addresses end in `example.com` and are fictitious.
- Don't submit passwords, MFA codes, health records or customer-sensitive content. Redact any real support data before AI processing.
- The model processes only locally through Ollama; `post --confirm` is the **only** osTicket network write operation.
- Model output is a suggestion, not an instruction. Require human review before emailing users, modifying accounts or making firewall changes.
- If you choose to use osTicket's native IMAP/POP3 email intake later, avoid creating a *second* duplicate importer for the same mailbox.

## Future improvements
- Import actual email using osTicket's native IMAP/POP3 fetch, or a separate consented mailbox connector.
- Map categories to real osTicket help topics and SLA policy.
- Add attachments policy, business-hours escalation, metrics, dashboards and stronger similarity-based duplicate detection.
- Introduce a supervised technician feedback dataset to measure routing accuracy and false positives.

## References
- https://docs.osticket.com/en/latest/Developer%20Documentation/API/Tickets.html
- https://docs.osticket.com/en/latest/Developer%20Documentation/API%20Docs.html
- https://docs.ollama.com/api
