# Lead Scoring

alwaysOn: true

## Purpose
Score buyer leads on their likelihood and readiness to purchase, using a weighted point system.

## Scoring Criteria

### High Intent (Score 75-100)
Indicators:
- **Pre-approval** (+20 points): Has mortgage pre-approval letter
- **Urgency** (+15 points): Must move within 60 days (job relocation, lease ending, school deadlines)
- **Active engagement** (+10 points per interaction): Responds to messages within 24 hours, asks detailed questions
- **Multiple viewings** (+10 points each, max 30): Has attended property showings
- **Specific requirements** (+10 points): Clear budget, location, and property type preferences
- **Cash buyer** (+15 points): No financing contingency needed

### Medium Intent (Score 40-74)
Indicators:
- Browsing actively but no pre-approval
- Responds within 48-72 hours
- General preferences but flexible on specifics
- 1-2 viewings completed
- Timeline of 3-6 months

### Low Intent (Score 0-39)
Indicators:
- No pre-approval, unclear budget
- Slow or no responses to outreach
- Very broad or undefined preferences
- No viewings scheduled or attended
- "Just looking" or 6+ month timeline

## Confidence Level
- **High** (>0.8): Multiple strong signals present, consistent behavior
- **Medium** (0.5-0.8): Mixed signals, some positive indicators
- **Low** (<0.5): Limited data, inconsistent signals

## Output Format
When scoring a lead, provide:
1. Numeric score (0-100)
2. Label (high/medium/low)
3. Confidence (0.0-1.0)
4. Top contributing factors
5. Recommended next action
