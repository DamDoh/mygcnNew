"""
Seed script to populate GCN database with realistic demo data
"""
import asyncio
import os
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
import uuid
import secrets

MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')

SECTORS = ['A', 'B', 'C', 'D', 'E', 'F', 'G']
SECTOR_NAMES = {
    'A': 'Arts & Media',
    'B': 'Business & Commerce',
    'C': 'Church & Faith',
    'D': 'Doctors & Healthcare',
    'E': 'Education & Academia',
    'F': 'Family & Social Services',
    'G': 'Government & Policy'
}

METRICS = ['economic', 'social', 'political', 'intellectual', 'spiritual', 'physical', 'environmental']
COUNTRIES = ['USA', 'UK', 'Canada', 'Germany', 'France', 'Japan', 'Brazil', 'India', 'Australia', 'Switzerland']
CITIES = ['New York', 'London', 'Toronto', 'Berlin', 'Paris', 'Tokyo', 'São Paulo', 'Mumbai', 'Sydney', 'Geneva']

SAMPLE_USERS = [
    {"full_name": "Alexandra Chen", "sector": "B", "headline": "CEO, Global Climate Initiative", "country": "USA", "city": "New York", "trust_score": 85, "impact_points": 2400},
    {"full_name": "Dr. Marcus Williams", "sector": "D", "headline": "Chief Medical Officer, WHO Advisory Board", "country": "Switzerland", "city": "Geneva", "trust_score": 92, "impact_points": 3100},
    {"full_name": "Senator Victoria Okonkwo", "sector": "G", "headline": "Chair, International Climate Policy Committee", "country": "UK", "city": "London", "trust_score": 88, "impact_points": 2800},
    {"full_name": "Prof. Hiroshi Tanaka", "sector": "E", "headline": "Dean of Global Studies, Tokyo University", "country": "Japan", "city": "Tokyo", "trust_score": 79, "impact_points": 1900},
    {"full_name": "Archbishop James Morrison", "sector": "C", "headline": "Global Interfaith Council President", "country": "Canada", "city": "Toronto", "trust_score": 91, "impact_points": 2600},
    {"full_name": "Maria Gonzalez", "sector": "F", "headline": "Director, Global Family Foundation", "country": "Brazil", "city": "São Paulo", "trust_score": 76, "impact_points": 1700},
    {"full_name": "Sir David Attenborough III", "sector": "A", "headline": "Documentary Filmmaker & Environmental Advocate", "country": "UK", "city": "London", "trust_score": 95, "impact_points": 4200},
    {"full_name": "Dr. Priya Sharma", "sector": "D", "headline": "Global Health Initiative Lead, Gates Foundation", "country": "India", "city": "Mumbai", "trust_score": 83, "impact_points": 2200},
    {"full_name": "Minister Hans Mueller", "sector": "G", "headline": "Federal Minister for Economic Cooperation", "country": "Germany", "city": "Berlin", "trust_score": 86, "impact_points": 2500},
    {"full_name": "Dr. Sarah Johnson", "sector": "E", "headline": "Director of AI Ethics, Stanford University", "country": "USA", "city": "San Francisco", "trust_score": 81, "impact_points": 2000},
    {"full_name": "Rev. Emmanuel Osei", "sector": "C", "headline": "Founder, African Faith Alliance", "country": "Ghana", "city": "Accra", "trust_score": 78, "impact_points": 1800},
    {"full_name": "Yuki Nakamura", "sector": "B", "headline": "VP Sustainability, Sony Corporation", "country": "Japan", "city": "Tokyo", "trust_score": 74, "impact_points": 1500},
    {"full_name": "Dr. Catherine Dubois", "sector": "D", "headline": "Pandemic Preparedness Advisor, EU Commission", "country": "France", "city": "Paris", "trust_score": 87, "impact_points": 2700},
    {"full_name": "Chief Adaora Eze", "sector": "F", "headline": "UN Women's Empowerment Champion", "country": "Nigeria", "city": "Lagos", "trust_score": 82, "impact_points": 2100},
    {"full_name": "Prof. Michael O'Brien", "sector": "E", "headline": "Climate Science Chair, Oxford University", "country": "UK", "city": "Oxford", "trust_score": 89, "impact_points": 2900},
    {"full_name": "Isabella Romano", "sector": "A", "headline": "Artistic Director, Venice Biennale", "country": "Italy", "city": "Venice", "trust_score": 77, "impact_points": 1600},
    {"full_name": "Dr. Ahmed Hassan", "sector": "D", "headline": "Director, Middle East Health Cooperation", "country": "UAE", "city": "Dubai", "trust_score": 80, "impact_points": 1950},
    {"full_name": "Prime Minister Emeritus Klaus Weber", "sector": "G", "headline": "Former PM, Now Climate Action Ambassador", "country": "Austria", "city": "Vienna", "trust_score": 94, "impact_points": 3800},
    {"full_name": "Dr. Li Wei", "sector": "B", "headline": "Chief Economist, Asian Development Bank", "country": "China", "city": "Beijing", "trust_score": 84, "impact_points": 2300},
    {"full_name": "Pastor Ruth Anderson", "sector": "C", "headline": "Global Youth Faith Network Founder", "country": "Australia", "city": "Sydney", "trust_score": 73, "impact_points": 1400},
]

