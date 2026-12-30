# Nuxt 4 dependency maintenance — 2026-12-30

This update migrates the existing project from Nuxt 3 to supported Nuxt 4.7.1, preserving the root directory layout, all tool routes, local storage keys and map datasets. Node 24 LTS is pinned by `engines.node` for reproducible local/Vercel builds (validated with Node 24.24.0). The lockfile resolves Vue 3.5.46, Vue Router 5.5.3, PWA module 2.0.5 and compatible framework modules. The unused validation adapter was removed, Zod updated, and the unused DevTools and Tailwind config viewer disabled. DevTools and `simple-git` no longer occur in the resolved lockfile.

## Advisory snapshot

Measured against npm's advisory registry on 2026-12-30, comparing the original lockfile at `8141f38256fda6b37b63981fed68a48edb8af2fd` with the newly resolved lockfile. Counts include npm's dependent-package/metavulnerability entries; they are not counts of demonstrated exploits.

| Audit | Before | After |
| --- | --- | --- |
| `npm audit --json` | 64 (6 critical, 32 high, 23 moderate, 3 low) | 13 (0 critical, 1 high, 9 moderate, 3 low) |
| `npm audit --omit=dev --json` | 57 (6 critical, 31 high, 17 moderate, 3 low) | 10 (0 critical, 1 high, 9 moderate, 0 low) |

Only three package names in the resolved lock remain directly matched by npm's bulk advisory endpoint:

- `tar@7.5.24` (high): Nitro → `@vercel/nft` → `@mapbox/node-pre-gyp`, used in build/output tracing. The parent still declares tar `^7.4.0`; a forced incompatible major override would be unsafe. Follow supported upstream upgrades. Example [advisory](https://github.com/advisories/GHSA-25mm-r35j-6hgm).
- `minimatch@10.2.6` (moderate): Nitro → `archiver` → `readdir-glob`, used by build/archive tooling. [Advisory](https://github.com/advisories/GHSA-g3hv-75wg-m249).
- `koa@2.16.4` (low): Tailwind config viewer tooling (viewer disabled). [Advisory](https://github.com/advisories/GHSA-hmmp-q352-cg4j).

These paths are build tooling in this project; none of those packages appeared in the emitted production node-server's `node_modules` or its chunk imports. The omit-dev audit still sees packages declared as production dependencies because Nuxt itself is declared there, not because every package is bundled into the deployed server. This is a risk reduction, not a claim of zero risk or evidence of any security incident. Continue to refresh advisories with `npm audit` and review upstream versions rather than forcing incompatible upgrades.

## PWA and telemetry compatibility

The PWA manifest now has an explicit link, the current `generateSW` option retains existing cache and shared-link query rules, and the PWA prompt watches reactive getters so later install/update events are observed. No local storage or cache deletion was introduced. Map assets remain excluded from precache. Nuxt 4 defers the requested query for prerendered pages until hydration resolves; map initialization now waits for that restored route and the actual map element before restoring shared and local workspace state. This preserves coordinates, zoom and temporary public layers without writing them into personal map preferences. Existing Vercel Web Analytics and Speed Insights endpoints are retained; the Router 4-only Analytics adapter is replaced by the documented script, and additional soft-navigation Speed Insights collection is explicitly disabled.

In isolated Chromium, an old #9 worker installed this version; an ordinary close/reopen activated it and preserved exact synthetic note, draft and saved-route storage bytes. The old UI did not display its waiting-worker update prompt; the corrected candidate displayed both first-install offline readiness and a synthetic second-revision update prompt, and the explicit update action preserved the saved note. Cached notes, craft and radio pages were tested offline; no complete-map offline guarantee is made. Physical Safari/iOS installation was not tested.

Official references: [Nuxt 4 migration](https://nuxt.com/docs/4.x/getting-started/upgrade), [Vercel Node.js versions](https://vercel.com/docs/functions/runtimes/node-js/node-js-versions), [Vercel Web Analytics](https://vercel.com/docs/analytics/quickstart), [Vercel Speed Insights](https://vercel.com/docs/speed-insights/quickstart).
