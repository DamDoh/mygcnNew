# Read the file
with open('backend/routes/events.py', 'r') as f:
    lines = f.readlines()

# Find the line after get_my_schedule endpoint
insert_index = None
for i, line in enumerate(lines):
    if 'async def get_my_schedule(' in line:
        # Find the end of this function (next @router or def at same indentation)
        for j in range(i+1, len(lines)):
            stripped = lines[j].lstrip()
            if stripped.startswith('@router.') or (stripped.startswith('def ') and lines[j][:len(lines[i])-len(stripped)] == lines[i][:len(lines[i])-len(stripped)]):
                insert_index = j
                break
        break

if insert_index is None:
    print("Could not find insertion point")
    exit(1)

print(f"Found insertion point at line {insert_index}: {lines[insert_index].strip()}")

# Create speaker management endpoints
speaker_endpoints = '''
@router.get("/events/{event_id}/schedule/sessions/{session_id}/speakers')
async def get_session_speakers(
    event_id: str,
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get detailed speaker information for a session"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Find the session
    session = None
    for s in event.get("sessions", []):
        if s.get("id") == session_id:
            session = s
            break
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    speaker_ids = session.get("speakers", [])
    speaker_details = session.get("speaker_details", [])
    
    # Get user details for each speaker
    speakers = []
    for speaker_id in speaker_ids:
        user = await db.users.find_one({"id": speaker_id}, {"_id": 0})
        if user:
            # Find matching speaker detail
            detail = next((d for d in speaker_details if d.get("user_id") == speaker_id), {})
            speakers.append({
                "user_id": speaker_id,
                "name": user.get("full_name", "Unknown"),
                "title": detail.get("title", user.get("title", "")),
                "bio": detail.get("bio", user.get("bio", "")),
                "photo_url": detail.get("photo_url", user.get("photo_url")),
                "social_links": detail.get("social_links", user.get("social_links", {})),
                "session_id": session_id,
                "event_id": event_id
            })
    
    return {
        "status": "success",
        "speakers": speakers,
        "session_id": session_id,
        "event_id": event_id
    }

@router.put("/events/{event_id}/schedule/sessions/{session_id}/speakers')
async def update_session_speakers(
    event_id: str,
    session_id: str,
    speaker_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update speaker details for a session (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check permissions
    if not (current_user["id"] == event.get("organizer_id") or 
            current_user["id"] in event.get("co_organizers", []) or
            await rbac.has_permission(current_user["id"], "events.manage_speakers", event_id)):
        raise HTTPException(status_code=403, detail="Not authorized to manage speakers")
    
    speaker_details = speaker_data.get("speaker_details", [])
    
    # Update speaker details
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$set": {"sessions.$.speaker_details": speaker_details}}
    )
    
    # Send real-time update
    await realtime_manager.send_to_event(
        event_id,
        "speakers_updated",
        {
            "session_id": session_id,
            "event_id": event_id,
            "speaker_count": len(speaker_details)
        }
    )
    
    return {
        "status": "success",
        "message": "Speaker details updated"
    }

@router.post("/events/{event_id}/schedule/sessions/{session_id}/speakers')
async def add_speaker_to_session(
    event_id: str,
    session_id: str,
    speaker_info: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a speaker to a session (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check permissions
    if not (current_user["id"] == event.get("organizer_id") or 
            current_user["id"] in event.get("co_organizers", []) or
            await rbac.has_permission(current_user["id"], "events.manage_speakers", event_id)):
        raise HTTPException(status_code=403, detail="Not authorized to manage speakers")
    
    user_id = speaker_info.get("user_id")
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")
    
    # Verify user exists
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Add speaker to session
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$addToSet": {"sessions.$.speakers": user_id}}
    )
    
    # Create speaker detail
    speaker_detail = {
        "user_id": user_id,
        "name": speaker_info.get("name", user.get("full_name", "Unknown")),
        "title": speaker_info.get("title", user.get("title", "")),
        "bio": speaker_info.get("bio", user.get("bio", "")),
        "photo_url": speaker_info.get("photo_url", user.get("photo_url")),
        "social_links": speaker_info.get("social_links", user.get("social_links", {})),
    }
    
    # Update speaker details
    session = await db.events.find_one(
        {"id": event_id, "sessions.id": session_id},
        {"sessions.$": 1}
    )
    existing_details = session.get("sessions", [{}])[0].get("speaker_details", [])
    
    # Update or add detail
    updated = False
    for i, detail in enumerate(existing_details):
        if detail.get("user_id") == user_id:
            existing_details[i] = speaker_detail
            updated = True
            break
    
    if not updated:
        existing_details.append(speaker_detail)
    
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$set": {"sessions.$.speaker_details": existing_details}}
    )
    
    # Send real-time update
    await realtime_manager.send_to_event(
        event_id,
        "speaker_added",
        {
            "session_id": session_id,
            "event_id": event_id,
            "speaker": speaker_detail
        }
    )
    
    return {
        "status": "success",
        "speaker": speaker_detail
    }

@router.delete("/events/{event_id}/schedule/sessions/{session_id}/speakers/{speaker_id}')
async def remove_speaker_from_session(
    event_id: str,
    session_id: str,
    speaker_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a speaker from a session (organizer only)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check permissions
    if not (current_user["id"] == event.get("organizer_id") or 
            current_user["id"] in event.get("co_organizers", []) or
            await rbac.has_permission(current_user["id"], "events.manage_speakers", event_id)):
        raise HTTPException(status_code=403, detail="Not authorized to manage speakers")
    
    # Remove speaker from session
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$pull": {"sessions.$.speakers": speaker_id}}
    )
    
    # Remove speaker details
    await db.events.update_one(
        {"id": event_id, "sessions.id": session_id},
        {"$pull": {"sessions.$.speaker_details": {"user_id": speaker_id}}}
    )
    
    # Send real-time update
    await realtime_manager.send_to_event(
        event_id,
        "speaker_removed",
        {
            "session_id": session_id,
            "event_id": event_id,
            "speaker_id": speaker_id
        }
    )
    
    return {
        "status": "success",
        "message": "Speaker removed"
    }

'''

lines.insert(insert_index, speaker_endpoints)

with open('backend/routes/events.py', 'w') as f:
    f.writelines(lines)

print("Speaker management endpoints added successfully!")
