// Lane Z: the warm-up's progress goes to the page's own loading screen (index.html), which stays up from the download
// through Prewarm and fades straight onto the title: one loading screen, not two with a jump between them, and its bar
// is animated by the browser's compositor, so it keeps moving while a shader compile holds the game's thread.
// k is 0..1 (the warm-up's share done), 2 when done. Returns 1 while the page shows it, 0 when the game must draw its own.
mergeInto(LibraryManager.library, {
  BeetsWeb_Load: function (k) { return typeof window.beetsLoad === 'function' ? window.beetsLoad(k) : 0; },
});