SAMPLE_SOLUTIONS = [
    {
        "title": "Global Carbon Credit Exchange Protocol",
        "body": "A standardized protocol for cross-border carbon credit trading that ensures transparency, prevents double-counting, and incentivizes real emission reductions. This solution proposes a blockchain-based verification system with multi-stakeholder governance.",
        "sector_tags": ["B", "G", "E"],
        "metric_category": "environmental",
        "consensus_score": 72.5,
        "votes": {"agree": 145, "disagree": 35, "abstain": 20}
    },
    {
        "title": "Universal Basic Healthcare Framework",
        "body": "A tiered approach to achieving universal healthcare coverage that balances public funding with private innovation. Includes provisions for pandemic preparedness, mental health integration, and cross-border health data sharing.",
        "sector_tags": ["D", "G", "F"],
        "metric_category": "social",
        "consensus_score": 68.3,
        "votes": {"agree": 120, "disagree": 45, "abstain": 15}
    },
    {
        "title": "AI Ethics Global Governance Charter",
        "body": "A comprehensive charter establishing ethical guidelines for AI development and deployment worldwide. Addresses bias mitigation, transparency requirements, liability frameworks, and the protection of human agency.",
        "sector_tags": ["E", "B", "G"],
        "metric_category": "intellectual",
        "consensus_score": 81.2,
        "votes": {"agree": 180, "disagree": 28, "abstain": 12}
    },
    {
        "title": "Interfaith Climate Action Covenant",
        "body": "A collaborative framework uniting faith communities worldwide in climate action. Leverages the moral authority and grassroots reach of religious organizations to drive behavioral change and policy advocacy.",
        "sector_tags": ["C", "A", "F"],
        "metric_category": "spiritual",
        "consensus_score": 76.8,
        "votes": {"agree": 156, "disagree": 32, "abstain": 18}
    },
    {
        "title": "Youth Leadership Pipeline Initiative",
        "body": "A global program to identify, train, and connect young leaders across all seven sectors. Includes mentorship matching, cross-sector internships, and a dedicated fund for youth-led projects addressing global challenges.",
        "sector_tags": ["E", "F", "B"],
        "metric_category": "social",
        "consensus_score": 85.4,
        "votes": {"agree": 195, "disagree": 22, "abstain": 8}
    },
]

