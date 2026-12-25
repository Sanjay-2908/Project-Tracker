# Project Tracker: design

Status: draft, awaiting approval

## Intent
One common portal where project teams run large projects and track them end to end:
activities, people, meetings, project mail and an AI assistant.

## Goals
- A personal portal for each engineer: any number of projects, tasks and personal work.
- A newcomer to a project can understand its story from the portal.
- Versioned history of project work and activities.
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
| Project manager | Create projects, add and remove members, manage activities, meetings, mail |
| Project lead | Assign and manage work on own projects; cannot add members |
| Engineer | See own projects, update assigned activities, send mail |

Project manager and lead are roles per project. The server checks permissions on every request.

## Personal portal
The home page shows the signed-in engineer's projects, assigned tasks and personal
work. Personal items are private to their owner: not visible to managers, other
engineers or project search.

## Joining a project
- Only that project's manager can add people, from the project's Team tab.
- The manager enters the engineer's email and shares the generated invite link.
- The link works once, only for that signed-in email, expires after 7 days and
  can be revoked. A forwarded link gives no access.

## Project story
- Overview: scope, goals, current status, key people.
- Links: repositories, drawings, shared folders, documents, with a short note each.
- Timeline: milestones, decisions (with reasons), major changes and meeting outcomes.
- Start here: an ordered reading list the manager keeps for new members.

## Version history
Applies to activities, project pages, links and uploaded documents.
- Every save creates a new version: who, when, what changed, optional note.
- Compare two versions; restore an old one (which creates a new version).
- History cannot be edited. Two people saving the same item: the second is told
  and shown the difference, nothing is silently overwritten.
- No branches or merging in the first release.
- Personal work history is private like the item.

## Screens
1. My portal (home): my projects, tasks, personal work, overdue, today's meetings.
2. Projects: list, then per project: Overview, Activities (table and board),
   Milestones, Team, Meetings, Mail, Links, Story, History.
3. Engineers: week-by-week availability (assigned, leave, free).
4. Calendar: meetings across my projects.
5. Mail: project mail by project, search, reply, compose.
6. AI assistant: side panel on every screen.
7. Admin: users, mail folders, AI settings.

## Data
User, Project, Membership, Milestone, Activity (owner, dates, status, percent,
priority), Comment, Allocation, Leave, Meeting, Attendee, MailMessage,
Attachment, AuditLog, PersonalItem, Invite, Link, Decision, Document, Version.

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
1. Sign-in, roles, projects, invites, activities and their version history,
   personal portal, project links.
2. Story page, documents and page versions.
3. Engineer availability, meetings, calendar.
4. Mail sync, filing, send.
5. AI assistant.

Each stage is usable on its own, with tests.

## Open items
- Classic or new Outlook on the host PC (new Outlook cannot be used by the pilot connector).
- Which AI service is allowed.
- Server and IT approval.

## Revision: technology stack (given by the owner, 2026-12-25)
This replaces "Stack" above, and the Outlook-on-a-PC mail connector.

| Layer | Technology |
|---|---|
| Sign-in | PingID (OIDC + PKCE) through Auth.js |
| Assistant and chat | Copilot Studio (web channel) or Microsoft 365 Agents SDK |
| Microsoft 365 grounding | Graph Copilot Retrieval API |
| Two-way sync | Graph Copilot connectors |
| Mail ingestion | Graph (Mail.Read, webhooks) with Celery and Redis |
| Web app | Next.js (TypeScript), FastAPI, PostgreSQL |

Points to settle before the mail and assistant stages:
- The Retrieval API acts as the signed-in Microsoft user, so PingID sign-in alone is not
  enough; users will also need a Microsoft Entra token.
- Graph webhooks need a publicly reachable HTTPS address.
- A Copilot connector must carry each project's member list as its access list, and must
  never index personal items or their history.
- Own passwords remain for the pilot; decide whether to remove them once SSO is live.
