import React, { useState, useEffect } from 'react';
import { Calendar, Clock, Users, Bot, TrendingUp, Award, Zap, Sparkles, Globe, Lightbulb } from 'lucide-react';

export function BriefingView({ userId, sendWsMessage }) {
  const [briefing, setBriefing] = useState(null);
  const [loading, setLoading] = useState(true);
  const [context, setContext] = useState(null);
  const today = new Date().toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });

  useEffect(() => {
    loadBriefing();
  }, [userId]);

  const loadBriefing = async () => {
    try {
      const resp = await fetch(
        `${process.env.REACT_APP_BACKEND_URL}/api/pulse/briefing?refresh=true`,
        { credentials: 'include' }
      );
      if (resp.ok) {
        const data = await resp.json();
        if (data.success) {
          setBriefing(data.data.briefing);
          setContext(data.data.context);
        }
      }
    } catch (err) {
      console.error('Failed to load briefing:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="text-center">
          <Bot className="w-8 h-8 animate-pulse text-violet-500 mx-auto mb-3" />
          <p className="text-sm text-gray-500">Generating your briefing...</p>
        </div>
      </div>
    );
  }

  if (!briefing) {
    return (
      <div className="flex flex-col items-center justify-center p-8 text-gray-400">
        <Sparkles className="w-12 h-12 mb-3 opacity-50" />
        <p className="text-sm mb-2">No briefing available yet</p>
        <p className="text-xs">Your AI briefing will appear here each morning</p>
      </div>
    );
  }

  // Parse structured sections from the briefing
  const sections = parseBriefingSections(briefing);

  // Quick stats from context
  const stats = [
    { icon: <Users className="w-4 h-4" />, label: 'Councils', value: context?.council_rooms?.council_rooms?.length || 0 },
    { icon: <TrendingUp className="w-4 h-4" />, label: 'Solutions', value: (context?.solutions?.authored_solutions?.length || 0) + (context?.solutions?.collaborating_solutions?.length || 0) },
    { icon: <Zap className="w-4 h-4" />, label: 'Pending Tasks', value: context?.council_rooms?.overdue_tasks?.length || 0 },
    { icon: <Award className="w-4 h-4" />, label: 'Impact Points', value: context?.gamification?.impact_points || 0 },
  ];

  return (
    <div className="flex flex-col h-full">
      {/* Date and greeting */}
      <div className="px-3 pt-2 pb-3 border-b border-gray-100 dark:border-gray-800">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-gray-900 dark:text-white text-sm">Good morning, {context?.profile?.full_name?.split(' ')[0] || 'Leader'}!</h3>
            <p className="text-xs text-gray-500 dark:text-gray-400">{today}</p>
          </div>
          <div className="flex gap-1">
            {stats.map((s, i) => (
              <div key={i} className="flex items-center gap-1 px-2 py-0.5 bg-gray-100 dark:bg-gray-800 rounded text-xs text-gray-600 dark:text-gray-300">
                {s.icon}
                <span className="font-medium">{s.value}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Scrollable briefing content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-4">
        {/* Headline */}
        {sections.headline && (
          <div className="bg-gradient-to-r from-violet-50 to-indigo-50 dark:from-violet-900/20 dark:to-indigo-900/20 rounded-lg p-3 border border-violet-100 dark:border-violet-800">
            <div className="flex items-start gap-2">
              <Zap className="w-5 h-5 text-violet-500 mt-0.5 flex-shrink-0" />
              <p className="text-sm font-medium text-violet-900 dark:text-violet-100">{sections.headline}</p>
            </div>
          </div>
        )}

        {/* Today's Priorities */}
        {sections.priorities?.length > 0 && (
          <div>
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-2">
              🎯 Today's Priorities
            </h4>
            <div className="space-y-2">
              {sections.priorities.map((p, i) => (
                <div key={i} className="flex items-start gap-2 p-2 bg-white dark:bg-gray-800 rounded-lg border border-gray-100 dark:border-gray-700 hover:border-violet-200 dark:hover:border-violet-700 transition-colors">
                  <span className="flex items-center justify-center w-5 h-5 rounded-full bg-violet-100 dark:bg-violet-800 text-violet-700 dark:text-violet-300 text-xs font-bold flex-shrink-0">
                    {i + 1}
                  </span>
                  <div className="text-sm">
                    <p className="font-medium text-gray-900 dark:text-white">{p.action || p}</p>
                    <div className="flex items-center gap-2 mt-0.5 text-xs text-gray-500 dark:text-gray-400">
                      {p.why && <span>{p.why}</span>}
                      {p.duration && <span className="flex items-center gap-0.5">
                        <Clock className="w-3 h-3" />
                        {p.duration}
                      </span>}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Council Rooms */}
        {(sections.overdueTasks?.length > 0 || sections.openDecisions?.length > 0) && (
          <div>
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-2">
              🏛️ Council Rooms
            </h4>
            <div className="space-y-2">
              {sections.overdueTasks?.map((t, i) => (
                <div key={i} className="flex items-center gap-2 p-2 bg-red-50 dark:bg-red-900/20 rounded-lg border border-red-100 dark:border-red-800">
                  <TrendingUp className="w-4 h-4 text-red-500" />
                  <div className="text-sm">
                    <p className="font-medium text-red-700 dark:text-red-400">{t.task}</p>
                    <p className="text-xs text-red-500">{t.room || 'Council Room'} — {t.days_overdue} days overdue</p>
                  </div>
                </div>
              ))}
              {sections.openDecisions?.map((d, i) => (
                <div key={i} className="flex items-center gap-2 p-2 bg-amber-50 dark:bg-amber-900/20 rounded-lg border border-amber-100 dark:border-amber-800">
                  <TrendingUp className="w-4 h-4 text-amber-500" />
                  <div className="text-sm">
                    <p className="font-medium text-amber-700 dark:text-amber-400">{d.decision}</p>
                    <p className="text-xs text-amber-500">{d.room || 'Council Room'} — deadline: {d.deadline || 'No deadline set'}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Network Pulse */}
        {sections.networkPulse?.length > 0 && (
          <div>
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-2">
              🌐 Network Pulse
            </h4>
            <div className="space-y-1">
              {sections.networkPulse.map((item, i) => (
                <p key={i} className="text-sm text-gray-700 dark:text-gray-300 leading-relaxed">
                  {item.replace(/^[-•*]\s*/, '')}
                </p>
              ))}
            </div>
          </div>
        )}

        {/* Solutions & Events */}
        {sections.solutionsEvents?.length > 0 && (
          <div>
            <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-2">
              💡 Solutions & Events
            </h4>
            <div className="space-y-1">
              {sections.solutionsEvents.map((item, i) => (
                <p key={i} className="text-sm text-gray-700 dark:text-gray-300 leading-relaxed">
                  {item.replace(/^[-•*]\s*/, '')}
                </p>
              ))}
            </div>
          </div>
        )}

        {/* Quick Win */}
        {sections.quickWin && (
          <div className="bg-green-50 dark:bg-green-900/20 rounded-lg p-3 border border-green-100 dark:border-green-800">
            <h4 className="text-xs font-semibold text-green-700 dark:text-green-400 uppercase tracking-wider mb-1">
              ⚡ Quick Win
            </h4>
            <p className="text-sm text-green-800 dark:text-green-200">{sections.quickWin}</p>
          </div>
        )}

        {/* Motivational Close */}
        {sections.motivationalClose && (
          <div className="text-center py-2">
            <p className="text-sm italic text-gray-600 dark:text-gray-400">
              "{sections.motivationalClose}"
            </p>
          </div>
        )}

        {/* Full briefing text fallback */}
        <details className="mt-2">
          <summary className="text-xs text-gray-500 dark:text-gray-400 cursor-pointer hover:text-gray-700 dark:hover:text-gray-300">
            View full briefing text
          </summary>
          <div className="mt-2 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg text-xs text-gray-600 dark:text-gray-300 whitespace-pre-wrap font-mono max-h-60 overflow-y-auto">
            {typeof briefing === 'string' ? briefing : JSON.stringify(briefing, null, 2)}
          </div>
        </details>
      </div>
    </div>
  );
}

function parseBriefingSections(text) {
  const sections = {
    headline: '',
    priorities: [],
    councilRooms: [],
    openDecisions: [],
    overdueTasks: [],
    networkPulse: [],
    solutionsEvents: [],
    quickWin: '',
    motivationalClose: ''
  };

  if (!text || typeof text !== 'string') return sections;

  // Helper to extract section content between headers
  const extractSection = (headerPattern, nextPattern, isArray = false) => {
    const regex = new RegExp(`${headerPattern}[\\s\\S]*?(?=${nextPattern}|$)`);
    const match = text.match(regex);
    if (!match) return isArray ? [] : '';

    let content = match[0].replace(headerPattern, '').trim();
    if (isArray) {
      // Split by newlines and clean up
      return content.split('\n')
        .map(line => line.replace(/^[-•*]\s*/, '').trim())
        .filter(line => line && !line.match(/^(TODO|TBD|None)/i));
    }
    return content;
  };

  // Extract headline (after HEADLINE header, before next numbered section)
  const headlineMatch = text.match(/1\.\s*HEADLINE[:\s]*([\s\S]*?)(?=\n(?:2\.|\d\.))/i);
  if (headlineMatch) sections.headline = headlineMatch[1].trim();

  // Extract today's priorities
  const prioritiesText = extractSection(/2\.\s*TODAY'?S\s*PRIORITIES[:\s]*/i, /3\.\s*COUNCIL/i, false);
  if (prioritiesText) {
    // Parse bullet points - each might have action, why, duration
    const priorityLines = prioritiesText.split('\n').filter(line => line.trim());
    sections.priorities = priorityLines.map(line => {
      // Try to extract duration
      const durationMatch = line.match(/(\d+)\s*(min|hour|minutes|hours)/i);
      const duration = durationMatch ? `${durationMatch[1]} ${durationMatch[2]}` : '';
      // Remove duration from action text
      const action = line.replace(durationMatch?.[0] || '', '').replace(/—|–|-/g, '').trim();
      return { action, why: '', duration };
    });
  }

  // Extract council rooms section (3.)
  const councilText = extractSection(/3\.\s*COUNCIL\s*ROOMS[:\s]*/i, /4\.\s*NETWORK/i, false);
  if (councilText) {
    // Parse overdue tasks
    const overdueMatches = councilText.match(/Overdue task[s]?[:\s]*([\s\S]*?)(?=Open decisions|Pending|$)/i);
    if (overdueMatches) {
      sections.overdueTasks = overdueMatches[1].split('\n')
        .filter(l => l.trim())
        .map(l => {
          const parts = l.split('—');
          return {
            task: parts[0]?.replace(/^[-•*]\s*/, '').trim(),
            room: parts[1]?.trim() || '',
            days_overdue: parseInt(l.match(/(\d+)\s*days?/i)?.[1] || '0')
          };
        });
    }

    // Parse open decisions
    const decisionMatches = councilText.match(/Open decision[s]?[:\s]*([\s\S]*?)(?=Pending|$)/i);
    if (decisionMatches) {
      sections.openDecisions = decisionMatches[1].split('\n')
        .filter(l => l.trim())
        .map(l => ({
          decision: l.replace(/^[-•*]\s*/, '').trim(),
          room: '',
          deadline: null
        }));
    }
  }

  // Extract network pulse (4.)
  const networkText = extractSection(/4\.\s*NETWORK\s*PULSE[:\s]*/i, /5\.\s*SOLUTIONS/i, false);
  if (networkText) {
    sections.networkPulse = networkText.split('\n').filter(l => l.trim());
  }

  // Extract solutions & events (5.)
  const solutionsText = extractSection(/5\.\s*SOLUTIONS\s*&\s*EVENTS[:\s]*/i, /6\.\s*QUICK/i, false);
  if (solutionsText) {
    sections.solutionsEvents = solutionsText.split('\n').filter(l => l.trim());
  }

  // Extract quick win (6.)
  const quickWinMatch = text.match(/6\.\s*QUICK\s*WIN[:\s]*([\s\S]*?)(?=7\.|MOTIVATIONAL|$)/i);
  if (quickWinMatch) sections.quickWin = quickWinMatch[1].trim();

  // Extract motivational close (7.)
  const motivationalMatch = text.match(/7\.\s*MOTIVATIONAL\s*CLOSE[:\s]*([\s\S]*?)$/i);
  if (motivationalMatch) sections.motivationalClose = motivationalMatch[1].trim();

  return sections;
}