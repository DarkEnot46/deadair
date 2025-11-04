# Pixel Triangle Web Build

This project contains the original `pixel_triangle.py` desktop experience and a lightweight wrapper (`pixel_triangle_web.py`) that lets the game run under [pygbag](https://github.com/pygame-web/pygbag) so it can be published as a static site (e.g., on Netlify).

## Local Web Build

```bash
python3 -m pip install -r requirements.txt
python3 -m pygbag --build pixel_triangle_web.py
python3 -m http.server 8000 --directory build/web
```

The `--build` flag tells pygbag to only emit the static assets under `build/web/` without starting its local preview server. The generated folder contains an `index.html`, the compiled WebAssembly payload, and a `game.apk` archive that embeds Python and your `assets/` tree.

## Netlify Deployment

Deploying the game to Netlify only requires connecting the repository:

- The root-level `netlify.toml` supplies a build command that upgrades `pip`, installs the Python packaging requirements, and runs the same `pygbag --build` step Netlify's CI environment.
- The `publish` directory is `build/web`, which Netlify will serve once the build completes.
- `runtime.txt` pins the build image to Python 3.11—pygbag downloads the matching WebAssembly runtime automatically at build time.

After the first successful deploy you can trigger redeploys directly from Netlify (no manual rebuild necessary) or run the local steps above to test changes before pushing.

### Large Asset Considerations

- The `assets/videos` directory contains multi-megabyte MP4 files. Netlify can serve them, but each deploy will upload the entire asset set. Consider trimming unused media or enabling Netlify Large Media if you need to keep the raw videos.
- During local builds pygbag reaches out to the official CDN for its template and runtime files. Make sure the build machine has outbound network access; the command will retry indefinitely if the CDN is unreachable.

## Repository Layout Highlights

- `pixel_triangle.py` – the original Pygame implementation.
- `pixel_triangle_web.py` – web-friendly entry point that stubs MoviePy usage for browser builds.
- `assets/` – images, audio, and video files that are bundled into the web build.
- `web/` – a separate JavaScript prototype (PixiJS). It is not part of the pygbag build but can be hosted independently if needed.
