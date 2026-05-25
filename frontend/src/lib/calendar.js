/**
 * Calendar Integration Utilities
 * Generate Google Calendar links and ICS file downloads
 */

/**
 * Generate Google Calendar URL for an event
 */
export const generateGoogleCalendarUrl = (event) => {
  const formatDateForGoogle = (dateStr) => {
    const date = new Date(dateStr);
    return date.toISOString().replace(/-|:|\.\d{3}/g, '');
  };

  const startDate = formatDateForGoogle(event.starts_at);
  const endDate = formatDateForGoogle(event.ends_at);
  
  const params = new URLSearchParams({
    action: 'TEMPLATE',
    text: event.title,
    dates: `${startDate}/${endDate}`,
    details: `${event.description}\n\nOrganized by: ${event.organizer_name}\nEvent Type: ${event.event_type}`,
    location: event.format === 'virtual' 
      ? (event.virtual_room_url || 'Virtual Event') 
      : (event.location_name || ''),
    sf: 'true',
  });

  return `https://calendar.google.com/calendar/render?${params.toString()}`;
};

/**
 * Generate Outlook/Office 365 Calendar URL
 */
export const generateOutlookCalendarUrl = (event) => {
  const formatDateForOutlook = (dateStr) => {
    return new Date(dateStr).toISOString();
  };

  const params = new URLSearchParams({
    path: '/calendar/action/compose',
    rru: 'addevent',
    subject: event.title,
    startdt: formatDateForOutlook(event.starts_at),
    enddt: formatDateForOutlook(event.ends_at),
    body: `${event.description}\n\nOrganized by: ${event.organizer_name}`,
    location: event.format === 'virtual' 
      ? (event.virtual_room_url || 'Virtual Event') 
      : (event.location_name || ''),
  });

  return `https://outlook.live.com/calendar/0/deeplink/compose?${params.toString()}`;
};

/**
 * Generate ICS file content for calendar download
 */
export const generateICSContent = (event) => {
  const formatDateForICS = (dateStr) => {
    const date = new Date(dateStr);
    return date.toISOString().replace(/-|:|\.\d{3}/g, '').slice(0, -1) + 'Z';
  };

  const escapeICS = (text) => {
    return (text || '').replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\n/g, '\\n');
  };

  const uid = `${event.id}@gcn.global`;
  const now = new Date().toISOString().replace(/-|:|\.\d{3}/g, '').slice(0, -1) + 'Z';
  const start = formatDateForICS(event.starts_at);
  const end = formatDateForICS(event.ends_at);
  const location = event.format === 'virtual' 
    ? (event.virtual_room_url || 'Virtual Event') 
    : (event.location_name || '');

  const icsContent = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//GCN//Global Council of Nations//EN',
    'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH',
    'BEGIN:VEVENT',
    `UID:${uid}`,
    `DTSTAMP:${now}`,
    `DTSTART:${start}`,
    `DTEND:${end}`,
    `SUMMARY:${escapeICS(event.title)}`,
    `DESCRIPTION:${escapeICS(event.description)}\\n\\nOrganized by: ${escapeICS(event.organizer_name)}\\nEvent Type: ${event.event_type}`,
    `LOCATION:${escapeICS(location)}`,
    `ORGANIZER;CN=${escapeICS(event.organizer_name)}:mailto:events@gcn.global`,
    'STATUS:CONFIRMED',
    'SEQUENCE:0',
    'END:VEVENT',
    'END:VCALENDAR'
  ].join('\r\n');

  return icsContent;
};

/**
 * Download ICS file
 */
export const downloadICSFile = (event) => {
  const icsContent = generateICSContent(event);
  const blob = new Blob([icsContent], { type: 'text/calendar;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  
  const link = document.createElement('a');
  link.href = url;
  link.download = `${event.title.replace(/[^a-z0-9]/gi, '_')}.ics`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
};
