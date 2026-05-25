"""
Open Graph and Social Share Image Generation
Generates dynamic OG images for events, profiles, and solutions
"""

from fastapi import APIRouter, HTTPException, Response
from PIL import Image, ImageDraw, ImageFont
import io
import hashlib
from datetime import datetime
from core.database import db

router = APIRouter(prefix="/api/og", tags=["Open Graph"])

# Color scheme matching GCN brand
COLORS = {
    'navy': (15, 44, 89),      # #0F2C59
    'gold': (212, 175, 55),    # #D4AF37
    'white': (255, 255, 255),
    'light_blue': (26, 68, 128),
    'slate': (100, 116, 139)
}

# Sector colors
SECTOR_COLORS = {
    'A': (239, 68, 68),    # Red - Arts
    'B': (59, 130, 246),   # Blue - Business
    'C': (34, 197, 94),    # Green - Civil Society
    'D': (168, 85, 247),   # Purple - Diplomacy
    'E': (234, 179, 8),    # Yellow - Education
    'F': (236, 72, 153),   # Pink - Faith
    'G': (20, 184, 166)    # Teal - Government
}

def get_font(size, bold=False):
    """Get font with fallback"""
    try:
        if bold:
            return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
    except Exception:
        return ImageFont.load_default()

def draw_rounded_rect(draw, coords, radius, fill):
    """Draw a rounded rectangle"""
    x1, y1, x2, y2 = coords
    draw.rectangle([x1 + radius, y1, x2 - radius, y2], fill=fill)
    draw.rectangle([x1, y1 + radius, x2, y2 - radius], fill=fill)
    draw.ellipse([x1, y1, x1 + radius * 2, y1 + radius * 2], fill=fill)
    draw.ellipse([x2 - radius * 2, y1, x2, y1 + radius * 2], fill=fill)
    draw.ellipse([x1, y2 - radius * 2, x1 + radius * 2, y2], fill=fill)
    draw.ellipse([x2 - radius * 2, y2 - radius * 2, x2, y2], fill=fill)

def truncate_text(text, font, max_width, draw):
    """Truncate text to fit within max_width"""
    if draw.textlength(text, font=font) <= max_width:
        return text
    
    while draw.textlength(text + "...", font=font) > max_width and len(text) > 0:
        text = text[:-1]
    
    return text + "..."

def generate_base_image(width=1200, height=630):
    """Generate base OG image with GCN branding"""
    img = Image.new('RGB', (width, height), COLORS['navy'])
    draw = ImageDraw.Draw(img)
    
    # Add decorative elements
    # Top gold line
    draw.rectangle([0, 0, width, 4], fill=COLORS['gold'])
    
    # GCN Logo area (top left)
    draw.ellipse([40, 30, 90, 80], fill=COLORS['white'])
    logo_font = get_font(32, bold=True)
    draw.text((52, 38), "G", fill=COLORS['navy'], font=logo_font)
    
    # GCN text
    gcn_font = get_font(24, bold=True)
    draw.text((100, 42), "GCN", fill=COLORS['white'], font=gcn_font)
    
    return img, draw

