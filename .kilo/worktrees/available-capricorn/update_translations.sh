#!/bin/bash
# Script to add translation keys to all remaining language files

LOCALES_DIR="/app/frontend/src/locales"

# Translation keys to add (feed section)
FEED_KEYS='"rsvpCancelled": "RSVP cancelled",
    "ticketRequired": "This event requires ticket purchase",
    "youreGoing": "You're going! 🎉",
    "rsvpFailed": "Failed to update RSVP",
    "attending": "attending",
    "interestedInEvent": "Interested in this event?",
    "viewTicket": "View Ticket",
    "rsvp": "RSVP",
    "maxImagesReached": "Maximum 4 images per post",
    "fileTooLarge": "{{fileName}} is too large. Max 10MB",
    "imageUploadFailed": "Failed to upload image",
    "imageCropped": "Image cropped and uploaded!",
    "croppedUploadFailed": "Failed to upload cropped image",
    "postPublished": "Post published!",
    "postFailed": "Failed to create post",
    "confirmDeletePost": "Delete this post?",
    "postDeleted": "Post deleted",
    "deletePostFailed": "Failed to delete post",
    "likeFailed": "Failed to like post",
    "connectionSent": "Connection request sent!",
    "connectionFailed": "Failed to send request",
    "linkCopied": "Link copied to clipboard!",
    "commentAdded": "Comment added!",
    "commentFailed": "Failed to add comment",
    "uploadedImage": "Upload {{number}}",
    "moreImages": "+{{count}}",
    "consensus": "consensus",
    "likes": "{{count}} like",
    "likes_plural": "{{count}} likes",
    "comments": "{{count}} comment",
    "comments_plural": "{{count}} comments"'

# Sector null keys
SECTOR_KEYS='"null": {
      "name": "Unknown Sector",
      "shortName": "Unknown"
    }'

echo "This script would add translation keys to remaining language files"
echo "Manual intervention required for proper translations"
