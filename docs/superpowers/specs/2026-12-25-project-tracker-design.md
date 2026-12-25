# Project Tracker: design

Status: draft, awaiting approval

## Intent
One common portal where project teams run large projects and track them end to end:
activities, people, meetings, project mail and an AI assistant.

## Goals
- A proper web application: designed UI/UX, backend API, database.
- All engineers use it. Several projects, each with its own team.
- One place to see progress, overdue work and who is free.

## Non-goals (first release)
- Replacing Outlook, or reading anyone's personal inbox.
- Native mobile apps (the web UI adapts to phones).
- Gantt scheduling with dependencies, costing, timesheets.

## Anti-goals
- A user seeing mail or data of a project they are not on.
- Anything sent in a user's name without that user pressing Send.
- Project mail reaching an outside AI service without company approval.

## Constraints
- Reading a Microsoft 365 mailbox from a web app may need IT admin approval.
- Hosting and use of company/customer mail need IT's agreement.
- The repository starts empty.

## Approaches
1. Pilot on an office PC, then move to a server. Quick to try; depends on that PC.
2. Company server from day one. Most robust; live use waits on IT.
3. Microsoft's own tools (SharePoint, Power Automate). Little code; limited UI.

Choice: a custom web application with its own UI and backend, so not 3.
Builder's call (to confirm): built server-ready, with mail and sign-in as
replaceable parts, piloted on one office PC until IT provides a server.

## Stack (builder's call)
- Frontend: React + TypeScript (Vite).
- Backend: Python, FastAPI, SQLAlchemy, Alembic migrations.
- Database: PostgreSQL (SQLite for local development).
- Background worker for mail sync.
- Sign-in: own accounts with hashed passwords for the pilot; Microsoft sign-in later.

## Roles
| Role | Can |
|---|---|
| Admin | Manage users and settings |
| Manager | See and edit all projects, view all engineers |
| Project lead | Manage own projects: team, activities, meetings, mail |
| Engineer | See own projects, update assigned activities, send mail |

The server checks permissions on every request.

## Screens
1. Dashboard: my tasks, overdue, project health, today's meetings.
2. Projects: list, then per project: Overview, Activities (table and board),
   Milestones, Team, Meetings, Mail.
3. Engineers: week-by-week availability (assigned, leave, free).
4. Calendar: meetings across my projects.
5. Mail: project mail by project, search, reply, compose.
6. AI assistant: side panel on every screen.
7. Admin: users, mail folders, AI settings.

## Data
User, Project, Membership, Milestone, Activity (owner, dates, status, percent,
priority), Comment, Allocation, Leave, Meeting, Attendee, MailMessage,
Attachment, AuditLog.

Project progress = average of activity percent, weighted equally.
Overdue = due date passed and status not Done.

## Mail
- Source: one shared project mailbox.
- A connector interface with two implementations: classic Outlook on the host
  PC (pilot), Microsoft Graph (server).
- Each message is filed by the project code in its subject or by folder.
  Unmatched mail waits in a queue visible to managers and admins only.
- Sync every few minutes, without duplicates; the screen shows last sync time.

## Meetings
Create in the portal; invite goes through the mail connector. A calendar file
(.ics) download works when no connector is set up. Clashes with other portal
meetings and leave are flagged.

## AI assistant
Summarise mail threads, draft replies, answer questions on activities and
availability. It only receives data the asking user may see. Provider is a
setting; off until one is approved. Mail access has its own switch. It drafts
and never sends or edits by itself.

## Build order
1. Sign-in, roles, projects, team, activities, dashboard.
2. Engineer availability, meetings, calendar.
3. Mail sync, filing, send.
4. AI assistant.

Each stage is usable on its own, with tests.

## Open items
- Classic or new Outlook on the host PC (new Outlook cannot be used by the pilot connector).
- Which AI service is allowed.
- Server and IT approval.