@router.get("/profile/{user_id}")
async def generate_profile_og(user_id: str):
    """Generate OG image for a user profile"""
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    img, draw = generate_base_image()
    
    # Profile section
    # Avatar circle
    sector = user.get('sector', 'B')
    sector_color = SECTOR_COLORS.get(sector, COLORS['gold'])
    draw.ellipse([80, 180, 230, 330], fill=sector_color)
    draw.ellipse([90, 190, 220, 320], fill=COLORS['white'])
    
    # Initials
    name = user.get('full_name', 'User')
    initials = ''.join([n[0].upper() for n in name.split()[:2]])
    initials_font = get_font(48, bold=True)
    
    # Center initials
    bbox = draw.textbbox((0, 0), initials, font=initials_font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    draw.text((155 - text_width // 2, 245 - text_height // 2), initials, fill=COLORS['navy'], font=initials_font)
    
    # Name
    name_font = get_font(42, bold=True)
    draw.text((260, 190), truncate_text(name, name_font, 800, draw), fill=COLORS['white'], font=name_font)
    
    # Title
    title = user.get('title', '')
    org = user.get('organization', '')
    subtitle = f"{title} at {org}" if title and org else title or org
    subtitle_font = get_font(24)
    draw.text((260, 245), truncate_text(subtitle, subtitle_font, 800, draw), fill=COLORS['gold'], font=subtitle_font)
    
    # Stats
    stats_y = 320
    stats_font = get_font(18)
    stats_value_font = get_font(28, bold=True)
    
    connections = user.get('connections_count', 0)
    solutions = user.get('solutions_count', 0)
    points = user.get('gamification', {}).get('total_points', 0)
    
    # Connections
    draw.text((260, stats_y), str(connections), fill=COLORS['white'], font=stats_value_font)
    draw.text((260, stats_y + 35), "Connections", fill=COLORS['slate'], font=stats_font)
    
    # Solutions
    draw.text((420, stats_y), str(solutions), fill=COLORS['white'], font=stats_value_font)
    draw.text((420, stats_y + 35), "Solutions", fill=COLORS['slate'], font=stats_font)
    
    # Points
    draw.text((560, stats_y), str(points), fill=COLORS['gold'], font=stats_value_font)
    draw.text((560, stats_y + 35), "Impact Points", fill=COLORS['slate'], font=stats_font)
    
    # Sector badge
    sector_names = {
        'A': 'Arts & Culture', 'B': 'Business', 'C': 'Civil Society',
        'D': 'Diplomacy', 'E': 'Education', 'F': 'Faith', 'G': 'Government'
    }
    sector_name = sector_names.get(sector, 'Leader')
    
    badge_font = get_font(16, bold=True)
    badge_text = f"SECTOR {sector}: {sector_name.upper()}"
    bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
    badge_width = bbox[2] - bbox[0] + 30
    
    draw_rounded_rect(draw, (260, 420, 260 + badge_width, 455), 8, sector_color)
    draw.text((275, 428), badge_text, fill=COLORS['white'], font=badge_font)
    
    # Footer
    footer_font = get_font(16)
    draw.text((80, 580), "Global Council of Nations • Join the action-network for global transformation", fill=COLORS['slate'], font=footer_font)
    
    # Convert to bytes
    buffer = io.BytesIO()
    img.save(buffer, format='PNG', optimize=True)
    buffer.seek(0)
    
    return Response(content=buffer.getvalue(), media_type="image/png")

@router.get("/event/{event_id}")
async def generate_event_og(event_id: str):
    """Generate OG image for an event"""
    event = await db.events.find_one({"id": event_id})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    img, draw = generate_base_image()
    
    # Event type badge
    event_type = event.get('event_type', 'summit').replace('_', ' ').title()
    badge_font = get_font(14, bold=True)
    badge_text = event_type.upper()
    bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
    badge_width = bbox[2] - bbox[0] + 24
    
    draw_rounded_rect(draw, (80, 140, 80 + badge_width, 170), 6, COLORS['gold'])
    draw.text((92, 147), badge_text, fill=COLORS['navy'], font=badge_font)
    
    # Event title
    title_font = get_font(48, bold=True)
    title = event.get('title', 'Untitled Event')
    
    # Word wrap title
    words = title.split()
    lines = []
    current_line = ""
    for word in words:
        test_line = f"{current_line} {word}".strip()
        if draw.textlength(test_line, font=title_font) <= 1000:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)
    
    y = 200
    for line in lines[:2]:  # Max 2 lines
        draw.text((80, y), line, fill=COLORS['white'], font=title_font)
        y += 60
    
    # Date and location
    info_font = get_font(22)
    
    starts_at = event.get('starts_at')
    if starts_at:
        if isinstance(starts_at, str):
            date_str = datetime.fromisoformat(starts_at.replace('Z', '+00:00')).strftime('%B %d, %Y')
        else:
            date_str = starts_at.strftime('%B %d, %Y')
    else:
        date_str = "Date TBD"
    
    location = event.get('location_name', 'Virtual Event')
    
    # Calendar icon area
    draw.text((80, y + 30), f"📅  {date_str}", fill=COLORS['white'], font=info_font)
    draw.text((80, y + 65), f"📍  {truncate_text(location, info_font, 600, draw)}", fill=COLORS['slate'], font=info_font)
    
    # Attendees count
    attendees = event.get('attendees_count', 0)
    max_attendees = event.get('max_attendees', 100)
    
    stats_font = get_font(18)
    stats_value_font = get_font(36, bold=True)
    
    draw.text((900, 400), str(attendees), fill=COLORS['gold'], font=stats_value_font)
    draw.text((900, 445), f"of {max_attendees} spots", fill=COLORS['slate'], font=stats_font)
    
    # Format badge
    is_virtual = event.get('is_virtual', False)
    format_text = "VIRTUAL" if is_virtual else "IN-PERSON"
    format_color = (34, 197, 94) if is_virtual else (59, 130, 246)
    
    bbox = draw.textbbox((0, 0), format_text, font=badge_font)
    badge_width = bbox[2] - bbox[0] + 24
    draw_rounded_rect(draw, (900, 500, 900 + badge_width, 530), 6, format_color)
    draw.text((912, 507), format_text, fill=COLORS['white'], font=badge_font)
    
    # Footer
    footer_font = get_font(16)
    draw.text((80, 580), "GCN Assembly Grounds • Register at gcn-leaders.preview.emergentagent.com", fill=COLORS['slate'], font=footer_font)
    
    # Convert to bytes
    buffer = io.BytesIO()
    img.save(buffer, format='PNG', optimize=True)
    buffer.seek(0)
    
    return Response(content=buffer.getvalue(), media_type="image/png")

@router.get("/solution/{solution_id}")
async def generate_solution_og(solution_id: str):
    """Generate OG image for a solution"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    img, draw = generate_base_image()
    
    # Solution badge
    badge_font = get_font(14, bold=True)
    status = solution.get('status', 'proposed').upper()
    status_colors = {
        'PROPOSED': (234, 179, 8),
        'IN_PROGRESS': (59, 130, 246),
        'IMPLEMENTED': (34, 197, 94),
        'ARCHIVED': (100, 116, 139)
    }
    status_color = status_colors.get(status, COLORS['gold'])
    
    bbox = draw.textbbox((0, 0), f"LIVING SOLUTION • {status}", font=badge_font)
    badge_width = bbox[2] - bbox[0] + 24
    draw_rounded_rect(draw, (80, 140, 80 + badge_width, 170), 6, status_color)
    draw.text((92, 147), f"LIVING SOLUTION • {status}", fill=COLORS['white'], font=badge_font)
    
    # Solution title
    title_font = get_font(44, bold=True)
    title = solution.get('title', 'Untitled Solution')
    
    # Word wrap
    words = title.split()
    lines = []
    current_line = ""
    for word in words:
        test_line = f"{current_line} {word}".strip()
        if draw.textlength(test_line, font=title_font) <= 1000:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)
    
    y = 200
    for line in lines[:2]:
        draw.text((80, y), line, fill=COLORS['white'], font=title_font)
        y += 55
    
    # Problem statement preview
    problem = solution.get('problem_statement', '')[:150]
    if len(solution.get('problem_statement', '')) > 150:
        problem += '...'
    
    desc_font = get_font(18)
    draw.text((80, y + 20), truncate_text(problem, desc_font, 900, draw), fill=COLORS['slate'], font=desc_font)
    
    # Metrics
    metrics_y = 420
    metrics_font = get_font(16)
    metrics_value_font = get_font(32, bold=True)
    
    contributors = len(solution.get('contributors', []))
    endorsements = solution.get('endorsements_count', 0)
    impact = solution.get('projected_impact', {}).get('people_affected', 0)
    
    # Format impact number
    if impact >= 1000000:
        impact_str = f"{impact/1000000:.1f}M"
    elif impact >= 1000:
        impact_str = f"{impact/1000:.0f}K"
    else:
        impact_str = str(impact)
    
    draw.text((80, metrics_y), str(contributors), fill=COLORS['white'], font=metrics_value_font)
    draw.text((80, metrics_y + 38), "Contributors", fill=COLORS['slate'], font=metrics_font)
    
    draw.text((250, metrics_y), str(endorsements), fill=COLORS['white'], font=metrics_value_font)
    draw.text((250, metrics_y + 38), "Endorsements", fill=COLORS['slate'], font=metrics_font)
    
    draw.text((450, metrics_y), impact_str, fill=COLORS['gold'], font=metrics_value_font)
    draw.text((450, metrics_y + 38), "People Impacted", fill=COLORS['slate'], font=metrics_font)
    
    # Footer
    footer_font = get_font(16)
    draw.text((80, 580), "GCN Living Solutions Lab • Collaborate at gcn-leaders.preview.emergentagent.com", fill=COLORS['slate'], font=footer_font)
    
    # Convert to bytes
    buffer = io.BytesIO()
    img.save(buffer, format='PNG', optimize=True)
    buffer.seek(0)
    
    return Response(content=buffer.getvalue(), media_type="image/png")

@router.get("/impact/{user_id}")
async def generate_impact_card(user_id: str):
    """Generate shareable impact story card"""
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Gather impact data
    solutions_count = await db.solutions.count_documents({"contributors": user_id})
    events_attended = await db.tickets.count_documents({"user_id": user_id, "status": "valid"})
    connections = user.get('connections_count', 0)
    points = user.get('gamification', {}).get('total_points', 0)
    
    img, draw = generate_base_image()
    
    # Header
    header_font = get_font(20, bold=True)
    draw.text((80, 140), "IMPACT STORY", fill=COLORS['gold'], font=header_font)
    
    # Name
    name_font = get_font(48, bold=True)
    name = user.get('full_name', 'GCN Member')
    draw.text((80, 180), name, fill=COLORS['white'], font=name_font)
    
    # Year
    year_font = get_font(24)
    draw.text((80, 240), f"GCN Impact Report • {datetime.now().year}", fill=COLORS['slate'], font=year_font)
    
    # Impact metrics in grid
    metrics = [
        (str(solutions_count), "Solutions\nContributed", COLORS['gold']),
        (str(events_attended), "Events\nAttended", (34, 197, 94)),
        (str(connections), "Leaders\nConnected", (59, 130, 246)),
        (f"{points:,}", "Impact\nPoints", (168, 85, 247))
    ]
    
    x_start = 80
    y_start = 320
    box_width = 250
    box_height = 120
    
    for i, (value, label, color) in enumerate(metrics):
        x = x_start + (i % 2) * (box_width + 30)
        y = y_start + (i // 2) * (box_height + 20)
        
        draw_rounded_rect(draw, (x, y, x + box_width, y + box_height), 12, (*color, 40))
        draw.rectangle([x, y, x + 4, y + box_height], fill=color)
        
        value_font = get_font(36, bold=True)
        label_font = get_font(14)
        
        draw.text((x + 20, y + 15), value, fill=COLORS['white'], font=value_font)
        
        label_lines = label.split('\n')
        for j, line in enumerate(label_lines):
            draw.text((x + 20, y + 65 + j * 18), line, fill=COLORS['slate'], font=label_font)
    
    # Footer
    footer_font = get_font(16)
    draw.text((80, 580), "Verified by Global Council of Nations • gcn-leaders.preview.emergentagent.com", fill=COLORS['slate'], font=footer_font)
    
    # Convert to bytes
    buffer = io.BytesIO()
    img.save(buffer, format='PNG', optimize=True)
    buffer.seek(0)
    
    return Response(content=buffer.getvalue(), media_type="image/png")
