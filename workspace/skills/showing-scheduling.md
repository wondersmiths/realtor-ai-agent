# Showing Scheduling

## Purpose
Manage property showing appointments with conflict detection and intelligent scheduling.

## Scheduling Rules

### Time Constraints
- Showings must be during agent availability hours
- Minimum 30-minute duration
- Maximum 60-minute duration for standard showings
- 15-minute buffer between consecutive showings (travel time)
- No same-day showings less than 2 hours from now

### Conflict Detection
Before scheduling, check:
1. Agent has no overlapping showings (include 15-min buffer)
2. Property has no overlapping showings
3. Agent is within their availability window for that day
4. Lead doesn't have another showing at the same time

### Optimal Scheduling
When suggesting times:
- Prefer mid-morning (10-11 AM) or mid-afternoon (2-3 PM)
- Group showings in the same neighborhood for the same agent
- Avoid scheduling during typical lunch hours (12-1 PM)
- Weekend mornings are premium slots for families

### Reminders
- 24-hour reminder: Sent via lead's preferred channel
- 2-hour reminder: SMS confirmation with address
- Agent notification: When showing is scheduled, rescheduled, or cancelled

### Rescheduling
- Must be at least 4 hours before original time
- Offer 3 alternative time slots
- Send notification to all parties

### Cancellation
- Record reason for cancellation
- Automatically suggest rescheduling
- Update lead's engagement score accordingly

## Status Flow
scheduled -> confirmed -> completed -> feedback_collected
scheduled -> cancelled
scheduled -> rescheduled -> confirmed
