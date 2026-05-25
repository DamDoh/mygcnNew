# Search System - User Guide

## Quick Start

### Basic Search

1. Click the search bar (or press `Ctrl+K` / `Cmd+K`)
2. Type your query
3. Press `Enter` or click a suggestion

**Example**: Type "education solutions" → See matching solutions, events, people

### Search Tips

**1. Use Specific Terms**
```
✓ "Python developer Berlin"  (specific)
✓ "education solutions"       (good)
✗ "stuff"                    (too vague)
```

**2. Use Filters**
After searching, use the filter buttons:
- **Type**: People, Solutions, Events, Posts, etc.
- **Sector**: A-G (Arts, Business, Church, etc.)
- **Sort**: Relevance, Recent, Popular

**3. Fuzzy Search Works**
The search understands typos:
```
"educaton" → finds "education"
"evemt" → finds "event"
"soltion" → finds "solution"
```

**4. Synonyms**
Try different words:
```
"create" = "build", "make", "develop"
"find" = "search", "discover"
"help" = "assist", "support"
```

---

## Advanced Features

### 1. Faceted Navigation

**What are facets?**
Facets are filters that show you how many results match each category.

**How to use**:
1. Perform a search (e.g., "education")
2. Look at the filter sidebar (or top bar on mobile)
3. See counts like:
   - Sector: E (67), A (23), B (15)
   - Status: Published (120), Draft (5)
4. Click a facet to narrow results
5. Multiple facets combine (AND logic)

**Example**:
```
Search: "education"
Apply: Sector = E (Education)
Result: 67 solutions in Education sector
```

### 2. Personalized Results

Your search results are boosted based on:

**Your Connections**: People you're connected with appear higher
**Your Hubs**: Content from your hubs gets priority
**Your Skills**: Solutions matching your skills rank higher
**Your Sector**: Content from your sector boosted
**Your Past Interactions**: Things you've viewed/liked before

**Example**:
If you're in the "Education" sector and connected to "John", searching "workshop" will show:
1. John's workshop event (+10 connection boost)
2. Education sector workshops (+3 sector boost)
3. Your hub's workshop (+5 hub boost)

### 3. Autocomplete & Suggestions

As you type, you'll see:
- **People**: Names matching your query
- **Content**: Solutions, events, posts
- **Recent**: Your past searches
- **Trending**: Popular searches globally
- **Synonyms**: Alternative terms

**Keyboard Navigation**:
- `↑` / `↓` - Navigate suggestions
- `Enter` - Select highlighted
- `Esc` - Close dropdown

### 4. Search History

Your recent searches are saved (private to you):
- View: Click clock icon in search dropdown
- Clear: Click "Clear all" at bottom
- Delete individual: Hover → × button

**Privacy**: History stored securely, only you can see it.

---

## Search by Entity Type

### People (Users)
Search for:
- Names: "John Doe"
- Skills: "Python developer"
- Organizations: "Google"
- Headlines: "AI researcher"

**Filters available**:
- Sector (A-G)
- Country
- Trust tier (bronze, silver, gold, council)
- Verified only

### Solutions
Search for:
- Titles: "Clean water initiative"
- Descriptions: "providing clean drinking water"
- Tags: "#water #health"
- Authors: "Jane Smith"

**Filters**:
- Sector
- Status (draft, published, archived)
- Featured only
- Tags

### Events
Search for:
- Event names: "Annual Conference 2025"
- Locations: "Berlin", "Virtual"
- Organizers: "GCN Central"
- Types: "workshop", "webinar", "conference"

**Filters**:
- Event type
- Country
- Date range (upcoming, past)
- Tags

### Posts (Feed)
Search for:
- Content: "#climate change discussion"
- Titles: "My thoughts on..."
- Hashtags: "#sustainability"

**Filters**:
- Hashtags

### Council Rooms
Search for:
- Names: "Climate Action Council"
- Topics: "carbon reduction"
- Descriptions: "discussing net-zero strategies"

**Filters**:
- Sector
- Status (active, inactive)

### Missions
Search for:
- Mission titles: "Reforestation Project"
- Skills needed: "forestry, botany"
- Descriptions: "plant 1M trees by 2025"

**Filters**:
- Sector
- Status (planning, active, completed)
- Skills required

### Hubs
Search for:
- Hub names: "Tech Innovators Hub"
- Topics: "AI, ML, robotics"
- Descriptions: "collaborative tech community"

**Filters**:
- Sector
- Country
- Topics

---

## Understanding Results

### Result Card

Each result shows:
1. **Title** (highlighted if matches query)
2. **Subtitle/Description** (excerpt with highlights)
3. **Image/Logo** (if available)
4. **Metadata** (counts, status, sector)
5. **Type badge** (Person, Solution, Event, etc.)

### Sorting Options

**Relevance** (default):
- Best match first
- Considers: title match, description match, engagement, recency, personalization

**Recent**:
- Newest first
- Useful for finding latest content

**Popular**:
- Most engaged (likes, comments, views)
- Useful for discovering trending content

