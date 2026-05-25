# Trending Hashtags Endpoint for Feed
# This file contains the trending hashtags functionality that can be added to feed.py

from fastapi import APIRouter, Depends
from datetime import datetime, timezone, timedelta
import re

# router = APIRouter(tags=["Feed"])

# @router.get("/feed/trending/hashtags")
# async def get_trending_hashtags(
#     current_user: dict = Depends(get_current_user), 
#     limit: int = 10,
#     sector: str = None
# ):
#     """Get trending hashtags across the platform.
#     
#     Extracts hashtags from posts and calculates trending based on:
#     - Usage frequency in recent posts
#     - Engagement on posts with the hashtag
#     - Recency of posts containing the hashtag
#     - Optional sector filtering
#     """
#     # Build query - recent posts with hashtags
#     query = {
#         "created_at": {
#             "$gte": (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
#         }
#     }
#     
#     # Filter by sector if provided
#     if sector:
#         query["author_sector"] = sector
#     
#     # Get recent posts
#     recent_posts = await db.feed_posts.find(query, {
#         "_id": 0, 
#         "id": 1,
#         "content": 1, 
#         "tags": 1,
#         "likes": 1, 
#         "comments": 1,
#         "reactions": 1,
#         "created_at": 1,
#         "author_sector": 1
#     }).to_list(200)
#     
#     # Extract hashtags and calculate scores
#     hashtag_scores = {}
#     hashtag_regex = re.compile(r'#(\w+)')
#     
#     for post in recent_posts:
#         content = post.get("content", "")
#         tags = post.get("tags", [])
#         
#         # Extract from content
#         found_hashtags = hashtag_regex.findall(content.lower())
#         
#         # Add manually tagged hashtags
#         if isinstance(tags, list):
#             found_hashtags.extend([t.lower().strip('#') for t in tags])
#         
#         # Calculate engagement for this post
#         likes_count = len(post.get("likes", []))
#         comments_count = len(post.get("comments", []))
#         reactions_count = 0
#         if post.get("reactions"):
#             for r_list in post.get("reactions", {}).values():
#                 if isinstance(r_list, list):
#                     reactions_count += len(r_list)
#         total_engagement = likes_count + comments_count + reactions_count
#         
#         # Calculate recency factor
#         post_time = post.get("created_at")
#         if post_time:
#             try:
#                 created = datetime.fromisoformat(post_time.replace("Z", "+00:00"))
#                 hours_old = (datetime.now(timezone.utc) - created).total_seconds() / 3600
#                 recency = max(0, 1 - (hours_old / 168))  # Decay over 7 days
#             except:
#                 recency = 0.5
#         else:
#             recency = 0.5
#         
#         # Update hashtag scores
#         for hashtag in set(found_hashtags):
#             if len(hashtag) >= 2:
#                 if hashtag not in hashtag_scores:
#                     hashtag_scores[hashtag] = {
#                         "hashtag": hashtag,
#                         "posts": 0,
#                         "engagement": 0,
#                         "last_used": None,
#                         "sectors": set()
#                     }
#                 
#                 hashtag_scores[hashtag]["posts"] += 1
#                 hashtag_scores[hashtag]["engagement"] += total_engagement
#                 hashtag_scores[hashtag]["sectors"].add(post.get("author_sector", "unknown"))
#                 
#                 if not hashtag_scores[hashtag]["last_used"] or post_time > hashtag_scores[hashtag]["last_used"]:
#                     hashtag_scores[hashtag]["last_used"] = post_time
# 
#     # Convert to list and calculate final scores
#     trending_hashtags = []
#     for hashtag, data in hashtag_scores.items():
#         posts_factor = data["posts"] * 10
#         engagement_factor = data["engagement"] * 2
#         
#         sectors_list = list(data["sectors"]) if data["sectors"] else ["general"]
#         
#         trending_hashtags.append({
#             "hashtag": f"#{hashtag}",
#             "posts_count": data["posts"],
#             "engagement": data["engagement"],
#             "sectors": sectors_list[:3],
#             "last_used": data["last_used"]
#         })
# 
#     # Sort by score
#     trending_hashtags.sort(key=lambda h: (h["posts_count"] * 10 + h["engagement"] * 2), reverse=True)
#     trending_hashtags = trending_hashtags[:limit]
# 
#     return {"hashtags": trending_hashtags}