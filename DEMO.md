# Real Estate AI Agent — Demo Script & Usage Guide

## Quick Start

```bash
# Terminal 1: Start the API server
cd /Users/dewang/Downloads/realtor_ai_agent
source venv/bin/activate
PYTHONPATH=. python3 -m uvicorn realtor.api:app --host 0.0.0.0 --port 18080

# Terminal 2: Start the Dashboard
cd /Users/dewang/Downloads/realtor_ai_agent/dashboard
npx next dev --port 3000
```

Open **http://localhost:3000/dashboard** in your browser.

---

## System Overview

| Service         | URL                                   |
|-----------------|---------------------------------------|
| Dashboard       | http://localhost:3000/dashboard        |
| API Server      | http://localhost:18080                 |
| Swagger Docs    | http://localhost:18080/docs            |
| WebSocket       | ws://localhost:18080/ws/dashboard      |

The dashboard has **4 pages** accessible from the left sidebar:

1. **Overview** — KPI stats, recent leads, upcoming showings, live status
2. **Leads** — Full lead table with filters, scoring, messaging, scheduling
3. **Showings** — Calendar view with reschedule/cancel actions
4. **Analytics** — Charts for pipeline, agent performance, channels

---

## Demo Script

### Step 1: Dashboard Overview

1. Open **http://localhost:3000/dashboard**
2. You'll see four KPI cards at the top:
   - **Active Leads** — number of leads in `active` or `new` status
   - **Scheduled Showings** — upcoming showings count
   - **Response Rate** — percentage of follow-ups that got a response
   - **Pipeline Value** — total budget of active leads (e.g., `$3.0M`)
3. The green **"Live"** badge in the top-right corner confirms the WebSocket connection is active. Real-time updates from the API will auto-refresh the page.
4. Below the KPIs you'll see:
   - **Recent Leads** (left) — 5 most recently added leads with intent score badges
   - **Upcoming Showings** (right) — next 5 scheduled showings with date cards
5. Click **"View all"** next to either section to jump to the full page.

---

### Step 2: Leads Page — View & Filter

1. Click **"Leads"** in the sidebar.
2. You'll see summary badges at the top: Total, Active, New, Under Contract, Cold.
3. The lead table shows all 8 leads with columns:
   - **Name** (with email/phone below)
   - **Status** (color-coded badge)
   - **Intent Score** (High/Medium/Low/Unscored badge)
   - **Budget** (range like `$350K - $500K`)
   - **Agent** (assigned agent name)
   - **Last Contact** (relative time: "Today", "3d ago", "Never")
   - **Actions** (icon buttons)

4. **Try the filters:**
   - Type `sarah` in the search box → only Sarah Johnson shows
   - Clear the search, set Status filter to **"Active"** → shows 5 active leads
   - Set Intent filter to **"High"** → shows only high-intent leads

---

### Step 3: Score a Lead with AI

1. On the Leads page, find a lead with a gray **"Unscored"** badge (e.g., Jessica Williams).
2. Click the **sparkle/star icon** (✨) in the Actions column.
3. The system runs the AI scoring engine, which evaluates:
   - Pre-approval status (+20 points)
   - Cash buyer (+15 points)
   - Urgency signals (+15 points)
   - Budget clarity (+10 points)
   - Showings attended (+10 each)
   - Follow-up response rate (+10 each)
   - Engagement recency (+10 / +5 points)
4. The lead's badge updates to **High** (green), **Medium** (amber), or **Low** (red) with a score out of 100.
5. Use the Intent filter dropdown to sort by intent level.

**API equivalent:**
```bash
curl -X POST http://localhost:18080/api/data/leads/lead_005/score
```

---

### Step 4: Send a Follow-Up Message

1. On the Leads page, click the **envelope icon** (✉️) on any lead row.
2. A modal appears: **"Send Message to {Name}"**
   - The channel (email/sms/whatsapp) is auto-selected from the lead's preference.
   - Type a message in the textarea, e.g.:
     ```
     Hi Sarah, I found a beautiful 4-bedroom home in Downtown
     that matches your criteria. Would you like to schedule
     a showing this week?
     ```
3. Click **"Send"**.
4. The follow-up is recorded in the system:
   - The lead's `last_contacted` timestamp updates
   - The lead's `follow_up_count` increments
   - The message appears in the follow-ups store
5. In production, the message would route through the configured channel adapter (SMTP for email, Twilio for SMS, WhatsApp bridge).

**API equivalent:**
```bash
curl -X POST http://localhost:18080/api/data/follow_ups \
  -H "Content-Type: application/json" \
  -d '{
    "lead_id": "lead_001",
    "agent_id": "agent_001",
    "channel": "email",
    "message_content": "Hi Sarah, I found a great property for you!"
  }'
```