SAMPLE_EVENTS = [
    {
        "title": "Global Climate Action Summit 2026",
        "description": "A grand council bringing together leaders from all seven sectors to coordinate the next phase of global climate action. Features keynotes, working sessions, and the launch of new collaborative initiatives.",
        "event_type": "grand_council",
        "format": "hybrid",
        "sector_requirements": [],
        "metric_focus": "environmental",
        "max_attendees": 500,
        "location_name": "United Nations Headquarters, New York",
        "virtual_room_url": "https://gcn.zoom.us/climate2026",
        "days_from_now": 45
    },
    {
        "title": "Healthcare Innovation Flash Strategy",
        "description": "Emergency coordination session to address the emerging health crisis in Southeast Asia. Rapid response planning and resource allocation discussion.",
        "event_type": "flash_strategy",
        "format": "virtual",
        "sector_requirements": ["D", "G", "F"],
        "metric_focus": "physical",
        "max_attendees": 100,
        "virtual_room_url": "https://gcn.zoom.us/health-flash",
        "days_from_now": 7
    },
    {
        "title": "Business-Government Sector Collision: Green Finance",
        "description": "A focused dialogue between business and government leaders on scaling green finance mechanisms. Topics include blended finance, carbon pricing, and sustainable investment standards.",
        "event_type": "sector_collision",
        "format": "physical",
        "sector_requirements": ["B", "G"],
        "metric_focus": "economic",
        "max_attendees": 150,
        "location_name": "World Economic Forum, Davos",
        "days_from_now": 30
    },
]

SAMPLE_WAR_ROOMS = [
    {
        "title": "Operation Clean Water",
        "description": "Coordinating the deployment of water purification systems to affected regions. Cross-sector collaboration between healthcare, government, and business.",
        "milestones": [
            {"title": "Supply chain mapping complete", "status": "completed", "due_days": -10},
            {"title": "First 100 units deployed", "status": "completed", "due_days": -5},
            {"title": "Local training programs launched", "status": "in_progress", "due_days": 5},
            {"title": "Full deployment (500 units)", "status": "pending", "due_days": 30}
        ],
        "messages": [
            "Team, we've secured the shipping routes. Moving forward with Phase 2.",
            "Excellent progress! The local government has approved expedited customs clearance.",
            "Training materials translated into 4 local languages. Ready for distribution.",
            "Weekly impact report: 12,000 people now have access to clean water."
        ]
    },
    {
        "title": "AI Ethics Framework Development",
        "description": "Collaborative drafting of the global AI ethics charter. Bringing together technologists, ethicists, and policymakers.",
        "milestones": [
            {"title": "Stakeholder consultation complete", "status": "completed", "due_days": -15},
            {"title": "First draft circulated", "status": "completed", "due_days": -7},
            {"title": "Public comment period", "status": "in_progress", "due_days": 14},
            {"title": "Final charter adoption", "status": "pending", "due_days": 45}
        ],
        "messages": [
            "The bias mitigation section needs more input from the healthcare sector.",
            "I've added case studies from our work in financial services AI.",
            "Public comments are coming in - overwhelmingly supportive so far!",
            "Let's schedule a call to review the liability framework proposals."
        ]
    }
]

