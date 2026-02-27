# Daily Analytics Report

## Purpose
Generate comprehensive daily analytics reports for the real estate team.

## Report Format

### Daily Summary (8 AM)
```
## Daily Pipeline Report - [Date]

### Key Metrics
| Metric | Today | This Week | This Month |
|--------|-------|-----------|------------|
| New Leads | X | X | X |
| Active Leads | X | - | - |
| Showings Scheduled | X | X | X |
| Showings Completed | X | X | X |
| Follow-ups Sent | X | X | X |
| Response Rate | X% | X% | X% |

### Lead Pipeline
| Stage | Count | Value |
|-------|-------|-------|
| New | X | $X |
| Active | X | $X |
| Under Contract | X | $X |
| Closed | X | $X |
| Cold/Lost | X | - |

### Agent Performance
| Agent | Leads | Showings | Response Rate | Closing Rate |
|-------|-------|----------|---------------|--------------|
| [Name] | X | X | X% | X% |

### Today's Showings
- [Time] - [Agent] showing [Property] to [Lead]

### Alerts
- Leads needing follow-up (overdue)
- High-intent leads without scheduled showings
- Agents with availability gaps
```

## Key Metrics Definitions
- **Response Rate**: % of follow-ups that received a reply within 48 hours
- **Closing Rate**: Closed deals / total leads assigned
- **Pipeline Value**: Sum of (lead budget_max) for all active leads
- **Channel Effectiveness**: Response rate by channel (email, SMS, WhatsApp)

## Alert Thresholds
- Lead follow-up overdue: > 3 days since last contact with no scheduled follow-up
- High-intent no showing: Score > 75 with no showing in next 7 days
- Cold lead re-engagement: Active lead with no contact in 14+ days
