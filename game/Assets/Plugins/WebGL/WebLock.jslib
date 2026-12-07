// Lane V: whether the browser really holds the pointer. Unity's Cursor.lockState keeps saying Locked after the browser
// gives the pointer back (Esc, switching tabs), so the game could not tell it should pause (UI/WebLock.cs).
mergeInto(LibraryManager.library, {
  BeetsWeb_Locked: function () { return document.pointerLockElement ? 1 : 0; },
});
