/**
 * CSP-init.js - Externalized inline scripts for strict CSP compliance
 * Contains: theme detection, error handler, badge remover, PostHog init
 */

// ============== THEME DETECTION ==============
(function() {
  // Early theme detection to prevent flash
  var theme = localStorage.getItem('gcn-theme-preference');
  if (theme === 'dark' || (theme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
    document.documentElement.classList.add('dark');
    document.documentElement.setAttribute('data-theme', 'dark');
  } else {
    document.documentElement.setAttribute('data-theme', 'light');
  }
})();

// ============== ERROR HANDLER ==============
window.addEventListener("error",function(e){if(e.error instanceof DOMException&&e.error.name==="DataCloneError"&&e.message&&e.message.includes("PerformanceServerTiming")){e.stopImmediatePropagation();e.preventDefault()}},true);

// ============== EMERGENT BADGE REMOVER ==============
(function () {
  function isEmergentBadge(node) {
    if (!node || node.nodeType !== 1) return false;
    try {
      if (node.id && /emergent/i.test(node.id)) return true;
      if (node.hasAttribute && node.hasAttribute('data-emergent-badge')) return true;
      if (node.className && typeof node.className === 'string' && /emergent/i.test(node.className)) return true;
      if (node.tagName === 'A' && node.href && /emergent/i.test(node.href)) return true;
      var txt = (node.textContent || '').trim();
      if (/Made with\s+Emergent/i.test(txt)) return true;
      if (node.querySelector) {
        var inner = node.querySelector('a[href*="emergent"], [id*="emergent"], [data-emergent-badge], img[src*="emergent"]');
        if (inner) return true;
      }
      var st = node.style || {};
      if (st.position === 'fixed' && node.parentNode === document.body && node.id !== 'root') {
        var r = node.getBoundingClientRect && node.getBoundingClientRect();
        if (r && r.bottom > window.innerHeight - 80 && r.right > window.innerWidth - 300) return true;
      }
    } catch (e) { /* ignore */ }
    return false;
  }
  function removeBadges(root) {
    try {
      var scope = root || document;
      var sel = '#emergent-badge, [id*="emergent-badge"], [data-emergent-badge], [class*="emergent"], a[href*="emergent"], img[src*="emergent"]';
      var matches = scope.querySelectorAll ? scope.querySelectorAll(sel) : [];
      for (var i = 0; i < matches.length; i++) {
        var el = matches[i];
        if (el && el.parentNode) el.parentNode.removeChild(el);
      }
      var bodyChildren = document.body ? document.body.children : [];
      for (var k = bodyChildren.length - 1; k >= 0; k--) {
        var child = bodyChildren[k];
        if (child && child.id !== 'root' && child.tagName !== 'SCRIPT' && child.tagName !== 'STYLE' && child.tagName !== 'NOSCRIPT' && child.tagName !== 'LINK') {
          if (isEmergentBadge(child)) {
            child.parentNode.removeChild(child);
          }
        }
      }
    } catch (e) { /* ignore */ }
  }
  function start() {
    removeBadges(document);
    var badge = document.getElementById('emergent-badge');
    if (badge) badge.remove();
    try {
      var mo = new MutationObserver(function (mutations) {
        for (var i = 0; i < mutations.length; i++) {
          var m = mutations[i];
          if (m.addedNodes && m.addedNodes.length) {
            for (var j = 0; j < m.addedNodes.length; j++) {
              var n = m.addedNodes[j];
              if (isEmergentBadge(n)) {
                try { n.parentNode && n.parentNode.removeChild(n); } catch (e) {}
              } else if (n && n.nodeType === 1) {
                removeBadges(n);
              }
            }
          }
        }
      });
      mo.observe(document.documentElement, { childList: true, subtree: true });
    } catch (e) { /* ignore */ }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
  window.addEventListener('load', function () {
    removeBadges(document);
    var sweepCount = 0;
    var sweepInterval = setInterval(function() {
      removeBadges(document);
      sweepCount++;
      if (sweepCount >= 10) clearInterval(sweepInterval);
    }, 1000);
  });
})();

// ============== POSTHOG ANALYTICS ==============
!(function (t, e) {
  var o, n, p, r;
  e.__SV ||
    ((window.posthog = e),
    (e._i = []),
    (e.init = function (i, s, a) {
      function g(t, e) {
        var o = e.split(".");
        if (2 == o.length) ((t = t[o[0]]), (e = o[1]));
        (t[e] = function () {
          t.push([e].concat(Array.prototype.slice.call(arguments, 0)));
        });
      }
      ((p = t.createElement("script")).type = "text/javascript"),
        (p.crossOrigin = "anonymous"),
        (p.async = !0),
        (p.src = s.api_host.replace(".i.posthog.com", "-assets.i.posthog.com") + "/static/array.js"),
        (r = t.getElementsByTagName("script")[0]).parentNode.insertBefore(p, r);
      var u = e;
      for (
        void 0 !== a ? (u = e[a] = []) : (a = "posthog"),
          u.people = u.people || [],
          u.toString = function (t) {
            var e = "posthog";
            return "posthog" !== a && (e += "." + a), t || (e += " (stub)"), e;
          },
          u.people.toString = function () {
            return u.toString(1) + ".people (stub)";
          },
          o =
            "init me ws ys ps bs capture je Di ks register register_once register_for_session unregister unregister_for_session Ps getFeatureFlag getFeatureFlagPayload isFeatureEnabled reloadFeatureFlags updateEarlyAccessFeatureEnrollment getEarlyAccessFeatures on onFeatureFlags onSurveysLoaded onSessionId getSurveys getActiveMatchingSurveys renderSurvey canRenderSurvey canRenderSurveyAsync identify setPersonProperties group resetGroups setPersonPropertiesForFlags resetPersonPropertiesForFlags setGroupPropertiesForFlags resetGroupPropertiesForFlags reset get_distinct_id getGroups get_session_id get_session_replay_url alias set_config startSessionRecording stopSessionRecording sessionRecordingStarted captureException loadToolbar get_property getSessionProperty Es $s createPersonProfile Is opt_in_capturing opt_out_capturing has_opted_in_capturing has_opted_out_capturing clear_opt_in_out_capturing Ss debug xs getPageViewId captureTraceFeedback captureTraceMetric".split(
              " "
            ),
          n = 0;
        n < o.length;
        n++
      )
        g(u, o[n]);
      e._i.push([i, s, a]);
    }),
    (e.__SV = 1));
})(document, window.posthog || []);

posthog.init("phc_xAvL2Iq4tFmANRE7kzbKwaSqp1HJjN7x48s3vr0CMjs", {
  api_host: "https://us.i.posthog.com",
  person_profiles: "identified_only",
  session_recording: {
    recordCrossOriginIframes: true,
    capturePerformance: false,
  },
});
