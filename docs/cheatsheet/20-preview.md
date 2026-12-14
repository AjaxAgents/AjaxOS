<!-- summary: the whole of AjaxOS running inside one browser tab, with nothing installed -->
## The browser preview

Some people can't install Python (locked-down company laptops). The browser preview runs the **real** AjaxOS server code
inside a web page, using Pyodide (Python built for browsers). Nothing is installed and no server is needed.

### Building it

[build_preview.py](@scripts/build_preview.py:build) makes a folder, `build/preview/`, that any plain web host can serve:

- Python for the browser and the libraries AjaxOS needs, checked against Pyodide's own checksums. Some hosts won't serve
  .zip files, so each archive is stored unpacked by [unpack_archive](@scripts/build_preview.py:unpack_archive) and rebuilt
  in the browser.
- AjaxOS's own code as one file, `app.json`, from [app_files](@scripts/build_preview.py:app_files).
- The normal website files, unchanged, and a version stamp so browsers pick up new builds.

### Starting it

[boot.js](@preview/boot.js:boot) runs when the page opens:

1. Load Python, rebuild the library archives ([rebuildArchive](@preview/boot.js:rebuildArchive)) and install them. Files are
   kept in the browser's cache ([cachedFetch](@preview/boot.js:cachedFetch)), so the second visit starts in seconds.
2. Write AjaxOS's code into Python's in-memory files and start the app with the demo data
   ([start](@preview/bridge.py:start)). The database is saved in the browser, so changes survive a reload.
3. Load the normal website. Its requests are handed straight to the Python app by [request](@preview/bridge.py:request)
   instead of going over the network.

If something goes wrong (a blocked file, a stuck download), [fail](@preview/boot.js:fail) shows a clear message instead of
a progress bar that never moves.

Because the same code runs in both places, the backend must stay "Pyodide-friendly": no threads, and no libraries that
only work on a normal computer.
