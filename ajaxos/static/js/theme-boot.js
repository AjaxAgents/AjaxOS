// Runs before anything is drawn so a dark-theme user never sees a white flash.
// (Their saved theme is copied into the browser by store.js -> applyLookPrefs.)
try { document.documentElement.dataset.theme = localStorage.getItem('ajaxos:theme') || 'light'; } catch (e) { /* storage blocked */ }