---

### Step 5: Schedule a Property Showing

1. On the Leads page, click the **calendar icon** (📅) on a lead row.
2. A modal appears: **"Schedule Showing for {Name}"**
   - Enter a **Property ID** (e.g., `prop_003`)
   - Pick a **Date & Time** using the datetime picker
   - The **Agent** field auto-fills from the lead's assigned agent
3. Click **"Schedule"**.
4. The system runs conflict detection:
   - Checks the agent isn't already booked at that time (with 15-min buffer)
   - Validates the time is at least 2 hours in the future
   - Duration: 30-60 minutes
5. If no conflicts, the showing is created and appears on the Showings page.
6. If there's a conflict, you'll get an error explaining the collision.

**API equivalent:**
```bash
curl -X POST http://localhost:18080/api/data/showings \
  -H "Content-Type: application/json" \
  -d '{
    "lead_id": "lead_001",
    "property_id": "prop_003",
    "agent_id": "agent_001",
    "scheduled_at": "2026-03-10T14:00:00Z",
    "duration_minutes": 30,
    "notes": "Client prefers afternoon showings"
  }'
```

---

### Step 6: Manage Showings

1. Click **"Showings"** in the sidebar.
2. The top row shows four stat cards: **Today**, **Scheduled**, **Completed**, **Cancelled**.
3. The calendar view groups showings by date.
4. Use the **tab buttons** to switch views:
   - **Upcoming** — future showings only (default)
   - **Past** — completed/past showings
   - **All** — everything

5. **Reschedule a showing:**
   - Click **"Reschedule"** on any scheduled showing
   - Enter the new date/time in `YYYY-MM-DDTHH:MM` format
   - The system validates the new time slot for conflicts
   - The showing moves to the new date

6. **Cancel a showing:**
   - Click **"Cancel"** (red text) on any scheduled showing
   - A confirmation modal appears: *"Are you sure? This action cannot be undone."*
   - Click **"Cancel Showing"** to confirm, or **"Keep"** to go back
   - The showing status changes to `cancelled` and the card fades out

**API equivalents:**
```bash
# Reschedule
curl -X POST http://localhost:18080/api/data/showings/show_002/reschedule \
  -H "Content-Type: application/json" \
  -d '{"scheduled_at": "2026-03-10T15:00:00Z"}'

# Cancel
curl -X POST http://localhost:18080/api/data/showings/show_002/cancel
```

---

### Step 7: Analytics Dashboard

1. Click **"Analytics"** in the sidebar.
2. You'll see five charts in a two-column grid:

   **Lead Pipeline Funnel** (top-left)
   - Horizontal funnel bars showing lead counts per stage
   - Stages: New → Active → Under Contract → Closed → Cold → Lost
   - Each bar shows count + total budget value (e.g., `5 leads — $3.0M`)

   **Agent Performance Score** (top-right)
   - Bar chart comparing agents by performance score
   - Score = (leads × 10) + (showings × 15) + (closing_rate × 100)

   **Channel Effectiveness** (middle-left)
   - Pie chart showing follow-up distribution by channel
   - Labels show response counts: `Email (1/3 resp.)`

   **Lead Sources** (middle-right)
   - Pie chart showing where leads come from
   - Sources: Zillow, Website, Referral, Open House, Facebook Ad, Realtor.com

   **Lead Intent Distribution** (bottom)
   - Bar chart: High / Medium / Low / Unscored counts
   - Color-coded: green, amber, red, gray

3. Below the charts is the **Agent Performance Details** table:
   - Columns: Agent, Total Leads, Active, Showings, Follow-ups, Response Rate, Closing Rate
   - Response Rate and Closing Rate show visual progress bars

**API equivalent (get raw report data):**
```bash
# Available report types:
curl "http://localhost:18080/api/data/analytics/daily?report=daily_summary"
curl "http://localhost:18080/api/data/analytics/daily?report=lead_pipeline"
curl "http://localhost:18080/api/data/analytics/daily?report=agent_performance"
curl "http://localhost:18080/api/data/analytics/daily?report=showing_report"
curl "http://localhost:18080/api/data/analytics/daily?report=channel_effectiveness"
```

---

### Step 8: Real-Time Updates (WebSocket)

The dashboard automatically connects to the WebSocket at `ws://localhost:18080/ws/dashboard`.

1. Watch for the **"Live"** badge (green dot) in the top-right corner of the Overview page.
2. When any mutation happens through the API (score a lead, send a follow-up, schedule/cancel a showing), the dashboard receives a real-time broadcast and refreshes data automatically.
3. To demonstrate:
   - Open the dashboard in one browser tab
   - In another terminal, score a lead via API:
     ```bash
     curl -X POST http://localhost:18080/api/data/leads/lead_007/score
     ```
   - Watch the dashboard update the lead's intent badge without refreshing

