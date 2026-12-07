// Lane R: fetch and decode a recorded line for Story/VoiceWeb.cs. The browser decodes the MP3 off the game's thread,
// at the recordings' own rate (22.05 kHz, mono); C# polls the job, then copies the samples out into an AudioClip.
mergeInto(LibraryManager.library, {
  VoiceWeb_Fetch: function (url) {
    var u = UTF8ToString(url);
    var V = Module.beetsVoice || (Module.beetsVoice = { n: 0, jobs: {} });
    if (!V.ctx) {
      var C = window.OfflineAudioContext || window.webkitOfflineAudioContext;
      try { V.ctx = new C(1, 1, 22050); } catch (e) { try { V.ctx = new C(1, 1, 44100); } catch (e2) { V.ctx = null; } }
    }
    var id = ++V.n, job = V.jobs[id] = { state: 0 };
    if (!V.ctx) { job.state = -1; return id; }
    fetch(u).then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(function (b) {
        return new Promise(function (ok, no) { var p = V.ctx.decodeAudioData(b, ok, no); if (p && p.catch) p.catch(no); });
      })
      .then(function (a) { job.buf = a; job.state = 1; })
      .catch(function (e) { job.state = -1; console.warn('voice line not loaded:', u, e && (e.message || e.name)); });
    return id;
  },
  // 0 = on its way, -1 = failed (or no such job), otherwise its length in samples
  VoiceWeb_State: function (id) {
    var j = Module.beetsVoice && Module.beetsVoice.jobs[id];
    if (!j) return -1;
    return j.state === 1 ? j.buf.length : j.state;
  },
  VoiceWeb_Rate: function (id) {
    var j = Module.beetsVoice && Module.beetsVoice.jobs[id];
    return j && j.buf ? j.buf.sampleRate : 0;
  },
  // copies the first channel into dst (n samples) and forgets the job
  VoiceWeb_Take: function (id, dst, n) {
    var V = Module.beetsVoice, j = V && V.jobs[id];
    if (j && j.buf && dst && n > 0) HEAPF32.set(j.buf.getChannelData(0).subarray(0, n), dst >> 2);
    if (V) delete V.jobs[id];
  },
});
