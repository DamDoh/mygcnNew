import React, { useState } from 'react';
import { ActionButtons } from './PulseActionButtons';

export function PulseActionButtons({ suggestedActions, draftContent, onAction }) {
  const ACTION_TYPES = {
    POST_TO_FEED:      { icon: '📢', label: 'Post to Feed',       color: 'green' },
    SEND_TO_CONNECTION: { icon: '✉️', label: 'Send to Connection', color: 'blue' },
    SAVE_TO_ROOM:      { icon: '🏛️', label: 'Save to Room',       color: 'purple' },
    ADD_TO_SOLUTION:   { icon: '💡', label: 'Add to Solution',    color: 'amber' },
    SCHEDULE_MEETING:  { icon: '📅', label: 'Schedule Meeting',   color: 'orange' },
    CREATE_TASK:       { icon: '✅', label: 'Create Task',        color: 'teal' },
    SHARE_WITH_NETWORK:{ icon: '🌐', label: 'Share with Network', color: 'indigo' },
    SET_REMINDER:      { icon: '🔔', label: 'Set Reminder',      color: 'red' },
    COPY_TO_CLIPBOARD: { icon: '📋', label: 'Copy',              color: 'gray' },
    OPEN_IN_EDITOR:    { icon: '✏️', label: 'Edit in Full',       color: 'slate' },
  };

  const colorStyles = {
    green:   { bg: 'bg-green-50', border: 'border-green-200', text: 'text-green-700', hover: 'hover:bg-green-100' },
    blue:    { bg: 'bg-blue-50',   border: 'border-blue-200',  text: 'text-blue-700',   hover: 'hover:bg-blue-100' },
    purple:  { bg: 'bg-purple-50', border: 'border-purple-200',text: 'text-purple-700', hover: 'hover:bg-purple-100' },
    amber:   { bg: 'bg-amber-50',  border: 'border-amber-200', text: 'text-amber-700',  hover: 'hover:bg-amber-100' },
    orange:  { bg: 'bg-orange-50', border: 'border-orange-200',text: 'text-orange-700', hover: 'hover:bg-orange-100' },
    teal:    { bg: 'bg-teal-50',   border: 'border-teal-200',  text: 'text-teal-700',   hover: 'hover:bg-teal-100' },
    indigo:  { bg: 'bg-indigo-50', border: 'border-indigo-200',text: 'text-indigo-700', hover: 'hover:bg-indigo-100' },
    red:     { bg: 'bg-red-50',    border: 'border-red-200',   text: 'text-red-700',    hover: 'hover:bg-red-100' },
    gray:    { bg: 'bg-gray-50',   border: 'border-gray-200',  text: 'text-gray-700',   hover: 'hover:bg-gray-100' },
    slate:   { bg: 'bg-slate-50',  border: 'border-slate-200', text: 'text-slate-700',  hover: 'hover:bg-slate-100' },
  };

  if (!suggestedActions || suggestedActions.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-2 mt-3">
      {suggestedActions.map((action, i) => {
        const config = ACTION_TYPES[action.type] || ACTION_TYPES.COPY_TO_CLIPBOARD;
        const colors = colorStyles[config.color] || colorStyles.gray;
        return (
          <button
            key={i}
            onClick={() => onAction(action, draftContent)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium border transition-all hover:scale-105 ${colors.bg} ${colors.border} ${colors.text} ${colors.hover}`}
          >
            <span>{config.icon}</span>
            <span>{config.label}</span>
            {action.target && (
              <span className="opacity-60 text-xs truncate max-w-[80px]">→ {action.target}</span>
            )}
          </button>
        );
      })}
    </div>
  );
}