**WebSocket events:**
| Event               | Trigger                     |
|---------------------|-----------------------------|
| `snapshot`          | Initial connection          |
| `lead_scored`       | Lead scoring completed      |
| `follow_up_created` | Follow-up message sent      |
| `showing_scheduled` | New showing created         |
| `showing_cancelled` | Showing cancelled           |
| `showing_rescheduled` | Showing time changed      |

---

## Sample Data

The system comes pre-loaded with:

| Data          | Count | Examples                                                   |
|---------------|-------|------------------------------------------------------------|
| Leads         | 8     | Sarah Johnson, Michael Chen, Emily Rodriguez, ...          |
| Properties    | 10    | 123 Main St ($425K), 456 Oak Ave ($375K), ...              |
| Agents        | 3     | Lisa Martinez (32%), James Park (41%), Maria Santos (28%)  |
| Showings      | 4+    | Scheduled, completed, and cancelled showings               |
| Follow-ups    | 3+    | Email, SMS, and WhatsApp messages                          |

### Lead Statuses
- **New** (purple) — freshly added, not yet engaged
- **Active** (blue) — currently being worked
- **Under Contract** (green) — deal in progress
- **Closed** (green) — deal completed
- **Cold** (gray) — unresponsive or low priority
- **Lost** (gray) — deal fell through

### Intent Scores
- **High** (green, 70-100) — ready to buy, pre-approved, urgent
- **Medium** (amber, 40-69) — interested but not ready
- **Low** (red, 0-39) — browsing, no urgency

---

## API Quick Reference

### Data Endpoints

```bash
# List all items in a collection
GET /api/data/{collection}
# Collections: leads, properties, agents, showings, follow_ups

# Filter by query params
GET /api/data/leads?status=active
GET /api/data/leads?intent_label=high

# Get single item
GET /api/data/{collection}/{item_id}

# Pagination
GET /api/data/leads?offset=0&limit=10
```

### Actions

```bash
# Score a lead
POST /api/data/leads/{lead_id}/score

# Send a follow-up
POST /api/data/follow_ups
Body: { lead_id, agent_id, channel, message_content }

# Schedule a showing
POST /api/data/showings
Body: { lead_id, property_id, agent_id, scheduled_at, duration_minutes?, notes? }

# Cancel a showing
POST /api/data/showings/{showing_id}/cancel

# Reschedule a showing
POST /api/data/showings/{showing_id}/reschedule
Body: { scheduled_at: "ISO 8601 datetime" }

# Get analytics report
GET /api/data/analytics/daily?report={type}
# Types: daily_summary, lead_pipeline, agent_performance, showing_report, channel_effectiveness
```

### Health & Docs

```bash
GET /health              # Server health check
GET /docs                # Swagger UI (interactive API docs)
GET /redoc               # ReDoc API documentation
```

---

## Keyboard & Navigation

| Action                    | How                                              |
|---------------------------|--------------------------------------------------|
| Switch pages              | Click sidebar: Overview, Leads, Showings, Analytics |
| Search leads              | Type in the search box on Leads page             |
| Filter by status          | Use the "All Statuses" dropdown on Leads page    |
| Filter by intent          | Use the "All Intents" dropdown on Leads page     |
| Score a lead              | Click the sparkle icon (✨) in the Actions column |
| Send a message            | Click the envelope icon (✉️) in the Actions column |
| Schedule a showing        | Click the calendar icon (📅) in the Actions column |
| Switch showing views      | Click Upcoming / Past / All tabs                 |
| Reschedule a showing      | Click "Reschedule" on a showing card             |
| Cancel a showing          | Click "Cancel" → confirm in modal                |
| Refresh data              | Click the "Refresh" button on Leads or Showings  |
| View API docs             | Open http://localhost:18080/docs                 |

---

## Troubleshooting

| Problem                        | Solution                                          |
|--------------------------------|---------------------------------------------------|
| Dashboard shows "Offline"      | Check API server is running on port 18080         |
| "Failed to load" error         | Click "Retry" or check API server logs            |
| Data not appearing             | Click the "Refresh" button on the page            |
| WebSocket won't connect        | Ensure `uvicorn[standard]` is installed (`pip install uvicorn[standard]`) |
| Showing conflict error         | Choose a different time slot (15-min buffer between showings) |
| Score button not visible       | Only appears for unscored leads (no intent_label) |
| Port 3000 already in use       | Kill existing process: `lsof -ti:3000 \| xargs kill` |
| Port 18080 already in use      | Kill existing process: `lsof -ti:18080 \| xargs kill` |
