# Property Matching

## Purpose
Match leads to properties based on their preferences, budget, and requirements.

## Matching Algorithm

### Must-Match Criteria (Eliminators)
- **Budget**: Property price must be within lead's budget_min to budget_max (allow 10% over budget_max for exceptional matches)
- **Bedrooms**: Property bedrooms >= lead's bedrooms_min
- **Property Type**: Must match lead's preferred property_type
- **Listing Status**: Only match active listings

### Scored Criteria (Ranking)
- **Location Match** (30 points): Property neighborhood in lead's preferred_locations
- **Price Sweet Spot** (20 points): Closer to budget midpoint scores higher
- **Feature Match** (20 points): Property features align with lead's noted preferences
- **Recency** (15 points): Newer listings scored higher
- **Agent Familiarity** (15 points): Listed by lead's assigned agent

### Output Format
For each match, provide:
1. Match score (0-100)
2. Property summary (address, price, beds/baths, sqft)
3. Why it matches (top 3 reasons)
4. Potential concerns (price at top of budget, farther location, etc.)

### Recommendations
- Present top 3-5 matches
- Include one "stretch" property slightly above budget if exceptional
- Note any new listings matching criteria in last 7 days
- Suggest a showing schedule if multiple strong matches exist