---

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+K` / `Cmd+K` | Open search modal |
| `↑` / `↓` | Navigate suggestions |
| `Enter` | Select/search |
| `Esc` | Close search |
| `/` | Focus search (when not in input) |

---

## Privacy & Data

### What's Tracked

Your searches are logged for:
- **Analytics**: Improve search quality (aggregated, anonymized)
- **Personalization**: Make results more relevant to you
- **Audit**: Security monitoring (admin only)
- **History**: Your recent searches (private)

### What's Not Tracked

- Exact query timestamps beyond 90 days (deleted)
- Personal data in logs (user ID only, no PII)
- Search history is **not** shared with other users
- You can clear history anytime

### Data Retention

- **Search History**: 90 days (auto-deleted)
- **Audit Logs**: 90 days (archived, then deleted)
- **Zero-Result Queries**: 90 days (for content gap analysis)
- **Personalization Data**: Indefinite (until account deletion)

### Export/Delete Your Data

```bash
# Request data export
GET /api/auth/data-export

# Request account deletion
DELETE /api/auth/account
# This also deletes your search history
```

---

## Best Practices

### For Better Results

1. **Be Specific**: "Python developer Berlin" > "developer"
2. **Use Keywords**: Include relevant terms
3. **Try Synonyms**: If no results, try alternate words
4. **Use Filters**: Narrow by sector, type, location
5. **Check Spelling**: Typos are handled but exact is better

### For Content Creators

**Make Your Content Discoverable**:
1. Use descriptive titles (not "My Solution")
2. Add relevant tags (#education, #health)
3. Fill in all fields (sector, country, skills)
4. Write clear descriptions
5. Choose appropriate visibility (public vs hub-private)

**Example**:
```
Title: "Clean Water Filtration System for Rural Communities"
Tags: #water #filtration #rural #sustainability
Sector: D (Healthcare) or E (Education) if for schools
Description: "Low-cost water filtration using local materials..."
```

---

## Troubleshooting

### "No results found"

**Try**:
1. Check spelling (even with fuzzy search, exact is best)
2. Remove filters (maybe too restrictive)
3. Use broader terms ("education" not "pedagogy")
4. Try synonyms ("learn" instead of "study")
5. Search for partial words ("educat" for "education")

**Still nothing?**
- Content may not exist yet → Suggest creation
- Content may be private/hub-only → Join relevant hub
- Content may be in different sector → Remove sector filter

### "Too many results"

**Narrow with**:
1. Add more specific terms
2. Use filters (sector, type, date)
3. Sort by relevance (not recent)
4. Add location filter

### "Results not relevant"

**Improve by**:
1. Use quotes for exact phrase: `"climate change"`
2. Add more keywords
3. Exclude terms (future feature: `-spam`)
4. Report irrelevant results (feedback button)

### "Can't find person"

**People search tips**:
- Use full name: "John Smith" not "J Smith"
- Try just first name or last name
- Add organization: "John Google"
- Add location: "John Berlin"
- Search by skill: "Python developer"

---

## Accessibility

- **Screen Readers**: Search results announced with type and title
- **Keyboard Navigation**: Full keyboard support (see shortcuts)
- **High Contrast**: Facet counts and highlights visible
- **Voice Search** (coming soon): Click mic icon to speak

---

## Feedback & Support

**Report Issues**:
- Click "Feedback" button in search modal
- Email: search@gcnplatform.com
- Slack: #gcn-search

**Suggest Improvements**:
- "Did you find this helpful?" buttons
- "Report irrelevant results"
- Feature requests via GitHub Issues

---

## Admin Features (For Moderators)

### Search Analytics Dashboard

Access: `/admin/search-analytics`

**Views**:
- Total searches (daily/weekly/monthly)
- Top queries
- Zero-result queries (content gaps)
- User engagement metrics
- Response time trends

**Actions**:
- Export data (CSV/JSON)
- Set alerts (high zero-result rate)
- Schedule reports (email weekly)

### Content Gap Analysis

**Identify missing content**:
1. Go to Analytics → Zero-Result Queries
2. See queries with no results
3. Prioritize by frequency
4. Create requested content or add synonyms

**Example**:
If "blockchain certification" appears 50 times with zero results:
→ Create a solution about blockchain certification
→ Add "certification" as synonym for "certificate"

### Manual Reindex

**When to use**:
- After bulk content import
- After schema changes
- To fix missing documents

**How**:
```bash
# Via admin UI: Admin → Search → Reindex
# Or via API:
POST /api/admin/search/reindex
# Or CLI:
python -m jobs.search_indexer
```

---

## Glossary

**Facet**: A filter category (e.g., sector, status) with counts
**N-gram**: Character sequence for partial matching
**Phonetic**: Sound-based matching (Soundex)
**Synonym**: Alternate word with same meaning
**Personalization**: Boosting results based on user context
**RBAC**: Role-Based Access Control
**Indexing**: Process of making content searchable
**Real-time**: < 1 second delay from content creation
**Cache**: Temporary storage for fast retrieval
**Circuit breaker**: Auto-failover to backup system

---

*Version: 2.0 (Enterprise)*  
*Last Updated: 2025-04-27*