async def seed_database():
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    print("Starting database seed...")
    
    # Check if already seeded
    existing_users = await db.users.count_documents({})
    if existing_users > 30:
        print(f"Database already has {existing_users} users. Skipping seed.")
        return
    
    created_user_ids = []
    
    # 1. Create Users
    print("Creating users...")
    for i, user_data in enumerate(SAMPLE_USERS):
        user_id = str(uuid.uuid4())
        created_user_ids.append(user_id)
        
        tier = "council" if user_data["trust_score"] >= 90 else "gold" if user_data["trust_score"] >= 80 else "silver" if user_data["trust_score"] >= 60 else "bronze"
        
        user_doc = {
            "id": user_id,
            "email": f"leader{i+1}@gcn-council.org",
            "password_hash": "$2b$12$X1c9EBbebFklgG01qOdG5.psJlq4jFzMwMWEdmqmpzdfI5utG76Dy",  # hash of "GCNDemo123!"
            "full_name": user_data["full_name"],
            "sector": user_data["sector"],
            "headline": user_data["headline"],
            "country": user_data["country"],
            "city": user_data["city"],
            "bio": f"A distinguished leader in the {SECTOR_NAMES[user_data['sector']]} sector with extensive experience in global collaboration and impact-driven initiatives.",
            "trust_score": user_data["trust_score"],
            "membership_tier": tier,
            "impact_points": user_data["impact_points"],
            "profile_completeness": 95,
            "is_verified": True,
            "email_verified": True,
            "badges": ["verified_leader", "early_adopter", f"sector_{user_data['sector'].lower()}_champion"],
            "connections_count": secrets.randbelow(50 - 15 + 1) + 15,
            "solutions_count": secrets.randbelow(5 - 1 + 1) + 1,
            "events_attended": secrets.randbelow(12 - 3 + 1) + 3,
            "vouches_received": secrets.randbelow(20 - 5 + 1) + 5,
            "milestones_completed": secrets.randbelow(10 - 2 + 1) + 2,
            "mentorship_count": secrets.randbelow(5 - 0 + 1) + 0,
            "onboarding_day": 8,  # Completed onboarding
            "created_at": (datetime.now(timezone.utc) - timedelta(days=secrets.randbelow(365 - 30 + 1) + 30)).isoformat()
        }
        
        await db.users.update_one({"email": user_doc["email"]}, {"$set": user_doc}, upsert=True)
    
    print(f"Created {len(SAMPLE_USERS)} users")
    
    # 2. Create Solutions
    print("Creating solutions...")
    for i, sol_data in enumerate(SAMPLE_SOLUTIONS):
        author_idx = i % len(created_user_ids)
        sol_id = str(uuid.uuid4())
        
        # Generate sector votes
        sector_votes = {}
        for s in SECTORS:
            if s in sol_data["sector_tags"]:
                sector_votes[s] = {
                    "agree": secrets.randbelow(50 - 20 + 1) + 20,
                    "disagree": secrets.randbelow(15 - 5 + 1) + 5,
                    "abstain": secrets.randbelow(5 - 0 + 1) + 0
                }
            else:
                sector_votes[s] = {"agree": secrets.randbelow(15 - 5 + 1) + 5, "disagree": secrets.randbelow(8 - 2 + 1) + 2, "abstain": secrets.randbelow(3 - 0 + 1) + 0}
        
        sol_doc = {
            "id": sol_id,
            "title": sol_data["title"],
            "body": sol_data["body"],
            "sector_tags": sol_data["sector_tags"],
            "metric_category": sol_data["metric_category"],
            "status": "active",
            "consensus_score": sol_data["consensus_score"],
            "votes": sol_data["votes"],
            "sector_votes": sector_votes,
            "created_by": created_user_ids[author_idx],
            "created_by_name": SAMPLE_USERS[author_idx]["full_name"],
            "created_by_sector": SAMPLE_USERS[author_idx]["sector"],
            "collaborators": [created_user_ids[author_idx], created_user_ids[(author_idx + 1) % len(created_user_ids)]],
            "pledges": [],
            "view_count": secrets.randbelow(500 - 50 + 1) + 50,
            "comments": [],
            "created_at": (datetime.now(timezone.utc) - timedelta(days=secrets.randbelow(60 - 5 + 1) + 5)).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.solutions.insert_one(sol_doc)
    
    print(f"Created {len(SAMPLE_SOLUTIONS)} solutions")
    
    # 3. Create Events with Ticket Tiers
    print("Creating events...")
    for i, event_data in enumerate(SAMPLE_EVENTS):
        organizer_idx = i % len(created_user_ids)
        event_id = str(uuid.uuid4())
        
        starts_at = datetime.now(timezone.utc) + timedelta(days=event_data["days_from_now"])
        ends_at = starts_at + timedelta(hours=8)
        
        event_doc = {
            "id": event_id,
            "title": event_data["title"],
            "description": event_data["description"],
            "event_type": event_data["event_type"],
            "format": event_data["format"],
            "status": "published",
            "sector_requirements": event_data["sector_requirements"],
            "metric_focus": event_data["metric_focus"],
            "max_attendees": event_data["max_attendees"],
            "location_name": event_data.get("location_name"),
            "virtual_room_url": event_data.get("virtual_room_url"),
            "starts_at": starts_at.isoformat(),
            "ends_at": ends_at.isoformat(),
            "organizer_id": created_user_ids[organizer_idx],
            "organizer_name": SAMPLE_USERS[organizer_idx]["full_name"],
            "bounty_fund_amount": secrets.choice([0, 5000, 10000, 25000]),
            "currency": "USD",
            "is_invitation_only": False,
            "attendees_count": secrets.randbelow(event_data["max_attendees"] // 2 - 10 + 1) + 10,
            "agenda": [],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.events.insert_one(event_doc)
        
        # Create ticket tiers
        tiers = [
            {"name": "Standard", "price": 0 if event_data["event_type"] == "flash_strategy" else 150, "qty": 300, "trust": 0},
            {"name": "VIP", "price": 500, "qty": 50, "trust": 50},
            {"name": "Council Member", "price": 0, "qty": 100, "trust": 80}
        ]
        
        for tier in tiers:
            tier_doc = {
                "id": str(uuid.uuid4()),
                "event_id": event_id,
                "name": tier["name"],
                "description": f"{tier['name']} access to {event_data['title']}",
                "price": tier["price"],
                "currency": "USD",
                "quantity_available": tier["qty"],
                "quantity_sold": secrets.randbelow(tier["qty"] // 3 - 0 + 1) + 0,
                "trust_score_required": tier["trust"],
                "sector_restrictions": [],
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.ticket_tiers.insert_one(tier_doc)
    
    print(f"Created {len(SAMPLE_EVENTS)} events with ticket tiers")
    
    # 4. Create War Rooms with Messages and Milestones
    print("Creating war rooms...")
    for i, wr_data in enumerate(SAMPLE_WAR_ROOMS):
        lead_idx = i % len(created_user_ids)
        wr_id = str(uuid.uuid4())
        
        # Create member list
        member_indices = [lead_idx, (lead_idx + 1) % len(created_user_ids), (lead_idx + 2) % len(created_user_ids)]
        members = [
            {"user_id": created_user_ids[lead_idx], "role": "lead", "joined_at": datetime.now(timezone.utc).isoformat()}
        ]
        for mi in member_indices[1:]:
            members.append({
                "user_id": created_user_ids[mi],
                "role": "member",
                "joined_at": datetime.now(timezone.utc).isoformat()
            })
        
        # Create messages
        messages = []
        for j, msg_content in enumerate(wr_data["messages"]):
            msg_author = member_indices[j % len(member_indices)]
            messages.append({
                "id": str(uuid.uuid4()),
                "user_id": created_user_ids[msg_author],
                "user_name": SAMPLE_USERS[msg_author]["full_name"],
                "content": msg_content,
                "created_at": (datetime.now(timezone.utc) - timedelta(hours=len(wr_data["messages"]) - j)).isoformat()
            })
        
        wr_doc = {
            "id": wr_id,
            "title": wr_data["title"],
            "description": wr_data["description"],
            "event_id": None,
            "solution_id": None,
            "status": "active",
            "created_by": created_user_ids[lead_idx],
            "members": members,
            "messages": messages,
            "milestones": [],
            "created_at": (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        }
        
        await db.war_rooms.insert_one(wr_doc)
        
        # Create milestones
        for ms_data in wr_data["milestones"]:
            ms_doc = {
                "id": str(uuid.uuid4()),
                "war_room_id": wr_id,
                "title": ms_data["title"],
                "description": "",
                "assigned_to": created_user_ids[member_indices[secrets.randbelow(len(member_indices))]],
                "due_date": (datetime.now(timezone.utc) + timedelta(days=ms_data["due_days"])).strftime("%Y-%m-%d"),
                "status": ms_data["status"],
                "created_by": created_user_ids[lead_idx],
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.milestones.insert_one(ms_doc)
    
    print(f"Created {len(SAMPLE_WAR_ROOMS)} war rooms with messages and milestones")
    
    # 5. Create some connections
    print("Creating connections...")
    connection_count = 0
    for i in range(len(created_user_ids)):
        for j in range(i + 1, min(i + 4, len(created_user_ids))):
            conn_doc = {
                "id": str(uuid.uuid4()),
                "requester_id": created_user_ids[i],
                "target_id": created_user_ids[j],
                "message": "Looking forward to collaborating!",
                "status": "accepted",
                "created_at": (datetime.now(timezone.utc) - timedelta(days=secrets.randbelow(100 - 10 + 1) + 10)).isoformat(),
                "accepted_at": (datetime.now(timezone.utc) - timedelta(days=secrets.randbelow(9 - 1 + 1) + 1)).isoformat()
            }
            await db.connections.insert_one(conn_doc)
            connection_count += 1
    
    print(f"Created {connection_count} connections")
    
    # 6. Create feed posts
    print("Creating feed posts...")
    post_contents = [
        "Excited to announce our sector collision event on green finance next month. Registration is now open!",
        "Just returned from an inspiring discussion on AI ethics. The cross-sector perspectives were invaluable.",
        "The latest solution on carbon credits has reached 70% consensus. This is what global collaboration looks like!",
        "Grateful for the mentorship I've received through GCN. Now paying it forward to the next generation of leaders.",
        "Breaking: Our war room has achieved a major milestone. Clean water access for 12,000 more people.",
        "The upcoming Grand Council will be a pivotal moment for climate action. Who else is attending?",
        "Fascinating research shared at the healthcare summit. Cross-sector learning at its finest.",
        "Just cast my vote on the Universal Healthcare Framework. Every voice matters in building consensus.",
    ]
    
    for i, content in enumerate(post_contents):
        author_idx = i % len(created_user_ids)
        post_doc = {
            "id": str(uuid.uuid4()),
            "author_id": created_user_ids[author_idx],
            "author_name": SAMPLE_USERS[author_idx]["full_name"],
            "author_avatar": None,
            "author_sector": SAMPLE_USERS[author_idx]["sector"],
            "author_headline": SAMPLE_USERS[author_idx]["headline"],
            "content": content,
            "post_type": "update",
            "likes": [created_user_ids[j] for j in secrets.SystemRandom().sample(range(len(created_user_ids)), secrets.randbelow(10 - 3 + 1) + 3)],
            "comments": [],
            "created_at": (datetime.now(timezone.utc) - timedelta(hours=secrets.randbelow(72 - 1 + 1) + 1)).isoformat()
        }
        await db.feed.insert_one(post_doc)
    
    print(f"Created {len(post_contents)} feed posts")
    

    # 7. Create crisis resources (helplines by country)
    print("Creating crisis resources...")
    crisis_resources = [
        {
            "country_code": "US",
            "country_name": "United States",
            "helplines": [
                {
                    "name": "988 Suicide & Crisis Lifeline",
                    "phone": "988",
                    "website": "https://988lifeline.org",
                    "description": "24/7 free, confidential support for people in distress",
                    "available_24_7": True,
                    "languages": ["en", "es"]
                },
                {
                    "name": "Crisis Text Line",
                    "number": "Text HOME to 741741",
                    "website": "https://www.crisistextline.org",
                    "description": "Free 24/7 crisis support via text message",
                    "available_24_7": True,
                    "languages": ["en", "es"]
                },
                {
                    "name": "SAMHSA National Helpline",
                    "phone": "1-800-662-HELP (4357)",
                    "website": "https://www.samhsa.gov/find-help/national-helpline",
                    "description": "Substance abuse and mental health treatment referral",
                    "available_24_7": True,
                    "languages": ["en", "es"]
                }
            ],
            "text_lines": [
                {
                    "name": "Crisis Text Line",
                    "number": "741741",
                    "description": "Text HOME to connect with a crisis counselor",
                    "available_24_7": True
                }
            ],
            "chat_lines": [
                {
                    "name": "988 Lifeline Chat",
                    "url": "https://988lifeline.org/chat/",
                    "description": "Online chat with 988 counselors",
                    "available_24_7": True
                }
            ],
            "is_active": True
        },
        {
            "country_code": "UK",
            "country_name": "United Kingdom",
            "helplines": [
                {
                    "name": "Samaritans",
                    "phone": "116 123",
                    "website": "https://www.samaritans.org",
                    "description": "24/7 emotional support for anyone in distress",
                    "available_24_7": True,
                    "languages": ["en"]
                },
                {
                    "name": "NHS Mental Health Helpline",
                    "phone": "111",
                    "website": "https://www.nhs.uk",
                    "description": "NHS urgent mental health support",
                    "available_24_7": True,
                    "languages": ["en"]
                },
                {
                    "name": "CALM (Campaign Against Living Miserably)",
                    "phone": "0800 58 58 58",
                    "website": "https://www.thecalmzone.net",
                    "description": "Suicide prevention for men",
                    "available_24_7": True,
                    "languages": ["en"]
                }
            ],
            "text_lines": [
                {
                    "name": "Samaritans Text",
                    "number": "85258",
                    "description": "Text SHOUT to 85258 for crisis support",
                    "available_24_7": True
                }
            ],
            "chat_lines": [],
            "is_active": True
        },
        {
            "country_code": "CA",
            "country_name": "Canada",
            "helplines": [
                {
                    "name": "Talk Suicide Canada",
                    "phone": "1-833-456-4566",
                    "website": "https://talksuicide.ca",
                    "description": "24/7 suicide prevention and support",
                    "available_24_7": True,
                    "languages": ["en", "fr"]
                },
                {
                    "name": "Kids Help Phone",
                    "phone": "1-800-668-6868",
                    "website": "https://kidshelpphone.ca",
                    "description": "Youth mental health support (24/7)",
                    "available_24_7": True,
                    "languages": ["en", "fr"]
                }
            ],
            "text_lines": [
                {
                    "name": "Talk Suicide Text",
                    "number": "45645",
                    "description": "Text 45645 to connect with crisis responders",
                    "available_24_7": True
                }
            ],
            "chat_lines": [
                {
                    "name": "Talk Suicide Chat",
                    "url": "https://talksuicide.ca/chat/",
                    "description": "Live chat with crisis counselors",
                    "available_24_7": True
                }
            ],
            "is_active": True
        },
        {
            "country_code": "AU",
            "country_name": "Australia",
            "helplines": [
                {
                    "name": "Lifeline Australia",
                    "phone": "13 11 14",
                    "website": "https://www.lifeline.org.au",
                    "description": "24/7 crisis support and suicide prevention",
                    "available_24_7": True,
                    "languages": ["en"]
                },
                {
                    "name": "Beyond Blue",
                    "phone": "1300 22 4636",
                    "website": "https://www.beyondblue.org.au",
                    "description": "Mental health support and information",
                    "available_24_7": True,
                    "languages": ["en"]
                }
            ],
            "text_lines": [
                {
                    "name": "Lifeline Text",
                    "number": "0477 131 114",
                    "description": "Text service available 24/7",
                    "available_24_7": True
                }
            ],
            "chat_lines": [
                {
                    "name": "Beyond Blue Chat",
                    "url": "https://www.beyondblue.org.au/get-support/online-chat",
                    "description": "Free online chat with mental health professional",
                    "available_24_7": False
                }
            ],
            "is_active": True
        }
    ]

    for resource in crisis_resources:
        existing = await db.crisis_resources.find_one({"country_code": resource["country_code"]})
        if not existing:
            resource_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc).isoformat()
            resource_doc = {
                "id": resource_id,
                "country_code": resource["country_code"],
                "country_name": resource["country_name"],
                "helplines": resource["helplines"],
                "text_lines": resource["text_lines"],
                "chat_lines": resource["chat_lines"],
                "is_active": resource["is_active"],
                "created_at": now,
                "updated_at": now,
            }
            await db.crisis_resources.insert_one(resource_doc)
            print(f"  Created crisis resources for {resource['country_name']}")
        else:
            print(f"  Crisis resources for {resource['country_name']} already exist")
    
    # 8. Create crisis playbooks
    print("Creating crisis playbooks...")
    playbooks = [
        {
            "trigger_reason": "self_harm",
            "severity": "high",
            "steps": [
                {
                    "step_number": 1,
                    "action": "Acknowledge",
                    "description": "Acknowledge the flag and ensure user is aware resources are available",
                    "responsible_role": "moderator",
                    "time_limit": 5
                },
                {
                    "step_number": 2,
                    "action": "Review Content",
                    "description": "Review flagged content for immediate danger signals",
                    "responsible_role": "moderator",
                    "time_limit": 10
                },
                {
                    "step_number": 3,
                    "action": "Escalate if Needed",
                    "description": "If user is in immediate danger, escalate to senior moderator/admin",
                    "responsible_role": "moderator",
                    "time_limit": 15
                },
                {
                    "step_number": 4,
                    "action": "Document",
                    "description": "Add notes about assessment and actions taken",
                    "responsible_role": "moderator",
                    "time_limit": 20
                }
            ],
            "resource_ids": [],
            "escalation_threshold": 3,
            "auto_notify": ["senior_moderator", "admin"]
        },
        {
            "trigger_reason": "suicide",
            "severity": "critical",
            "steps": [
                {
                    "step_number": 1,
                    "action": "Immediate Escalation",
                    "description": "Immediately escalate to senior moderators and admins",
                    "responsible_role": "moderator",
                    "time_limit": 2
                },
                {
                    "step_number": 2,
                    "action": "Contact User",
                    "description": "Send supportive message with crisis resources",
                    "responsible_role": "moderator",
                    "time_limit": 5
                },
                {
                    "step_number": 3,
                    "action": "Review History",
                    "description": "Check user's recent activity for other concerning content",
                    "responsible_role": "senior_moderator",
                    "time_limit": 15
                },
                {
                    "step_number": 4,
                    "action": "Consider Emergency Services",
                    "description": "If location known and immediate danger, contact law enforcement",
                    "responsible_role": "admin",
                    "time_limit": 30
                }
            ],
            "resource_ids": [],
            "escalation_threshold": 1,
            "auto_notify": ["senior_moderator", "admin"]
        },
        {
            "trigger_reason": "abuse",
            "severity": "high",
            "steps": [
                {
                    "step_number": 1,
                    "action": "Assess",
                    "description": "Determine if abuse is ongoing or historical",
                    "responsible_role": "moderator",
                    "time_limit": 10
                },
                {
                    "step_number": 2,
                    "action": "Protect",
                    "description": "If ongoing, take immediate action to protect victim",
                    "responsible_role": "moderator",
                    "time_limit": 15
                },
                {
                    "step_number": 3,
                    "action": "Report",
                    "description": "Escalate to admin for potential law enforcement notification",
                    "responsible_role": "senior_moderator",
                    "time_limit": 30
                }
            ],
            "resource_ids": [],
            "escalation_threshold": 1,
            "auto_notify": ["senior_moderator", "admin"]
        }
    ]
    
    for playbook in playbooks:
        existing = await db.crisis_playbooks.find_one({
            "trigger_reason": playbook["trigger_reason"],
            "severity": playbook["severity"]
        })
        if not existing:
            playbook_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc).isoformat()
            playbook_doc = {
                "id": playbook_id,
                "trigger_reason": playbook["trigger_reason"],
                "severity": playbook["severity"],
                "steps": playbook["steps"],
                "resources": playbook["resource_ids"],
                "escalation_threshold": playbook["escalation_threshold"],
                "auto_notify": playbook["auto_notify"],
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            }
            await db.crisis_playbooks.insert_one(playbook_doc)
            print(f"  Created playbook for {playbook['trigger_reason']} ({playbook['severity']})")
        else:
            print(f"  Playbook for {playbook['trigger_reason']} already exists")
    
    print(f"Created crisis resources and playbooks")
    print("\n✅ Database seeding complete!")
    print("Demo credentials: leader1@gcn-council.org / GCNDemo123!")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(seed_database())
